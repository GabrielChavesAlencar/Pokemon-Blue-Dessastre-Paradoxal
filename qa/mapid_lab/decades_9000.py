"""Read-only Decades ownership and topology audit for the Windows MapID Lab."""
import argparse
from collections import Counter
from hashlib import sha1
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from server.ruby_marshal import loads
from projection import Projection, Source, export_map_index, map_file, parse_map_file
from registry import empty, need

PINS = Path(__file__).with_name("decades_9000_source.json")
LEGACY_TRANSFERS = {(1, 1, 1, 148): [0, 3, 25, 6, 2, 0],
                    (1, 2, 1, 10): [0, 3, 25, 6, 2, 1]}
LEGACY_ENCOUNTERS = {"2_0", "5_0", "5_1", "21_0", "28_0", "31_0", "34_0",
                     "39_0", "41_0", "44_0", "47_0", "49_0", "50_0", "51_0",
                     "66_0", "68_0", "69_0", "70_0", "75_0"}


def git_blob(raw):
    return sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest()


def projection_for(document, preserved_ids):
    revision = document["revision"]
    ids = {int(mid) for mid in document["maps"]}
    targets = {document["offset"] + mid for mid in ids}
    need(document["offset"] == 9000 and len(ids) == 207 and
         min(targets) >= 9000 and max(targets) <= 9999 and not targets & preserved_ids,
         "Decades candidate is out of block or collides with an existing owner")
    registry = empty()
    aliases = []
    evidence = "Decades:" + revision
    for mid in sorted(ids):
        key = f"base:decades:map_{mid:03d}"
        registry["maps"][key] = {"owner": "base", "id": 9000 + mid, "state": "occupied",
                                 "evidence": evidence, "history": [["reserved", evidence],
                                                                   ["occupied", evidence]]}
        aliases.append((Source("decades", revision, mid), key))
    return Projection(registry, aliases)


def stock_map_ids(data):
    return {parse_map_file(p.name) for p in data.glob("Map[0-9]*.rxdata")}


def event_commands(maps):
    for mid, row in maps:
        for eid, event in row.attrs["@events"].items():
            for number, page in enumerate(event.attrs["@pages"], 1):
                for index, command in enumerate(page.attrs["@list"]):
                    yield (mid, eid, number, index), command.attrs


def audit_transfers(commands, project, revision, assembly_ids):
    legacy = {}
    projected = 0
    for key, cmd in commands:
        if cmd["@code"] != 201:
            continue
        value = cmd["@parameters"]
        if key in LEGACY_TRANSFERS:
            need(value == LEGACY_TRANSFERS[key] and 3 not in assembly_ids,
                 f"historical Map003 transfer changed or gained an owner: {key}")
            legacy[key] = value
            continue
        projected_row = project.reference({"profile": "decades", "revision": revision,
                                           "role": "event-transfer", "value": value})
        need(projected_row[:1] == value[:1] and projected_row[2:] == value[2:],
             f"transfer changed coordinates/flags: {key}")
        if key[:3] == (32, 3, 1) and value == [0, 77, 19, 17, 2, 1]:
            need(projected_row == [0, 9077, 19, 17, 2, 1], "airport lost its authored arrival")
        projected += 1
    need(legacy == LEGACY_TRANSFERS and projected == 1121, "pinned transfers changed")
    return projected


def read_tables(data):
    files = ("System.rxdata", "MapInfos.rxdata", "encounters.dat", "map_connections.dat",
             "map_metadata.dat", "metadata.dat", "player_metadata.dat", "town_map.dat")
    return {rel: loads((data / rel).read_bytes()) for rel in files}


def system_point(table):
    data = table.attrs
    return [data[key] for key in ("@start_map_id", "@start_x", "@start_y", "@edit_map_id")]


