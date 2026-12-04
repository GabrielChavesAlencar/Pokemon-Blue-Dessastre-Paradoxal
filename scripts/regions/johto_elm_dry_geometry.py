"""Scoped Johto Elm dry-mask proof, extracted unchanged from J19 dry candidates.

This is source geometry only. No Ice Path dependencies, installation or travel hooks.
"""
from dataclasses import dataclass
from build_johto_elm_lab_v1 import table_values
from server.ruby_marshal import RubyData, RubyObject

DIRECTIONS = {"North": (0, -1, 8, 1), "South": (0, 1, 1, 8),
              "East": (1, 0, 4, 2), "West": (-1, 0, 2, 4)}


@dataclass(frozen=True)
class Surface:
    size: tuple[int, int]
    dry_mask: dict[tuple[int, int], int]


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


