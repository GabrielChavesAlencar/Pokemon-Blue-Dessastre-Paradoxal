"""Match an independent Game.exe terrain census against candidate Map6010.

This is an audit, not an encounter hook. It deliberately makes no assignments
to story zones before the coordinates and corresponding access gates are proven.
"""
import argparse
import csv
import json
from hashlib import sha256
from pathlib import Path

from alola_primary_v01_opening import ROUTE, ROUTE_ARRIVAL, connected, dry, layout, masks, need
from server.ruby_marshal import loads
from alola_primary_v01_encounters import load_rules

LAND_TAGS = frozenset((2, 10, 11, 14))
# The census is from a fresh land-based session. In the pinned Decades engine,
# None and Neutral are transparent to terrain lookup and bridges are inactive.
TRANSPARENT_TAGS = frozenset((0, 13, 15))


def grass_cells(raw, sheet):
    w, h, layers = layout(raw)
    need((w, h) == (68, 65), "not the two-panel Map6010 candidate")
    grid = set()
    for y in range(h):
        for x in range(w):
            col = (layer[x + y*w] for layer in reversed(layers))
            tags = (masks(sheet, '@terrain_tags', v) for v in col if v)
            tag = next((t for t in tags if t not in TRANSPARENT_TAGS), 0)
            if tag in LAND_TAGS:
                grid.add((x, y))
    return grid


def native_cells(reader):
    grid = set()
    for row in csv.reader(reader):
        need(len(row) == 2 and all(v.isascii() and v.isdecimal() for v in row),
             "invalid native terrain row")
        xy = tuple(map(int, row))
        need(0 <= xy[0] < 68 and 0 <= xy[1] < 65 and xy not in grid,
             "duplicate or outside Map6010")
        grid.add(xy)
    need(grid, "empty native terrain receipt")
    return grid


def audit(raw, sheet, native=None):
    grass = grass_cells(raw, sheet)
    if native is not None:
        need(grass == native, f"terrain mismatch: offline-only={sorted(grass-native)}, native-only={sorted(native-grass)}")
    event_cells = {(r.attrs['@x'], r.attrs['@y']) for r in raw.attrs['@events'].values()}
    reachable = connected(ROUTE_ARRIVAL, dry(raw, sheet)-event_cells)
    todo = grass.copy()
    patches = []
    while todo:
        anchor = min(todo, key=lambda p:(p[1],p[0]))
        patch = connected(anchor,todo)
        patches.append(dict(anchor=anchor, bounds=[min(x for x,y in patch),min(y for x,y in patch),
            max(x for x,y in patch),max(y for x,y in patch)], grass=len(patch),
            dry_path_from_home=len(patch & reachable), zones_activated=0))
        todo -= patch
    return dict(map_id=ROUTE, native_census_matched=native is not None, grass_tiles=len(grass),
                dry_path_from_home_is_static_only=True, patches=patches)


# Only unambiguous locations with dry access are in this candidate. The west
# patch is next to the verified Iki-side anchor. The other patches here belong
# to panel 1B, containing the lab and the school approach, not the upper trail.
ANCHORS = {(3,7):"west_and_near_iki", (51,44):"outskirts",
           (59,45):"outskirts", (56,46):"outskirts",
           (50,48):"outskirts", (43,55):"outskirts"}
CERT = Path(__file__).with_name("primary_v01")/"map6010_grass_certificate.csv"
CERT_SHA = "6927c800b6c12baa3bf9506ca034d91c424466adec91107e1bf21e1035d7e5ab"


def bind(raw, sheet):
    data = CERT.read_bytes().replace(b"\r\n", b"\n")
    need(sha256(data).hexdigest() == CERT_SHA, "unexpected Windows terrain certificate")
    grid = native_cells(data.decode("ascii").splitlines())
    audit(raw, sheet, grid)
    events = {(e.attrs['@x'],e.attrs['@y']) for e in raw.attrs['@events'].values()}
    reachable = connected(ROUTE_ARRIVAL, dry(raw,sheet)-events)
    rows = {}
    for anchor, zone in ANCHORS.items():
        for p in connected(anchor,grid) & reachable:
            need(p not in rows and (p[1]<27 if zone=="west_and_near_iki" else p[1]>=29),
                 "zone overlaps or crosses approved panels")
            rows[p] = zone
    need(list(rows.values()).count("west_and_near_iki")==12 and
         list(rows.values()).count("outskirts")==66, "changed checked access coverage")
    return rows


def game_table(raw, sheet):
    cells = bind(raw, sheet)
    rules = load_rules()
    rows = []
    for z in sorted(set(cells.values())):
        r = rules[z]
        need(r['method']=="grass" and r['unlock']=="starter_selected", "wrong encounter gate")
        for time in ("day","night"):
            for spec,form,weight in r[time]:
                rows.append(f"E,{z},{time},{spec},{form},{weight},{r['min']},{r['max']}")
    for (x,y), z in sorted(cells.items()):
        rows.append(f"C,{x},{y},{z}")
    return "\n".join(rows)+"\n"


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('map', type=Path)
    parser.add_argument('tilesets', type=Path)
    parser.add_argument('--native-csv', type=Path)
    args = parser.parse_args()
    raw = loads(args.map.read_bytes())
    slots = loads(args.tilesets.read_bytes())
    sheet = slots[raw.attrs['@tileset_id']]
    native = None
    if args.native_csv is not None:
        with args.native_csv.open(encoding='ascii', newline='') as f:
            native = native_cells(f)
    print(json.dumps(audit(raw,sheet,native),ensure_ascii=False))
