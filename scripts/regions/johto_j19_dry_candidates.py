"""Conservative dry-geometry candidates from Johto's exact event-free terrain.

Outputs evidence only: no destination is implied when an author PBS edge or
native event is absent; never modify maps, PBS, IDs, or runtime.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import hashlib
import re

from build_johto_elm_lab_v1 import table_values
from johto_blackthorn_approach import BOTTOM_EAST
from johto_ice_depths import CACHE, EXTRA, LAND, NEXT, OUT, PIT_X, RESET, ROLES, START_X, TRACKS
from johto_j19_mapid_bindings import JohtoMapBinding
from server.ruby_marshal import RubyData, RubyObject

PBS_MEMBER = "Remastered Kanto Johto Map Pack/PBS v16 - v21/map_connections.txt"
PBS_SHA256 = "f7fa3768fa968b8dd4b284342c29e5ea03e7722ab3cb0f3660f38d57e3bd7170"
PBS_BYTES = 6743
LINE = re.compile(r"(\d{1,3}),(North|South|East|West),(\d{1,5}),(\d{1,3}),(North|South|East|West),(\d{1,5})")
DIRECTIONS = {"North": (0, -1, 8, 1), "South": (0, 1, 1, 8),
              "East": (1, 0, 4, 2), "West": (-1, 0, 2, 4)}
OPPOSITE = {"North": "South", "South": "North", "East": "West", "West": "East"}
SOURCE_REGION = range(79, 153)


@dataclass(frozen=True)
class Surface:
    size: tuple[int, int]
    dry_mask: dict[tuple[int, int], int]


def _author_edges(raw):
    if (type(raw) is not bytes or len(raw) != PBS_BYTES or hashlib.sha256(raw).hexdigest() != PBS_SHA256):
        raise ValueError("Johto author PBS differs; do not synthesize missing border connections")
    kept, scanned, seen = [], 0, set()
    for line in raw.decode("utf-8-sig").splitlines():
        value = line.split("#", 1)[0].strip()
        if not value:
            continue
        m = LINE.fullmatch(value)
        if not m:
            raise ValueError("Unknown source PBS edge syntax")
        a, side_a, offset_a, b, side_b, offset_b = m.groups()
        a, b, oa, ob = int(a), int(b), int(offset_a), int(offset_b)
        scanned += 1
        if (a in SOURCE_REGION) != (b in SOURCE_REGION):
            raise ValueError("Author Johto edge crosses into a non-Johto source block")
        if a not in SOURCE_REGION:
            continue
        item = (a, side_a, oa, b, side_b, ob)
        if (a == b or OPPOSITE[side_a] != side_b or item in seen or item[3:] + item[:3] in seen):
            raise ValueError("Ambiguous author Johto edges")
        seen.add(item)
        kept.append(item)
    if (scanned, len(kept)) != (111, 42):
        raise ValueError("Author edge inventory changed")
    return tuple(kept)


def _table(value, ndim):
    if not isinstance(value, RubyData) or value.name != "Table":
        raise ValueError("Native terrain table missing")
    return table_values(value.data, ndim)


def _surface(room, palettes):
    if not isinstance(room, RubyObject) or room.name != "RPG::Map":
        raise ValueError("Native author map missing")
    data = room.attrs
    if type(data.get("@events")) is not dict or data["@events"]:
        raise ValueError("Terrain witness must not include native overlays/events")
    w, h, tid = (data.get(k) for k in ("@width", "@height", "@tileset_id"))
    if (any(type(x) is not int or x <= 0 for x in (w, h, tid)) or w * h > 250_000
            or type(palettes) is not list or tid >= len(palettes)):
        raise ValueError("Native geometry out of scope")
    palette = palettes[tid]
    if not isinstance(palette, RubyObject) or palette.name != "RPG::Tileset":
        raise ValueError("Native palette missing")
    shape, grid = _table(data.get("@data"), 3)
    if shape != (w, h, 3):
        raise ValueError("Unexpected native terrain layers")
    _, passes = _table(palette.attrs.get("@passages"), 1)
    _, priorities = _table(palette.attrs.get("@priorities"), 1)
    _, tags = _table(palette.attrs.get("@terrain_tags"), 1)
    max_tile = min(len(passes), len(priorities), len(tags))
    cells = {}
    for y in range(h):
        for x in range(w):
            chips = [grid[x + w * (y + h * z)] for z in range(3)]
            if any(i >= max_tile for i in chips if i):
                raise ValueError("Terrain chip missing native passage metadata")
            visible = [i for i in chips if i]
            # Restrict to plain tag 0 without priority overlays. Do not guess
            # meanings of other tags, ledges, slick floor, bridges or deep water.
            if not chips[0] or any(tags[i] != 0 or priorities[i] != 0 for i in visible):
                continue
            mask = 0
            for i in visible:
                mask |= passes[i] & 15
            cells[(x, y)] = mask
    return Surface((w, h), cells)


def _step(surface, start, side):
    dx, dy, out, back = DIRECTIONS[side]
    end = (start[0] + dx, start[1] + dy)
    a, b = surface.dry_mask.get(start), surface.dry_mask.get(end)
    if a is None or b is None or a & out or b & back:
        return None
    return end


def _border(surface, side, along):
    w, h = surface.size
    if side in ("North", "South") and 0 <= along < w:
        return along, 0 if side == "North" else h - 1
    if side in ("East", "West") and 0 <= along < h:
        return (0 if side == "West" else w - 1), along
    return None


def edge_witnesses(a, side_a, oa, b, side_b, ob):
    if (side_a not in DIRECTIONS or OPPOSITE[side_a] != side_b or type(oa) is not int
            or type(ob) is not int or min(oa, ob) < 0):
        raise ValueError("Invalid reviewed border direction/offset")
    axis = 0 if side_a in ("North", "South") else 1
    witnesses = []
    for pos in range(max(0, oa - ob), min(a.size[axis], b.size[axis] + oa - ob)):
        pa, pb = _border(a, side_a, pos), _border(b, side_b, pos + ob - oa)
        ma, mb = a.dry_mask.get(pa), b.dry_mask.get(pb)
        if (ma is None or mb is None or ma & DIRECTIONS[side_a][2] or mb & DIRECTIONS[side_b][2]):
            continue
        ia, ib = _step(a, pa, side_b), _step(b, pb, side_a)
        if ia is None or ib is None or _step(a, ia, side_a) != pa or _step(b, ib, side_b) != pb:
            continue
        witnesses.append({"border_a": pa, "border_b": pb, "inland_a": ia, "inland_b": ib})
    return witnesses


def _reachable(surface, start):
    if start not in surface.dry_mask or surface.dry_mask[start] == 15:
        return set()
    seen, queue = {start}, deque([start])
    while queue:
        here = queue.popleft()
        for side in DIRECTIONS:
            there = _step(surface, here, side)
            if there is not None and there not in seen:
                seen.add(there)
                queue.append(there)
    return seen


def _ice_points(surfaces):
    b1, b2, b3 = ROLES
    markers = {
        b1: {"entry": LAND[0][:2], "return": OUT[0], "down": NEXT[0], "retreat": EXTRA},
        b2: {"entry": LAND[1][:2], "return": OUT[1], "down": NEXT[1], "reset": RESET,
             **{f"rock_{i}": (START_X, y) for i, y in enumerate(TRACKS)},
             **{f"pit_{i}": (PIT_X, y) for i, y in enumerate(TRACKS)}},
        b3: {"entry": LAND[2][:2], "return": OUT[2], "waterfall_item": CACHE,
             "east_trigger": BOTTOM_EAST.trigger, "east_landing": BOTTOM_EAST.landing},
    }
    result = []
    for role, points in markers.items():
        source = surfaces[role]
        reachable = _reachable(source, points["entry"])
        cells = [{"name": label, "point": point, "plain_dry_candidate": (
                    point in source.dry_mask and source.dry_mask[point] != 15),
                  "dry_component_from_entry": point in reachable} for label, point in points.items()]
        result.append({"role": role, "points": cells, "entry_component_cells": len(reachable),
                       "source_points_fit_plain_dry_route": all(c["dry_component_from_entry"] for c in cells)})
    return result


def inspect_candidates(bindings: tuple[JohtoMapBinding, ...], rooms, palettes, author_pbs):
    by_source = {x.source_id: x for x in bindings}
    if len(bindings) != 11 or len(by_source) != 11 or set(rooms) != {x.role for x in bindings}:
        raise ValueError("Dry witness requires the full verified eleven-map scope")
    surfaces = {role: _surface(room, palettes) for role, room in rooms.items()}
    kept, external = [], []
    for a, side_a, oa, b, side_b, ob in _author_edges(author_pbs):
        if a not in by_source or b not in by_source:
            if a in by_source or b in by_source:
                # Explicitly exclude Mahogany and every out-of-slice role.
                external.append((a, side_a, oa, b, side_b, ob))
            continue
        aa, bb = by_source[a], by_source[b]
        w = edge_witnesses(surfaces[aa.role], side_a, oa, surfaces[bb.role], side_b, ob)
        kept.append({"roles": (aa.role, bb.role), "stable_ids": (aa.map_id, bb.map_id),
                     "author_edges": (side_a, oa, side_b, ob), "reciprocal_plain_dry_count": len(w),
                     "witness_sample": w[:4], "native_events_checked": 0, "runtime_approved": False})
    return {"status": "JOHTO_J16_J19_DRY_CANDIDATES_ONLY", "author_pbs_sha256": PBS_SHA256,
            "existing_author_edges_in_scope": kept, "author_edges_touching_excluded_roles": external,
            "ice_point_geometry": _ice_points(surfaces),
            "requires_event_overlays": True, "runtime_enabled": False, "can_install": False}
