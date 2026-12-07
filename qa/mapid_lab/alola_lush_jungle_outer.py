"""Original exterior labyrinth for Lush Jungle, with dry clearings and no trial logic."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import unittest

from alola_iki_stage import CLIFF_CAP, CLIFF_FACE, DIRT, GRASS, TREE, HERE, need, read
from alola_fossil_clearing import receipt as fossil_receipt
from alola_trainers_school import audit_palette, map_bytes, rectangle
from alola_verdant_trial_gallery import distances
from registry import parse, validate
from server.ruby_marshal import loads

SIZE=(51,37)
RES={"lush_jungle":6048,"route_05":6014}
ENTRY,ENTRY_CAP=(25,35),(25,36)
HUB=(25,24)
EAST_REST,EAST_FACE=(47,13),(48,13)
MAIN=((24,26,26,35),(21,21,29,27))
BRANCHES={
    "west":((15,22,22,24),(13,14,15,23),(7,12,14,15),(5,8,7,14),(3,6,8,10)),
    "north":((24,15,26,22),(24,12,30,15),(28,6,30,13),(22,5,31,8)),
    "east":((29,23,36,25),(35,17,37,25),(36,16,43,18),(42,12,44,17),(43,12,47,14)),
}
# Every branch has its own neck, and removing that neck must never block the
# dry route from the entrance to either of the other clearings.
NECKS={"west":(17,22,17,24),"north":(24,18,26,18),"east":(33,23,33,25)}
PADS={"west":(3,6,8,10),"north":(22,5,31,8),"east":(39,15,44,18)}
MARKS={"west":(5,8),"north":(25,6),"east":(41,16)}
CLEARINGS=((4,7,8,12),(22,4,25,11),(28,5,33,10),(38,15,44,20))
BRUSH_ISLAND={(24,6),(24,7),(25,7),(31,7),(31,8),(31,9),(41,17),(42,17)}
CAVE_RIM={(47,12),(48,12),(48,13),(47,14),(48,14)}
FOSSIL_SHA="e6ce8b9a9964a64a0d7c40a7fbb761014cbb2607a050ec34f02584264a027676"


def refs():
    reg=parse((HERE/"extended_registry.json").read_bytes())
    idx=validate(reg)
    cat=json.loads((HERE/"alola_lab_candidate.json").read_text(encoding="utf-8"))["maps"]
    for name,n in RES.items():
        key="alola:usum:"+name
        rows=[r for r in cat if r["id"]==n or r["key"]==key]
        need(idx.get(n)==key and reg["maps"][key]["state"]=="reserved" and len(rows)==1 and
             (rows[0]["id"],rows[0]["key"],rows[0]["state"])==(n,key,"reference_only"),
             "Route 5 and Lush Jungle reservations are not separately held")


def geometry():
    w,h=SIZE
    grid=rectangle((0,0,w-1,h-1))
    rim=grid-rectangle((1,1,w-2,h-2))
    corridors=set().union(*(rectangle(b) for b in (*MAIN,*(q for v in BRANCHES.values() for q in v))))
    meadow=set().union(*(rectangle(b) for b in CLEARINGS))
    floor=(corridors|meadow)-BRUSH_ISLAND-CAVE_RIM
    path=corridors-floor.intersection(meadow)-BRUSH_ISLAND-CAVE_RIM
    rock={p:CLIFF_FACE if p==EAST_FACE else CLIFF_CAP for p in CAVE_RIM}
    forest=grid-floor-rock.keys()
    need(rim<=forest and EAST_REST in floor and EAST_FACE in rock and HUB in floor and ENTRY in floor,
         "an authored clearing or the southern cap disappeared")
    return grid,rim,forest,floor,path,rock


def build():
    w,h=SIZE
    _,_,forest,_,path,rock=geometry()
    g,o,u=[GRASS]*(w*h),[0]*(w*h),[0]*(w*h)
    for x,y in path:
        g[x+y*w]=DIRT
    for (x,y),t in {**dict.fromkeys(forest,TREE),**rock}.items():
        o[x+y*w]=t
    return [g,o,u]


def analyze(layers):
    w,h=SIZE
    grid,rim,forest,floor,path,rock=geometry()
    g,o,u=layers
    at=lambda z,p:layers[z][p[0]+w*p[1]]
    need(len(g)==len(o)==len(u)==w*h and not any(u),"an unexpected third layer is active")
    need(ENTRY_CAP in rim and all(at(1,p)==TREE for p in rim) and at(1,EAST_FACE)==CLIFF_FACE,
         "closed trailhead or inactive rock face was opened")
    walls={**dict.fromkeys(forest,TREE),**rock}
    need({p:at(1,p) for p in grid if at(1,p)}==walls,"hedge or rock feature differs")
    need({p for p in grid if at(0,p)==DIRT}==path and all(t in (GRASS,DIRT) for t in g),
         "dry trail surface differs")
    walk=distances(ENTRY,floor)
    need(walk.keys()==floor and EAST_REST in walk and set(MARKS.values())<=walk.keys(),
         "some authored glade is not reachable and reversible")
    for name,b in NECKS.items():
        cut=rectangle(b)
        others={v for k,v in MARKS.items() if k!=name}
        after=distances(ENTRY,floor-cut)
        need(cut<=floor and MARKS[name] not in after and others<=after.keys(),
             "a forest neck permits a shortcut or blocks distinct glades")
        need(MARKS[name] in rectangle(PADS[name]) and walk[MARKS[name]]==distances(MARKS[name],floor)[ENTRY],
             "clearing marker moved or cannot be reached in reverse")
    return set(walls),len(floor),len(path),{k:walk[v] for k,v in MARKS.items()},walk[EAST_REST]


def receipt(src=None,layers=None):
    refs()
    layers=build() if layers is None else layers
    blocked,dry,road,steps,east=analyze(layers)
    slot=1
    d={"size":SIZE}
    if src is not None:
        src=src.resolve(strict=True)
        index=loads(read(src,"Data/MapInfos.rxdata"))
        need(5 in index and set(RES.values()).isdisjoint(index),"unexpected source artwork or map ownership")
        slot=loads(read(src,"Data/Map005.rxdata")).attrs["@tileset_id"]
        audit_palette(src,loads(read(src,"Data/Tilesets.rxdata")),slot,d,layers,blocked)
    raw=map_bytes(d,layers,slot)
    a=loads(raw).attrs
    need(a["@events"]=={} and a["@encounter_list"]==[] and not a["@autoplay_bgm"] and not a["@autoplay_bgs"],
         "geometry wash must not contain authored gameplay")
    previous=fossil_receipt()
    need(previous["sha256"]==FOSSIL_SHA and previous["route8_preserved"] and not previous["transfers"],
         "earlier fossil clearing or Route 8 has changed")
    return {"reference":6048,"size":SIZE,"dry_connected":dry,"trail_cells":road,
            "separate_dry_glades":len(MARKS),"from_entry_to_glades_steps_each_way":steps,
            "to_solid_east_rock_face_steps_each_way":east,"route8_preserved":True,
            "fossil_clearing_preserved":True,"palette_cells_audited":SIZE[0]*SIZE[1] if src else 0,
            "fossil_service":False,"trial":False,"mounts":False,"events":0,"transfers":0,"new_ids":0,
            "native":False,"installed":False,"sha256":sha256(raw).hexdigest()}


class JungleChecks(unittest.TestCase):
    def setUp(self):
        self.layers=build()

    def put(self,z,p,t):
        self.layers[z][p[0]+SIZE[0]*p[1]]=t

    def test_three_independent_glades(self):
        r=receipt(layers=self.layers)
        self.assertEqual((r["separate_dry_glades"],r["dry_connected"],r["trail_cells"],r["to_solid_east_rock_face_steps_each_way"]),(3,419,287,44))
        self.assertEqual(r["from_entry_to_glades_steps_each_way"],{"west":47,"north":31,"east":35})
        self.assertTrue(r["fossil_clearing_preserved"] and r["route8_preserved"])
        self.assertFalse(r["trial"] or r["mounts"] or r["events"] or r["transfers"])

    def test_reject_route5_opening(self):
        self.put(1,ENTRY_CAP,0)
        with self.assertRaisesRegex(ValueError,"trailhead"):
            analyze(self.layers)

    def test_reject_eastern_rock_opening(self):
        self.put(1,EAST_FACE,0)
        with self.assertRaisesRegex(ValueError,"rock face"):
            analyze(self.layers)

    def test_reject_hedge_shortcut(self):
        self.put(1,(32,22),0)
        with self.assertRaisesRegex(ValueError,"hedge"):
            analyze(self.layers)

    def test_reject_flattening_trail(self):
        self.put(0,(25,34),GRASS)
        with self.assertRaisesRegex(ValueError,"surface"):
            analyze(self.layers)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--frlg",type=Path)
    p.add_argument("--self-test",action="store_true")
    a=p.parse_args()
    if a.self_test and not unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(JungleChecks)).wasSuccessful():
        raise SystemExit(1)
    print("MAPID_ALOLA_LUSH_JUNGLE_OUTER_LABYRINTH_OK "+json.dumps(receipt(a.frlg),sort_keys=True))
