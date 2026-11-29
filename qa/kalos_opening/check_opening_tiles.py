"""Read-only audit of authored tile slots against existing installed Kanto."""
from collections import deque
import json
import struct
import sys
from pathlib import Path

from server.ruby_marshal import loads


def field(table, tile):
    assert tile >= 0 and 20 + 2 * (tile + 1) <= len(table.data)
    return struct.unpack_from("<H", table.data, 20 + 2 * tile)[0]


def reach(start, walkable):
    seen, todo = {start}, deque([start])
    while todo:
        x, y = todo.popleft()
        for point in ((x-1,y), (x+1,y), (x,y-1), (x,y+1)):
            if point in walkable and point not in seen:
                seen.add(point)
                todo.append(point)
    return seen


def load(root, path):
    p = root / path
    assert p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(root)
    return p.read_bytes()


def verify(root, layouts):
    # Resolve the Kanto source roles through its current installation manifest.
    # The layout has no assigned Kalos MapIDs and this audit writes nothing.
    manifest = json.loads(load(root, "Data/blue-kanto-install.json"))
    maps = manifest["maps"]
    catalog = loads(load(root, "Data/Tilesets.rxdata"))
    assert set(layouts) == {"QUARTO", "TERREO", "VANIVILLE"}
    for name, layout in layouts.items():
        role = "5" if name == "VANIVILLE" else "7"
        mid = maps[role]
        assert type(mid) is int and 0 < mid < 1000
        donor = loads(load(root, f"Data/Map{mid:03}.rxdata")).attrs
        sheet = catalog[donor["@tileset_id"]].attrs
        sheet_name = sheet["@tileset_name"].decode("utf8")
        assert sheet_name == layout["sheet_role"] or any(
            sheet_name == prefix + layout["sheet_role"]
            for prefix in ("FRLG_Pilot_", "FRLG_Preview_")
        ), (name, sheet_name)
        art = load(root, f"Graphics/Tilesets/{sheet_name}.png")
        assert art.startswith(b"\x89PNG\r\n\x1a\n") and art[12:16] == b"IHDR"
        width, height = struct.unpack_from(">II", art, 16)
        assert width == 256 and height % 32 == 0
        used = {cell[0] for cell in struct.iter_unpack("<H", donor["@data"].data[20:])}
        tiles = layout["local_tile_slots"]
        assert tiles and tiles[0] and all(len(row) == len(tiles[0]) for row in tiles)
        walkable = set()
        for y,row in enumerate(tiles):
            for x,value in enumerate(row):
                stack = [value] if type(value) is int else value
                masks = []
                for tile in stack:
                    if tile == 0:
                        continue
                    assert type(tile) is int and 384 <= tile < 384+8*(height//32)
                    assert tile in used, (name, tile, "not already present in source-role Kanto map")
                    masks.append(field(sheet["@passages"],tile) & 15)
                assert masks and set(masks) <= {0,15}, (name,x,y,masks)
                if 15 not in masks:
                    walkable.add((x,y))
                walls = layout["expected_walls"]
                if walls is not None:
                    assert (15 in masks) == (walls[y][x] == "#"), (name,x,y)
        ports = layout["links"]
        triggers = {tuple(value["trigger"]) for value in ports.values()}
        anchors = {tuple(value["standing"]) for value in ports.values()}
        if layout.get("new_game_spawn"):
            anchors.add(tuple(layout["new_game_spawn"]))
        assert anchors <= walkable and triggers <= walkable and not anchors & triggers
        assert all(anchors <= reach(start, walkable-triggers) for start in anchors)
        for dest, value in ports.items():
            a,b = value["trigger"],value["standing"]
            assert abs(a[0]-b[0])+abs(a[1]-b[1]) == 1
            if dest in layouts:
                assert name in layouts[dest]["links"]
            else:
                assert name == "VANIVILLE" and dest == "R01" and value["enabled"] is False
        if name == "VANIVILLE":
            assert tuple(layout["closed_facade"]) not in walkable
    print("KALOS_KANTO_INSTALLED_TILE_PLAN_OK: layouts=3; no MapID, native gameplay or allocation", flush=True)


if __name__ == "__main__":
    verify(Path(sys.argv[1]).resolve(strict=True),
           json.loads(Path(sys.argv[2]).read_bytes()))
