"""AL01y: detached Melemele Meadow terrain with authenticated neutral Kanto flower."""
import argparse
from hashlib import sha256
import json
import struct
from pathlib import Path

from alola_iki_stage import CLIFF_CAP, CLIFF_FACE, GRASS, HERE, PALETTE_HASHES, STAIRS, TREE, need, plans, read
from alola_trainers_school import audit_palette, map_bytes, reach, rectangle
from registry import parse, validate
from server.ruby_marshal import loads

ID=6036
KEY="alola:usum:melemele_meadow"
DIMS=[42,30]
FIELDS={"schema","scope","reference_id","key","size","caps","anchors","patches","effects"}
CAPS=dict.fromkeys(("route3","seaward_cave"),False)
ANCHORS={"route3_approach":[40,14],"seaward_approach":[1,16],"north_view":[19,3],"south_view":[24,27]}
PATCHES=[[4,2,12,7],[26,16,35,18],[27,23,37,27]]
FLOWER=1340
EARTH=(484,485,486,487)
RISES=((19,9),(24,20))
BANDS=((18,3,20,14),(19,13,40,15),(1,15,21,17),(19,14,25,16),(23,15,25,27))


def ownership(registry,candidate):
    ref=[r for r in candidate["maps"] if r["id"]==ID or r["key"]==KEY]
    need(validate(registry).get(ID)==KEY and registry["maps"][KEY]["state"]=="reserved" and
         ref==[{"key":KEY,"name":"Melemele Meadow","area":"melemele","source_code":"AD02_AREAS","id":ID,"state":"reference_only"}],
         "existing Melemele Meadow identity or reservation differs; no new allocation")
    _,role=plans()
    need(role==276,"verified Kanto role changed")


def load_plan():
    ownership(parse((HERE/"extended_registry.json").read_bytes()),
              json.loads((HERE/"alola_lab_candidate.json").read_text(encoding="utf-8")))
    return json.loads((HERE/"alola_melemele_meadow_layout.json").read_text(encoding="utf-8"))


def paths():
    return set().union(*(rectangle(r) for r in BANDS))


def bed_cells():
    return {p for band in PATCHES for p in rectangle(band) if (p[0]+2*p[1])%4==0}


def geometry(p):
    need(type(p) is dict and set(p)==FIELDS and
         (p["schema"],p["scope"],p["key"],p["reference_id"],p["size"]) ==
         (1,"sealed_melemele_meadow_topography",KEY,ID,DIMS),"wrong scope, shape or identity")
    need(p["caps"]==CAPS and all(v is False for v in p["caps"].values()) and
         type(p["effects"]) is int and p["effects"]==0,"all exits and effects are sealed")
    need(p["anchors"]==ANCHORS and p["patches"]==PATCHES,"unreviewed topography")
    w,h=p["size"]
    ground,decor,high=([GRASS]*(w*h),[0]*(w*h),[0]*(w*h))
    tread=paths()
    rim=rectangle((0,0,w-1,h-1))-rectangle((1,1,w-2,h-2))
    walls=set(rim)
    for x,y in rim:
        decor[x+y*w]=TREE
    for x,y in tread:
        ground[x+y*w]=EARTH[(x+2*y)%4]
    for cx,cy in RISES:
        for dy,stair in enumerate(STAIRS):
            y=cy+dy
            for x in range(1,w-1):
                if abs(x-cx)<=1:
                    need((x,y) in tread,"stair must be on path")
                    ground[x+y*w]=stair[x-cx+1]
                else:
                    need((x,y) not in tread,"cliff intersects the approach")
                    walls.add((x,y))
                    decor[x+y*w]=CLIFF_CAP if dy==0 else CLIFF_FACE
    for x,y in bed_cells():
        need(not decor[x+y*w] and (x,y) not in tread,"flower must sit on clear underlying short grass")
        decor[x+y*w]=FLOWER
    layers=(ground,decor,high)
    return layers,walls,check(p,layers,walls)


def check(p,layers,walls):
    w,h=p["size"]
    full=rectangle((0,0,w-1,h-1))
    rim=full-rectangle((1,1,w-2,h-2))
    floor=full-walls
    tread=paths()
    a={k:tuple(v) for k,v in p["anchors"].items()}
    ground,decor,high=layers
    flowers={(i%w,i//w) for i,t in enumerate(decor) if t==FLOWER}
    need(rim<=walls and not any(high),"outside rim or cap opened")
    need(flowers==bed_cells() and flowers<=floor and not (flowers&tread) and
         all(ground[x+y*w]==GRASS for x,y in flowers),"flower must be decorative over neutral short grass")
    need(set(ground)<=set(EARTH)|set(STAIRS[0])|set(STAIRS[1])|{GRASS},
         "capture terrain or unreviewed ground")
    need(set(a.values())<=tread<=floor and reach(a["route3_approach"],tread)==tread and
         reach(a["route3_approach"],floor)==floor,"dry path or viewpoint disconnected")
    for i,(cx,cy) in enumerate(RISES):
        stair=rectangle((cx-1,cy,cx+1,cy+1))
        need(a[("north_view","south_view")[i]] not in reach(a["route3_approach"],floor-stair),
             "terrace bypass")
        for dy,row in enumerate(STAIRS):
            at=(cy+dy)*w+cx-1
            need(tuple(ground[at:at+3])==row and not any(decor[at:at+3]),"unverified rise")
    return {"ref_id":ID,"dry_cells":len(floor),"path_cells":len(tread),"neutral_flower_cells":len(flowers),
            "flower_tile":FLOWER,"terraces":2,"event_count":0,"opened_ports":0,
            "mounted":False,"native":False,"installed":False}


def exact(root,d,layers,walls):
    index=loads(read(root,"Data/MapInfos.rxdata"))
    need(5 in index and ID not in index,"original Kanto palette owner missing or ID occupied")
    slot=loads(read(root,"Data/Map005.rxdata")).attrs["@tileset_id"]
    palettes=loads(read(root,"Data/Tilesets.rxdata"))
    name=audit_palette(root,palettes,slot,d,layers,walls)
    table=palettes[slot].attrs
    for attr in ("@passages","@priorities","@terrain_tags"):
        raw=table[attr].data
        for tile in (FLOWER,GRASS):
            need(20+2*(tile+1)<=len(raw),"neutral flower entry outside palette")
            need(struct.unpack_from("<H",raw,20+2*tile)[0]==0,
                 "nonzero raw table entry under meadow plants: "+attr)
    return {"actual_slot":slot,"palette":name,"cells_audited":d["size"][0]*d["size"][1],
            "raw_flower_flags":0,"raw_flower_tag":0,"raw_flower_priority":0,
            "original_palette_sha256":PALETTE_HASHES["art"],
            "map_bytes_sha256":sha256(map_bytes(d,layers,slot)).hexdigest()}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--frlg",type=Path,help="Previously SHA-verified Kanto source, read only")
    args=ap.parse_args()
    p=load_plan()
    layers,walls,report=geometry(p)
    if args.frlg is None:
        report["simulated_map_sha256"]=sha256(map_bytes(p,layers,1)).hexdigest()
        marker="MAPID_ALOLA_AL01Y_MELEMELE_MEADOW_STATIC_OK"
    else:
        report.update(exact(args.frlg.resolve(strict=True),p,layers,walls))
        marker="MAPID_ALOLA_AL01Y_MELEMELE_MEADOW_EXACT_PALETTE_OK"
    print(marker,json.dumps(report,sort_keys=True))


if __name__=="__main__":
    main()
