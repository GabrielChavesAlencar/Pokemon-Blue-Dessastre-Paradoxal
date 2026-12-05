"""AL01n: no-vessel, detached Hau'oli Marina exterior drawn in Kanto Outside."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from alola_hauoli_beachfront import ID, KEY, ROAD, SEA, source_proof, verify_owner
from alola_iki_stage import CLIFF_CAP, CLIFF_FACE, GRASS, HERE, HOUSE, STAIRS, TREE, need
from alola_trainers_school import map_bytes, reach, rectangle
from registry import parse

DIMS=[40,32]
FIELDS={"schema","scope","key","reference_id","size","ports","anchors","ramp","water","shore_guard_y","facade","plants","events"}
PORTS=dict.fromkeys(("city_road","terminal","water"),False)
ANCHORS={"city_road_stand":[34,1],"terminal_stand":[13,12],"west_forecourt":[8,13],
         "east_ramp_head":[31,14],"east_ramp_foot":[31,17],"quay_stop":[31,24]}
PIER_PAVING=((31,1,36,14),(7,12,35,14),(26,17,34,24),(19,23,35,24))


def load_plan():
    verify_owner(parse((HERE/"extended_registry.json").read_bytes()),
                 json.loads((HERE/"alola_lab_candidate.json").read_text(encoding="utf-8")))
    return json.loads((HERE/"alola_hauoli_marina_layout.json").read_text(encoding="utf-8"))


def geometry(p):
    need(type(p) is dict and p.keys()==FIELDS and
         (p["schema"],p["scope"],p["key"],p["reference_id"],p["size"]) ==
         (1,"sealed_marina_terminal_forecourt",KEY,ID,DIMS),"detached Marina identity differs")
    need(p["ports"]==PORTS and all(v is False for v in p["ports"].values()) and
         type(p["events"]) is int and not p["events"],"no services, doors, water travel or other effects")
    need(p["anchors"]==ANCHORS and p["ramp"]==[31,15] and p["water"]==[1,26,38,30] and
         p["shore_guard_y"]==25 and p["facade"]==[11,8],"observed upper and lower landmarks differ")
    w,h=p["size"]
    ground,objects,top=([GRASS]*(w*h),[0]*(w*h),[0]*(w*h))
    road=set().union(*(rectangle(r) for r in PIER_PAVING))
    water=rectangle(p["water"])
    rim=rectangle((0,0,w-1,h-1))-rectangle((1,1,w-2,h-2))
    blocked=set()

    def make_wall(pt,tile,solid=True):
        x,y=pt
        need(0<=x<w and 0<=y<h and not objects[x+y*w] and pt not in road and pt not in water,
             "wall or facade overlaps the apron or sea")
        objects[x+y*w]=tile
        if solid:
            blocked.add(pt)

    for x,y in road:
        ground[x+y*w]=ROAD[(x+2*y)%len(ROAD)]
    for x,y in water:
        ground[x+y*w]=SEA
        blocked.add((x,y))
    for pt in rim:
        make_wall(pt,TREE)
    rx,ry=p["ramp"]
    for x in range(1,w-1):
        for dy,row in enumerate(STAIRS):
            if abs(x-rx)<=1:
                ground[x+(ry+dy)*w]=row[x-rx+1]
            else:
                make_wall((x,ry+dy),CLIFF_CAP if dy==0 else CLIFF_FACE)
        make_wall((x,p["shore_guard_y"]),CLIFF_FACE)
    ox,oy=p["facade"]
    for dy,row in enumerate(HOUSE):
        extended=row[:2]+(row[2],)*5+row[3:]
        for dx,tile in enumerate(extended):
            make_wall((ox+dx,oy+dy),tile,dy!=0)
    for x,y in p["plants"]:
        need(17<=y<25,"decoration must remain on lower quay sides")
        make_wall((x,y),TREE)
    layers=(ground,objects,top)
    return layers,blocked,check(p,layers,blocked)


def check(p,layers,blocked):
    w,h=p["size"]
    full=rectangle((0,0,w-1,h-1))
    rim=full-rectangle((1,1,w-2,h-2))
    floor=full-blocked
    ground,objects,top=layers
    wet=rectangle(p["water"])
    need(not any(top) and rim<=blocked,"road boundary opened")
    need(all((x,p["shore_guard_y"]) in blocked for x in range(w)) and wet<=blocked and
         all(ground[x+y*w]==SEA and not objects[x+y*w] for x,y in wet),"sea edge opened or vessel substitute")
    need(all((x+dx,y+dy) not in wet for x,y in floor for dx,dy in ((1,0),(0,1),(-1,0),(0,-1))),
         "unapproved land-to-water adjacency")
    a={k:tuple(v) for k,v in p["anchors"].items()}
    start=a["city_road_stand"]
    need(set(a.values())<=floor and reach(start,floor)==floor,"an exterior approach became isolated")
    ox,oy=p["facade"]
    need(all((x,y) in blocked for x in range(ox,ox+9) for y in range(oy+1,oy+4)),
         "terminal facade or entrance opened")
    rx,ry=p["ramp"]
    pass_cells={(x,y) for x,y in floor if y==ry or y==ry+1}
    need(pass_cells==rectangle((rx-1,ry,rx+1,ry+1)) and
         a["quay_stop"] not in reach(start,floor-pass_cells),"slope bypassed")
    need(a["terminal_stand"][0] < rx and a["terminal_stand"][1] < ry and a["quay_stop"][1]>ry+1,
         "the west terminal and east lower quay were confused")
    return {"ref_id":ID,"dry_cells":len(floor),"sea_cells":len(wet),"ramp_cells":len(pass_cells),
            "sealed_caps":3,"vessels":0,"events":0,"opened_ports":0,"installed":False,"native":False}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--frlg",type=Path,help="Read-only exact verified Kanto source")
    args=ap.parse_args()
    doc=load_plan()
    layers,blocked,report=geometry(doc)
    if args.frlg is None:
        report["simulated_map_sha256"]=sha256(map_bytes(doc,layers,1)).hexdigest()
        marker="MAPID_ALOLA_HAUOLI_MARINA_STATIC_OK"
    else:
        report.update(source_proof(args.frlg.resolve(strict=True),doc,layers,blocked))
        marker="MAPID_ALOLA_HAUOLI_MARINA_EXACT_PALETTE_OK"
    print(marker,json.dumps(report,sort_keys=True))


if __name__=="__main__":
    main()
