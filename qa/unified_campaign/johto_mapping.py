"""Pure Johto staging transforms for reviewed, explicitly provided MapIDs.

This module neither chooses nor reserves a destination. Use on donor-native
objects and Johto-owned PBS rows before merging them into another campaign.
"""
from __future__ import annotations

import re
from collections.abc import Mapping
from copy import deepcopy
from dataclasses import dataclass
from types import MappingProxyType

from server.ruby_marshal import RubyObject

MAX_MAP_ID = 999
MAX_ENGINE_INT = 2 ** 31 - 1
DIRECTIONS = (0, 2, 4, 6, 8)
OPPOSITE = {b"North": b"South", b"South": b"North", b"East": b"West", b"West": b"East"}
EDGE = rb"(?:North|South|East|West)"
TABS = rb"[ \t]*"
DELIM = TABS + b"," + TABS
NUMBER = rb"[0-9]{1,10}"
CONNECTION = re.compile(
    TABS + rb"(?P<a>[0-9]{1,3})" + DELIM + rb"(?P<ad>" + EDGE + b")" + DELIM +
    rb"(?P<ao>" + NUMBER + b")" + DELIM + rb"(?P<b>[0-9]{1,3})" + DELIM +
    rb"(?P<bd>" + EDGE + b")" + DELIM + rb"(?P<bo>" + NUMBER + b")" + TABS
)
# Only explicitly scoped RMXP event command types. No scripts, extensions,
# dynamic branches, common events or unknown types are silently accepted.
SAFE_EVENT_CODES = frozenset({
    0, 101, 102, 103, 104, 105, 106, 108, 112, 113, 115, 116, 118, 119,
    121, 123, 124, 125, 126, 127, 128, 129,
    131, 132, 133, 134, 135, 136,
    202, 203, 204, 205, 206, 207, 208, 210,
    221, 222, 223, 224, 225, 231, 232, 233, 234, 235, 236,
    241, 242, 245, 246, 247, 248, 249, 250, 251,
    401, 402, 403, 404, 408, 411, 412, 413,
})
DYNAMIC_EVENT_CODES = {
    111: "conditional_branch_needs_review", 117: "common_event_unreviewed",
    122: "control_variables_needs_review", 355: "ruby_script_unreviewed",
    655: "ruby_script_unreviewed",
}


class RemapBlocked(ValueError):
    """Opaque/scripted, unknown, or malformed staging reference."""

    def __init__(self, reason, where):
        self.reason = reason
        self.where = where
        super().__init__(f"{reason} at {where}")


def map_id(value):
    return type(value) is int and 1 <= value <= MAX_MAP_ID


@dataclass(frozen=True, init=False)
class RemapPlan:
    old_to_target: Mapping
    allowed_external: frozenset

    def __init__(self, pairs, *, allowed_external=()):
        table = {}
        targets = set()
        rows = pairs.items() if isinstance(pairs, Mapping) else pairs
        try:
            for row in rows:
                if not isinstance(row, (tuple, list)) or len(row) != 2:
                    raise RemapBlocked("invalid_manifest_row", "plan")
                old, target = row
                if not map_id(old) or not map_id(target):
                    raise RemapBlocked("invalid_map_id", "plan")
                if old in table or target in targets:
                    raise RemapBlocked("noninjective_manifest", "plan")
                table[old] = target
                targets.add(target)
            external = tuple(allowed_external)
        except TypeError as error:
            raise RemapBlocked("invalid_manifest", "plan") from error
        if not table or any(not map_id(mid) for mid in external):
            raise RemapBlocked("invalid_manifest", "plan")
        if len(set(external)) != len(external):
            raise RemapBlocked("duplicate_external_id", "plan")
        if set(external) & (table.keys() | targets):
            raise RemapBlocked("internal_external_id_overlap", "plan")
        object.__setattr__(self, "old_to_target", MappingProxyType(table))
        object.__setattr__(self, "allowed_external", frozenset(external))

    def resolve(self, old, where):
        if not map_id(old):
            raise RemapBlocked("invalid_map_id", where)
        if old in self.old_to_target:
            return self.old_to_target[old]
        if old in self.allowed_external:
            return old
        raise RemapBlocked("unknown_map_id", where)


