"""Two original, detached USUM school floor plans. No MapID/doors/events emitted."""
import argparse
from collections import deque
from hashlib import sha256
import json
from pathlib import Path

from alola_home_compile import FRLG_HOME, FRLG_SLOT, SHA, SHEET, attr_table
from alola_trainers_school import map_bytes, read
from server.ruby_marshal import loads, text

TILES = {".":760,"#":542,"f":416,"l":542,"d":542}
SHAPES = {
    "1f": {
        "size": [28,20],
        "rooms": [(2,2,12,9),(2,12,25,15),(20,5,24,9)],
        "walk": [(7,10),(7,11),(22,10),(15,16),(15,17),(15,18),(1,14)],
        "furniture": [(4,2,10,2),(4,5,5,7),(9,5,10,7)],
        "doors": {"side":(0,14),"front":(15,19)},
        "stair_lock":(22,11),
        "anchors": {"side_inside":(1,14),"front_inside":(15,18),"mia_approach":(7,5),
                    "mia_position":(7,4),"stair_approach":(22,12),"upper_landing":(22,9)}
    },
    "2f": {
        "size": [20,16],
        "rooms": [(3,8,16,12),(4,2,15,6)],
        "walk": [(9,7),(10,7),(10,13)],
        "furniture": [(6,2,13,2),(6,4,7,5),(12,4,13,5)],
        "doors": {"down_stair":(10,14)},
        "anchors": {"stair_landing":(10,13),"emily_approach":(10,11),
                    "emily_position":(10,10),"classroom_entry":(10,7)}
    }
}


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def rect(bounds):
    x1,y1,x2,y2=bounds
    return {(x,y) for y in range(y1,y2+1) for x in range(x1,x2+1)}


def connected(start, floor):
    need(start in floor,"anchor is not walkable")
    seen={start}
    pending=deque([start])
    while pending:
        x,y=pending.popleft()
        for point in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
            if point in floor and point not in seen:
                seen.add(point)
                pending.append(point)
    return seen


def plan(name, shape):
    w,h=shape["size"]
    extent=rect((0,0,w-1,h-1))
    rim=extent-rect((1,1,w-2,h-2))
    floor=set(shape["walk"]).union(*(rect(room) for room in shape["rooms"]))
    furniture=set().union(*(rect(box) for box in shape["furniture"]))
    doors=set(shape["doors"].values())
    need(furniture<=floor and floor<=extent and not floor&rim and not doors&floor,
         f"{name}: furniture outside the structure or an exterior gap")
    floor-=furniture
    anchors=shape["anchors"]
    need(set(anchors.values())<=floor,"furniture or wall obscures an anchor")
    lock=shape.get("stair_lock")
    if name=="1f":
        need(lock is not None and lock not in floor and lock not in doors,"first stair already open")
        from_side=connected(anchors["side_inside"],floor)
        need(anchors["mia_approach"] in from_side and anchors["mia_position"] in from_side and
             anchors["stair_approach"] in from_side and anchors["upper_landing"] not in from_side and
             anchors["upper_landing"] in connected(anchors["side_inside"],floor|{lock}),
             "west classroom inaccessible or the stair lock has a bypass")
        need(anchors["front_inside"] in from_side and shape["doors"]["side"]!=shape["doors"]["front"],
             "two exterior thresholds must remain distinct")
    else:
        reached=connected(anchors["stair_landing"],floor)
        need({anchors[k] for k in ("emily_approach","emily_position","classroom_entry")}<=reached,
             "upper landing does not reach Emily and the documented classroom")
    need(all(abs(x-ax)+abs(y-ay)==1 for role, (x,y) in shape["doors"].items()
             for ax,ay in [anchors[{"side":"side_inside","front":"front_inside",
                                   "down_stair":"stair_landing"}[role]]]),
         "a sealed threshold is not beside its own landing")
    grid=["".join("." if (x,y) in floor else "f" if (x,y) in furniture else
                  "d" if (x,y) in doors else "l" if (x,y)==lock else "#"
                  for x in range(w)) for y in range(h)]
    return grid, len(floor), len(furniture)


def audit(frlg):
    art=read(frlg,f"Graphics/Tilesets/{SHEET}.png")
    need(sha256(art).hexdigest()==SHA,"wrong Kanto Interior general PNG")
    infos=loads(read(frlg,"Data/MapInfos.rxdata"))
    need(FRLG_HOME in infos and not ({6010,6030}&set(infos)),"wrong Kanto reference owner")
    origin=loads(read(frlg,f"Data/Map{FRLG_HOME:03}.rxdata")).attrs
    need(origin["@tileset_id"]==FRLG_SLOT,"authenticated interior slot changed")
    palette=loads(read(frlg,"Data/Tilesets.rxdata"))[FRLG_SLOT].attrs
    need(text(palette["@tileset_name"])==SHEET,"wrong Kanto sheet name")
    flags,priority,terrain=[attr_table(palette,k) for k in ("@passages","@priorities","@terrain_tags")]
    for role,t in TILES.items():
        need(384<=t<min(len(flags),len(priority),len(terrain)) and
             flags[t]&15==(0 if role=="." else 15) and priority[t]==0 and terrain[t]==0,
             f"invalid authentic palette for role {role}")
    records={}
    for label,shape in SHAPES.items():
        rows,dry,furniture=plan(label,shape)
        base=[TILES[cell] for row in rows for cell in row]
        empty=[0]*len(base)
        payload=map_bytes({"size":shape["size"]},(base,empty,empty),FRLG_SLOT)
        checked=loads(payload).attrs
        need((checked["@width"],checked["@height"])==tuple(shape["size"]) and checked["@events"]=={},
             "serialized floor has an unexpected event or size")
        records[label]={"size":shape["size"],"walkable":dry,"furniture_placeholders":furniture,
                        "sha256":sha256(payload).hexdigest()}
    print("ALOLA_AL01U_SCHOOL_INTERIOR_KANTO_PLAN_OK",json.dumps({
        "exterior_id":6030,"interior_ids":[],"opened_doors":0,"runtime_events":0,
        "native":False,"installed":False,"sheet":SHEET,"floor_plans":records
    },sort_keys=True))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--frlg",type=Path,required=True)
    args=p.parse_args()
    audit(args.frlg.resolve(strict=True))
