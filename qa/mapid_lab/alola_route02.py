"""AL01q: detached Rota 2 spine, authored rises and separate sealed side approaches."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from alola_iki_stage import CLIFF_CAP, CLIFF_FACE, GRASS, HERE, HOUSE, STAIRS, TREE, need, plans, read
from alola_trainers_school import audit_palette, map_bytes, reach, rectangle
from registry import parse, validate
from server.ruby_marshal import loads

ID=6011
KEY="alola:usum:route_02"
DIMS=[40,36]
FIELDS={"schema","scope","reference_id","key","size","caps","anchors","terraces","motel","plants","enabled_events"}
CAPS=dict.fromkeys(("hauoli_south","big_wave_west","cemetery_east","berries_east","upper_route","motel_door"),False)
ANCHORS={"hauoli_approach":[13,34],"motel_front":[5,31],"cemetery_view":[38,27],
         "big_wave_view":[1,17],"berries_view":[38,7],"upper_checkpoint":[22,1]}
EARTH=(484,485,486,487)
BANDS=((12,29,14,34),(13,28,23,30),(21,1,23,29),(22,26,38,28),(1,16,22,18),(22,6,38,8),(5,31,13,32))


def ownership(registry,candidate):
    ref=[r for r in candidate["maps"] if r["id"]==ID or r["key"]==KEY]
    need(validate(registry).get(ID)==KEY and registry["maps"][KEY]["state"]=="reserved" and
         ref==[{"key":KEY,"name":"Rota 2","area":"melemele","source_code":"R02","id":ID,"state":"reference_only"}],
         "existing Route 2 identity or reservation differs; no new allocation")
    _,role=plans()
    need(role==276,"verified Kanto role changed")


def load_plan():
    ownership(parse((HERE/"extended_registry.json").read_bytes()),
              json.loads((HERE/"alola_lab_candidate.json").read_text(encoding="utf-8")))
    return json.loads((HERE/"alola_route02_layout.json").read_text(encoding="utf-8"))


def geometry(d):
    need(type(d) is dict and set(d)==FIELDS and
         (d["schema"],d["scope"],d["reference_id"],d["key"],d["size"]) ==
         (1,"sealed_route02_ascent_slice",ID,KEY,DIMS),"unexpected authoring scope, identity or grid")
    need(d["caps"]==CAPS and all(v is False for v in d["caps"].values()) and
         type(d["enabled_events"]) is int and d["enabled_events"]==0,
         "all approaches, doors and other effects stay closed")
    need(d["anchors"]==ANCHORS and d["terraces"]==[[22,24],[22,11]] and d["motel"]==[3,27],
         "source order or adaptation anchors changed")
    w,h=d["size"]
    ground,decoration,upper=([GRASS]*(w*h),[0]*(w*h),[0]*(w*h))
    tread=set().union(*(rectangle(band) for band in BANDS))
    rim=rectangle((0,0,w-1,h-1))-rectangle((1,1,w-2,h-2))
    walls=set()

    def obstacle(pt,tile,solid=True):
        x,y=pt
        need(0<=x<w and 0<=y<h and not decoration[x+y*w] and pt not in tread,
             "overlapping terrain feature or road obstruction")
        decoration[x+y*w]=tile
        if solid:
            walls.add(pt)

    for x,y in tread:
        ground[x+y*w]=EARTH[(x+2*y)%4]
    for p in rim:
        obstacle(p,TREE)
    for cx,cy in d["terraces"]:
        for dy,stairs in enumerate(STAIRS):
            for x in range(1,w-1):
                y=cy+dy
                if abs(x-cx)<=1:
                    need((x,y) in tread,"a stair does not meet the authored road")
                    ground[x+y*w]=stairs[x-cx+1]
                else:
                    obstacle((x,y),CLIFF_CAP if dy==0 else CLIFF_FACE)
    for x,y in d["plants"]:
        obstacle((x,y),TREE)
    hx,hy=d["motel"]
    for dy,row in enumerate(HOUSE):
        for dx,tile in enumerate(row):
            obstacle((hx+dx,hy+dy),tile,dy!=0)
    layers=(ground,decoration,upper)
    return layers,walls,check(d,layers,walls)


def check(d,layers,walls):
    w,h=d["size"]
    full=rectangle((0,0,w-1,h-1))
    rim=full-rectangle((1,1,w-2,h-2))
    floor=full-walls
    tread=set().union(*(rectangle(band) for band in BANDS))
    a={k:tuple(v) for k,v in d["anchors"].items()}
    ground,decoration,upper=layers
    need(rim<=walls and not any(upper),"unreviewed side opening or exterior cap removed")
    need(all((x,y) in walls for x in range(3,8) for y in range(28,31)),"motel door opened")
    need(set(a.values())<=tread<=floor and reach(a["hauoli_approach"],tread)==tread and
         reach(a["hauoli_approach"],floor)==floor,"dry corridor to a source-backed approach is broken")
    need(a["cemetery_view"][1] > a["big_wave_view"][1] > a["berries_view"][1] and
         a["cemetery_view"][0]==a["berries_view"][0]==w-2 and a["big_wave_view"][0]==1,
         "east/west approach roles or south-to-north order drifted")
    for cx,cy in d["terraces"]:
        expected=rectangle((cx-1,cy,cx+1,cy+1))
        need(all({x for x,y0 in floor if y0==y}=={cx-1,cx,cx+1} for y in (cy,cy+1)) and
             a["upper_checkpoint"] not in reach(a["hauoli_approach"],floor-expected),"ledge/terrace bypass")
        for dy,row in enumerate(STAIRS):
            y=cy+dy
            need(tuple(ground[y*w+cx-1:y*w+cx+2])==row and
                 not any(decoration[y*w+cx-1:y*w+cx+2]),"wrong dry stair surface")
    return {"ref_id":ID,"dry_cells":len(floor),"corridor_cells":len(tread),"stair_rises":2,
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
        marker="MAPID_ALOLA_ROUTE02_STATIC_OK"
    else:
        report.update(exact(args.frlg.resolve(strict=True),p,layers,walls))
        marker="MAPID_ALOLA_ROUTE02_EXACT_PALETTE_OK"
    print(marker,json.dumps(report,sort_keys=True))


if __name__=="__main__":
    main()