def attributes(obj, expected, where):
    if not isinstance(obj, RubyObject) or obj.name != expected or not isinstance(obj.attrs, dict):
        raise RemapBlocked("unexpected_native_type", where)
    return obj.attrs


def rewrite_event_command(command, plan, *, where="event"):
    """Return a fresh RMXP command; rewrite exactly index 1 of direct 201."""
    out = deepcopy(command)
    attrs = attributes(out, "RPG::EventCommand", where)
    code, args = attrs.get("@code"), attrs.get("@parameters")
    if type(code) is not int or not isinstance(args, list):
        raise RemapBlocked("malformed_event_command", where)
    if code in DYNAMIC_EVENT_CODES:
        raise RemapBlocked(DYNAMIC_EVENT_CODES[code], where)
    if code == 201:
        if len(args) != 6 or any(type(p) is not int for p in args):
            raise RemapBlocked("malformed_transfer", where)
        if args[0] != 0:
            raise RemapBlocked("dynamic_transfer_mode", where)
        if (not all(0 <= n <= MAX_ENGINE_INT for n in args[2:4]) or
            args[4] not in DIRECTIONS or args[5] not in (0, 1)):
            raise RemapBlocked("malformed_transfer", where)
        args[1] = plan.resolve(args[1], where)
    elif code == 209:
        if len(args) != 2 or type(args[0]) is not int:
            raise RemapBlocked("malformed_move_route", where)
        validate_move_route(args[1], where)
    elif code == 509:
        if len(args) != 1:
            raise RemapBlocked("malformed_move_route", where)
        validate_move_command(args[0], where)
    elif code not in SAFE_EVENT_CODES:
        raise RemapBlocked("unknown_event_command", where)
    # Native command 202 is Set Event Location; it has no MapID field.
    return out


def validate_move_command(command, where):
    op = attributes(command, "RPG::MoveCommand", where)
    code = op.get("@code")
    if code == 45:
        raise RemapBlocked("move_route_script_unreviewed", where)
    if type(code) is not int or not 0 <= code <= 44 or not isinstance(op.get("@parameters"), list):
        raise RemapBlocked("unknown_move_command", where)


def validate_move_route(route, where):
    ops = attributes(route, "RPG::MoveRoute", where).get("@list")
    if not isinstance(ops, list):
        raise RemapBlocked("malformed_move_route", where)
    for command in ops:
        validate_move_command(command, where)


def rewrite_map_events(native_map, plan, *, old_id):
    if not map_id(old_id) or old_id not in plan.old_to_target:
        raise RemapBlocked("map_not_in_manifest", "map")
    where = f"Map{old_id:03d}"
    output = deepcopy(native_map)
    events = attributes(output, "RPG::Map", where).get("@events")
    if not isinstance(events, dict):
        raise RemapBlocked("malformed_map_events", where)
    for event_number, event in events.items():
        if type(event_number) is not int or event_number < 1:
            raise RemapBlocked("invalid_event_id", where)
        event_where = f"{where}/event{event_number}"
        attrs = attributes(event, "RPG::Event", event_where)
        pages = attrs.get("@pages")
        if attrs.get("@id") != event_number or not isinstance(pages, list):
            raise RemapBlocked("malformed_event_pages", event_where)
        for index, page in enumerate(pages, 1):
            page_where = f"{event_where}/page{index}"
            fields = attributes(page, "RPG::Event::Page", page_where)
            if "@move_route" in fields:
                validate_move_route(fields["@move_route"], page_where)
            commands = fields.get("@list")
            if not isinstance(commands, list):
                raise RemapBlocked("malformed_event_command_list", page_where)
            fields["@list"] = [
                rewrite_event_command(command, plan, where=f"{page_where}/command{i}")
                for i, command in enumerate(commands, 1)
            ]
    return output


