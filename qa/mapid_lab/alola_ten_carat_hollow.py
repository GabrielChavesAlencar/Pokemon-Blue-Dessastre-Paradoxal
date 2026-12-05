"""AL01x: sealed outdoor Farthest Hollow, not the connecting cave."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from alola_iki_stage import CLIFF_CAP, CLIFF_FACE, GRASS, HERE, STAIRS, TREE, need, plans, read
from alola_trainers_school import audit_palette, map_bytes, reach, rectangle
from registry import parse, validate
from server.ruby_marshal import loads

ID=6040
KEY="alola:usum:ten_carat_hill"
DIMS=[40,31]
FIELDS={"schema","scope","reference_id","key","size","caps","anchors","events"}
CAPS=dict.fromkeys(("main_cave","upper_shelf_door","pocket"),False)
ANCHORS={"cave_approach":[2,24],"west_path":[7,24],"hollow_floor":[19,18],"upper_view":[27,7],"isolated_shelf":[35,13]}
EARTH=(484,485,486,487)
CLIFF=(22,11)
BANDS=((1,23,9,25),(7,17,9,24),(8,17,23,19),(21,9,23,18),
       (21,6,28,9),(33,11,37,15))
GROVES=((1,1,5,4),(8,1,15,4),(25,1,29,4),(2,9,4,16),(2,26,6,29),
        (13,26,19,29),(23,23,29,26))
SHELF=(33,10,38,16)


def ownership(registry,candidate):
    ref=[r for r in candidate["maps"] if r["id"]==ID or r["key"]==KEY]
    need(validate(registry).get(ID)==KEY and registry["maps"][KEY]["state"]=="reserved" and
         ref==[{"key":KEY,"name":"Ten Carat Hill","area":"melemele","source_code":"AD02_AREAS","id":ID,"state":"reference_only"}],
         "existing Rota 3 identity or reservation differs; no new allocation")
    _,role=plans()
    need(role==276,"verified Kanto role changed")


def load_plan():
    ownership(parse((HERE/"extended_registry.json").read_bytes()),
              json.loads((HERE/"alola_lab_candidate.json").read_text(encoding="utf-8")))
    return json.loads((HERE/"alola_ten_carat_hollow_layout.json").read_text(encoding="utf-8"))


def masks(p):
    w,h=p["size"]
    full=rectangle((0,0,w-1,h-1))
    rim=full-rectangle((1,1,w-2,h-2))
    tread=set().union(*(rectangle(b) for b in BANDS))
    return full,rim,tread,rectangle(SHELF)


def geometry(p):
    need(type(p) is dict and set(p)==FIELDS and
         (p["schema"],p["scope"],p["key"],p["reference_id"],p["size"]) ==
         (1,"sealed_farthest_hollow",KEY,ID,DIMS),"wrong scope, shape or identity")
    need(p["caps"]==CAPS and all(v is False for v in p["caps"].values()) and
         type(p["events"]) is int and p["events"]==0,"sealed cave, shelf and effects required")
    need(p["anchors"]==ANCHORS,"unreviewed location or scope")
    w,h=p["size"]
    ground,objects,top=([GRASS]*(w*h),[0]*(w*h),[0]*(w*h))
    full,rim,tread,shelf=masks(p)
    forests=set().union(*(rectangle(b) for b in GROVES))
    cliffs=rectangle((31,1,32,29))|rectangle((33,1,38,9))|rectangle((33,17,38,29))
    cx,cy=CLIFF
    stair=rectangle((cx-1,cy,cx+1,cy+1))
    ledge=rectangle((1,cy,30,cy+1))-stair
    walls=rim|forests|cliffs|ledge
    need(not (walls&tread),"approved trail obstructed")
    for x,y in tread:
        ground[x+y*w]=EARTH[(x+2*y)%4]
    for x,y in rim|forests:
        objects[x+y*w]=TREE
    for x,y in cliffs|ledge:
        objects[x+y*w]=CLIFF_CAP if y==cy else CLIFF_FACE
    for i,tiles in enumerate(STAIRS):
        off=(cy+i)*w+cx-1
        ground[off:off+3]=tiles
    layers=(ground,objects,top)
    return layers,walls,check(p,layers,walls)


def check(p,layers,walls):
    w,h=p["size"]
    full,rim,tread,shelf=masks(p)
    ground,objects,top=layers
    floor=full-walls
    anchors={k:tuple(v) for k,v in p["anchors"].items()}
    need(rim<=walls and not any(top),"cave or exterior border opened")
    start=anchors["cave_approach"]
    sc=anchors["isolated_shelf"]
    main=reach(start,floor)
    need(sc not in main and reach(sc,floor)==shelf and main|shelf==floor,
         "isolated shelf joined or outdoor terrain disconnected")
    target=anchors["upper_view"]
    cx,cy=CLIFF
    stair=rectangle((cx-1,cy,cx+1,cy+1))
    need(target in main and target not in reach(start,floor-stair),"rock ledge overrun")
    need({anchors[x] for x in ("west_path","hollow_floor","upper_view")}<=reach(start,tread),
         "dry authored outdoor paths disconnected")
    for i,tiles in enumerate(STAIRS):
        off=(cy+i)*w+cx-1
        need(tuple(ground[off:off+3])==tiles and not any(objects[off:off+3]),"bad stair surface")
    need(set(ground)<=set(EARTH)|set(STAIRS[0])|set(STAIRS[1])|{GRASS},"capture tile or unknown ground")
    return {"ref_id":ID,"connected_main":len(main),"isolated_shelf":len(shelf),"stair_cells":len(stair),
            "opened_ports":0,"events":0,"mounted":False,"native":False,"installed":False}


def exact(root,d,layers,walls):
    index=loads(read(root,"Data/MapInfos.rxdata"))
    need(5 in index and ID not in index,"original Kanto palette owner missing or ID occupied")
    slot=loads(read(root,"Data/Map005.rxdata")).attrs["@tileset_id"]
    sheet=audit_palette(root,loads(read(root,"Data/Tilesets.rxdata")),slot,d,layers,walls)
    return {"actual_slot":slot,"palette":sheet,"cells_audited":d["size"][0]*d["size"][1],
            "map_bytes_sha256":sha256(map_bytes(d,layers,slot)).hexdigest()}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--frlg",type=Path,help="Previously SHA-verified Kanto source, read only")
    args=ap.parse_args()
    p=load_plan()
    layers,walls,report=geometry(p)
    if args.frlg is None:
        report["simulated_map_sha256"]=sha256(map_bytes(p,layers,1)).hexdigest()
        marker="MAPID_ALOLA_AL01X_FARTHEST_HOLLOW_STATIC_OK"
    else:
        report.update(exact(args.frlg.resolve(strict=True),p,layers,walls))
        marker="MAPID_ALOLA_AL01X_FARTHEST_HOLLOW_EXACT_PALETTE_OK"
    print(marker,json.dumps(report,sort_keys=True))


if __name__=="__main__":
    main()
