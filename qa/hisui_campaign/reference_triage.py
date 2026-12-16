"""Read-only first pass on an assembled Windows root; never clears a MapID.

The scoped reader and file listing come from the QA host. No game or Ruby
execution, path discovery, save-file reads, ID assignment, or report writes.
"""
from __future__ import annotations

from collections import Counter
from hashlib import sha256
import re

from qa.unified_campaign.johto_mapping import attributes
from server.ruby_marshal import loads

MAX_INPUT = 16_000_000
MAX_CORPUS = 256_000_000
MAP_FILE = re.compile(r"Data/Map([0-9]{3,4})\.rxdata\Z", re.I)
MAP_SHAPED = re.compile(r"Data/Map[0-9].*\.rxdata\Z", re.I)
SECTION = re.compile(r"\[([0-9]{1,4})(?:,([0-9]{1,2}))?\]\Z")
EDGE = re.compile(r"([0-9]{1,4})\s*,\s*(?:North|South|East|West|[NSEW])\s*,\s*-?[0-9]+\s*,\s*([0-9]{1,4})\s*,\s*(?:North|South|East|West|[NSEW])\s*,\s*-?[0-9]+\Z", re.I)
GPS = re.compile(r"([0-9]{1,4})\s*,\s*[0-9]+\s*,\s*[0-9]+\Z")
DECIMAL = re.compile(r"[0-9]{1,4}\Z")
OPEN_REVIEW = (
    "runtime_scripts_and_plugins", "computed_or_indirect_transfers",
    "synthetic_save_reopen", "pending_pr_reservations",
)

def map_id(value):
    return type(value) is int and 1 <= value <= 9999


