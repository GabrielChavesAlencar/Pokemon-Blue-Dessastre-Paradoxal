"""Heahea Beach's original Ultra dry sand, promenade and separate city approaches."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import unittest

from alola_iki_stage import CLIFF_CAP, CLIFF_FACE, DIRT, GRASS, PLANK, STAIRS, TREE, HERE, need, read
from alola_heahea_dry_city import receipt as city_receipt
from alola_heahea_dimensional_lab_vestibule import receipt as lab_receipt
from alola_trainers_school import audit_palette, map_bytes, rectangle
from alola_verdant_trial_gallery import distances
from registry import parse, validate
from server.ruby_marshal import loads

SIZE=(52,35)
RES={"heahea_beach":6041,"heahea_city":6002}
ARRIVAL=(8,17)
LOW,LOW_CAP=(34,33),(34,34)
HIGH,HIGH_CAP=(50,14),(51,14)
ESPLANADE=(30,20,32,28)
SAND=(540,541,542,543)
PALM_BANKS=((1,1,9,4),(12,1,18,5),(23,1,30,7),(1,26,7,33),(16,29,23,33),
            (48,26,50,33),(37,5,41,8),(45,1,50,5))
SHORE=((1,6,3,25),(4,7,5,11),(7,7,13,9),(19,8,28,9))
LONG_SAND=((6,12,19,21),(8,20,29,27),(18,17,28,23),(6,15,12,19),(12,11,16,14))
ROAD=((25,22,34,24),ESPLANADE,(30,27,35,29),(33,29,35,33),(32,22,45,24),
      (43,15,45,22),(43,13,50,15))
STAIRS_HEADS=((44,19),(44,20))
DRY_VIEWS=((7,14),(12,24),(22,18))
CITY_SHA="e4bad67b80680fc924d99adb42861bee65fe0f7f279ddba5637ed19e9f541d2e"
LAB_SYNTHETIC_SHA="4916d9d0d9f3c34218f93ab29864677086d382998c809874282463064293f881"
LAB_EXACT_SHA="a789d5a804b6951125f88ebf7544a3fdafef22f4b6ada75b5d64cbf722905481"


def owners():
    reg=parse((HERE/"extended_registry.json").read_bytes())
    lookup=validate(reg)
    cat=json.loads((HERE/"alola_lab_candidate.json").read_text(encoding="utf-8"))["maps"]
    for name,n in RES.items():
        key="alola:usum:"+name
        rows=[r for r in cat if r["key"]==key or r["id"]==n]
        need(lookup.get(n)==key and reg["maps"][key]["state"]=="reserved" and len(rows)==1 and
             (rows[0]["id"],rows[0]["key"],rows[0]["state"])==(n,key,"reference_only"),
             "beach is a separate inactive Ultra reference")


def geometry():
    w,h=SIZE
    whole=rectangle((0,0,w-1,h-1))
    rim=whole-rectangle((1,1,w-2,h-2))
    woods=rim|set().union(*(rectangle(b) for b in PALM_BANKS))
    road=set().union(*(rectangle(b) for b in ROAD))
    sand=set().union(*(rectangle(b) for b in LONG_SAND))-road
    rocks={p:CLIFF_FACE for p in set().union(*(rectangle(b) for b in SHORE))}
    upper_barrier=rectangle((36,1,36,20))|rectangle((37,19,50,20))
    stairs={(x0+i-1,y):t for (x0,y),row in zip(STAIRS_HEADS,STAIRS,strict=True) for i,t in enumerate(row)}
    for x,y in upper_barrier-stairs.keys():
        rocks[x,y]=CLIFF_CAP if y==19 else CLIFF_FACE
    planks={(x,y):PLANK[x-ESPLANADE[0]] for x,y in rectangle(ESPLANADE)}
    need(not ((road|sand)&(woods|rocks.keys()) or woods&rocks.keys() or stairs.keys()&planks.keys()) and
         stairs.keys()|planks.keys()<=road,"boardwalk, shoreline or stair overlaps another feature")
    return whole,rim,woods,road,sand,rocks,stairs,planks


def build():
    w,h=SIZE
    _,_,woods,road,sand,rocks,stairs,planks=geometry()
    g,o,u=[GRASS]*(w*h),[0]*(w*h),[0]*(w*h)
    for x,y in road:
        g[x+y*w]=stairs.get((x,y),planks.get((x,y),DIRT))
    for x,y in sand:
        g[x+y*w]=SAND[(x+y)%4]
    for (x,y),t in {**dict.fromkeys(woods,TREE),**rocks}.items():
        o[x+y*w]=t
    return [g,o,u]


def analyze(layers):
    w,h=SIZE
    full,rim,woods,road,sand,rocks,stairs,planks=geometry()
    g,o,u=layers
    at=lambda z,p:layers[z][p[0]+p[1]*w]
    need(len(g)==len(o)==len(u)==w*h and not any(u),"extra terrain or animation layer")
    need({LOW_CAP,HIGH_CAP}<=rim and all(at(1,p)==TREE for p in rim),"a city cap or shore boundary opened")
    walls={**dict.fromkeys(woods,TREE),**rocks}
    need({p:at(1,p) for p in full if at(1,p)}==walls,"rocky shore or terrace changed")
    need({p for p in full if at(0,p) in SAND}==sand and
         {p for p in full if at(0,p) not in SAND+(GRASS,)}==road and
         all(at(0,p)==v for p,v in {**planks,**stairs}.items()) and
         all(at(0,p)==DIRT for p in road-planks.keys()-stairs.keys()),"sand, promenade or stairs changed")
    floor=full-walls.keys()
    track=road|sand
    walking=distances(ARRIVAL,track)
    need(distances(ARRIVAL,floor).keys()==floor and walking.keys()==track and {LOW,HIGH,*DRY_VIEWS}<=walking.keys(),
         "dry beach has an unreachable viewpoint or cap")
    without_stairs=distances(ARRIVAL,floor-stairs.keys())
    need(HIGH not in without_stairs and LOW in without_stairs,"lower approach must not use the raised stairs or bypass them")
    need(all(walking[q]==distances(q,track)[ARRIVAL] for q in (LOW,HIGH)) and set(DRY_VIEWS)<=sand,
         "city approaches or sand viewpoints ceased to be separate dry routes")
    return set(walls),len(floor),len(sand),(walking[LOW],walking[HIGH]),tuple(walking[p] for p in DRY_VIEWS)


def receipt(source=None,layers=None):
    owners()
    layers=build() if layers is None else layers
    blocked,dry,sand,city,views=analyze(layers)
    d={"size":SIZE}
    slot=1
    if source is not None:
        source=source.resolve(strict=True)
        index=loads(read(source,"Data/MapInfos.rxdata"))
        need(5 in index and set(RES.values()).isdisjoint(index),"Kanto source or beach reservation was replaced")
        slot=loads(read(source,"Data/Map005.rxdata")).attrs["@tileset_id"]
        audit_palette(source,loads(read(source,"Data/Tilesets.rxdata")),slot,d,layers,blocked)
    raw=map_bytes(d,layers,slot)
    a=loads(raw).attrs
    need(a["@events"]=={} and a["@encounter_list"]==[] and not a["@autoplay_bgm"] and not a["@autoplay_bgs"],
         "dry coast may not introduce travel or services")
    prior,prior_lab=city_receipt(),lab_receipt(source)
    need(prior["sha256"]==CITY_SHA and not prior["transfers"] and prior_lab["sha256"]==(LAB_EXACT_SHA if source else LAB_SYNTHETIC_SHA) and
         prior_lab["interior_map_id"] is None,"city or separate closed Lab layout changed")
    return {"reference":6041,"size":SIZE,"dry_connected":dry,"sand_cells":sand,
            "city_lower_and_raised_steps_each_way":city,"sand_viewpoints_steps":views,
            "dry_boardwalk_cells":len(rectangle(ESPLANADE)),"stairs_cells":len(STAIRS_HEADS)*3,
            "city_preserved":True,"lab_geometry_preserved":True,
            "palette_cells_audited":SIZE[0]*SIZE[1] if source else 0,
            "water_cells":0,"surf":False,"boats":False,"scoreboards":False,"story":False,
            "events":0,"transfers":0,"new_ids":0,"installed":False,"native":False,
            "sha256":sha256(raw).hexdigest()}


class BeachChecks(unittest.TestCase):
    def setUp(self):
        self.layers=build()

    def put(self,z,p,t):
        self.layers[z][p[0]+SIZE[0]*p[1]]=t

    def test_two_inactive_city_approaches(self):
        r=receipt(layers=self.layers)
        self.assertEqual((r["dry_connected"],r["sand_cells"],r["dry_boardwalk_cells"],r["stairs_cells"]),(1200,309,27,6))
        self.assertEqual(r["city_lower_and_raised_steps_each_way"],(42,55))
        self.assertEqual(r["sand_viewpoints_steps"],(4,11,15))
        self.assertTrue(r["city_preserved"] and r["lab_geometry_preserved"])
        self.assertFalse(r["surf"] or r["boats"] or r["scoreboards"] or r["story"] or r["transfers"])

    def test_no_removing_boundary_caps(self):
        for p in (LOW_CAP,HIGH_CAP):
            self.layers=build()
            self.put(1,p,0)
            with self.assertRaisesRegex(ValueError,"cap"):
                analyze(self.layers)

    def test_no_open_coast(self):
        self.put(1,(2,18),0)
        with self.assertRaisesRegex(ValueError,"shore"):
            analyze(self.layers)

    def test_preserve_dry_boardwalk(self):
        self.put(0,(31,23),DIRT)
        with self.assertRaisesRegex(ValueError,"promenade"):
            analyze(self.layers)

    def test_preserve_sand_without_boat_floor(self):
        self.put(0,ARRIVAL,94)
        with self.assertRaisesRegex(ValueError,"sand"):
            analyze(self.layers)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--frlg",type=Path)
    p.add_argument("--self-test",action="store_true")
    a=p.parse_args()
    if a.self_test and not unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(BeachChecks)).wasSuccessful():
        raise SystemExit(1)
    print("MAPID_ALOLA_HEAHEA_BEACH_DRY_OK "+json.dumps(receipt(a.frlg),sort_keys=True))
