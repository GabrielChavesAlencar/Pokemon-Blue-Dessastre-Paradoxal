"""A04v · Isolated original west-valley terrain, with no world connections."""
from collections import deque
import hashlib

import paldea_cabo_poco as cabo
from paldea_los_platos import STAMPS

ID, KEY = 8013, "paldea:sv:province_02"
W, H = 56, 38
MARKER = "MAPID_PALDEA_A04V_AREA_TWO_KANTO_TERRAIN_OK"
MAP, INDEX = "Data/Map8013.rxdata", "Data/MapInfos.rxdata"
STONE, CAP = 1185, 1668
TARGETS = {KEY: ID, "paldea:sv:mesagoza": 8002, "paldea:sv:cortondo": 8003}
ENDS = {"mesagoza_west_gate": ((54, 20), (55, 20), "paldea:sv:mesagoza"),
        "cortondo_east": ((10, 36), (10, 37), "paldea:sv:cortondo")}
LANDMARKS = {"east_road": (51, 20), "valley_turn": (10, 20),
             "olive_orchard_lane": (23, 14), "watchtower_foot": (36, 12),
             "center_front": (40, 27)}
ROADS = ((9, 54, 19, 21), (9, 11, 22, 36), (35, 37, 12, 18),
         (23, 25, 14, 18), (39, 41, 26, 27))
RIDGES = ((4, 26, 4), (43, 53, 8), (2, 7, 28), (17, 37, 32))
ORCHARDS = ((7, 7), (12, 7), (17, 7), (22, 7),
            (7, 11), (12, 11), (17, 11),
            (7, 15), (12, 15), (17, 15))
FOOTPRINTS = {
    "center": ((37, 22), STAMPS["center"]),
    # This narrow facade uses only Kanto Outside tiles from a verified tower
    # vocabulary. It signifies a watchtower silhouette, not an active ladder.
    "watchtower": ((34, 5), ((1960, 1962, 1964), (1968, 1969, 1972),
                            (1984, 1985, 1988), (1984, 1985, 1988),
                            (1984, 1985, 1988), (1992, 1994, 1996))),
}


def ownership(registry, catalog):
    assigned = cabo.validate(registry)
    cabo.need(catalog["owner"] == "paldea", "wrong Area Two catalog")
    for key, mid in TARGETS.items():
        row = registry["maps"].get(key, {})
        matches = [item for item in catalog["maps"] if item["id"] == mid or item["key"] == key]
        cabo.need(assigned.get(mid) == key and row.get("owner") == "paldea" and
                  row.get("state") == "reserved" and row.get("evidence") == cabo.PLAN and
                  len(matches) == 1 and (matches[0]["key"], matches[0]["id"], matches[0]["state"]) ==
                  (key, mid, "reference_only"), f"Area Two reservation changed: {key}")


def geometry():
    planes = [[0] * (W * H) for _ in range(3)]
    for y in range(H):
        for x in range(W):
            n = x + y * W
            planes[0][n] = 385 + (x + 7*y + x*y) % 5
            if x in (0, W-1) or y in (0, H-1):
                planes[1][n] = STONE
    for x1, x2, y1, y2 in ROADS:
        for y in range(y1, y2+1):
            for x in range(x1, x2+1):
                n = x + y * W
                cabo.need(not planes[1][n], "Area Two road cuts the edge")
                planes[0][n] = 484 + (x + 3*y) % 4
    for x1, x2, y in RIDGES:
        for x in range(x1, x2+1):
            n = x + y * W
            cabo.need(not planes[1][n] and planes[0][n] < 484, "ridge crosses the road")
            planes[1][n] = 1184 if x == x1 else 1178 if x == x2 else STONE
    stamps = list(FOOTPRINTS.values()) + [(at, STAMPS["tree"]) for at in ORCHARDS]
    for (x0, y0), art in stamps:
        for dy, row in enumerate(art):
            for dx, tile in enumerate(row):
                n = (y0 + dy)*W + x0 + dx
                cabo.need(not planes[1][n] and not planes[2][n] and planes[0][n] < 484,
                          "a landmark overlaps another footprint or the road")
                # A decorative priority tile must not create a passage through a facade.
                planes[1][n], planes[2][n] = STONE, tile
    for _approach, (x, y), _target in ENDS.values():
        n = y * W + x
        cabo.need(planes[1][n] == STONE and not planes[2][n], "Area Two cap overlay conflict")
        planes[1][n] = CAP
    return planes