def rewrite_map_infos(infos, plan):
    """Re-key only donor entries; remap only their typed parent references."""
    if not isinstance(infos, dict) or any(not map_id(mid) for mid in infos):
        raise RemapBlocked("malformed_map_infos", "MapInfos")
    sources = plan.old_to_target.keys()
    if not sources <= infos.keys():
        raise RemapBlocked("missing_map_info", "MapInfos")
    if set(plan.old_to_target.values()) & (infos.keys() - sources):
        raise RemapBlocked("target_already_in_index", "MapInfos")
    result = deepcopy(infos)
    # Remove all source keys before inserting, allowing a deliberate swap.
    staged = {mid: result.pop(mid) for mid in infos if mid in sources}
    for old, data in staged.items():
        where = f"MapInfos/{old}"
        attrs = attributes(data, "RPG::MapInfo", where)
        parent = attrs.get("@parent_id")
        if type(parent) is not int:
            raise RemapBlocked("invalid_map_info_parent", where)
        target = plan.old_to_target[old]
        new_parent = plan.resolve(parent, where) if parent != 0 else 0
        if target == new_parent:
            raise RemapBlocked("self_parent_map_info", where)
        attrs["@parent_id"] = new_parent
        result[target] = data
    # Detect cycles in the staged part; external ancestry is not certified.
    targets = set(plan.old_to_target.values())
    for target in targets:
        pending = target
        visited = set()
        while pending in targets:
            if pending in visited:
                raise RemapBlocked("cyclic_map_info_parent", f"MapInfos/{target}")
            visited.add(pending)
            pending = result[pending].attrs["@parent_id"]
    return result


def rewrite_connections(content, plan):
    """Rewrite both six-field PBS endpoints; leave all non-ID bytes alone."""
    if not isinstance(content, bytes) or b"\0" in content:
        raise RemapBlocked("invalid_connections_bytes", "PBS/map_connections")
    try:
        content.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise RemapBlocked("invalid_connections_encoding", "PBS/map_connections") from error
    if b"\r" in content.replace(b"\r\n", b""):
        raise RemapBlocked("invalid_connections_newline", "PBS/map_connections")
    out, edges = [], set()
    for no, line in enumerate(content.splitlines(keepends=True), 1):
        where = f"PBS/map_connections:{no}"
        bom = b"\xef\xbb\xbf" if no == 1 and line.startswith(b"\xef\xbb\xbf") else b""
        source = line[len(bom):]
        data, sep, comment = source.rstrip(b"\r\n").partition(b"#")
        body_len = len(data) + len(sep) + len(comment)
        tail = source[body_len:]
        if not data.strip(b" \t"):
            out.append(line)
            continue
        match = CONNECTION.fullmatch(data)
        if not match:
            raise RemapBlocked("malformed_connection", where)
        source_a, source_b = (int(match[name]) for name in ("a", "b"))
        edge_a, edge_b = (match[name] for name in ("ad", "bd"))
        off_a, off_b = (int(match[name]) for name in ("ao", "bo"))
        if (not map_id(source_a) or not map_id(source_b) or source_a == source_b or
            OPPOSITE[edge_a] != edge_b or max(off_a, off_b) > MAX_ENGINE_INT):
            raise RemapBlocked("invalid_connection_geometry", where)
        target_a, target_b = plan.resolve(source_a, where), plan.resolve(source_b, where)
        pair = tuple(sorted(((target_a, edge_a, off_a), (target_b, edge_b, off_b))))
        if target_a == target_b or pair in edges:
            raise RemapBlocked("duplicate_or_self_connection", where)
        edges.add(pair)
        # Keep digit formatting for identity/external endpoints; all other
        # tokens, including comments, offsets, BOM and CRLF, are byte exact.
        rendered_a = match["a"] if source_a == target_a else str(target_a).encode("ascii")
        rendered_b = match["b"] if source_b == target_b else str(target_b).encode("ascii")
        aa, az = match.span("a")
        ba, bz = match.span("b")
        out.append(bom + data[:aa] + rendered_a + data[az:ba] + rendered_b + data[bz:] + sep + comment + tail)
    return b"".join(out)


def rewrite_staging(maps, infos, connections, plan):
    """Return in-memory new maps, index and PBS, or raise without touching inputs.

    The map payload must be exactly the manifest's source scope. Unrelated
    index records and expressly allowed external PBS edges stay untouched.
    """
    if not isinstance(maps, Mapping) or any(not map_id(mid) for mid in maps) or maps.keys() != plan.old_to_target.keys():
        raise RemapBlocked("staged_map_inventory_does_not_match_manifest", "staging")
    rewritten_maps = {
        plan.old_to_target[old]: rewrite_map_events(native_map, plan, old_id=old)
        for old, native_map in maps.items()
    }
    return rewritten_maps, rewrite_map_infos(infos, plan), rewrite_connections(connections, plan)
