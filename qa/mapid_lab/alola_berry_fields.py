"""AL01p: original sealed Berry Fields exterior in the authored Kanto style."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from alola_iki_stage import DIRT, DIRT_LEFT, DIRT_RIGHT, GRASS, HERE, HOUSE, TREE, need, read, plans
from alola_trainers_school import audit_palette, map_bytes, reach, rectangle
from registry import parse, validate
from server.ruby_marshal import loads

ID=6034
KEY="alola:usum:berry_fields"
DIMS=[36,31]
ANCHORS={"route02_stand":[4,29],"field_lane":[18,25],"northfield":[18,12],"house_stand":[26,9]}
BEDS=[[6,13,14,16],[22,13,30,16],[6,20,14,24],[22,20,30,24]]
LANES=((3,27,5,29),(4,26,19,28),(17,9,19,28),(16,10,27,12),(24,9,27,10))
CAPS={"route_02":False,"farmhouse":False}
SLOTS={"schema","scope","key","reference_id","size","caps","anchors","house","beds","plants","enabled_events"}
EARTH=(484,485,486,487)
EXPECTED={"key":KEY,"name":"Berry Fields","area":"melemele","source_code":"AD02_AREAS","id":ID,"state":"reference_only"}


def ownership(central,regional):
    records=[r for r in regional["maps"] if r["id"]==ID or r["key"]==KEY]
    need(validate(central).get(ID)==KEY and central["maps"][KEY]["state"]=="reserved" and
         records==[EXPECTED],"record already changed; do not allocate an alternative")
    _,donor=plans()
    need(donor==276,"Kanto style owner drifted")


def load_plan():
    ownership(parse((HERE/"extended_registry.json").read_bytes()),
              json.loads((HERE/"alola_lab_candidate.json").read_text(encoding="utf-8")))
    return json.loads((HERE/"alola_berry_fields_layout.json").read_text(encoding="utf-8"))


def geometry(d):
    need(type(d) is dict and set(d)==SLOTS and
         (d["schema"],d["scope"],d["key"],d["reference_id"],d["size"]) ==
         (1,"sealed_berry_fields_exterior",KEY,ID,DIMS),"unexpected scope, size or identity")
    need(d["caps"]==CAPS and all(v is False for v in d["caps"].values()) and
         type(d["enabled_events"]) is int and d["enabled_events"]==0,
         "door, Route 2 access, services and events must stay closed")
    need(d["anchors"]==ANCHORS and d["house"]==[24,5] and d["beds"]==BEDS,
         "adaptation anchors, farmhouse or bed layout changed")
    w,h=d["size"]
    ground,objects,top=([GRASS]*(w*h),[0]*(w*h),[0]*(w*h))
    rim=rectangle((0,0,w-1,h-1))-rectangle((1,1,w-2,h-2))
    lanes=set().union(*(rectangle(r) for r in LANES))
    beds=set().union(*(rectangle(r) for r in BEDS))
    need(not (lanes&beds),"blocking field bed overlaps its dirt access")
    blocked=set()

    def plant(pt,t,solid=True):
        x,y=pt
        need(0<=x<w and 0<=y<h and not objects[x+y*w] and pt not in lanes|beds,
             "a physical object blocks the corridor or cultivated soil")
        objects[x+y*w]=t
        if solid:
            blocked.add(pt)

    for x,y in lanes:
        ground[x+y*w]=EARTH[(x+2*y)%4]
    for left,y0,right,y1 in BEDS:
        for y in range(y0,y1+1):
            for x in range(left,right+1):
                ground[x+y*w]=DIRT_LEFT if x==left else DIRT_RIGHT if x==right else DIRT
    for pt in rim:
        plant(pt,TREE)
    for point in d["plants"]:
        plant(tuple(point),TREE)
    hx,hy=d["house"]
    for dy,row in enumerate(HOUSE):
        for dx,t in enumerate(row):
            plant((hx+dx,hy+dy),t,dy!=0)
    layers=(ground,objects,top)
    return layers,blocked,check(d,layers,blocked)


def check(d,layers,blocked):
    w,h=d["size"]
    full=rectangle((0,0,w-1,h-1))
    rim=full-rectangle((1,1,w-2,h-2))
    dry=full-blocked
    lanes=set().union(*(rectangle(r) for r in LANES))
    off=set().union(*(rectangle(r) for r in BEDS))
    a={k:tuple(v) for k,v in d["anchors"].items()}
    ground,objects,high=layers
    need(rim<=blocked and not any(high),"the field approach or perimeter is open")
    need(all((x,y) in blocked for x in range(24,29) for y in range(6,9)),
         "farmhouse door/facade became walkable")
    need(set(a.values())<=lanes<=dry and reach(a["route02_stand"],lanes)==lanes and
         reach(a["route02_stand"],dry)==dry,"dry access to the plots or house approach is broken")
    need(off<=dry and not off&lanes and all(not objects[x+y*w] and ground[x+y*w] in
         (DIRT,DIRT_LEFT,DIRT_RIGHT) for x,y in off),"a cultivated bed is blocked or not separate")
    return {"reference_id":ID,"dry_cells":len(dry),"corridor_cells":len(lanes),"beds":len(BEDS),
            "cultivated_cells":len(off),"enabled_doors":0,"enabled_events":0,"native":False,
            "mounted":False,"installed":False}


def exact(root,d,layers,blocked):
    members=loads(read(root,"Data/MapInfos.rxdata"))
    need(5 in members and ID not in members,"unexpected source MapID membership")
    outside_owner=loads(read(root,"Data/Map005.rxdata"))
    slot=outside_owner.attrs["@tileset_id"]
    name=audit_palette(root,loads(read(root,"Data/Tilesets.rxdata")),slot,d,layers,blocked)
    return {"actual_slot":slot,"palette":name,"cells_audited":d["size"][0]*d["size"][1],
            "map_bytes_sha256":sha256(map_bytes(d,layers,slot)).hexdigest()}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frlg",type=Path,help="Read-only verified Kanto original package root")
    args=parser.parse_args()
    d=load_plan()
    layers,walls,report=geometry(d)
    if args.frlg is None:
        report["simulated_map_sha256"]=sha256(map_bytes(d,layers,1)).hexdigest()
        marker="MAPID_ALOLA_BERRY_FIELDS_STATIC_OK"
    else:
        report.update(exact(args.frlg.resolve(strict=True),d,layers,walls))
        marker="MAPID_ALOLA_BERRY_FIELDS_EXACT_PALETTE_OK"
    print(marker,json.dumps(report,sort_keys=True))


if __name__=="__main__":
    main()
