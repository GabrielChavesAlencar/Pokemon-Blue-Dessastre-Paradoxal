"""Memorial Hill dry hedge paths and sealed Akala Outskirts/Route 9 approaches."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import unittest

from alola_iki_stage import CLIFF_CAP, CLIFF_FACE, DIRT, GRASS, STAIRS, TREE, HERE, need, read
from alola_konikoni_market_exterior import receipt as konikoni_receipt
from alola_trainers_school import audit_palette, map_bytes, rectangle
from alola_verdant_trial_gallery import distances
from registry import parse, validate
from server.ruby_marshal import loads

SIZE=(50,39)
REFS={"memorial_hill":6051,"route_09":6018,"akala_outskirts":6052}
START,WEST_CAP=(1,30),(0,30)
END,EAST_CAP=(48,15),(49,15)
STAIR_BAND=(12,25,14,26)
DUST=((1,29,14,31),(12,22,14,30),(9,20,23,23),(9,12,11,22),(9,10,19,12),
      (17,10,19,21),(17,19,31,21),(29,9,31,21),(29,8,39,10),(37,9,39,16),
      (38,14,48,16),(11,16,16,18),(20,13,26,15),(24,10,26,19),(32,12,37,14))
LAWNS=((5,10,10,15),(20,10,25,16),(35,5,41,9),(39,21,45,25))
ROCK_GARDENS=((6,11,8,12),(21,11,23,12),(35,6,37,7),(40,22,43,23))
VISITS={"west":(8,13),"center":(23,13),"east":(36,8)}
SOUTH_VIEW=(43,24)
SOUTH_PATH=((43,16,45,24),)
PRIOR_SHA="42677a6832a33fffec0b9f18d1681c56218bf9d42b3d4ff0398d6b5e44a8a013"


def owners():
    reg=parse((HERE/"extended_registry.json").read_bytes())
    identify=validate(reg)
    candidates=json.loads((HERE/"alola_lab_candidate.json").read_text(encoding="utf-8"))["maps"]
    for name,n in REFS.items():
        key="alola:usum:"+name
        rows=[r for r in candidates if r["key"]==key or r["id"]==n]
        need(identify.get(n)==key and reg["maps"][key]["state"]=="reserved" and len(rows)==1 and
             (rows[0]["id"],rows[0]["key"],rows[0]["state"])==(n,key,"reference_only"),
             "memorial reference is not the existing 6051 reservation")


def geometry():
    w,h=SIZE
    grid=rectangle((0,0,w-1,h-1))
    rim=grid-rectangle((1,1,w-2,h-2))
    trails=set().union(*(rectangle(b) for b in (*DUST,*SOUTH_PATH)))
    lawns=set().union(*(rectangle(b) for b in LAWNS))
    rocks={}
    for x0,y0,x1,y1 in ROCK_GARDENS:
        for x,y in rectangle((x0,y0,x1,y1)):
            rocks[x,y]=CLIFF_CAP if y==y0 else CLIFF_FACE
    stair={p:t for p,t in (
        ((12+dx,25+dy),value) for dy,row in enumerate(STAIRS) for dx,value in enumerate(row))}
    floor=(trails|lawns)-rocks.keys()
    path=trails-lawns-rocks.keys()
    forest=grid-floor-rocks.keys()
    need(stair.keys()<=path and rim<=forest and
         set(VISITS.values())|{SOUTH_VIEW,START,END}<=floor,"hedge maze lost paths or a protected edge")
    return grid,rim,floor,path,forest,rocks,stair


def build():
    w,h=SIZE
    _,_,_,path,forest,rocks,stair=geometry()
    g,o,u=[GRASS]*(w*h),[0]*(w*h),[0]*(w*h)
    for x,y in path:
        g[x+y*w]=stair.get((x,y),DIRT)
    for (x,y),v in {**dict.fromkeys(forest,TREE),**rocks}.items():
        o[x+y*w]=v
    return [g,o,u]


def check(layers):
    w,h=SIZE
    full,rim,floor,path,forest,rocks,stair=geometry()
    g,o,u=layers
    at=lambda z,p:layers[z][p[0]+w*p[1]]
    need(len(g)==len(o)==len(u)==w*h and not any(u),"unexpected terrain layer")
    need({WEST_CAP,EAST_CAP}<=rim and all(at(1,p)==TREE for p in rim),
         "the Route 9 or Akala Outskirts cap opened")
    walls={**dict.fromkeys(forest,TREE),**rocks}
    need({p:at(1,p) for p in full if at(1,p)}==walls,"a memorial rock bed or hedge was moved")
    need({p for p in full if at(0,p)!=GRASS}==path and
         all(at(0,p)==v for p,v in stair.items()) and all(at(0,p)==DIRT for p in path-stair.keys()),
         "stair or dry dirt differs")
    track=distances(START,floor)
    need(track.keys()==floor and all(track[q]==distances(q,floor)[START] for q in (END,*VISITS.values(),SOUTH_VIEW)),
         "a separate garden or eastern approach is not reachable and reversible")
    no_stairs=distances(START,floor-rectangle(STAIR_BAND))
    need(END not in no_stairs and not set(VISITS.values())&no_stairs.keys(),"entrance has an unreviewed stair bypass")
    southern={p for p in floor if p[1]>=18 and p[0]>=39}
    need(END in distances(START,floor-southern) and SOUTH_VIEW in southern,
         "the optional southeastern lawn became mandatory")
    return set(walls),len(floor),len(path),track[END],{k:track[p] for k,p in VISITS.items()},track[SOUTH_VIEW]


def receipt(src=None,layers=None):
    owners()
    layers=build() if layers is None else layers
    blocked,dry,road,end,views,south=check(layers)
    d={"size":SIZE}
    slot=1
    if src is not None:
        src=src.resolve(strict=True)
        index=loads(read(src,"Data/MapInfos.rxdata"))
        need(5 in index and set(REFS.values()).isdisjoint(index),"wrong Kanto source or Alola registry")
        slot=loads(read(src,"Data/Map005.rxdata")).attrs["@tileset_id"]
        audit_palette(src,loads(read(src,"Data/Tilesets.rxdata")),slot,d,layers,blocked)
    raw=map_bytes(d,layers,slot)
    a=loads(raw).attrs
    need(a["@events"]=={} and a["@encounter_list"]==[] and not a["@autoplay_bgm"] and not a["@autoplay_bgs"],
         "memorial geometry may not activate any event or story")
    earlier=konikoni_receipt()
    need(earlier["sha256"]==PRIOR_SHA and earlier["route9_preserved"] and not earlier["transfers"],
         "Konikoni or original Route 9 no longer matches its receipt")
    return {"reference":6051,"size":SIZE,"dry_connected":dry,"dirt_cells":road,
            "to_outskirts_closed_end_steps_each_way":end,"garden_views_steps_each_way":views,
            "optional_south_view_steps_each_way":south,"formal_rock_gardens":len(ROCK_GARDENS),
            "r9_konikoni_preserved":True,"closed_neighbor_refs":[6018,6052],"applicable_stair_cells":6,
            "palette_cells_audited":SIZE[0]*SIZE[1] if src else 0,"trials":False,"story":False,
            "water_tiles":0,"events":0,"transfers":0,"new_ids":0,"native":False,"installed":False,
            "sha256":sha256(raw).hexdigest()}


class MemorialChecks(unittest.TestCase):
    def setUp(self):
        self.layers=build()

    def put(self,z,p,v):
        self.layers[z][p[0]+p[1]*SIZE[0]]=v

    def test_dry_stair_hedge_maze_and_lookouts(self):
        r=receipt(layers=self.layers)
        self.assertEqual((r["reference"],r["closed_neighbor_refs"],r["formal_rock_gardens"]),(6051,[6018,6052],4))
        self.assertEqual((r["dry_connected"],r["dirt_cells"],r["to_outskirts_closed_end_steps_each_way"],r["optional_south_view_steps_each_way"]),(477,355,64,70))
        self.assertEqual(r["garden_views_steps_each_way"],{"west":32,"center":39,"east":57})
        self.assertTrue(r["r9_konikoni_preserved"])
        self.assertFalse(r["events"] or r["trials"] or r["story"] or r["transfers"])

    def test_no_west_or_east_opening(self):
        for p in (WEST_CAP,EAST_CAP):
            self.layers=build()
            self.put(1,p,0)
            with self.assertRaisesRegex(ValueError,"cap"):
                check(self.layers)

    def test_no_unreviewed_stairs(self):
        self.put(0,(13,25),DIRT)
        with self.assertRaisesRegex(ValueError,"stair"):
            check(self.layers)

    def test_no_collapsing_hedge_or_rock_beds(self):
        self.put(1,(7,11),0)
        with self.assertRaisesRegex(ValueError,"hedge"):
            check(self.layers)

    def test_no_water_in_optional_lawn(self):
        self.put(0,SOUTH_VIEW,94)
        with self.assertRaisesRegex(ValueError,"dirt"):
            check(self.layers)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--frlg",type=Path)
    p.add_argument("--self-test",action="store_true")
    a=p.parse_args()
    if a.self_test and not unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(MemorialChecks)).wasSuccessful():
        raise SystemExit(1)
    print("MAPID_ALOLA_MEMORIAL_HILL_DRY_HEDGE_OK "+json.dumps(receipt(a.frlg),sort_keys=True))
