"""AL01l: authored Hau'oli Beachfront, exact verified Kanto palette, no installation."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct

from alola_iki_stage import CLIFF_CAP, CLIFF_FACE, GRASS, HERE, HOUSE, PALETTE_HASHES, STAIRS, TREE, need, plans, read
from alola_trainers_school import map_bytes, reach, rectangle
from registry import parse, validate
from server.ruby_marshal import loads, text

KEY="alola:usum:hauoli_city"
ID=6001
SEA=96  # Kanto Sea without shore, inward/all-neighbors member
SEA_SHA="1372e0609a2377b1248d0774a77ff61d938d2667e885384aadc9e52ac0899645"
SAND=(540,541,542,543)
ROAD=(484,485,486,487)
DIMS=[42,30]
ANCHORS={"east_road":[40,10],"west_road":[1,10],"street_center":[20,10],
         "ramp_head":[31,14],"ramp_foot":[31,17],"sand_view":[19,21],"sea_stop":[19,23]}
FIELDS={"schema","scope","key","reference_id","size","ports","anchors","facades","promenade","ramp",
        "seawall_y","water","beach_plants","events"}


def verify_owner(registry,candidate):
    need(validate(registry).get(ID)==KEY and registry["maps"][KEY]["state"]=="reserved",
         "central C02 reference ownership differs; do not allocate")
    found=[row for row in candidate["maps"] if row["id"]==ID or row["key"]==KEY]
    expected={"key":KEY,"name":"Hau'oli City","area":"melemele","source_code":"C02",
              "id":ID,"state":"reference_only"}
    need(found==[expected],"regional C02 reference differs; do not allocate")


def load_plan():
    verify_owner(parse((HERE/"extended_registry.json").read_bytes()),
                 json.loads((HERE/"alola_lab_candidate.json").read_text(encoding="utf-8")))
    _,role=plans()
    need(role==276,"Kanto role remap drift")
    return json.loads((HERE/"alola_hauoli_beachfront_layout.json").read_text(encoding="utf-8"))


def geometry(p):
    need(type(p) is dict and set(p)==FIELDS and
         (p["schema"],p["scope"],p["key"],p["reference_id"],p["size"]) ==
         (1,"sealed_beachfront_slice",KEY,ID,DIMS),"wrong scope, shape or identity")
    need(p["ports"]==dict.fromkeys(("route_01_east","shopping_west","sea"),False) and
         all(v is False for v in p["ports"].values()) and p["anchors"]==ANCHORS and type(p["events"]) is int and
         not p["events"],"no opened road or sea caps, actor, encounter or other effect")
    need(p["ramp"]==[31,15] and p["seawall_y"]==24 and p["facades"]==[[7,5],[29,5]] and
         p["water"]==[1,25,40,28] and p["promenade"]==[1,9,40,13],"visual footprint changed")

    w,h=p["size"]
    width=w*h
    layers=([GRASS]*width,[0]*width,[0]*width)
    ground,objects,_=layers
    blocked=set()
    full=rectangle((0,0,w-1,h-1))
    rim=full-rectangle((1,1,w-2,h-2))
    sand=rectangle((1,17,40,23))
    water=rectangle(p["water"])
    road=rectangle(p["promenade"]) | rectangle((29,14,33,14))
    ramp_x,ramp_y=p["ramp"]

    def put(pt,tile,solid):
        x,y=pt
        need(pt in full and not objects[x+y*w],"overlapping or unknown exterior feature")
        objects[x+y*w]=tile
        if solid:
            blocked.add(pt)

    for x,y in sand | road:
        colors=SAND if (x,y) in sand else ROAD
        ground[x+y*w]=colors[(x+2*y)%4]
    for x,y in sorted(water):
        ground[x+y*w]=SEA
        blocked.add((x,y))
    for pt in sorted(rim):
        put(pt,TREE,True)
    for x in range(1,w-1):
        put((x,p["seawall_y"]),CLIFF_FACE,True)
        for n,row in enumerate(STAIRS):
            y=ramp_y+n
            if abs(x-ramp_x)<=1:
                ground[x+y*w]=row[x-ramp_x+1]
            else:
                put((x,y),CLIFF_CAP if n==0 else CLIFF_FACE,True)
    for x,y in p["beach_plants"]:
        need((x,y) in sand,"decorations must remain on the sand")
        put((x,y),TREE,True)
    for x,y in p["facades"]:
        for dy,row in enumerate(HOUSE):
            for dx,tile in enumerate(row):
                put((x+dx,y+dy),tile,dy!=0)
    report=check(p,layers,blocked)
    return layers,blocked,report


def check(p,layers,blocked):
    w,h=p["size"]
    full=rectangle((0,0,w-1,h-1))
    rim=full-rectangle((1,1,w-2,h-2))
    water=rectangle(p["water"])
    shore={pt for pt in full if pt[1]==24}
    floor=full-blocked
    anchors={k:tuple(v) for k,v in p["anchors"].items()}
    ground,objects,top=layers
    need(not any(top) and rim<=blocked,"unowned road edge opened")
    need(shore<=blocked and water<=blocked and all(ground[x+y*w]==SEA for x,y in water),
         "seawall or sea opened")
    need(all((x+dx,y+dy) not in water for x,y in floor for dx,dy in ((1,0),(0,1),(-1,0),(0,-1))),
         "land-to-water adjacency permits unreviewed movement")
    start=anchors["east_road"]
    need(set(anchors.values())<=floor and reach(start,floor)==floor,"walk does not cover the dry exterior")
    x,y=p["ramp"]
    bridge={(i,j) for i,j in floor if j in (y,y+1)}
    need(bridge==rectangle((x-1,y,x+1,y+1)) and
         anchors["sand_view"] not in reach(start,floor-bridge),"promenade can bypass the single ramp")
    need(ground[anchors["sea_stop"][0]+anchors["sea_stop"][1]*w] in SAND,"shore view is not beach sand")
    return {"dry_cells":len(floor),"sea_cells":len(water),"ramp_cells":len(bridge),
            "caps":3,"events":0,"installed":False,"native":False,"ref_id":ID}


def source_proof(root,p,layers,blocked):
    infos=loads(read(root,"Data/MapInfos.rxdata"))
    need(5 in infos and ID not in infos,"original Kanto map membership differs")
    original=loads(read(root,"Data/Map005.rxdata"))
    palettes=loads(read(root,"Data/Tilesets.rxdata"))
    idx=original.attrs["@tileset_id"]
    need(type(idx) is int and 0<idx<len(palettes),"invalid original Outside slot")
    palette=palettes[idx].attrs
    name=text(palette["@tileset_name"])
    need(name=="Outside" and text(palette["@autotile_names"][1])=="Sea without shore","exact Outside water slot required")
    for key,digest in PALETTE_HASHES.items():
        raw=read(root,"Graphics/Tilesets/Outside.png") if key=="art" else palette[key].data
        need(sha256(raw).hexdigest()==digest,"exact Kanto palette mismatch: "+key)
    need(sha256(read(root,"Graphics/Autotiles/Sea without shore.png")).hexdigest()==SEA_SHA,"exact sea art mismatch")
    masks,prior=(palette[key].data for key in ("@passages","@priorities"))
    w,h=p["size"]
    for i,stack in enumerate(zip(*layers,strict=True)):
        walk=True
        for tile in reversed(stack):
            if not tile:
                continue
            need((tile==SEA or 384<=tile) and 20+2*(tile+1)<=min(len(masks),len(prior)),"unknown Kanto tile")
            mask=struct.unpack_from("<H",masks,20+2*tile)[0]&15
            need(mask in (0,15),"directional passage needs review")
            if mask==15:
                walk=False
                break
            if not struct.unpack_from("<H",prior,20+2*tile)[0]:
                break
        need(walk==((i%w,i//w) not in blocked),f"verified collision differs at cell {i%w},{i//w}")
    return {"palette":name,"actual_slot":idx,"cells_audited":w*h,
            "authored_map_sha256":sha256(map_bytes(p,layers,idx)).hexdigest()}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--frlg",type=Path,help="Previously hash-verified exact Kanto original data, read only")
    args=ap.parse_args()
    p=load_plan()
    layers,blocked,report=geometry(p)
    if args.frlg is None:
        report["simulated_map_sha256"]=sha256(map_bytes(p,layers,1)).hexdigest()
        marker="MAPID_ALOLA_HAUOLI_BEACHFRONT_STATIC_OK"
    else:
        report.update(source_proof(args.frlg.resolve(strict=True),p,layers,blocked))
        marker="MAPID_ALOLA_HAUOLI_BEACHFRONT_EXACT_PALETTE_OK"
    print(marker,json.dumps(report,sort_keys=True))


if __name__=="__main__":
    main()
