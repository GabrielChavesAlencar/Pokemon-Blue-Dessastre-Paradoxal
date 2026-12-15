"""Stage native Essentials land encounters on Paldea wilderness cells.

Use an authored mask over the exact native Map*.rxdata, never infer wilderness
from walkability or from the pixels of the comparison art. After the bake,
the usual Land/LandDay/LandNight PBS table and stock encounter code do the work.
"""
import re
from hashlib import sha256
import struct

REGION = range(8000, 9000)
LAND_METHODS = ("Land", "LandMorning", "LandDay", "LandNight", "LandAfternoon", "LandEvening")


def bake_land_layer(*, map_id, map_bytes, expected_sha256, width, height, cells,
                    mask, events, reserved, dry_floor, wilderness, passages,
                    priorities, terrain_tags, land_tag):
    """Return new bottom-layer tile IDs; never alter maps, events, rosters or inputs in place.

    mask: one row per y; "." leaves the cell unchanged; "W" marks reviewed dry
    wilderness. Exclude doors, warp arrivals, route transitions, towns and all
    occupiable paths of moving NPCs from W. List incoming warp tiles and those
    paths in reserved. Water is intentionally not classified as W.
    """
    def require(ok, why):
        if not ok:
            raise ValueError(why)

    def point(p):
        x, y = p
        return type(x) is int and type(y) is int and 0 <= x < width and 0 <= y < height

    require(type(map_id) is int and map_id in REGION, "Not a Paldea MapID")
    require(sha256(map_bytes).hexdigest() == expected_sha256, "Unexpected native map")
    require(width > 0 and height > 0 and len(cells) == width * height * 3, "Unexpected map shape")
    require(len(mask) == height and all(len(row) == width and not set(row) - {".", "W"} for row in mask),
            "Unexpected habitat mask")
    forbidden = set(events) | set(reserved)
    require(all(point(p) for p in forbidden), "Invalid protected point")
    require(384 <= dry_floor < 65536 and 384 <= wilderness < 65536 and dry_floor != wilderness,
            "Distinct ordinary tiles are required")
    require(all(len(a) > max(dry_floor, wilderness) for a in (passages, priorities, terrain_tags)),
            "Incomplete native tile tables")
    require(passages[dry_floor] == passages[wilderness] == 0 and priorities[dry_floor] == priorities[wilderness] == 0,
            "Wilderness tile changes collision or layering")
    require(terrain_tags[dry_floor] == 0 and terrain_tags[wilderness] == land_tag > 0,
            "Wilderness and neutral tiles are not distinct")
    area = width * height
    changes = [y * width + x for y, row in enumerate(mask) for x, mark in enumerate(row) if mark == "W"]
    require(bool(changes), "No reviewed wilderness cells")
    require(wilderness not in cells, "Wilderness tile already in use")
    require(all((i % width, i // width) not in forbidden and cells[i] == dry_floor and
                not cells[i + area] and not cells[i + 2 * area] for i in changes),
            "Wilderness overlaps a protected, blocked or covered cell")
    result = list(cells)
    for i in changes:
        result[i] = wilderness
    return result, [(i % width, i // width) for i in changes]


def render_land_pbs(map_id, chance, tables, species_ids):
    """Return the checked Land PBS stanza to merge, not a replacement PBS tree."""
    if type(map_id) is not int or map_id not in REGION or type(chance) is not int or not 1 <= chance <= 100:
        raise ValueError("Invalid owner or step chance")
    if "Land" not in tables or any(method not in LAND_METHODS for method in tables):
        raise ValueError("A day-independent Land fallback and native land methods are required")
    lines = [f"[{map_id:03d}]"]
    for method in LAND_METHODS:
        if method not in tables:
            continue
        rows = tables[method]
        if not rows:
            raise ValueError("Empty land encounters")
        lines.append(f"{method},{chance}")
        for weight, species, lo, hi in rows:
            if (species not in species_ids or not re.fullmatch(r"[A-Z][A-Z_0-9]*", species) or
                    any(type(x) is not int for x in (weight, lo, hi)) or
                    not (1 <= weight <= 100 and 1 <= lo <= hi <= 100)):
                raise ValueError("Invalid native encounter row")
            lines.append(f"    {weight},{species},{lo},{hi}")
    return "\n".join(lines) + "\n"


def assemble_map(raw, *, map_id, expected_sha256, mask, reserved, dry_floor, wilderness,
                 passages, priorities, terrain_tags, land_tag, tileset_png):
    """Return a checked Map*.rxdata and its wilderness cells, for the QA build."""
    from io import BytesIO
    from PIL import Image
    from build_johto_events import EVENT_CLASSES
    from connect_approved_poco_seam import read_cells
    from paldea_cabo_poco import RubyData, serialize

    if sha256(raw).hexdigest() != expected_sha256:
        raise ValueError("Unexpected native map")
    obj, (width, height), cells = read_cells(raw)
    with Image.open(BytesIO(tileset_png)) as image:
        if image.width != 256:
            raise ValueError("Unexpected tileset width")
        def pixels(tile):
            x, y = ((tile - 384) % 8) * 32, ((tile - 384) // 8) * 32
            if y + 32 > image.height:
                raise ValueError("Undrawn wilderness tile")
            return image.crop((x, y, x + 32, y + 32)).convert("RGBA").tobytes()
        if pixels(dry_floor) != pixels(wilderness):
            raise ValueError("Wilderness tile changes approved artwork")
    events = [(e.attrs["@x"], e.attrs["@y"]) for e in obj.attrs["@events"].values()]
    updated, points = bake_land_layer(map_id=map_id, map_bytes=raw, expected_sha256=expected_sha256,
        width=width, height=height, cells=cells, mask=mask, events=events, reserved=reserved,
        dry_floor=dry_floor, wilderness=wilderness, passages=passages, priorities=priorities,
        terrain_tags=terrain_tags, land_tag=land_tag)
    obj.attrs["@data"] = RubyData("Table", native_table_bytes(width, height, updated))
    output = serialize(obj, EVENT_CLASSES)
    if read_cells(output)[0] != obj:
        raise ValueError("Native map did not round-trip")
    return output, points


def native_table_bytes(width, height, values):
    return struct.pack("<5I", 3, width, height, 3, len(values)) + struct.pack(f"<{len(values)}H", *values)
