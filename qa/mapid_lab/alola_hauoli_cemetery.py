"""AL01r: original, event-free Hau'oli Cemetery (USUM visual reference only)."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from alola_iki_stage import CLIFF_CAP, GRASS, HERE, TREE, need, plans, read
from alola_trainers_school import audit_palette, map_bytes, reach, rectangle
from registry import parse, validate
from server.ruby_marshal import loads

ID=6033
KEY="alola:usum:hauoli_cemetery"
DIMS=[34,28]
FIELDS={"schema","scope","reference_id","key","size","caps","anchors","memorial_rows","enabled_events"}
CAPS={"route2_west":False}
ANCHORS={"approach":[1,19],"crossing":[16,18],"north_memorial":[24,5],"south_memorial":[23,21]}
ROWS=[[8,12,5],[19,23,5],[7,11,12],[23,27,13],[8,14,23],[24,28,23]]
EARTH=(484,485,486,487)
BANDS=((1,18,17,20),(15,7,17,19),(16,6,25,8),(24,5,26,7),
       (15,18,24,20),(22,20,24,21),(5,7,16,8),(5,8,6,14))
CLUSTERS=((1,1,5,3),(28,1,32,4),(1,22,4,26),(30,20,32,26),
          (2,7,3,13),(29,8,32,11))

def ownership(registry,candidate):
    ref=[r for r in candidate["maps"] if r["id"]==ID or r["key"]==KEY]
    need(validate(registry).get(ID)==KEY and registry["maps"][KEY]["state"]=="reserved" and
         ref==[{"key":KEY,"name":"Hau'oli Cemetery","area":"melemele","source_code":"AD02_AREAS","id":ID,"state":"reference_only"}],
         "existing Hau'oli Cemetery identity or reservation differs; no new allocation")
    _,role=plans()
    need(role==276,"verified Kanto role changed")


def load_plan():
    ownership(parse((HERE/"extended_registry.json").read_bytes()),
              json.loads((HERE/"alola_lab_candidate.json").read_text(encoding="utf-8")))
    return json.loads((HERE/"alola_hauoli_cemetery_layout.json").read_text(encoding="utf-8"))


def memorial_stones():
    return {(x,y) for x1,x2,y in ROWS for x in range(x1,x2+1,2)}


def ground_paths():
    return set().union(*(rectangle(box) for box in BANDS))


def geometry(d):
    need(type(d) is dict and set(d)==FIELDS and
         (d["schema"],d["scope"],d["reference_id"],d["key"],d["size"]) ==
         (1,"sealed_hauoli_cemetery_slice",ID,KEY,DIMS),"unexpected authoring scope, identity or grid")
    need(d["caps"]==CAPS and all(value is False for value in d["caps"].values()) and
         type(d["enabled_events"]) is int and d["enabled_events"]==0,
         "Route 2 cap and all events stay closed")
    need(d["anchors"]==ANCHORS and d["memorial_rows"]==ROWS,"detached authored anchors moved")
    w,h=d["size"]
    ground,decor,upper=([GRASS]*(w*h),[0]*(w*h),[0]*(w*h))
    tread=ground_paths()
    rim=rectangle((0,0,w-1,h-1))-rectangle((1,1,w-2,h-2))
    groves=set().union(*(rectangle(box) for box in CLUSTERS))
    stones=memorial_stones()
    need(not ((rim|groves|stones)&tread) and not stones&(rim|groves),"landmark blocks the path or overlaps")
    for x,y in tread:
        ground[x+y*w]=EARTH[(x+2*y)%4]
    for x,y in rim|groves:
        decor[x+y*w]=TREE
    # Use existing stone silhouettes, not new grave or flower artwork.
    for x,y in stones:
        decor[x+y*w]=CLIFF_CAP
    layers=(ground,decor,upper)
    walls=rim|groves|stones
    return layers,walls,check(d,layers,walls)


def check(d,layers,walls):
    w,h=d["size"]
    full=rectangle((0,0,w-1,h-1))
    rim=full-rectangle((1,1,w-2,h-2))
    floor=full-walls
    tread=ground_paths()
    anchors={tuple(p) for p in d["anchors"].values()}
    ground,decor,upper=layers
    stones=memorial_stones()
    need(rim<=walls and not any(upper),"exterior cap removed")
    need(stones<=walls and {i for i,t in enumerate(decor) if t==CLIFF_CAP}==
         {x+y*w for x,y in stones},"missing, opened or added memorial stone")
    need(set(ground)<=set(EARTH)|{GRASS} and all(ground[x+y*w] in EARTH for x,y in tread),
         "non-authored terrain or capture patch")
    need(anchors<=tread<=floor and reach((1,19),tread)==tread and
         reach((1,19),floor)==floor,"dry corridor to the memorial areas is broken")
    return {"ref_id":ID,"dry_cells":len(floor),"corridor_cells":len(tread),
            "memorial_rows":len(ROWS),"stone_markers":len(stones),"event_count":0,
            "opened_ports":0,"mounted":False,"native":False,"installed":False}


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
        marker="MAPID_ALOLA_AL01R_CEMETERY_STATIC_OK"
    else:
        report.update(exact(args.frlg.resolve(strict=True),p,layers,walls))
        marker="MAPID_ALOLA_AL01R_CEMETERY_EXACT_PALETTE_OK"
    print(marker,json.dumps(report,sort_keys=True))


if __name__=="__main__":
    main()
