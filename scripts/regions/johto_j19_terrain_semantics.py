"""Identify official Johto tile/controller semantics using pinned native script data, without evaluation."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import hashlib
import re
import zlib

from johto_blackthorn_approach import BOTTOM_EAST
from johto_ice_depths import CACHE, EXTRA, LAND, NEXT, OUT, PIT_X, RESET, ROLES, START_X, TRACKS
from johto_j19_dry_candidates import _table
from server.ruby_marshal import RubyObject, loads, text

ENGINE_COMMIT = "ff6091b23603b3298ad72a7584b02a51e1d01c0e"
SCRIPT_BLOB_SHA1 = "0b86c9e18e2cfbda692d6d1ce3c3e5bf178f6c35"
SCRIPT_BYTES = 1_081_746
MAX_SECTION = 2 * 1024 * 1024
REGISTER = re.compile(rb"^[ \t]*GameData::TerrainTag\.register\s*\(\s*\{(.*?)^\s*\}\s*\)", re.M | re.S)
FIELD = re.compile(rb":(\w+)\s*=>\s*(:\w+|true|false|\d+)\s*,?")
CONTROL_FLAGS = {"ice", "can_surf", "can_dive", "waterfall", "waterfall_crest", "ledge", "bridge",
                 "ignore_passability", "must_walk", "must_walk_or_run", "deep_bush"}


@dataclass(frozen=True)
class Tag:
    index: int
    name: str
    flags: frozenset[str]


def _inflate(raw):
    decoder = zlib.decompressobj()
    result = decoder.decompress(raw, MAX_SECTION + 1)
    if len(result) > MAX_SECTION or not decoder.eof or decoder.unused_data:
        raise ValueError("Engine section oversized or malformed")
    return result


def _registry(archive_data):
    sections, result = [], {}
    if type(archive_data) is not list:
        raise ValueError("No native RPG Maker script list")
    for row in archive_data:
        if (type(row) is not list or len(row) != 3 or type(row[0]) is not int
                or type(row[1]) is not bytes or type(row[2]) is not bytes):
            raise ValueError("Unexpected native RPG Maker script structure")
        if not row[2]:
            continue
        decoded = _inflate(row[2])
        match = REGISTER.findall(decoded)
        if len(match) != len(re.findall(rb"TerrainTag\s*\.\s*register\b", decoded)):
            raise ValueError("Unparsed terrain registration in native script data")
        if match:
            sections.append(text(row[1]))
        for blob in match:
            keys = {}
            for line in blob.replace(b"\r", b"").split(b"\n"):
                line = line.partition(b"#")[0].strip()
                if not line:
                    continue
                pair = FIELD.fullmatch(line)
                if not pair:
                    raise ValueError("Native tag registration contains a nonliteral attribute")
                key, value = (x.decode("ascii") for x in pair.groups())
                if key in keys:
                    raise ValueError("Ambiguous native tag attribute")
                keys[key] = value
            n, name = keys.get("id_number", ""), keys.get("id", "")
            if (not n.isdecimal() or not 0 <= int(n) <= 255 or not name.startswith(":")
                    or int(n) in result or any(tag.name == name[1:] for tag in result.values())):
                raise ValueError("Ambiguous native terrain tag ID")
            result[int(n)] = Tag(int(n), name[1:], frozenset(k for k, v in keys.items() if v == "true"))
    if len(sections) != 1 or result.get(0) != Tag(0, "None", frozenset()) or not any("ice" in t.flags for t in result.values()):
        raise ValueError("Native base tag registry was not recovered unambiguously")
    return sections[0], result


def engine_terrain_tags(raw):
    if type(raw) is not bytes or len(raw) != SCRIPT_BYTES:
        raise ValueError("Unexpected pinned Decades engine script length")
    obj = b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw
    if hashlib.sha1(obj).hexdigest() != SCRIPT_BLOB_SHA1:
        raise ValueError("Unexpected pinned Decades engine script blob")
    return _registry(loads(raw))


def _layer_grid(room, palettes):
    if not isinstance(room, RubyObject) or room.name != "RPG::Map":
        raise ValueError("Native creator cave is missing")
    a = room.attrs
    if type(a.get("@events")) is not dict or a["@events"]:
        raise ValueError("Source terrain audit cannot certify event overlays")
    w, h, tid = a.get("@width"), a.get("@height"), a.get("@tileset_id")
    if (any(type(x) is not int or x <= 0 for x in (w, h, tid)) or w*h > 250_000
            or type(palettes) is not list or tid >= len(palettes)):
        raise ValueError("Unreviewed creator map extents or palette")
    tile = palettes[tid]
    if not isinstance(tile, RubyObject) or tile.name != "RPG::Tileset":
        raise ValueError("Native palette is missing")
    shape, values = _table(a.get("@data"), 3)
    if shape != (w, h, 3):
        raise ValueError("Unexpected creator map layer dimensions")
    _, passages = _table(tile.attrs.get("@passages"), 1)
    _, priorities = _table(tile.attrs.get("@priorities"), 1)
    _, tags = _table(tile.attrs.get("@terrain_tags"), 1)
    bound = min(len(passages), len(priorities), len(tags))
    layer_grid = {}
    for y in range(h):
        for x in range(w):
            cells = []
            for z in range(3):
                t = values[x + w*(y + h*z)]
                if not t:
                    continue
                if t >= bound:
                    raise ValueError("Source tile lacks base metadata")
                cells.append({"layer": z, "chip": t, "tag": tags[t], "priority": priorities[t], "mask": passages[t] & 15})
            if cells:
                layer_grid[(x,y)] = cells
    return w, h, layer_grid


def _cell_reason(cells, registry):
    reasons, mask = set(), 0
    if not cells or cells[0]["layer"] != 0:
        reasons.add("no_base_tile")
    tags = {c["tag"] for c in cells}
    if any(c["priority"] > 0 for c in cells):
        reasons.add("priority_overlay")
    if len(tags - {0}) > 1:
        reasons.add("multiple_nonzero_tags")
    for c in cells:
        mask |= c["mask"]
        tag = registry.get(c["tag"])
        if tag is None:
            reasons.add("unknown_tag")
        else:
            reasons.update("controller_" + flag for flag in tag.flags & CONTROL_FLAGS)
    if mask == 15:
        reasons.add("no_direction_open_under_conservative_mask")
    elif mask:
        reasons.add("directionally_restricted")
    return sorted(reasons)


def _fixed_points():
    b1, b2, b3 = ROLES
    return {
        b1: {"entry": LAND[0][:2], "return": OUT[0], "down": NEXT[0], "retreat": EXTRA},
        b2: {"entry": LAND[1][:2], "return": OUT[1], "down": NEXT[1], "reset": RESET,
             **{f"rock_{i}": (START_X, y) for i, y in enumerate(TRACKS)},
             **{f"pit_{i}": (PIT_X, y) for i, y in enumerate(TRACKS)}},
        b3: {"entry": LAND[2][:2], "return": OUT[2], "waterfall_item": CACHE,
             "east_trigger": BOTTOM_EAST.trigger, "east_landing": BOTTOM_EAST.landing},
    }


def audit(rooms, palettes, scripts, dry_geometry):
    section, registry = engine_terrain_tags(scripts)
    watched = _fixed_points()
    observed = []
    for role, room in rooms.items():
        w, h, tiles = _layer_grid(room, palettes)
        counts = Counter(cell["tag"] for layer in tiles.values() for cell in layer)
        cell_reasons = Counter(reason for layer in tiles.values() for reason in _cell_reason(layer, registry))
        old_points = []
        for name, xy in watched.get(role, {}).items():
            x, y = xy
            layers = tiles.get(xy, [])
            reasons = _cell_reason(layers, registry) if 0 <= x < w and 0 <= y < h else ["out_of_source_bounds"]
            old_points.append({"checkpoint": name, "point": xy, "source_layers": layers,
                               "reasons": reasons, "accepted_as_event_point": False})
        observed.append({"role": role, "size": (w, h), "layer_tiles_by_base_engine_tag": [
                            {"tag": n, "name": registry[n].name if n in registry else None, "layer_tiles": count}
                            for n, count in sorted(counts.items())],
                         "cell_reason_counts": dict(sorted(cell_reasons.items())), "old_checkpoints": old_points})
    candidates = [{"stable_ids": e["stable_ids"], "roles": e["roles"],
                   "existing_author_return_candidates": e["reciprocal_plain_dry_count"],
                   "witness_sample": e["witness_sample"], "emit_new_event": False}
                  for e in dry_geometry["existing_author_edges_in_scope"] if e["reciprocal_plain_dry_count"]]
    return {"status": "JOHTO_J16_J19_SOURCE_TAG_PRIORITY_AUDIT_ONLY", "engine_commit": ENGINE_COMMIT,
            "engine_blob": SCRIPT_BLOB_SHA1, "native_tag_section": section,
            "base_engine_tags": [{"id": n, "name": tag.name, "flags": sorted(tag.flags)}
                                 for n, tag in sorted(registry.items())],
            "plugin_or_composed_runtime_overrides_proven": False, "official_source_geometry": observed,
            "existing_seams_only": candidates, "new_events_emitted": 0,
            "missing_controller_proof": [
                "Reviewed paired trigger/arrival/return endpoints on the authentic R44/Ice/Blackthorn and Dark Cave maps",
                "Physical slide, rock/pit lanes and ledge/Surf/Waterfall conditions in actual compiled Johto overlay",
                "Native event pages, exact pending runtime receipt and passability/return proof in isolated engine",
            ],
            "runtime_enabled": False, "can_install": False}