def collect(*, listing, read, event_scripts=None):
    """Return positive observations and an explicit incomplete result."""
    if not isinstance(listing, (list, tuple)) or not all(isinstance(p, str) for p in listing):
        raise ValueError("invalid scoped listing")
    files = set(listing)
    if len(files) != len(listing) or len({path.casefold() for path in files}) != len(files):
        raise ValueError("ambiguous Windows file list")
    consumed = 0
    read_sha256 = {}
    observations = {kind: set() for kind in (
        "indexed_ids", "map_file_ids", "transfer_destinations", "metadata_ids", "connection_ids",
    )}
    opaque = Counter()
    sampled = {}

    def note(reason, where):
        opaque[reason] += 1
        if len(sampled.setdefault(reason, [])) < 5:
            sampled[reason].append(where)

    def read_known(path):
        nonlocal consumed
        if path not in files:
            note("missing_source", path)
            return None
        blob = read(path)
        if not isinstance(blob, bytes) or not 0 < len(blob) <= MAX_INPUT:
            raise ValueError(f"unexpected reference input: {path}")
        consumed += len(blob)
        if consumed > MAX_CORPUS:
            raise ValueError("Hisui reference corpus too large")
        read_sha256[path] = sha256(blob).hexdigest()
        return blob

    def record(kind, value, where):
        if map_id(value):
            observations[kind].add(value)
        else:
            note("invalid_or_out_of_scope_id", where)

    def route(obj, where, *, standalone=False):
        if event_scripts is None:
            return
        if standalone:
            moves = [obj]
        else:
            moves = attributes(obj, "RPG::MoveRoute", where).get("@list")
        if not isinstance(moves, list):
            note("invalid_move_route", where)
            return
        for index, move in enumerate(moves):
            source = f"{where}/move{index}"
            values = attributes(move, "RPG::MoveCommand", source)
            if values.get("@code") == 45:
                args = values.get("@parameters")
                event_scripts(args if isinstance(args, list) and len(args) == 1 else [], source)

    def commands(sequence, where):
        if not isinstance(sequence, list):
            raise ValueError(f"invalid event command list: {where}")
        pending = []
        start = None
        for i, cmd in enumerate(sequence):
            position = f"{where}/{i}"
            fields = attributes(cmd, "RPG::EventCommand", position)
            code, args = fields.get("@code"), fields.get("@parameters")
            if type(code) is not int or not isinstance(args, list):
                raise ValueError(f"invalid event command: {position}")
            if event_scripts is not None:
                if code != 655 and pending:
                    event_scripts(pending, start)
                    pending = []
                if code == 355:
                    pending, start = [args[0] if len(args) == 1 else None], position
                elif code == 655:
                    if pending:
                        pending.append(args[0] if len(args) == 1 else None)
                    else:
                        note("orphan_inline_script_continuation", position)
                elif code == 111 and args and args[0] == 12:
                    event_scripts(args[1:] if len(args) == 2 else [], position)
                elif code == 209 and len(args) == 2:
                    route(args[1], position)
                elif code == 509 and len(args) == 1:
                    route(args[0], position, standalone=True)
            if code == 201:
                if len(args) != 6 or any(type(v) is not int for v in args) or args[0] != 0:
                    note("nonliteral_transfer", position)
                else:
                    record("transfer_destinations", args[1], position)
            elif code in (111, 122, 209, 355, 509, 655):
                note("possible_indirect_reference", position)
        if pending:
            event_scripts(pending, start)

    index = read_known("Data/MapInfos.rxdata")
    if index is None:
        raise ValueError("MapInfos absent from candidate")
    entries = loads(index)
    if not isinstance(entries, dict) or not entries:
        raise ValueError("invalid MapInfos")
    for mid, info in entries.items():
        if not map_id(mid):
            raise ValueError("invalid MapInfos MapID")
        record("indexed_ids", mid, "MapInfos")
        path = f"MapInfos/{mid}"
        owner = attributes(info, "RPG::MapInfo", path)
        parent = owner.get("@parent_id")
        if parent != 0 or type(parent) is not int:
            record("metadata_ids", parent, path)
    for path in sorted(files):
        if not MAP_SHAPED.fullmatch(path):
            continue
        match = MAP_FILE.fullmatch(path)
        if not match:
            raise ValueError(f"invalid native map file name: {path}")
        mid = int(match[1])
        if not map_id(mid) or path != f"Data/Map{mid:03}.rxdata":
            raise ValueError(f"noncanonical native map file name: {path}")
        record("map_file_ids", mid, path)
        fields = attributes(loads(read_known(path)), "RPG::Map", path)
        events = fields.get("@events")
        if not isinstance(events, dict):
            raise ValueError(f"malformed events: {path}")
        for eid, evt in events.items():
            if type(eid) is not int or eid < 1:
                raise ValueError(f"invalid event id: {path}")
            event = f"{path}/event{eid}"
            pages = attributes(evt, "RPG::Event", event).get("@pages")
            if not isinstance(pages, list):
                raise ValueError(f"malformed pages: {event}")
            for i, page in enumerate(pages):
                position = f"{event}/page{i}"
                fields = attributes(page, "RPG::Event::Page", position)
                commands(fields.get("@list"), position)
                if fields.get("@move_route") is not None:
                    note("move_route_requires_review", position)
                    route(fields["@move_route"], position)
    if observations["indexed_ids"] != observations["map_file_ids"]:
        raise ValueError("MapInfos differs from physical map set")

    source = read_known("Data/CommonEvents.rxdata")
    if source is not None:
        common = loads(source)
        if not isinstance(common, list):
            raise ValueError("invalid native common events table")
        for i, event in enumerate(common):
            if event is not None:
                where = f"CommonEvents/{i}"
                commands(attributes(event, "RPG::CommonEvent", where).get("@list"), where)

    source = read_known("Data/System.rxdata")
    if source is not None:
        system = attributes(loads(source), "RPG::System", "Data/System.rxdata")
        record("metadata_ids", system.get("@start_map_id"), "System/start")
        if system.get("@edit_map_id"):
            record("metadata_ids", system["@edit_map_id"], "System/editor")

    for path, klass, field in (
        ("Data/map_metadata.dat", "GameData::MapMetadata", "@id"),
        ("Data/encounters.dat", "GameData::Encounter", "@map"),
    ):
        source = read_known(path)
        if source is None:
            continue
        rows = loads(source)
        if not isinstance(rows, dict):
            raise ValueError(f"invalid compiled layer: {path}")
        for i, obj in enumerate(rows.values()):
            where = f"{path}/{i}"
            fields = attributes(obj, klass, where)
            record("metadata_ids", fields.get(field), where)
            if fields.get("@dive_map_id"):
                record("metadata_ids", fields["@dive_map_id"], where)
            pose = fields.get("@teleport_destination")
            if pose is not None:
                if isinstance(pose, list) and len(pose) == 3 and all(type(v) is int for v in pose):
                    record("metadata_ids", pose[0], where)
                else:
                    note("invalid_healing_destination", where)

    source = read_known("Data/map_connections.dat")
    if source is not None:
        edges = loads(source)
        if not isinstance(edges, list):
            raise ValueError("invalid compiled connection table")
        for i, row in enumerate(edges):
            where = f"Data/map_connections.dat/{i}"
            if isinstance(row, list) and len(row) == 6:
                for endpoint in (row[0], row[3]):
                    record("connection_ids", endpoint, where)
            else:
                note("unrecognized_connection", where)

    for name in ("map_metadata.txt", "encounters.txt", "map_connections.txt"):
        path = "PBS/" + name
        source = read_known(path)
        if source is None:
            continue
        for i, line in enumerate(source.decode("utf-8-sig").splitlines(), 1):
            raw = line.partition("#")[0].strip()
            if not raw:
                continue
            where = f"{path}/{i}"
            if name == "map_connections.txt":
                match = EDGE.fullmatch(raw)
                if match:
                    for end in match.groups():
                        record("connection_ids", int(end), where)
                else:
                    note("unrecognized_connection", where)
            elif raw.startswith("["):
                match = SECTION.fullmatch(raw)
                if match and (name != "map_metadata.txt" or match[2] is None):
                    record("metadata_ids", int(match[1]), where)
                else:
                    note("unrecognized_section", where)
            elif name == "map_metadata.txt":
                key, _, value = (part.strip() for part in raw.partition("="))
                if key.casefold() == "healingspot":
                    match = GPS.fullmatch(value)
                    if match:
                        record("metadata_ids", int(match[1]), where)
                    else:
                        note("invalid_healing_destination", where)
                elif key.casefold() == "divemap":
                    if DECIMAL.fullmatch(value):
                        record("metadata_ids", int(value), where)
                    else:
                        note("invalid_dive_destination", where)

    return {"schema": "hisui-native-reference-triage-v1", "complete": False,
            "activation": False, "can_install": False,
            "observed": {kind: sorted(ids) for kind, ids in observations.items()},
            "unresolved": dict(opaque), "sample_locations": sampled,
            "inputs_sha256": read_sha256,
            "independent_review_required": list(OPEN_REVIEW)}
