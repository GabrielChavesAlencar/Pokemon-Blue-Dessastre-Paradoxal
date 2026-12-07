"""Detached 2F Aether Conservation dry garden. It is not the missing 1F."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import unittest

from alola_aether_docks_dry import receipt as docks_receipt, reservations
from alola_iki_stage import CLIFF_CAP, CLIFF_FACE, DIRT, GRASS, TREE, HERE, need, read
from alola_trainers_school import audit_palette, map_bytes, rectangle
from alola_verdant_trial_gallery import distances
from registry import parse, validate
from server.ruby_marshal import loads

W,H=SIZE=(46,36)
ID=6089
KEY="alola:usum:aether_paradise_conservation"
DOCKS_SHA_DRY="0939a4c449f83e0529d21aadf27b7b84f8cc6c81ee0b22e09cd3d63e99bf7ab7"
DOCKS_SHA_SOURCE="206b2dea4ebaec8126186fb5db2ac1df72208902cd382642af72c53055093eb0"
GRID=rectangle((0,0,W-1,H-1))
RIM=GRID-rectangle((1,1,W-2,H-2))
ARRIVAL=(28,24)
CLEARING=(11,6)
SW_TURN=(12,28)
WEST_PATH=(9,16)
COURT_SIDE=(33,26)
LIFT_FACE=rectangle((27,23,29,23))
NORTH_LIMIT=(11,3)
CLEARING_RECT=(6,4,19,10)
DRY_BOXES=((25,24,35,29),(14,27,27,29),(8,26,15,31),
           (8,12,11,27),(8,10,11,14),CLEARING_RECT)
HABITAT=rectangle((14,13,28,21))
HABITAT_LIP={(x,22):CLIFF_CAP for x in range(14,29)}
EDGE_STONES={**HABITAT_LIP,**{p:CLIFF_CAP for p in LIFT_FACE},
             **{(x,12):CLIFF_FACE for x in range(14,29)}}


def validate_floors():
    reservations()
    reg=parse((HERE/"extended_registry.json").read_bytes())
    idx=validate(reg)
    rows=json.loads((HERE/"alola_lab_candidate.json").read_text(encoding="utf-8"))["maps"]
    need(idx.get(ID)==KEY and not any(
        str(r["key"]).startswith("alola:usum:aether_paradise_") and
        r["key"] not in {KEY,"alola:usum:aether_paradise_docks","alola:usum:aether_paradise_labs",
                         "alola:usum:aether_paradise_mansion"} for r in rows),
         "Aether catalog changed; distinguish and re-review the 1F lobby instead of substituting 2F")
    need(not any(k.startswith("alola:usum:aether_paradise_") and idx.get(d["id"])==k and
                 k not in {KEY,"alola:usum:aether_paradise_docks","alola:usum:aether_paradise_labs",
                           "alola:usum:aether_paradise_mansion"} for k,d in reg["maps"].items()),
         "new Aether floor registry requires explicit review")


def shape():
    dry=set().union(*(rectangle(box) for box in DRY_BOXES))
    # Inaccessible greenery and raised planting bed are scenery only.
    need(not dry&(RIM|HABITAT|EDGE_STONES.keys()) and NORTH_LIMIT not in dry,"a cap overlaps dry terrain")
    walls={**dict.fromkeys(GRID-dry,TREE),**EDGE_STONES}
    soft=rectangle((7,5,17,8))
    need(soft<=dry and CLEARING in soft,"northwest clearing undermined")
    return dry,walls,soft


def build():
    dry,walls,soft=shape()
    g,o,u=[GRASS]*(W*H),[0]*(W*H),[0]*(W*H)
    for x,y in dry-soft:
        g[x+y*W]=DIRT
    for (x,y),t in walls.items():
        o[x+y*W]=t
    return [g,o,u]


def inspect(layers):
    g,o,u=layers
    need(len(g)==len(o)==len(u)==W*H and not any(u),"unsupported map or object layer")
    at=lambda layer,p: layers[layer][p[0]+W*p[1]]
    dry,walls,soft=shape()
    need(all(at(1,p)==TREE for p in RIM|{NORTH_LIMIT}) and
         all(at(1,p)==CLIFF_CAP for p in LIFT_FACE),"an exit or the lift face opened")
    need({p:at(1,p) for p in GRID if at(1,p)}==walls,
         "west path cut or planted bed boundary changed")
    need(all(at(0,p)==DIRT for p in dry-soft) and all(at(0,p)==GRASS for p in (GRID-dry)|soft),
         "unexpected floor; do not add water or tall-grass events")
    walk=distances(ARRIVAL,dry)
    marks=(SW_TURN,WEST_PATH,CLEARING,COURT_SIDE)
    need(walk.keys()==dry and all(walk[p]==distances(p,dry)[ARRIVAL] for p in marks),
         "a public route or safe return is blocked")
    need(CLEARING not in distances(ARRIVAL,dry-rectangle((8,18,11,18))) and
         CLEARING not in distances(ARRIVAL,dry-rectangle((20,27,20,29))) and
         walk[SW_TURN] < walk[WEST_PATH] < walk[CLEARING],
         "first-visit southwest-to-west approach has an eastern bypass")
    return dry,walls,tuple(walk[p] for p in marks),len(soft)


def receipt(source=None,layers=None):
    validate_floors()
    layers=build() if layers is None else layers
    dry,walls,steps,soft=inspect(layers)
    slot=1
    if source is not None:
        source=source.resolve(strict=True)
        index=loads(read(source,"Data/MapInfos.rxdata"))
        need(5 in index and not ({6088,ID,6090}&index.keys()) and not any(
             (source/f"Data/Map{n}.rxdata").exists() for n in (6088,ID,6090)),
             "source is not the isolated Kanto palette input")
        slot=loads(read(source,"Data/Map005.rxdata")).attrs["@tileset_id"]
        audit_palette(source,loads(read(source,"Data/Tilesets.rxdata")),slot,{"size":SIZE},layers,set(walls))
    previous=docks_receipt(source)
    need(previous["sha256"]==(DOCKS_SHA_SOURCE if source else DOCKS_SHA_DRY) and
         not (previous["elevator"] or previous["transfers"] or previous["other_aether_floors_built"]),
         "B1F geometry or lift connection changed")
    raw=map_bytes({"size":SIZE},layers,slot)
    a=loads(raw).attrs
    need(a["@events"]=={} and a["@encounter_list"]==[] and not a["@autoplay_bgm"] and not a["@autoplay_bgs"],
         "Conservation introduced event, audio or encounter state")
    return {"reference":ID,"floor":"2F","separate_1f_map_id":None,"b1f_preserved":True,
            "tested_direct_connection_from_b1f":False,"lift_active":False,"size":SIZE,"dry_connected":len(dry),
            "footsteps_each_way_sw_west_nw_court":steps,"clear_patch_cells":soft,"protected_habitat_cells":len(HABITAT),
            "palette_cells_audited":W*H if source else 0,
            "events":0,"encounters":0,"transfers":0,"new_ids":0,"installed":False,
            "native":False,"sha256":sha256(raw).hexdigest()}


class ConservationChecks(unittest.TestCase):
    def setUp(self):
        self.layers=build()

    def put(self,z,p,t):
        self.layers[z][p[0]+W*p[1]]=t

    def test_southwest_west_and_northwest_in_order(self):
        r=receipt(layers=self.layers)
        self.assertEqual(r["footsteps_each_way_sw_west_nw_court"],(20,33,41,7))
        self.assertEqual((r["dry_connected"],r["clear_patch_cells"],r["protected_habitat_cells"]),(299,44,135))
        self.assertEqual((r["reference"],r["floor"]),(6089,"2F"))
        self.assertTrue(r["b1f_preserved"])
        self.assertIsNone(r["separate_1f_map_id"])
        self.assertFalse(r["tested_direct_connection_from_b1f"] or r["lift_active"] or r["installed"])

    def test_closed_lift_and_north_edge(self):
        for p in ((28,23),NORTH_LIMIT):
            self.layers=build()
            self.put(1,p,0)
            with self.assertRaisesRegex(ValueError,"exit or the lift"):
                inspect(self.layers)

    def test_protected_habitat_is_not_a_shortcut(self):
        self.put(1,(22,19),0)
        with self.assertRaisesRegex(ValueError,"planted bed"):
            inspect(self.layers)

    def test_no_unlicensed_floor_or_encounter(self):
        self.put(0,CLEARING,94)
        with self.assertRaisesRegex(ValueError,"unexpected floor"):
            inspect(self.layers)

    def test_no_scene_markers_or_objects(self):
        self.put(2,CLEARING,1538)
        with self.assertRaisesRegex(ValueError,"object layer"):
            inspect(self.layers)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--frlg",type=Path)
    a=p.parse_args()
    if a.self_test and not unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(ConservationChecks)).wasSuccessful():
        raise SystemExit(1)
    print("MAPID_ALOLA_AETHER_CONSERVATION_DRY_OK "+json.dumps(receipt(a.frlg),sort_keys=True))
