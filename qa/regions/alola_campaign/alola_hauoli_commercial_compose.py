"""AL01z: compose the orla and shopping exteriors of the same sealed Map6001."""
import argparse
import json
from pathlib import Path
import re

import alola_hauoli_beachfront as beach
import alola_hauoli_shopping as shopping
from alola_iki_stage import GRASS, TREE, need
from alola_trainers_school import reach, rectangle
from registry import parse

ROOT = Path(__file__).resolve().parents[3]
WIDTH, HEIGHT = 90, 55
BEACH_OFFSET = (48, 25)
SEAM = ((47, 35), (48, 35))
MARKER = "ALOLA_AL01Z_HAUOLI_COMMERCIAL_COMPOSE_OK"


def shift(point, offset=BEACH_OFFSET):
    return point[0] + offset[0], point[1] + offset[1]


def compose(beach_doc, shop_doc):
    left, left_walls, _ = shopping.geometry(shop_doc)
    right, right_walls, _ = beach.geometry(beach_doc)
    all_cells = rectangle((0, 0, WIDTH - 1, HEIGHT - 1))
    walls = set(all_cells)
    layers = ([GRASS] * len(all_cells), [TREE] * len(all_cells), [0] * len(all_cells))

    def stamp(source, source_walls, dimensions, offset):
        w, h = dimensions
        for y in range(h):
            for x in range(w):
                gx, gy = shift((x, y), offset)
                idx = gx + gy * WIDTH
                need((gx, gy) in all_cells, "layout goes outside composite")
                for old, new in zip(source, layers, strict=True):
                    new[idx] = old[x + y * w]
                if (x, y) not in source_walls:
                    walls.remove((gx, gy))

    stamp(left, left_walls, shop_doc["size"], (0, 0))
    stamp(right, right_walls, beach_doc["size"], BEACH_OFFSET)
    for x, y in SEAM:
        idx = x + y * WIDTH
        need((x, y) in walls and layers[1][idx] == TREE and not layers[2][idx],
             "only an approved cap can become internal road")
        layers[0][idx] = beach.ROAD[(x + 2 * y) % len(beach.ROAD)]
        layers[1][idx] = 0
        walls.remove((x, y))

    outside = rectangle((0, 0, WIDTH - 1, HEIGHT - 1)) - rectangle((1, 1, WIDTH - 2, HEIGHT - 2))
    need(outside <= walls, "an external border leaked")
    waypoints = {key: tuple(value) for key, value in shop_doc["anchors"].items()}
    shore = {key: shift(value) for key, value in beach_doc["anchors"].items()}
    start = shore["east_road"]
    need(waypoints["beachfront_approach"] == (46, 35) and shore["west_road"] == (49, 35),
         "layout changed its approach to the internal seam")
    floor = all_cells - walls
    visited = reach(start, floor)
    fenced = set().union(*(shopping.enclosed(lawn["box"])[0] for lawn in shop_doc["lawns"]))
    need(set(waypoints.values()) | set(shore.values()) <= visited and floor - visited == fenced,
         "unexpected inaccessible sidewalk or accessible fenced yard")
    for tile in SEAM:
        need(waypoints["beachfront_approach"] not in reach(start, floor - {tile}),
             "the two areas have an unaudited shortcut")
    doors = {(x + 2, y + 3) for x, y in shop_doc["facades"].values()}
    need(doors <= walls and shift((41, 10)) in walls and shift((19, 24)) in walls,
         "opened a storefront, road to Route 1 or seawall")
    return layers, walls, {"dry_reachable": len(visited), "sealed_fenced_cells": len(fenced),
                           "sealed_storefronts": len(doors), "internal_seam_cells": len(SEAM)}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--frlg", type=Path, required=True)
    ap.add_argument("--beach", type=Path, required=True)
    ap.add_argument("--shopping", type=Path, required=True)
    opt = ap.parse_args()
    read = lambda path: json.loads(path.read_text(encoding="utf8"))
    registry = ROOT / "qa/mapid_lab"
    beach.verify_owner(parse((registry / "extended_registry.json").read_bytes()),
                       read(registry / "alola_lab_candidate.json"))
    beach_doc, shop_doc = read(opt.beach), read(opt.shopping)
    layers, walls, report = compose(beach_doc, shop_doc)
    verified = beach.source_proof(opt.frlg.resolve(strict=True),
                                  {"size": [WIDTH, HEIGHT]}, layers, walls)
    need(re.fullmatch(r"[a-f0-9]{64}", verified["authored_map_sha256"]),
         "no serialized map digest")
    report.update(verified, id=beach.ID, new_ids=0, size=[WIDTH,HEIGHT], events=0,
                  route_1_open=False, sea_open=False, native=False, installed=False)
    print(MARKER, json.dumps(report,sort_keys=True))


if __name__ == "__main__":
    main()
