"""AL01aa: closed school access along Route 1 Outskirts, no second map index."""
import argparse
from hashlib import sha1, sha256
import json
from pathlib import Path

from alola_iki_stage import GRASS, HERE, HOUSE, TREE, need, plans, read
from alola_trainers_school import audit_palette, map_bytes, reach, rectangle
from registry import parse, validate
from server.ruby_marshal import loads

ID=6010
KEY="alola:usum:route_01"
FIELDS={"schema","scope","reference_id","key","size","ports","anchors","center_facade","effects"}
CAPS={"school_courtyard":False,"center_door":False}
ANCHORS={"school_gate_approach":[1,15],"center_step":[26,12],"road_between":[14,16]}
ROAD=(484,485,486,487)
BANDS=((1,14,10,16),(8,14,28,17),(25,12,27,16))
GROVES=((2,1,7,5),(12,1,18,5),(33,2,36,7),(1,20,5,24),(28,20,36,24),(31,10,36,12))
LOCKED_LAYOUTS={
    "alola_route01_layout.json":"2e739f09fc1c3eb2d53e420f69722fa7c713c37e",
    "alola_trainers_school_layout.json":"af27f32a352a97275087df691a9cae66df3025bf",
}


def load_plan():
    reg=parse((HERE/"extended_registry.json").read_bytes())
    active=validate(reg)
    cat=json.loads((HERE/"alola_lab_candidate.json").read_text(encoding="utf8"))["maps"]
    for n,key in ((ID,KEY),(6030,"alola:usum:trainers_school")):
        row,=(r for r in cat if r["id"]==n or r["key"]==key)
        need(active.get(n)==key and reg["maps"][key]["state"]=="reserved" and
             (row["id"],row["key"],row["state"])==(n,key,"reference_only"),"existing Alola owner changed")
    for filename,expected in LOCKED_LAYOUTS.items():
        data=(HERE/filename).read_bytes()
        need(sha1(f"blob {len(data)}\0".encode()+data).hexdigest()==expected,
             "original Route 1 or School exterior layout was edited")
    _,role=plans()
    need(role==276,"existing Kanto palette role changed")
    return json.loads((HERE/"alola_outskirts_school_approach_layout.json").read_text(encoding="utf8"))


def geometry(p):
    need(type(p) is dict and set(p)==FIELDS and
         (p["schema"],p["scope"],p["key"],p["reference_id"],p["size"]) ==
         (1,"sealed_route01_outskirts_school_approach",KEY,ID,[38,26]),"wrong role, scope or grid")
    need(p["ports"]==CAPS and all(v is False for v in p["ports"].values()) and
         type(p["effects"]) is int and p["effects"]==0,"center and courtyard remain sealed")
    need(p["anchors"]==ANCHORS and p["center_facade"]==[24,8],"unreviewed school approach")
    w,h=p["size"]
    ground,decor,high=([GRASS]*(w*h),[0]*(w*h),[0]*(w*h))
    road=set().union(*(rectangle(r) for r in BANDS))
    rim=rectangle((0,0,w-1,h-1))-rectangle((1,1,w-2,h-2))
    vegetation=set().union(*(rectangle(r) for r in GROVES))
    walls=rim|vegetation
    need(not walls&road,"road blocked by greenery")
    for x,y in road:
        ground[x+y*w]=ROAD[(x+2*y)%4]
    for x,y in walls:
        decor[x+y*w]=TREE
    fx,fy=p["center_facade"]
    for dy,row in enumerate(HOUSE):
        for dx,tile in enumerate(row):
            x,y=fx+dx,fy+dy
            need((x,y) not in road|walls and not decor[x+y*w],"overlapping closed frontage")
            decor[x+y*w]=tile
            if dy:
                walls.add((x,y))
    layers=ground,decor,high
    return layers,walls,check(p,layers,walls)


def check(p,layers,walls):
    w,h=p["size"]
    full=rectangle((0,0,w-1,h-1))
    rim=full-rectangle((1,1,w-2,h-2))
    road=set().union(*(rectangle(r) for r in BANDS))
    floor=full-walls
    a={k:tuple(v) for k,v in p["anchors"].items()}
    ground,decor,high=layers
    need(rim<=walls and not any(high),"campus or exterior border opened")
    x,y=p["center_facade"]
    need(rectangle((x,y+1,x+4,y+3))<=walls and (a["center_step"][0],a["center_step"][1]-1) in walls,
         "closed Center doorway opened")
    start=a["center_step"]
    need(a["school_gate_approach"][0] < a["road_between"][0] < start[0] and
         set(a.values())<=road<=floor and reach(start,road)==road and reach(start,floor)==floor,
         "confirmed westward path to the school ground is disconnected")
    need(set(ground)<={GRASS}|set(ROAD),"unknown ground or unsanctioned encounter terrain")
    return {"ref_id":ID,"school_peer_id":6030,"new_numeric_ids":0,"authored_footpath":len(road),
            "dry_cells":len(floor),"caps_kept_closed":len(CAPS),"opened_ports":0,
            "event_count":0,"mounted":False,"native":False,"installed":False}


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
        marker="MAPID_ALOLA_AL01AA_OUTSKIRTS_SCHOOL_STATIC_OK"
    else:
        report.update(exact(args.frlg.resolve(strict=True),p,layers,walls))
        marker="MAPID_ALOLA_AL01AA_OUTSKIRTS_SCHOOL_EXACT_PALETTE_OK"
    print(marker,json.dumps(report,sort_keys=True))


if __name__=="__main__":
    main()
