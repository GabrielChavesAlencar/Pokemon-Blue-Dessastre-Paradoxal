"""AL01o: sealed authorial civic-street schematic, not canonical cardinal geometry."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from alola_hauoli_beachfront import ID, KEY, ROAD, source_proof, verify_owner
from alola_iki_stage import GRASS, HERE, HOUSE, TREE, need
from alola_trainers_school import map_bytes, reach, rectangle
from registry import parse

DIMS=[46,30]
ANCHORS={"commercial_stand":[44,7],"civic_turn":[25,7],"city_hall":[34,14],
         "malasada":[40,14],"police":[10,19],"marina_stand":[1,21]}
FACADES={"city_hall":[32,10],"malasada":[38,10],"police":[8,15]}
ROAD_BANDS=((24,6,44,8),(24,7,26,22),(25,14,42,15),(1,20,25,22),(9,19,11,20))
FIELDS={"schema","scope","key","reference_id","size","ports","anchors","facades","plants","event_count","source_orientation"}
PORTS=dict.fromkeys(("commercial_contact","marina_contact","all_buildings"),False)


def load_plan():
    verify_owner(parse((HERE/"extended_registry.json").read_bytes()),
                 json.loads((HERE/"alola_lab_candidate.json").read_text(encoding="utf-8")))
    return json.loads((HERE/"alola_hauoli_civic_layout.json").read_text(encoding="utf-8"))


def geometry(p):
    need(type(p) is dict and set(p)==FIELDS and
         (p["schema"],p["scope"],p["key"],p["reference_id"],p["size"]) ==
         (1,"detached_civic_cct",KEY,ID,DIMS),"unexpected civic identity or size")
    need(p["source_orientation"]=="camera_relative_unresolved" and p["anchors"]==ANCHORS and
         p["facades"]==FACADES,"unverified orientation or displaced civic markers")
    need(p["ports"]==PORTS and all(v is False for v in p["ports"].values()) and
         type(p["event_count"]) is int and p["event_count"]==0,"services/contacts must stay closed")
    w,h=p["size"]
    floor,objects,top=([GRASS]*(w*h),[0]*(w*h),[0]*(w*h))
    road=set().union(*(rectangle(r) for r in ROAD_BANDS))
    rim=rectangle((0,0,w-1,h-1))-rectangle((1,1,w-2,h-2))
    sealed=set()

    def place(pt,tile,solid=True):
        x,y=pt
        need(0<=x<w and 0<=y<h and pt not in road and not objects[x+y*w],
             "sealed object overlaps the civic road")
        objects[x+y*w]=tile
        if solid:
            sealed.add(pt)

    for x,y in road:
        floor[x+w*y]=ROAD[(x+y)%len(ROAD)]
    for pt in rim:
        place(pt,TREE)
    for xy in p["plants"]:
        place(tuple(xy),TREE)
    for x,y in p["facades"].values():
        for dy,row in enumerate(HOUSE):
            for dx,tile in enumerate(row):
                place((x+dx,y+dy),tile,dy!=0)
    layers=(floor,objects,top)
    return layers,sealed,check(p,layers,sealed)


def check(p,layers,sealed):
    w,h=p["size"]
    full=rectangle((0,0,w-1,h-1))
    rim=full-rectangle((1,1,w-2,h-2))
    floor=full-sealed
    a={k:tuple(v) for k,v in p["anchors"].items()}
    road=set().union(*(rectangle(r) for r in ROAD_BANDS))
    need(rim<=sealed and not any(layers[2]),"outer contact opened")
    need(set(a.values())<=road<=floor and reach(a["commercial_stand"],road)==road and
         reach(a["commercial_stand"],floor)==floor,"civic approach or the road is disconnected")
    need(a["city_hall"][1]==a["malasada"][1]<a["police"][1]<a["marina_stand"][1] and
         a["city_hall"][0]<a["malasada"][0],"documented landmark relationship changed")
    for name,(x,y) in p["facades"].items():
        dx,dy=a[name]
        need(x<=dx<=x+4 and dy==y+4 and all((i,j) in sealed for i in range(x,x+5)
             for j in range(y+1,y+4)),"civic facility has an open or misplaced exterior door")
    return {"reflection_of_grid_not_confirmed":True,"reference_id":ID,"dry_cells":len(floor),
            "street_cells":len(road),"facades":len(p["facades"]),"opened_ports":0,
            "events":0,"mounted":False,"native":False,"installed":False}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--frlg",type=Path,help="Previously verified FRLG read-only source")
    args=ap.parse_args()
    doc=load_plan()
    grids,walls,report=geometry(doc)
    if args.frlg is None:
        report["map_bytes_sha256"]=sha256(map_bytes(doc,grids,1)).hexdigest()
        marker="MAPID_ALOLA_HAUOLI_CIVIC_STATIC_OK"
    else:
        report.update(source_proof(args.frlg.resolve(strict=True),doc,grids,walls))
        marker="MAPID_ALOLA_HAUOLI_CIVIC_EXACT_PALETTE_OK"
    print(marker,json.dumps(report,sort_keys=True))


if __name__=="__main__":
    main()
