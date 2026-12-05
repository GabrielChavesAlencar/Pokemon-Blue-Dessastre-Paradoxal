"""AL01t: sealed exterior Big Wave Beach, using verified Kanto tiles."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct

from alola_iki_stage import CLIFF_CAP, CLIFF_FACE, GRASS, HERE, PALETTE_HASHES, STAIRS, TREE, need, plans, read
from alola_trainers_school import map_bytes, reach, rectangle
from registry import parse, validate
from server.ruby_marshal import loads, text

KEY="alola:usum:big_wave_beach"
ID=6035
SEA=96
SEA_SHA="1372e0609a2377b1248d0774a77ff61d938d2667e885384aadc9e52ac0899645"
SAND=(540,541,542,543)
ROAD=(484,485,486,487)
DIMS=[41,34]
ANCHORS={"east_approach":[39,7],"ramp_head":[30,10],"ramp_foot":[30,13],"central_beach":[23,20],"shore_view":[6,22],"sandy_cave_approach":[12,30]}
CAPS=dict.fromkeys(("route2_east","sea_west","sandy_cave"),False)
FIELDS={"schema","scope","key","reference_id","size","ports","anchors","water","ramp","cave_cap","effects"}


def verify_owner(registry,candidate):
    need(validate(registry).get(ID)==KEY and registry["maps"][KEY]["state"]=="reserved",
         "central AD02_AREAS reference ownership differs; do not allocate")
    found=[row for row in candidate["maps"] if row["id"]==ID or row["key"]==KEY]
    expected={"key":KEY,"name":"Big Wave Beach","area":"melemele","source_code":"AD02_AREAS",
              "id":ID,"state":"reference_only"}
    need(found==[expected],"regional AD02_AREAS reference differs; do not allocate")


def load_plan():
    verify_owner(parse((HERE/"extended_registry.json").read_bytes()),
                 json.loads((HERE/"alola_lab_candidate.json").read_text(encoding="utf-8")))
    _,role=plans()
    need(role==276,"Kanto role remap drift")
    return json.loads((HERE/"alola_big_wave_beach_layout.json").read_text(encoding="utf-8"))


def geometry(p):
    need(type(p) is dict and set(p)==FIELDS and
         (p["schema"],p["scope"],p["key"],p["reference_id"],p["size"]) ==
         (1,"sealed_big_wave_beach",KEY,ID,DIMS),"wrong scope, shape or identity")
    need(p["ports"]==CAPS and all(v is False for v in p["ports"].values()) and p["anchors"]==ANCHORS and
         type(p["effects"]) is int and p["effects"]==0,"keep every gate, actor and service inactive")
    need((p["water"],p["ramp"],p["cave_cap"])==([1,1,4,32],[30,11],[11,31,13,32]),
         "unreviewed exterior footprint")
    w,h=p["size"]
    layers=([GRASS]*(w*h),[0]*(w*h),[0]*(w*h))
    ground,objects,_=layers
    water=rectangle(p["water"])
    blocked=set(water)
    full=rectangle((0,0,w-1,h-1))
    rim=full-rectangle((1,1,w-2,h-2))
    sand=rectangle((6,13,39,32))
    road=rectangle((29,6,39,8)) | rectangle((29,8,31,10))
    sx,sy=p["ramp"]

    def put(pt,tile):
        x,y=pt
        need(not objects[x+y*w],"overlapping exterior landmarks")
        objects[x+y*w]=tile
        blocked.add(pt)

    for x,y in sand|road:
        colors=SAND if (x,y) in sand else ROAD
        ground[x+y*w]=colors[(x+2*y)%4]
    for x,y in water:
        ground[x+y*w]=SEA
    for pt in rim:
        put(pt,TREE)
    for y in range(1,h-1):
        put((5,y),CLIFF_FACE)
    for k,stair in enumerate(STAIRS):
        for x in range(6,w-1):
            y=sy+k
            if abs(x-sx)<=1:
                ground[x+y*w]=stair[x-sx+1]
            else:
                put((x,y),CLIFF_CAP if k==0 else CLIFF_FACE)
    for pt in rectangle(p["cave_cap"]):
        put(pt,CLIFF_FACE)
    for pt in ((8,15),(10,17),(17,15),(26,24),(32,21),(36,27),(8,28),(16,30)):
        put(pt,TREE)
    return layers,blocked,check(p,layers,blocked)


def check(p,layers,blocked):
    w,h=p["size"]
    full=rectangle((0,0,w-1,h-1))
    rim=full-rectangle((1,1,w-2,h-2))
    water=rectangle(p["water"])
    west=rectangle((5,1,5,32))
    cave=rectangle(p["cave_cap"])
    floor=full-blocked
    anchors={k:tuple(v) for k,v in p["anchors"].items()}
    ground,objects,top=layers
    need(not any(top) and rim<=blocked,"external boundary opened")
    need(west|water<=blocked and all(ground[x+y*w]==SEA for x,y in water),
         "western coast or surf boundary opened")
    need(cave<=blocked,"inactive Sandy Cave approach opened")
    need(all((x+dx,y+dy) not in water for x,y in floor for dx,dy in ((1,0),(0,1),(-1,0),(0,-1))),
         "unauthorized land-to-water adjacency")
    start=anchors["east_approach"]
    need(set(anchors.values())<=floor and reach(start,floor)==floor,"dry exterior disconnected")
    x,y=p["ramp"]
    bridge={(i,j) for i,j in floor if j in (y,y+1)}
    need(bridge==rectangle((x-1,y,x+1,y+1)) and
         anchors["central_beach"] not in reach(start,floor-bridge),"dry beach bypasses its one descent")
    for k,stair in enumerate(STAIRS):
        i=(y+k)*w+x-1
        need(tuple(ground[i:i+3])==stair and not any(objects[i:i+3]),"wrong descent surface")
    need(all(ground[x+y*w] in SAND for x,y in (anchors[k] for k in
         ("shore_view","central_beach","sandy_cave_approach"))),"shore landmark is not sand")
    return {"dry_cells":len(floor),"sea_cells":len(water),"ramp_cells":len(bridge),"sealed_fronts":len(CAPS),
            "opened_ports":0,"events":0,"mounted":False,"installed":False,"native":False,"ref_id":ID}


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
        marker="MAPID_ALOLA_AL01T_BIG_WAVE_STATIC_OK"
    else:
        report.update(source_proof(args.frlg.resolve(strict=True),p,layers,blocked))
        marker="MAPID_ALOLA_AL01T_BIG_WAVE_EXACT_PALETTE_OK"
    print(marker,json.dumps(report,sort_keys=True))


if __name__=="__main__":
    main()
