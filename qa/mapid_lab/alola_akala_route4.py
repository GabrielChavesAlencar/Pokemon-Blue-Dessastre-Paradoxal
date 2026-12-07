"""Author the low-cliff Akala Route 4 ascent without mounting or opening any neighbor."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import unittest

from alola_iki_stage import GRASS, TREE, CLIFF_CAP, CLIFF_FACE, STAIRS, HERE, need, read
from alola_route02 import EARTH
from alola_trainers_school import audit_palette, map_bytes, rectangle
from alola_verdant_trial_gallery import distances
from alola_pikachu_valley import receipt as valley_receipt
from registry import parse, validate
from server.ruby_marshal import loads

ID = 6013
SIZE = (48,41)
ROLES={
    "route_04":ID, "heahea_city":6002, "paniola_town":6003, "pikachu_valley":6042,
}
PORTS={"heahea_city":((6,40),(6,39)),"paniola_town":((36,0),(36,1)),
       "pikachu_valley":((0,13),(1,13))}
ROWS=((17,31),(25,20))
ROAD=((5,35,7,39),(5,34,18,36),(16,27,18,34),(17,26,26,28),
      (24,17,26,27),(25,16,37,18),(35,1,37,17),
      (12,15,25,17),(11,12,13,16),(1,12,12,14),(3,9,5,12))
MEADOWS={"low_grass":(24,34,34,37),"middle_grass":(33,24,43,27),
         "upper_grass":(19,5,30,10)}
GROVES=((1,24,7,30),(2,1,10,6),(12,2,16,8),(40,2,46,8),(40,11,46,14),(40,34,46,37),(6,16,10,18),
        (4,27,5,29),(38,29,45,29))
VALLEY_HASH="6314e44f7636d50ecec83ebc494de071d6779030a638dce6add9823668f5d300"


def verify_owners():
    document=parse((HERE/"extended_registry.json").read_bytes())
    lookup=validate(document)
    catalog=json.loads((HERE/"alola_lab_candidate.json").read_text(encoding="utf-8"))["maps"]
    for name,id_ in ROLES.items():
        key="alola:usum:"+name
        entries=[r for r in catalog if r["key"]==key or r["id"]==id_]
        need(lookup.get(id_)==key and document["maps"][key]["state"]=="reserved" and len(entries)==1 and
             (entries[0]["id"],entries[0]["key"],entries[0]["state"])==(id_,key,"reference_only"),
             "Akala identities are not separate reserved inactive references")


def features():
    w,h=SIZE
    full=rectangle((0,0,w-1,h-1))
    rim=full-rectangle((1,1,w-2,h-2))
    road=set().union(*(rectangle(b) for b in ROAD))
    trees=rim|set().union(*(rectangle(b) for b in GROVES))
    cliff={}; stair={}
    for sx,y0 in ROWS:
        for dy,row in enumerate(STAIRS):
            y=y0+dy
            for x in range(1,w-1):
                if abs(sx-x)<=1:
                    stair[x,y]=row[x-sx+1]
                else:
                    cliff[x,y]=CLIFF_CAP if dy==0 else CLIFF_FACE
    need(set(stair)<=road and not ((trees|set(cliff))&road) and not (trees&cliff.keys()),
         "tree or terrace overlaps the authored path")
    return full, rim, road, trees, cliff, stair


def build():
    w,h=SIZE
    g,o,u=[GRASS]*(w*h),[0]*(w*h),[0]*(w*h)
    _,_,road,trees,cliff,stair=features()
    for x,y in road:
        g[x+y*w]=stair.get((x,y),EARTH[(x+2*y)%4])
    for (x,y),t in cliff.items():
        o[x+y*w]=t
    for x,y in trees:
        o[x+y*w]=TREE
    return [g,o,u]


def analyze(layers):
    w,h=SIZE
    full,rim,road,trees,cliff,stair=features()
    g,obs,top=layers
    tile=lambda layer,p: layers[layer][p[0]+p[1]*w]
    need(len(g)==len(obs)==len(top)==w*h and not any(top),"unsupported extra layer")
    need(all(tile(1,c)==TREE for c in rim) and
         all(cap in rim and stand in road for cap,stand in PORTS.values()),"an authored port opened")
    need({(p,tile(1,p)) for p in full if tile(1,p)}==set(cliff.items())|{(p,TREE) for p in trees},
         "terrace or grove topology differs")
    need({p for p in full if tile(0,p)!=GRASS}==road and
         all(tile(0,p)==t for p,t in stair.items()) and
         all(tile(0,p) in EARTH for p in road-stair.keys()),"snaking path or stair artwork differs")
    blocked=trees|cliff.keys()
    floor=full-blocked
    south,north,west=(PORTS[k][1] for k in ("heahea_city","paniola_town","pikachu_valley"))
    seen=distances(south,floor)
    trail=distances(south,road)
    need(set(seen)==floor and set(trail)==road,"dry route has a disconnected pocket")
    need(trail[north]==distances(north,road)[south] and trail[west]==distances(west,road)[south],
         "the junction does not allow a dry return")
    for x0,y in ROWS:
        stop=rectangle((x0-1,y,x0+1,y+1))
        need(north not in distances(south,floor-stop), "cliff bypass avoids a low ascent")
    for box in MEADOWS.values():
        grass=rectangle(box)
        need(grass<=floor and all(tile(0,p)==GRASS for p in grass),"a grass sweep is not safely walkable")
    # Keep an optional western spur: reaching Paniola does not require the Valley threshold.
    need(north in distances(south,road-{west}) and west[1]>north[1] and west[0]<south[0]<north[0],
         "Paniola must not depend on the optional northwest spur")
    return blocked,len(floor),len(road),trail[north],trail[west]


def receipt(source=None,layers=None):
    verify_owners()
    layers=build() if layers is None else layers
    walls,dry,path,north,west=analyze(layers)
    d={"size":SIZE}
    slot=1
    if source is not None:
        source=source.resolve(strict=True)
        index=loads(read(source,"Data/MapInfos.rxdata"))
        need(5 in index and set(ROLES.values()).isdisjoint(index),"unexpected native ID ownership")
        slot=loads(read(source,"Data/Map005.rxdata")).attrs["@tileset_id"]
        audit_palette(source,loads(read(source,"Data/Tilesets.rxdata")),slot,d,layers,walls)
    raw=map_bytes(d,layers,slot)
    a=loads(raw).attrs
    need(a["@events"]=={} and not a["@encounter_list"] and not a["@autoplay_bgm"] and not a["@autoplay_bgs"],
         "unmounted route may not enable gameplay")
    prior=valley_receipt(source)
    need(prior["sha256"]==VALLEY_HASH and prior["transfers"]==0,"original Pikachu Valley preview changed")
    return {"reference_id":ID,"size":SIZE,"connected_dry":dry,"trail_cells":path,
            "heahea_to_paniola_roundtrip":[north,north],"heahea_to_valley_spur_roundtrip":[west,west],
            "two_low_ascents":len(ROWS),"grass_blocks":len(MEADOWS),"closed_adjacent_references":
            {k:ROLES[k] for k in PORTS},"palette_cells_audited": SIZE[0]*SIZE[1] if source else 0,
            "valley_preserved":True,"events":0,"transfers":0,"encounters":0,"new_ids":0,
            "ride_changed":False,"installed":False,"native":False,"sha256":sha256(raw).hexdigest()}


class Route4Tests(unittest.TestCase):
    def setUp(self):
        self.layers=build()

    def place(self,z,p,tile):
        self.layers[z][p[0]+p[1]*SIZE[0]]=tile

    def test_route_preflight(self):
        r=receipt(layers=self.layers)
        self.assertEqual(r["heahea_to_paniola_roundtrip"],[68,68])
        self.assertEqual(r["heahea_to_valley_spur_roundtrip"],[67,67])
        self.assertEqual(r["two_low_ascents"],2)
        self.assertTrue(r["valley_preserved"])
        self.assertFalse(r["transfers"] or r["ride_changed"] or r["installed"])

    def test_do_not_open_neighbor(self):
        self.place(1,PORTS["paniola_town"][0],0)
        with self.assertRaisesRegex(ValueError,"port"):
            analyze(self.layers)

    def test_reject_cliff_bypass(self):
        self.place(1,(2,20),0)
        with self.assertRaisesRegex(ValueError,"topology"):
            analyze(self.layers)

    def test_reject_cosmetic_substitution_in_stairs(self):
        self.place(0,(25,20),EARTH[0])
        with self.assertRaisesRegex(ValueError,"artwork"):
            analyze(self.layers)

    def test_reject_blocked_grass_pocket(self):
        self.place(1,(26,35),TREE)
        with self.assertRaisesRegex(ValueError,"topology"):
            analyze(self.layers)


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--frlg",type=Path)
    parser.add_argument("--self-test",action="store_true")
    args=parser.parse_args()
    if args.self_test and not unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(Route4Tests)).wasSuccessful():
        raise SystemExit(1)
    print("MAPID_ALOLA_AKALA_ROUTE4_SOURCE_OK "+json.dumps(receipt(args.frlg),sort_keys=True))
