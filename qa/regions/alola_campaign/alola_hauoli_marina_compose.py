"""AL01ad: compose the city and marina exteriors inside a single sealed Map6001."""
import argparse
import json
from pathlib import Path

import alola_hauoli_beachfront as beach
import alola_hauoli_marina as marina
import alola_hauoli_shopping as shopping
from alola_hauoli_civic_compose import (
    BASE_OFFSET as COMMERCIAL_OFFSET, CIVIC_OFFSET, HEIGHT as CIVIC_H, WIDTH as CIVIC_W,
    ROOT, combine, shift,
)
from alola_iki_stage import GRASS,TREE,need
from alola_trainers_school import reach,rectangle
from registry import parse

WIDTH,HEIGHT=178,58
CITY_OFFSET=(42,0)
MARINA_OFFSET=(0,26)
CITY_CAP=(42,25)
MARINA_CAP=(34,26)
CONNECTION=tuple((x,25) for x in range(34,43))+(MARINA_CAP,)
CITY_SHA="9c8f5de03340717991a2039a6ed8e50371f28ae40128875c2e62ac7e470f351d"
MARKER="ALOLA_AL01AD_HAUOLI_MARINA_COMPOSE_OK"


def add_marina(coast_doc,shopping_doc,civic_doc,marina_doc,frlg):
    city,city_walls,_=combine(coast_doc,shopping_doc,civic_doc,frlg)
    proof=beach.source_proof(frlg,{"size":[CIVIC_W,CIVIC_H]},city,city_walls)
    need(proof["authored_map_sha256"]==CITY_SHA,"city component differs from audited and walked geometry")
    wharf,wharf_walls,_=marina.geometry(marina_doc)
    full=rectangle((0,0,WIDTH-1,HEIGHT-1))
    layers=([GRASS]*len(full),[TREE]*len(full),[0]*len(full))
    walls=set(full)
    stamped=set()

    def stamp(section,section_walls,dims,offset):
        w,h=dims
        for y in range(h):
            for x in range(w):
                pt=shift((x,y),offset)
                need(pt in full and pt not in stamped,"city and apron have overlapping footprints")
                stamped.add(pt)
                i=pt[0]+pt[1]*WIDTH
                for source,out in zip(section,layers,strict=True):
                    out[i]=source[x+y*w]
                if (x,y) not in section_walls:
                    walls.remove(pt)

    stamp(city,city_walls,(CIVIC_W,CIVIC_H),CITY_OFFSET)
    stamp(wharf,wharf_walls,marina_doc["size"],MARINA_OFFSET)
    need(set(CONNECTION)&stamped=={CITY_CAP,MARINA_CAP},"approach consumes a reviewed tile inside a sector")
    for x,y in CONNECTION:
        i=x+y*WIDTH
        need((x,y) in walls and [layer[i] for layer in layers]==[GRASS,TREE,0],
             "approach may open only an inert tree cap, not pavement, sea or a facade")
        layers[0][i]=beach.ROAD[(x+2*y)%len(beach.ROAD)]
        layers[1][i]=0
        walls.remove((x,y))

    aisle=shift(shift(civic_doc["anchors"]["marina_stand"],CIVIC_OFFSET),CITY_OFFSET)
    apron={k:shift(v,MARINA_OFFSET) for k,v in marina_doc["anchors"].items()}
    floor=full-walls
    found=reach(aisle,floor)
    yard=set().union(*(shopping.enclosed(lawn["box"])[0] for lawn in shopping_doc["lawns"]))
    need(aisle==(43,25) and apron["city_road_stand"]==(34,27)
         and set(apron.values())<=found and floor-found=={shift(shift(pt,COMMERCIAL_OFFSET),CITY_OFFSET) for pt in yard},
         "marina did not join the city cleanly or a fenced area was opened")
    for cell in CONNECTION:
        need(apron["city_road_stand"] not in reach(aisle,floor-{cell}),"unreviewed alternate marina approach")
    ox,oy=marina_doc["facade"]
    terminal={shift((x,y),MARINA_OFFSET) for x in range(ox,ox+9) for y in range(oy+1,oy+4)}
    guard={shift((x,marina_doc["shore_guard_y"]),MARINA_OFFSET) for x in range(marina_doc["size"][0])}
    wet={shift(pt,MARINA_OFFSET) for pt in rectangle(marina_doc["water"])}
    boundary=full-rectangle((1,1,WIDTH-2,HEIGHT-2))
    need(terminal|guard|wet|boundary<=walls and all(layers[0][x+y*WIDTH]==beach.SEA for x,y in wet),
         "terminal, sea, or perimeter is no longer sealed")
    rx,ry=marina_doc["ramp"]
    ramp={shift(pt,MARINA_OFFSET) for pt in rectangle((rx-1,ry,rx+1,ry+1))}
    need(ramp<=floor and apron["quay_stop"] not in reach(aisle,floor-ramp),
         "quay can be reached without its original ramp")
    return layers,walls,{"id":beach.ID,"size":[WIDTH,HEIGHT],"vertices_reached":len(found),
        "connector_cells":len(CONNECTION),"sector_caps_opened":2,"water_cells_sealed":len(wet),
        "ramp_cells":len(ramp),"events":0,"vessels":0,"new_ids":0,"native":False,"installed":False}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for field in ("beach","shopping","civic","marina","frlg"):
        ap.add_argument("--"+field,type=Path,required=True)
    opt=ap.parse_args()
    load=lambda file:json.loads(file.read_text(encoding="utf8"))
    registry=ROOT/"qa/mapid_lab"
    beach.verify_owner(parse((registry/"extended_registry.json").read_bytes()),
                       load(registry/"alola_lab_candidate.json"))
    frlg=opt.frlg.resolve(strict=True)
    layers,walls,report=add_marina(load(opt.beach),load(opt.shopping),load(opt.civic),load(opt.marina),frlg)
    report.update(beach.source_proof(frlg,{"size":[WIDTH,HEIGHT]},layers,walls))
    print(MARKER,json.dumps(report,sort_keys=True))


if __name__=="__main__":
    main()
