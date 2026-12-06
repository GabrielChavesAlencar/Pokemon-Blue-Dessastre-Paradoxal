"""AL01u: original northern Route 3 fork and sealed approaches."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from alola_iki_stage import CLIFF_CAP, CLIFF_FACE, GRASS, HERE, TREE, need, plans, read
from alola_trainers_school import audit_palette, map_bytes, reach, rectangle
from registry import parse, validate
from server.ruby_marshal import loads

ID=6012
KEY="alola:usum:route_03"
DIMS=[43,29]
FIELDS={"schema","scope","reference_id","key","size","caps","anchors","events"}
CAPS=dict.fromkeys(("route2_west","meadow","bridge_south"),False)
ANCHORS={"route2_approach":[1,14],"split":[9,14],"north_lane":[19,7],"south_lane":[19,22],"merge":[32,14],"meadow_stop":[35,2],"bridge_stop":[35,27]}
EARTH=(484,485,486,487)
ROCK=(12,10,27,19)
BANDS=((1,13,10,15),(9,6,11,22),(10,6,32,8),(10,21,32,23),
       (30,6,32,22),(32,13,36,15),(34,2,36,27))
GROVES=((1,1,7,4),(16,1,26,3),(1,19,5,26),(14,25,25,27),
        (37,2,40,7),(38,20,40,26))


def ownership(registry,candidate):
    ref=[r for r in candidate["maps"] if r["id"]==ID or r["key"]==KEY]
    need(validate(registry).get(ID)==KEY and registry["maps"][KEY]["state"]=="reserved" and
         ref==[{"key":KEY,"name":"Rota 3","area":"melemele","source_code":"R03","id":ID,"state":"reference_only"}],
         "existing Rota 3 identity or reservation differs; no new allocation")
    _,role=plans()
    need(role==276,"verified Kanto role changed")


def load_plan():
    ownership(parse((HERE/"extended_registry.json").read_bytes()),
              json.loads((HERE/"alola_lab_candidate.json").read_text(encoding="utf-8")))
    return json.loads((HERE/"alola_route03_north_layout.json").read_text(encoding="utf-8"))


def ground_paths():
    return set().union(*(rectangle(x) for x in BANDS))


def geometry(p):
    need(type(p) is dict and set(p)==FIELDS and
         (p["schema"],p["scope"],p["key"],p["reference_id"],p["size"]) ==
         (1,"sealed_route03_north",KEY,ID,DIMS),"wrong scope, shape or identity")
    need(p["caps"]==CAPS and all(v is False for v in p["caps"].values()) and
         type(p["events"]) is int and p["events"]==0,"approaches and events must stay sealed")
    need(p["anchors"]==ANCHORS,"north flank adaptation anchors changed")
    w,h=p["size"]
    ground,objects,top=([GRASS]*(w*h),[0]*(w*h),[0]*(w*h))
    cliff=rectangle(ROCK)
    # No extra obstacles within either authored dry lane.
    groves=set().union(*(rectangle(x) for x in GROVES))
    full=rectangle((0,0,w-1,h-1))
    rim=full-rectangle((1,1,w-2,h-2))
    walls=rim|groves|cliff
    tread=ground_paths()
    need(not (walls&tread),"dry lane obstructed")
    for x,y in tread:
        ground[x+y*w]=EARTH[(x+2*y)%4]
    for x,y in rim|groves:
        objects[x+y*w]=TREE
    for x,y in cliff:
        objects[x+y*w]=CLIFF_CAP if y==ROCK[1] else CLIFF_FACE
    layers=(ground,objects,top)
    return layers,walls,check(p,layers,walls)


def check(p,layers,walls):
    w,h=p["size"]
    full=rectangle((0,0,w-1,h-1))
    rim=full-rectangle((1,1,w-2,h-2))
    floor=full-walls
    tread=ground_paths()
    anchors={k:tuple(v) for k,v in p["anchors"].items()}
    ground,objects,top=layers
    need(rim<=walls and not any(top),"route, meadow or bridge edge opened")
    rock=rectangle(ROCK)
    need(rock<=walls and all(objects[x+y*w]==(CLIFF_CAP if y==ROCK[1] else CLIFF_FACE)
         for x,y in rock),"central cliff obstructed or gap opened")
    start=anchors["route2_approach"]
    split,merge=anchors["split"],anchors["merge"]
    need(set(anchors.values())<=tread<=floor and reach(start,tread)==tread and
         reach(start,floor)==floor,"dry route or sealed landmark disconnected")
    for y1,y2,lane in ((6,8,"north_lane"),(21,23,"south_lane")):
        flank=tread & rectangle((12,y1,27,y2))
        cut=tread-flank
        need(anchors[lane] in flank and merge in reach(split,cut),"other fork cannot get around the central rock")
    need(merge not in reach(split,tread-{(20,y) for y in (6,7,8,21,22,23)}),
         "fork geometry provides an unreviewed shortcut")
    need(set(ground)<=set(EARTH)|{GRASS},"non-authored ground or capture patch")
    return {"ref_id":ID,"dry_cells":len(floor),"corridor_cells":len(tread),
            "cliff_cells":len(rock),"dry_lanes":2,"sealed_approaches":len(CAPS),
            "event_count":0,"opened_ports":0,"mounted":False,"native":False,"installed":False}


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
        marker="MAPID_ALOLA_AL01U_ROUTE03_NORTH_STATIC_OK"
    else:
        report.update(exact(args.frlg.resolve(strict=True),p,layers,walls))
        marker="MAPID_ALOLA_AL01U_ROUTE03_NORTH_EXACT_PALETTE_OK"
    print(marker,json.dumps(report,sort_keys=True))


if __name__=="__main__":
    main()
