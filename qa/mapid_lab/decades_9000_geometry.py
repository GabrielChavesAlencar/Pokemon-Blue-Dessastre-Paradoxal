"""Project Decades MapInfos, System and command-201 map fields in memory."""
import argparse
import json
from pathlib import Path

from decades_9000 import (LEGACY_TRANSFERS, PINS, event_commands, git_blob, map_file,
                          projection_for, stock_map_ids, system_point)
from projection import Source
from registry import need
from server.ruby_marshal import Reader, integer, loads


class LocatedInteger(int):
    def __new__(cls, value, start, stop):
        number = super().__new__(cls, value)
        number.span = (start, stop)
        return number


class IntegerReader(Reader):
    def read(self, depth=0):
        start = self.i
        value = super().read(depth)
        if self.data[start:start + 1] == b"i":
            return LocatedInteger(value, start + 1, self.i)
        return value


def decode_with_spans(raw):
    reader = IntegerReader(raw)
    data = reader.read()
    need(reader.i == len(raw), "unexpected trailing Marshal data")
    return data


def replace_integers(raw, edits):
    """Retain all bytes outside the exact decoded integer spans."""
    result = bytearray()
    offset = 0
    by_position = sorted((number.span, value) for number, value in edits)
    for (start, stop), value in by_position:
        need(offset <= start < stop <= len(raw) and raw[start - 1:start] == b"i",
             "invalid or duplicate Marshal integer edit")
        result.extend(raw[offset:start])
        result.extend(integer(value))
        offset = stop
    result.extend(raw[offset:])
    return bytes(result)


def project_map(mid, raw, project, revision, world):
    indexed = decode_with_spans(raw)
    edits = []
    for address, cmd in event_commands([(mid, indexed)]):
        if cmd["@code"] != 201:
            continue
        params = cmd["@parameters"]
        if address in LEGACY_TRANSFERS:
            need(params == LEGACY_TRANSFERS[address] and 3 not in world,
                 f"historical Map003 transfer changed: {address}")
            continue
        need(isinstance(params, list) and all(isinstance(value, LocatedInteger) for value in params),
             f"unexpected Marshal types at command-201: {address}")
        typed = {"profile": "decades", "revision": revision, "role": "event-transfer",
                 "value": list(map(int, params))}
        target = project.reference(typed)[1]
        # Only the map operand is edited. Coordinates, indent, flags and
        # Marshal representations of scripts and unrelated fields stay intact.
        edits.append((params[1], target))
        params[1] = target
    result = replace_integers(raw, edits)
    need(loads(result) == indexed, f"non-map event state drifted: source {mid}")
    return result, len(edits)


def project_geometry(data, stock_system, manifest):
    """Return new filenames and bytes, with replacements for MapInfos and System.

    The caller controls the disposable staging transaction. This routine never
    changes the input tree. It is deliberately limited to indexed geometry.
    """
    revision = manifest["revision"]
    old_maps = {int(mid) for mid in manifest["maps"]}
    world = stock_map_ids(data)
    need(old_maps <= world and 3 not in world, "Decades source absent or Map003 gained an owner")
    project = projection_for(manifest, world - old_maps)

    def resolve(mid, role):
        return project.id_for(Source("decades", revision, int(mid)), role)

    index_raw = (data / "MapInfos.rxdata").read_bytes()
    original_index = decode_with_spans(index_raw)
    need(isinstance(original_index, dict) and original_index.keys() == world, "runtime MapInfos mismatch")
    expected = {}
    edits = []
    for mid, record in original_index.items():
        parent = record.attrs["@parent_id"]
        if mid in old_maps:
            number = resolve(mid, "map-metadata")
            edits.append((mid, number))
            if parent:
                projected_parent = resolve(parent, "mapinfo-parent")
                edits.append((parent, projected_parent))
                record.attrs["@parent_id"] = projected_parent
        else:
            need(parent not in old_maps, f"unattested foreign parent: {mid} -> {parent}")
            number = mid
        expected[number] = record
    index = replace_integers(index_raw, edits)
    need(loads(index) == expected and len(expected) == len(world), "projected hierarchy disagrees")

    raw = (data / "System.rxdata").read_bytes()
    original_system = decode_with_spans(raw)
    original_bytes = stock_system.read_bytes()
    need(git_blob(original_bytes) == manifest["tables"]["System.rxdata"], "unexpected System donor")
    start, x, y, editor = system_point(loads(original_bytes))
    need([start, x, y, editor] == [1, 9, 7, 33], "expected stock start/editor coordinates")
    current = system_point(original_system)
    need(current in ([1, 9, 7, 33], [278, 25, 7, 33]), f"unclassified runtime System: {current!r}")
    edits = []
    fields = original_system.attrs
    values = {"@start_map_id": resolve(start, "script-constant"), "@start_x": x, "@start_y": y,
              "@edit_map_id": resolve(editor, "script-constant")}
    for field, value in values.items():
        if fields[field] != value:
            edits.append((fields[field], value))
            fields[field] = value
    sysdata = replace_integers(raw, edits)
    need(loads(sysdata) == original_system, "non-geography System fields drifted")
    files = {"MapInfos.rxdata": index, "System.rxdata": sysdata}
    transfers = 0
    for mid in sorted(old_maps):
        source = (data / map_file(mid)).read_bytes()
        need(git_blob(source) == manifest["maps"][str(mid)], f"stock map bytes drifted: {mid}")
        target = map_file(resolve(mid, "map-metadata"))
        files[target], count = project_map(mid, source, project, revision, world)
        transfers += count
    need(transfers == 1121, "unexpected count of projected direct map transfers")
    return files


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    parser.add_argument("stock_system", type=Path)
    args = parser.parse_args()
    pins = json.loads(PINS.read_text(encoding="utf-8"))
    preview = project_geometry(args.data, args.stock_system, pins)
    index = loads(preview["MapInfos.rxdata"])
    print("MAPID_QA_DECADES_9000_GEOMETRY_ONLY",
          f"indexed={len(index)} projected_maps={len(preview) - 2} transfers=1121",
          f"system={system_point(loads(preview['System.rxdata']))}")
