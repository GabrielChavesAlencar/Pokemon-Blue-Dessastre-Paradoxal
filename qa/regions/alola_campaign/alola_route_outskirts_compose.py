"""Compose the two authored Route 1 drafts into one sealed Map6010 candidate."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

# Both imported drafts come from the pinned AL01aa source checkout, not from a
# game directory. The output is serialized in memory only.
import alola_route01_stage as main_route
import alola_outskirts_school_approach as outskirts
import alola_trainers_school as school
from registry import parse, validate
from server.ruby_marshal import loads

WIDTH, HEIGHT = 38, 59
OFFSET = (0, 33)
ROAD = ([(32,y) for y in range(24,31)] +
        [(x,30) for x in range(31,28,-1)] +
        [(29,y) for y in range(31,50)] + [(28,49)])
OPENED_INTERNAL = {(32,28),(29,33)}
KEY = "alola:usum:route_01"
SCHOOL = "alola:usum:trainers_school"


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def translate(pos):
    return pos[0]+OFFSET[0],pos[1]+OFFSET[1]


def compose(route_doc, outside_doc, school_doc):
    route, r_walls, tread = main_route.terrain(route_doc)
    main_route.verify(route_doc,route,r_walls,tread)
    outside, o_walls, _ = outskirts.geometry(outside_doc)
    school_layers, school_walls, *_ = school.geometry(school_doc)
    need(school_layers and (17,28) in school_walls,"school entrance must remain sealed")
    need(route_doc["id"]==outside_doc["reference_id"]==6010 and
         route_doc["key"]==outside_doc["key"]==KEY and
         school_doc["reference_id"]==6030 and school_doc["key"]==SCHOOL,
         "not the same existing Rota 1 owner or the reserved school exterior")
    w1,h1=route_doc["size"]
    w2,h2=outside_doc["size"]
    need((w1,h1,w2,h2)==(34,29,38,26),"pinned draft size changed")
    walls={(x,y) for x in range(WIDTH) for y in range(HEIGHT)}
    base=[[outskirts.GRASS]*(WIDTH*HEIGHT),
          [outskirts.TREE]*(WIDTH*HEIGHT),[0]*(WIDTH*HEIGHT)]
    used=set()
    for layers,borders,w,h,offset in ((route,r_walls,w1,h1,(0,0)),(outside,o_walls,w2,h2,OFFSET)):
        for y in range(h):
            for x in range(w):
                gx,gy=x+offset[0],y+offset[1]
                need(0<=gx<WIDTH and 0<=gy<HEIGHT and (gx,gy) not in used,"overlapping drafts")
                used.add((gx,gy))
                for i,layer in enumerate(layers):
                    base[i][gy*WIDTH+gx]=layer[y*w+x]
                if (x,y) not in borders:
                    walls.remove((gx,gy))
    sealed={
        (7,0):"Iki", (33,24):"old East rim",
        (26,44):"Pokémon Center", (0,48):"School west exit"
    }
    need(all(pos in walls for pos in sealed),"draft portal already open")
    need({p for p in ROAD if p in used and p in walls}==OPENED_INTERNAL,
         "internal footpath would cross an existing obstacle or an unexpected rim")
    need(all(abs(ax-bx)+abs(ay-by)==1 for (ax,ay),(bx,by) in zip(ROAD,ROAD[1:])),
         "internal footpath is not cardinal and continuous")
    for x,y in ROAD:
        n=y*WIDTH+x
        need(base[0][n] in {outskirts.GRASS, main_route.D, *outskirts.ROAD} and
             base[1][n] in {0,outskirts.TREE} and base[2][n]==0,
             "corridor would overwrite a special tile")
        base[0][n],base[1][n]=main_route.D,0
        walls.discard((x,y))
    floor={(x,y) for x in range(WIDTH) for y in range(HEIGHT)}-walls
    rim={(x,y) for x in range(WIDTH) for y in range(HEIGHT)
         if x in (0,WIDTH-1) or y in (0,HEIGHT-1)}
    landmarks=[tuple(p) for p in route_doc["anchors"].values()]
    landmarks+=list(map(translate,outside_doc["anchors"].values()))
    need(set(landmarks)<=school.reach((32,24),floor) and rim<=walls and
         all(pos in walls for pos in sealed),"landmark disconnected or exterior cap opened")
    return tuple(base), walls, sealed


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--reference",type=Path,required=True)
    p.add_argument("--registry",type=Path,required=True)
    args=p.parse_args()
    owners=validate(parse(args.registry.read_bytes()))
    need(owners.get(6010)==KEY and owners.get(6030)==SCHOOL,
         "central owner changed; never allocate an ID")
    def doc(name):
        return json.loads((args.reference/name).read_text(encoding="utf8"))
    route=doc("alola_route01_layout.json")
    outside=doc("alola_outskirts_school_approach_layout.json")
    yard=doc("alola_trainers_school_layout.json")
    layers,walls,seals=compose(route,outside,yard)
    payload=school.map_bytes({"size":[WIDTH,HEIGHT]},layers,1)
    parsed=loads(payload).attrs
    need(parsed["@width"]==WIDTH and parsed["@height"]==HEIGHT and parsed["@events"]=={},
         "serialized candidate must be sealed without events")
    print("ALOLA_AL01Q_ROUTE_OUTSKIRTS_SINGLE_OWNER_OK",json.dumps({
        "map_id":6010,"yard_id":6030,"size":[WIDTH,HEIGHT],"internal_tiles":len(ROAD),
        "physical_seam":False,"new_map_ids":0,"removed_internal_rim_cells":len(OPENED_INTERNAL),
        "wall_cells":len(walls),"closed_caps":list(seals.values()),"events":0,
        "palette_audited":False,"gba_art_copied":False,"installed":False,
        "candidate_sha256":sha256(payload).hexdigest()},sort_keys=True))


if __name__=="__main__":
    main()
