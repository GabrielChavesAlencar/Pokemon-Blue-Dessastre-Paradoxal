"""Join the shopping T-junction and the civic street of sealed Map6001."""
import argparse
import json
from pathlib import Path

import alola_hauoli_beachfront as beach
import alola_hauoli_civic as civic
import alola_hauoli_shopping as shopping
from alola_hauoli_commercial_compose import HEIGHT as BASE_H, WIDTH as BASE_W
from alola_hauoli_commercial_compose import ROOT, compose, shift
from alola_iki_stage import GRASS, TREE, need
from alola_trainers_school import reach, rectangle
from registry import parse

WIDTH, HEIGHT = 136, 55
BASE_OFFSET = (46, 0)
CIVIC_OFFSET = (0, 4)
ROAD = tuple((x, 11) for x in range(45, 53))
OPEN_TREES = {(45, 11), (46, 11)}
BASE_SHA = "3916a2327076fdcd52fc546b072abfc828414c26ecae5d40a97901134970db64"
MARKER = "ALOLA_AL01AB_HAUOLI_CIVIC_COMPOSE_OK"


def combine(coast_doc, shop_doc, civic_doc, frlg):
    base, base_walls, _ = compose(coast_doc, shop_doc)
    base_proof = beach.source_proof(frlg, {"size":[BASE_W,BASE_H]}, base, base_walls)
    need(base_proof["authored_map_sha256"] == BASE_SHA,
         "not the same sealed beachfront and shopping layout already exercised in Game.exe")
    side, side_walls, _ = civic.geometry(civic_doc)
    all_cells = rectangle((0, 0, WIDTH - 1, HEIGHT - 1))
    walls = set(all_cells)
    layers = ([GRASS] * len(all_cells), [TREE] * len(all_cells), [0] * len(all_cells))
    stamped = set()

    def stamp(original, original_walls, dimensions, offset):
        w, h = dimensions
        for y in range(h):
            for x in range(w):
                target = shift((x,y), offset)
                need(target in all_cells and target not in stamped,"sub-layouts overlap or extend past candidate")
                stamped.add(target)
                tx, ty = target
                for src, dst in zip(original, layers, strict=True):
                    dst[tx + ty * WIDTH] = src[x + y * w]
                if (x,y) not in original_walls:
                    walls.remove(target)

    stamp(base, base_walls, (BASE_W,BASE_H), BASE_OFFSET)
    stamp(side, side_walls, civic_doc["size"], CIVIC_OFFSET)
    for x,y in ROAD:
        pt = x,y
        index = x + y * WIDTH
        need(not layers[2][index],"unexpected structure above connector")
        if pt in OPEN_TREES:
            need(pt in walls and layers[1][index] == TREE,"wrong civic or commercial cap")
            layers[1][index] = 0
            walls.remove(pt)
        else:
            need(pt not in walls and not layers[1][index] and layers[0][index] == GRASS,
                 "connector may only pave empty dry grass")
        layers[0][index] = beach.ROAD[(x + 2 * y) % len(beach.ROAD)]

    commercial = {key:shift(value,BASE_OFFSET) for key,value in shop_doc["anchors"].items()}
    shore = {key:shift(shift(value),BASE_OFFSET) for key,value in coast_doc["anchors"].items()}
    seats = {key:shift(value,CIVIC_OFFSET) for key,value in civic_doc["anchors"].items()}
    need(commercial["t_west"] == (53,11) and seats["commercial_stand"] == (44,11),
         "wrong storefront junction or civic approach")
    # t_west is already paved (x=53); the connector terminates immediately before it.
    floor = all_cells - walls
    east = shore["east_road"]
    connected = reach(east,floor)
    yard = set().union(*(shopping.enclosed(lawn["box"])[0] for lawn in shop_doc["lawns"]))
    need(set(commercial.values()) | set(shore.values()) | set(seats.values()) <= connected and
         floor - connected == {shift(pt,BASE_OFFSET) for pt in yard},
         "an exterior landmark is disconnected or an enclosed yard leaked")
    for cell in OPEN_TREES:
        need(seats["commercial_stand"] not in reach(east,floor - {cell}),"unreviewed civic bypass")
    closed = {shift((x+2,y+3),BASE_OFFSET) for x,y in shop_doc["facades"].values()}
    closed |= {shift((x+2,y+3),CIVIC_OFFSET) for x,y in civic_doc["facades"].values()}
    closed |= {shift((0,21),CIVIC_OFFSET), shift(shift((41,10)),BASE_OFFSET),
               shift(shift((19,24)),BASE_OFFSET)}
    outer = all_cells - rectangle((1,1,WIDTH-2,HEIGHT-2))
    need(closed | outer <= walls and len(closed)==11,
         "storefront, marina, seawall or external path opened")
    return layers,walls,{"id":beach.ID,"size":[WIDTH,HEIGHT],"internal_caps_opened":len(OPEN_TREES),
        "connector_cells":len(ROAD),"walkable_reachable":len(connected),"closed_probes":len(closed),
        "new_ids":0,"events":0,"marina_open":False,"native":False,"installed":False}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ("beach","shopping","civic","frlg"):
        ap.add_argument("--"+name,type=Path,required=True)
    opt=ap.parse_args()
    read=lambda path:json.loads(path.read_text(encoding="utf8"))
    registry=ROOT/"qa/mapid_lab"
    beach.verify_owner(parse((registry/"extended_registry.json").read_bytes()),
                       read(registry/"alola_lab_candidate.json"))
    layers,walls,report=combine(read(opt.beach),read(opt.shopping),read(opt.civic),
                                opt.frlg.resolve(strict=True))
    report.update(beach.source_proof(opt.frlg,{"size":[WIDTH,HEIGHT]},layers,walls))
    print(MARKER,json.dumps(report,sort_keys=True))


if __name__=="__main__":
    main()
