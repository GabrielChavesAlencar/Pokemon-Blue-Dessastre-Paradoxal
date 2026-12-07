"""Dry Brooklet Hill exterior: original Kanto stairs, boardwalk, and two sealed rock recesses."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import unittest

from alola_iki_stage import CLIFF_CAP, CLIFF_FACE, DIRT, GRASS, PLANK, STAIRS, TREE, HERE, need, read
from alola_route05_exterior import receipt as route5_receipt
from alola_trainers_school import audit_palette, map_bytes, rectangle
from alola_verdant_trial_gallery import distances
from registry import parse, validate
from server.ruby_marshal import loads

SIZE=(50,41)
REFERENCES={"brooklet_hill":6045,"route_05":6014}
ENTRY,ENTRY_CAP=(48,5),(49,5)
LOWER,LOWER_CAP=(9,39),(9,40)
BRIDGE=(36,10,38,11)
STAIR_HEADS=((28,20),(16,31))
BASINS=(
    {(x,y) for x,y in rectangle((8,13,23,18)) if not (x in (8,23) and y in (13,18))},
    {(x,y) for x,y in rectangle((24,25,42,29)) if not (x in (24,42) and y in (25,29))}
)
VIEW_STANDS=((19,16),(27,27))
PADS=((17,15,21,18),(25,26,29,29))
ROAD=((36,4,48,6),(36,5,38,13),(27,12,38,14),(27,13,29,23),
      (18,15,28,17),(15,22,28,24),(15,23,17,34),(16,26,27,28),
      (8,33,17,35),(8,34,10,39))
WOODS=((1,1,9,7),(16,1,22,6),(27,2,31,7),(2,22,6,29),
       (42,13,47,18),(36,35,47,39),(22,34,27,37),(1,34,3,39))
ROUTE_HASH="f368e4c160322ca402badf566e9c94aa19dfcde0f5caf4c58f56f4413603e28d"


def owners():
    reg=parse((HERE/"extended_registry.json").read_bytes())
    lookup=validate(reg)
    candidates=json.loads((HERE/"alola_lab_candidate.json").read_text(encoding="utf-8"))["maps"]
    for name,n in REFERENCES.items():
        key="alola:usum:"+name
        rows=[r for r in candidates if r["key"]==key or r["id"]==n]
        need(lookup.get(n)==key and reg["maps"][key]["state"]=="reserved" and len(rows)==1 and
             (rows[0]["id"],rows[0]["key"],rows[0]["state"])==(n,key,"reference_only"),
             "Brooklet reservation or Route 5 reference changed")


def features():
    w,h=SIZE
    full=rectangle((0,0,w-1,h-1))
    rim=full-rectangle((1,1,w-2,h-2))
    woods=rim|set().union(*(rectangle(b) for b in WOODS))
    trail=set().union(*(rectangle(r) for r in (*ROAD,*PADS)))
    # Keep each lookout on the ridge and each excluded basin on its other side.
    rock=(BASINS[0]-rectangle((17,13,23,18)))|(BASINS[1]-rectangle((24,25,29,29)))
    cliffs={p:CLIFF_FACE for p in rock}
    steps={}
    for x,y in rectangle((1,10,w-2,11)):
        if (x,y) in rectangle(BRIDGE):
            steps[x,y]=PLANK[x-BRIDGE[0]]
        else:
            cliffs[x,y]=CLIFF_CAP if y==10 else CLIFF_FACE
    for sx,sy in STAIR_HEADS:
        for dy,tiles in enumerate(STAIRS):
            y=sy+dy
            for x in range(1,w-1):
                if abs(x-sx)<=1:
                    steps[x,y]=tiles[x-sx+1]
                else:
                    cliffs[x,y]=CLIFF_CAP if dy==0 else CLIFF_FACE
    need(steps.keys()<=trail and not (trail&(woods|cliffs.keys()) or woods&cliffs.keys()),
         "path, viewpoint or rock cut overlaps authored terrain")
    return full,rim,woods,trail,rock,cliffs,steps


def build():
    w,h=SIZE
    _,_,woods,trail,_,cliffs,steps=features()
    g,o,u=[GRASS]*(w*h),[0]*(w*h),[0]*(w*h)
    for x,y in trail:
        g[x+y*w]=steps.get((x,y),DIRT)
    for x,y in woods:
        o[x+y*w]=TREE
    for (x,y),t in cliffs.items():
        o[x+y*w]=t
    return [g,o,u]


def analyze(layers):
    w,h=SIZE
    full,rim,woods,trail,rock,cliffs,steps=features()
    g,o,u=layers
    tile=lambda z,p:layers[z][p[0]+p[1]*w]
    need(len(g)==len(o)==len(u)==w*h and not any(u),"unexpected overlay or bad tile layer size")
    need({ENTRY_CAP,LOWER_CAP}<=rim and all(tile(1,p)==TREE for p in rim),"outside endpoint opened")
    need({p:tile(1,p) for p in full if tile(1,p)}=={**dict.fromkeys(woods,TREE),**cliffs},
         "solid rock, ravine or barrier changed")
    need({p for p in full if tile(0,p)!=GRASS}==trail and
         all(tile(0,p)==v for p,v in steps.items()) and
         all(tile(0,p)==DIRT for p in trail-steps.keys()),"only audited dry wood, dirt and steps belong to route")
    blocked=woods|cliffs.keys()
    floor=full-blocked
    walked=distances(ENTRY,floor)
    p=distances(ENTRY,trail)
    need(walked.keys()==floor and p.keys()==trail and LOWER in p and set(VIEW_STANDS)<=trail,
         "viewpoint or dry terrace no longer reachable")
    bridge=rectangle(BRIDGE)
    needed=[bridge]+[rectangle((x-1,y,x+1,y+1)) for x,y in STAIR_HEADS]
    need(all(LOWER not in distances(ENTRY,floor-cut) for cut in needed),
         "a dry shortcut bypasses the boardwalk or a stair run")
    need(all(r in blocked for r in rock) and rock.isdisjoint(p),"one of the protected recesses became usable")
    need(p[LOWER]==distances(LOWER,trail)[ENTRY] and p[VIEW_STANDS[0]]<p[VIEW_STANDS[1]]<p[LOWER],
         "the west hillside overlooks or dry return are out of order")
    return blocked,len(floor),len(trail),p[LOWER],tuple(p[q] for q in VIEW_STANDS),len(rock)


def receipt(src=None,layers=None):
    owners()
    layers=build() if layers is None else layers
    blocked,dry,path,end,look,rocks=analyze(layers)
    d={"size":SIZE}
    slot=1
    if src is not None:
        src=src.resolve(strict=True)
        index=loads(read(src,"Data/MapInfos.rxdata"))
        need(5 in index and set(REFERENCES.values()).isdisjoint(index),"Kanto donor or Alola reservation changed")
        slot=loads(read(src,"Data/Map005.rxdata")).attrs["@tileset_id"]
        audit_palette(src,loads(read(src,"Data/Tilesets.rxdata")),slot,d,layers,blocked)
    raw=map_bytes(d,layers,slot)
    a=loads(raw).attrs
    need(a["@events"]=={} and a["@encounter_list"]==[] and not a["@autoplay_bgm"] and not a["@autoplay_bgs"],
         "dry exterior may not start any gameplay")
    prior=route5_receipt()
    need(prior["sha256"]==ROUTE_HASH and not prior["transfers"],"former Route 5 exterior changed")
    return {"reference":6045,"size":SIZE,"dry_connected":dry,"trail_cells":path,
            "ridge_to_lower_cap_steps_each_way":end,"viewpoint_steps":look,
            "boardwalk_cells":len(rectangle(BRIDGE)),"stair_runs":len(STAIR_HEADS),
            "navigable_water_cells":0,"unentered_rock_cells":rocks,"palette_cells_audited":SIZE[0]*SIZE[1] if src else 0,
            "route5_preserved":True,"events":0,"transfers":0,"ride_changed":False,"totem_active":False,
            "new_ids":0,"native":False,"installed":False,"sha256":sha256(raw).hexdigest()}


class BrookletTests(unittest.TestCase):
    def setUp(self):
        self.layers=build()

    def put(self,z,p,t):
        self.layers[z][p[0]+p[1]*SIZE[0]]=t

    def test_terrain_and_inputs_are_isolated(self):
        report=receipt(layers=self.layers)
        self.assertEqual((report["boardwalk_cells"],report["stair_runs"]),(6,2))
        self.assertEqual((report["dry_connected"],report["trail_cells"],report["ridge_to_lower_cap_steps_each_way"],report["viewpoint_steps"],report["unentered_rock_cells"]),(1174,297,73,(40,63),115))
        self.assertTrue(report["route5_preserved"])
        self.assertFalse(report["navigable_water_cells"] or report["events"] or report["totem_active"])

    def test_no_alternate_downhill_route(self):
        self.put(1,(34,10),0)
        with self.assertRaisesRegex(ValueError,"ravine"):
            analyze(self.layers)

    def test_rule_applies_to_both_edge_caps(self):
        for p in (ENTRY_CAP,LOWER_CAP):
            self.layers=build()
            self.put(1,p,0)
            with self.assertRaisesRegex(ValueError,"endpoint"):
                analyze(self.layers)

    def test_no_unverified_boardwalk_role(self):
        self.put(0,(37,10),DIRT)
        with self.assertRaisesRegex(ValueError,"audited dry wood"):
            analyze(self.layers)

    def test_cannot_enter_protected_rock_recess(self):
        self.put(1,(10,15),0)
        with self.assertRaisesRegex(ValueError,"solid rock"):
            analyze(self.layers)


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--frlg",type=Path)
    parser.add_argument("--self-test",action="store_true")
    args=parser.parse_args()
    if args.self_test and not unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(BrookletTests)).wasSuccessful():
        raise SystemExit(1)
    print("MAPID_ALOLA_BROOKLET_DRY_EXTERIOR_OK "+json.dumps(receipt(args.frlg),sort_keys=True))
