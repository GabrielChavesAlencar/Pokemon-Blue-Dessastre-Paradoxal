"""AL01w: detached dry arrival near Seaward Cave, Kala’e Bay (USUM)."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct

from alola_iki_stage import CLIFF_CAP, CLIFF_FACE, GRASS, HERE, PALETTE_HASHES, TREE, need, plans, read
from alola_trainers_school import map_bytes, reach, rectangle
from registry import parse, validate
from server.ruby_marshal import loads, text

KEY="alola:usum:kalae_bay"
ID=6038
SEA=96
SEA_SHA="1372e0609a2377b1248d0774a77ff61d938d2667e885384aadc9e52ac0899645"
SAND=(540,541,542,543)
ROAD=(484,485,486,487)
DIMS=[34,27]
ANCHORS={"cave_forecourt":[14,4],"rocky_bend":[18,10],"water_view":[23,19]}
CAPS=dict.fromkeys(("seaward_cave","bay_water"),False)
FIELDS={"schema","scope","key","reference_id","size","ports","anchors","effects"}


def verify_owner(registry,candidate):
    need(validate(registry).get(ID)==KEY and registry["maps"][KEY]["state"]=="reserved",
         "central AD02_AREAS reference ownership differs; do not allocate")
    found=[row for row in candidate["maps"] if row["id"]==ID or row["key"]==KEY]
    expected={"key":KEY,"name":"Kala'e Bay","area":"melemele","source_code":"AD02_AREAS",
              "id":ID,"state":"reference_only"}
    need(found==[expected],"regional AD02_AREAS reference differs; do not allocate")


def load_plan():
    verify_owner(parse((HERE/"extended_registry.json").read_bytes()),
                 json.loads((HERE/"alola_lab_candidate.json").read_text(encoding="utf-8")))
    _,role=plans()
    need(role==276,"Kanto role remap drift")
    return json.loads((HERE/"alola_kalae_bay_layout.json").read_text(encoding="utf-8"))


WATER=(1,21,32,25)
CAVE=(12,2,16,3)
ROCKS=((1,1,7,7),(19,1,32,5),(1,10,6,14),(28,6,32,12),(1,17,5,19),(29,17,32,19))
ROAD_BANDS=((13,4,15,8),(14,8,19,10),(17,10,19,13),(18,12,24,15))


def shapes():
    road=set().union(*(rectangle(band) for band in ROAD_BANDS))
    rocks=set().union(*(rectangle(box) for box in ROCKS))
    return road,rocks,rectangle(WATER),rectangle(CAVE)


def geometry(p):
    need(type(p) is dict and set(p)==FIELDS and
         (p["schema"],p["scope"],p["key"],p["reference_id"],p["size"]) ==
         (1,"sealed_kalae_arrival_shore",KEY,ID,DIMS),"wrong scope, shape or identity")
    need(p["ports"]==CAPS and all(v is False for v in p["ports"].values()) and
         p["anchors"]==ANCHORS and type(p["effects"]) is int and p["effects"]==0,
         "cave, water and services must stay inactive")
    w,h=p["size"]
    ground,decoration,high=([GRASS]*(w*h),[0]*(w*h),[0]*(w*h))
    road,rocks,water,cave=shapes()
    full=rectangle((0,0,w-1,h-1))
    rim=full-rectangle((1,1,w-2,h-2))
    sand=rectangle((1,14,32,19))
    seawall=rectangle((1,20,32,20))
    need(not (road&(cave|rocks|seawall|water|rim)),"landmark overlaps approach")
    for x,y in sand|road:
        colors=ROAD if (x,y) in road else SAND
        ground[x+y*w]=colors[(x+2*y)%4]
    for x,y in water:
        ground[x+y*w]=SEA
    for x,y in rim:
        decoration[x+y*w]=TREE
    for x,y in rocks|cave|seawall:
        decoration[x+y*w]=CLIFF_CAP if (x,y) in cave else CLIFF_FACE
    layers=(ground,decoration,high)
    walls=rim|rocks|cave|seawall|water
    return layers,walls,check(p,layers,walls)


def check(p,layers,walls):
    w,h=p["size"]
    full=rectangle((0,0,w-1,h-1))
    rim=full-rectangle((1,1,w-2,h-2))
    road,rocks,water,cave=shapes()
    seawall=rectangle((1,20,32,20))
    ground,_,high=layers
    floor=full-walls
    anchors={k:tuple(v) for k,v in p["anchors"].items()}
    need(rim<=walls and not any(high),"exterior boundary opened")
    need(cave<=walls,"cave mouth opened")
    need(seawall|water<=walls and all(ground[x+y*w]==SEA for x,y in water),
         "sea or coast opened")
    need(all((x+dx,y+dy) not in water for x,y in floor for dx,dy in ((0,1),(0,-1),(-1,0),(1,0))),
         "unauthenticated contact with water")
    need(set(anchors.values())<=floor and reach(anchors["cave_forecourt"],floor)==floor,
         "dry arrival to shore is disconnected")
    need({anchors["cave_forecourt"],anchors["rocky_bend"]}<=road<=floor and
         reach(anchors["cave_forecourt"],road)==road,"cave approach path broken")
    x,y=anchors["water_view"]
    need(ground[x+y*w] in SAND,"shore viewpoint is not on sand")
    return {"ref_id":ID,"dry_cells":len(floor),"road_cells":len(road),"marine_cells":len(water),
            "sealed_fronts":len(CAPS),"opened_ports":0,"events":0,
            "native":False,"mounted":False,"installed":False}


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
        marker="MAPID_ALOLA_AL01W_KALAE_BAY_STATIC_OK"
    else:
        report.update(source_proof(args.frlg.resolve(strict=True),p,layers,blocked))
        marker="MAPID_ALOLA_AL01W_KALAE_BAY_EXACT_PALETTE_OK"
    print(marker,json.dumps(report,sort_keys=True))


if __name__=="__main__":
    main()