def verify(planes, passages, priorities):
    cabo.need(len(planes) == 3 and all(len(p) == W * H for p in planes), "unexpected dimensions")
    def permits(p, direction):
        x, y = p
        return 0 <= x < W and 0 <= y < H and all(
            not layer[x+y*W] or not passages[layer[x+y*W]] & direction for layer in planes)
    def visit(seed):
        todo, seen = deque([seed]), {seed}
        while todo:
            x, y = here = todo.popleft()
            for dx, dy, outgoing, incoming in cabo.DIR:
                other = (x+dx, y+dy)
                if other not in seen and permits(here, outgoing) and permits(other, incoming):
                    todo.append(other)
                    seen.add(other)
        return seen
    start = ENDS["mesagoza_west_gate"][0]
    seen = visit(start)
    for label, p in [*LANDMARKS.items(), *((label, row[0]) for label, row in ENDS.items())]:
        cabo.need(permits(p, 15) and p in seen and start in visit(p),
                  f"Area Two walking or return route missing: {label}")
    for role, (p, cap, target) in ENDS.items():
        dx, dy = cap[0]-p[0], cap[1]-p[1]
        cabo.need(abs(dx)+abs(dy) == 1 and target in TARGETS and
                  not any(permits(cap, bit) for bit in (1,2,4,8)) and cap not in seen,
                  f"unsealed cap {role}")
    cabo.need(all(0 < x < W-1 and 0 < y < H-1 for x,y in seen), "walk can exit Area Two")
    for (x0, y0), art in list(FOOTPRINTS.values()) + [(a, STAMPS["tree"]) for a in ORCHARDS]:
        for dy, row in enumerate(art):
            for dx, tiled in enumerate(row):
                p = (x0 + dx, y0 + dy)
                n = p[1]*W + p[0]
                cabo.need(planes[2][n] == tiled and p not in seen and
                          ((passages[tiled] & 15) == 15 or priorities[tiled] > 0) and
                          not any(permits(p, bit) for bit in (1,2,4,8)), "landmark footprint can be entered")
    return len(seen)


def prepare(read_file, mode, registry, catalog):
    ownership(registry, catalog)
    old, slot, passage, art = cabo.anchor_pallet(read_file, mode, expected_open_id=ID)
    planes = geometry()
    palette = cabo.loads(read_file("Data/Tilesets.rxdata"))[slot]
    priorities = cabo.table(palette.attrs["@priorities"], 1, 4400, 1, 1)
    safe = verify(planes, passage, priorities)
    raw = cabo.pack({"width":W,"height":H}, slot, planes)
    map_object = cabo.loads(raw)
    cabo.need(not map_object.attrs["@events"] and not map_object.attrs["@encounter_list"] and
              not map_object.attrs["@autoplay_bgm"] and not map_object.attrs["@autoplay_bgs"],
              "unreviewed Area Two map behavior")
    info = cabo.RubyObject("RPG::MapInfo", {"@name": b"South Province (Area Two)", "@parent_id": 0,
                                          "@expanded": False, "@scroll_x": W*16, "@scroll_y": H*16,
                                          "@order": max(p.attrs["@order"] for p in old.values()) + 1})
    new = cabo.serialize({**old, ID: info})
    cabo.need(cabo.loads(new) == {**old, ID: info}, "previous map index changed")
    return {MAP:raw, INDEX:new}, {
        "marker":MARKER, "map_id":ID, "width":W, "height":H,
        "walkable_cells_static":safe, "preserved_index_entries":len(old),
        "map_sha256":hashlib.sha256(raw).hexdigest(), "palette":art,
        "orchard_stamps":len(ORCHARDS), "landmarks":len(LANDMARKS),
        "sealed_caps":len(ENDS), "events":0, "transfers":0,
        "materialized_to_installation":False, "native_gameplay_tested":False,
    }