def compiled_audit(tables, decades, world):
    encounters = tables["encounters.dat"]
    connections = tables["map_connections.dat"]
    metadata = tables["map_metadata.dat"]
    home = tables["metadata.dat"][0].attrs.get("@home")
    player_homes = [v.attrs["@home"] for v in tables["player_metadata.dat"].values() if v.attrs.get("@home")]
    points = [p for r in tables["town_map.dat"].values() for p in r.attrs["@point"]]
    matched = Counter()
    old_encounters = {}
    for key, record in encounters.items():
        attrs = record.attrs
        identity = f'{attrs["@map"]}_{attrs["@version"]}'
        need(str(key) == identity and attrs["@id"] == key, "compiled encounter identity drift")
        suffix = attrs["@pbs_file_suffix"]
        suffix = suffix.decode("utf-8") if isinstance(suffix, bytes) else suffix
        matched[str(suffix)] += 1
        if identity in LEGACY_ENCOUNTERS:
            old_encounters[identity] = {"pbs_suffix": suffix, "physical_in_runtime": attrs["@map"] in world}
    return {
        "encounters": len(encounters),
        "encounters_by_pbs_suffix": dict(matched),
        "historical_encounter_slots": old_encounters,
        "connections": len(connections),
        "connections_touching_stock": [row for row in connections if row[0] in decades or row[3] in decades],
        "metadata": len(metadata),
        "metadata_on_stock": len(set(metadata) & decades),
        "metadata_without_map": sorted(set(metadata) - world),
        "home": home,
        "player_homes": player_homes,
        "town_points": len(points),
        "town_points_with_stock_destination": sum(len(row) > 4 and row[4] in decades for row in points),
        "town_points_with_missing_destination": sorted({row[4] for row in points if len(row) > 4 and
                                                        row[4] is not None and row[4] != 0 and row[4] not in world}),
    }


def read_source(data, document):
    ids = {int(mid) for mid in document["maps"]}
    need(stock_map_ids(data) == ids, "pinned Decades physical inventory disagrees")
    for rel, digest in document["tables"].items():
        need(git_blob((data / rel).read_bytes()) == digest, f"Decades donor table mismatch: {rel}")
    parsed = []
    for mid in sorted(ids):
        raw = (data / map_file(mid)).read_bytes()
        need(git_blob(raw) == document["maps"][str(mid)], f"Decades donor map mismatch: {mid}")
        parsed.append((mid, loads(raw)))
    return parsed, read_tables(data)


def audit(data, *, mode):
    document = json.loads(PINS.read_text(encoding="utf-8"))
    revision = document["revision"]
    old = {int(mid) for mid in document["maps"]}
    if mode == "donor":
        maps, tables = read_source(data, document)
    else:
        tables = read_tables(data)
        maps = []
        for mid in sorted(old):
            raw = (data / map_file(mid)).read_bytes()
            need(git_blob(raw) == document["maps"][str(mid)], f"compiled Decades differs from pinned map {mid}")
            maps.append((mid, loads(raw)))
    index = tables["MapInfos.rxdata"]
    physical = stock_map_ids(data)
    need(isinstance(index, dict) and set(index) == physical and old <= physical,
         "physical/indexed ownership or MapInfos shape differs")
    other = physical - old
    if mode == "runtime":
        need(len(index) == 990 and Counter(mid // 1000 for mid in other) ==
             {0: 182, 1: 74, 2: 211, 3: 144, 4: 7, 5: 165}, "mounted region ownership differs")
    project = projection_for(document, other)
    plan = export_map_index(project, ((Source("decades", revision, mid), map_file(mid),
                                        index[mid].attrs["@parent_id"]) for mid in sorted(old)))
    parents = sum(row["parent_id"] != 0 for row in plan.values())
    need(len(plan) == 207 and parents == 203, "stock hierarchy changed")
    transfers = audit_transfers(event_commands(maps), project, revision, physical)
    compiled = compiled_audit(tables, old, physical)
    if mode == "donor":
        need(set(compiled["historical_encounter_slots"]) == LEGACY_ENCOUNTERS and
             all(not row["physical_in_runtime"] for row in compiled["historical_encounter_slots"].values()),
             "pinned donor encounter exceptions changed")
        need(system_point(tables["System.rxdata"]) == [1, 9, 7, 33], "original System changed")
    else:
        foreign = ((mid, loads((data / map_file(mid)).read_bytes())) for mid in sorted(other))
        compiled["foreign_direct_transfers_to_old_decades"] = [
            [*key, *cmd["@parameters"]] for key, cmd in event_commands(foreign)
            if cmd["@code"] == 201 and cmd["@parameters"][0] == 0 and cmd["@parameters"][1] in old
        ]
    return {
        "mode": mode, "donor": revision, "maps_indexed": len(index), "decades": len(plan),
        "other": len(other), "nonzero_parents": parents, "system": system_point(tables["System.rxdata"]),
        "projected_examples": {"intro": 9001, "airport": 9032, "editor": 9033, "cherryhill": 9077},
        "typed_decades_transfers": transfers, "historical_missing_transfers": list(LEGACY_TRANSFERS),
        "compiled": compiled
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    parser.add_argument("--mode", choices=("donor", "runtime"), required=True)
    arguments = parser.parse_args()
    print("MAPID_QA_DECADES_9000_INVENTORY " + json.dumps(audit(arguments.data, mode=arguments.mode),
                                                      ensure_ascii=True, sort_keys=True))
