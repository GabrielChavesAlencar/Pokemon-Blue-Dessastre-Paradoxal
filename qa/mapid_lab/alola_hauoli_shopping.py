"""AL01m: the first Hau'oli commercial street, authored and detached from C02."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from alola_hauoli_beachfront import ID, KEY, ROAD, verify_owner
from alola_iki_stage import GRASS, HERE, HOUSE, TREE, need, read
from alola_trainers_school import audit_palette, map_bytes, reach, rectangle
from registry import parse
from server.ruby_marshal import loads

DIMS=[48,38]
TALL=390
ANCHORS={"beachfront_approach":[46,35],"tourist_bureau":[35,32],"apparel":[34,27],
         "salon":[34,22],"mall":[34,17],"pokemon_center":[35,8],"t_junction":[28,11],
         "t_west":[7,11],"t_east":[40,11]}
FRONTS={"tourist_bureau":[33,28],"apparel":[32,23],"salon":[32,18],"mall":[32,13],"pokemon_center":[33,4]}
LAWNS=[{"box":[12,26,21,32],"gate":[21,29]},{"box":[11,16,21,22],"gate":[21,19]}]
FIELDS={"schema","scope","key","reference_id","size","ports","anchors","facades","lawns","events"}
PORTS=dict.fromkeys(("beachfront","t_junction_continuation","building_doors"),False)
STREETS=((26,10,30,36),(27,34,46,36),(7,10,40,12),(29,32,38,33),(29,27,37,27),
         (29,22,37,22),(29,17,37,17),(34,8,36,10))


def load_plan():
    verify_owner(parse((HERE/"extended_registry.json").read_bytes()),
                 json.loads((HERE/"alola_lab_candidate.json").read_text(encoding="utf-8")))
    return json.loads((HERE/"alola_hauoli_shopping_layout.json").read_text(encoding="utf-8"))


def enclosed(box):
    x0,y0,x1,y1=box
    return (rectangle((x0+1,y0+1,x1-1,y1-1)),rectangle(box))


def geometry(p):
    need(type(p) is dict and p.keys()==FIELDS and
         (p["schema"],p["scope"],p["key"],p["reference_id"],p["size"]) ==
         (1,"sealed_shopping_first_stretch",KEY,ID,DIMS),"unexpected detached identity or size")
    need(p["anchors"]==ANCHORS and p["facades"]==FRONTS and p["lawns"]==LAWNS,
         "source-backed adaptation markers changed")
    need(p["ports"]==PORTS and all(v is False for v in p["ports"].values()) and
         type(p["events"]) is int and p["events"]==0,"no opened doors/ports or game effects")
    w,h=p["size"]
    layers=([GRASS]*(w*h),[0]*(w*h),[0]*(w*h))
    ground,objects,_=layers
    road=set().union(*(rectangle(a) for a in STREETS))
    rim=rectangle((0,0,w-1,h-1))-rectangle((1,1,w-2,h-2))
    blocked=set()

    def place(pt,tile,solid):
        x,y=pt
        need(0<=x<w and 0<=y<h and not objects[x+y*w] and pt not in road,
             "facade or boundary overlaps the street")
        objects[x+y*w]=tile
        if solid:
            blocked.add(pt)

    for x,y in road:
        ground[x+y*w]=ROAD[(x+2*y)%4]
    for pt in rim:
        place(pt,TREE,True)
    for lawn in p["lawns"]:
        inner,boundary=enclosed(lawn["box"])
        need(set(lawn)=={"box","gate"} and tuple(lawn["gate"]) in boundary-inner,
             "bad sealed lawn threshold")
        for x,y in inner:
            need((x,y) not in road,"lawn overlaps the main street")
            ground[x+y*w]=TALL
        for point in boundary-inner:
            place(point,TREE,True)
    for x,y in p["facades"].values():
        for dy,row in enumerate(HOUSE):
            for dx,tile in enumerate(row):
                place((x+dx,y+dy),tile,dy!=0)
    return layers,blocked,check(p,layers,blocked)


def check(p,layers,blocked):
    w,h=p["size"]
    full=rectangle((0,0,w-1,h-1))
    rim=full-rectangle((1,1,w-2,h-2))
    need(rim<=blocked,"outside cap opened")
    ground,objects,upper=layers
    need(not any(upper),"unexpected overhead layer")
    road=set().union(*(rectangle(a) for a in STREETS))
    floor=full-blocked
    seats={k:tuple(v) for k,v in p["anchors"].items()}
    found=reach(seats["beachfront_approach"],floor)
    need(set(seats.values())<=road<=found and reach(seats["beachfront_approach"],road)==road,
         "T-junction or street not linked to its visual markers")
    need([seats[a][1] for a in ("tourist_bureau","apparel","salon","mall","pokemon_center")] ==
         [32,27,22,17,8],"visitable storefront order drift")
    skipped=set()
    for lawn in p["lawns"]:
        inner,boundary=enclosed(lawn["box"])
        need(boundary-inner<=blocked and inner<=floor and not inner&found and
             all(ground[x+y*w]==TALL for x,y in inner),"fenced tall-grass yard can be entered")
        skipped|=inner
    need(floor-found==skipped,"unexpected disconnected third yard or sidewalk")
    for name,(x,y) in p["facades"].items():
        dx,dy=seats[name]
        need(x<=dx<=x+4 and dy>=y+4 and all((i,j) in blocked
             for i in range(x,x+5) for j in range(y+1,y+4)),"open or displaced facade")
    return {"ref_id":ID,"dry_reachable":len(found),"sealed_grass_cells":len(skipped),"yards":2,
            "facade_count":len(p["facades"]),"opened_doors":0,"opened_ports":0,
            "events":0,"staged":False,"native":False,"installed":False}


def authentic(source,p,layers,blocked):
    ids=loads(read(source,"Data/MapInfos.rxdata"))
    need(5 in ids and ID not in ids,"original Kanto map membership differs")
    owner=loads(read(source,"Data/Map005.rxdata"))
    index=owner.attrs["@tileset_id"]
    sheets=loads(read(source,"Data/Tilesets.rxdata"))
    name=audit_palette(source,sheets,index,p,layers,blocked)
    return {"cells_audited":p["size"][0]*p["size"][1],"palette":name,"actual_slot":index,
            "map_bytes_sha256":sha256(map_bytes(p,layers,index)).hexdigest()}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frlg",type=Path,help="Read-only exact authenticated Kanto source")
    args=parser.parse_args()
    p=load_plan()
    layers,walls,report=geometry(p)
    if args.frlg is None:
        report["simulated_map_sha256"]=sha256(map_bytes(p,layers,1)).hexdigest()
        marker="MAPID_ALOLA_HAUOLI_SHOPPING_STATIC_OK"
    else:
        report.update(authentic(args.frlg.resolve(strict=True),p,layers,walls))
        marker="MAPID_ALOLA_HAUOLI_SHOPPING_EXACT_PALETTE_OK"
    print(marker,json.dumps(report,sort_keys=True))


if __name__=="__main__":
    main()
