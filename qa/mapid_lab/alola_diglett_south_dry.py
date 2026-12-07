"""Isolated Diglett's Tunnel southern gallery: dry rock bend with Route 9 mouth capped."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import unittest

from alola_iki_stage import HERE, need
from alola_diglett_north_dry import receipt as north_receipt
from alola_trainers_school import rectangle
import alola_verdant_trial_gallery as cave
from registry import parse, validate

SIZE=(36,31)
RES={"digletts_tunnel":6050,"route_09":6018}
UPPER,UPPER_CAP=(8,1),(8,0)
SOUTH,SOUTH_CAP=(27,29),(27,30)
SHELF=(12,12,20,16)
ISLAND=(15,13,18,15)
ENTRY_HALL=((6,1,10,5),(7,4,10,10),(8,8,17,11))
BEND=((10,10,22,20),(20,18,28,21),(25,20,29,29))
BAY=((25,11,30,15),(22,13,27,17))
BAY_MARK=(29,13)
HIGH_GATE,LOW_GATE=(13,14),(20,14)
FLOOR,RIM,STONE,SOLID=(610,494,557,565)
PALETTE=6
NORTH_SHA="941533bbdd080e0e6709138b546cd8dc6346aa57dacbed1c6308ddcb979d4d74"


def expect_references():
    reg=parse((HERE/"extended_registry.json").read_bytes())
    found=validate(reg)
    rows=json.loads((HERE/"alola_lab_candidate.json").read_text(encoding="utf-8"))["maps"]
    for name,n in RES.items():
        key="alola:usum:"+name
        match=[r for r in rows if r["id"]==n or r["key"]==key]
        need(found.get(n)==key and reg["maps"][key]["state"]=="reserved" and len(match)==1 and
             (match[0]["id"],match[0]["key"],match[0]["state"])==(n,key,"reference_only"),
             "Alola Diglett or Route 9 reservation changed")


def layout():
    w,h=SIZE
    whole=rectangle((0,0,w-1,h-1))
    rim=whole-rectangle((1,1,w-2,h-2))
    island=rectangle(ISLAND)
    walk=set().union(*(rectangle(b) for b in (*ENTRY_HALL,*BEND,*BAY)))-island
    need(not(rim&walk or rim&island) and {UPPER,SOUTH,BAY_MARK,HIGH_GATE,LOW_GATE}<=walk and
         rectangle(SHELF)-island<=walk,"approach or rock island geometry is incomplete")
    return whole,rim,island,walk


def build():
    w,h=SIZE
    whole,rim,island,walk=layout()
    return [RIM if p in rim else SOLID if p in island else FLOOR if p in walk else STONE
            for y in range(h) for x in range(w) for p in ((x,y),)]+[0]*(w*h*2)


def analyze(cells):
    w,h=SIZE
    full,rim,island,walk=layout()
    at=lambda p:cells[p[0]+w*p[1]]
    need(len(cells)==w*h*3 and not any(cells[w*h:]),"mixed cave layers are unsupported")
    need({UPPER_CAP,SOUTH_CAP}<=rim and all(at(p)==RIM for p in rim),"continuation cap or Route 9 mouth opened")
    need({p for p in full if at(p)==SOLID}==island and {p for p in full if at(p)==FLOOR}==walk and
         all(at(p)==STONE for p in full-rim-island-walk),"dry rock bend, floor or monument changed")
    d=cave.distances(UPPER,walk)
    need(d.keys()==walk and d[SOUTH]==cave.distances(SOUTH,walk)[UPPER] and BAY_MARK in d,
         "southern through-trail or optional alcove is disconnected")
    ring=rectangle(SHELF)-island
    north={p for p in ring if p[1]<=14}
    south={p for p in ring if p[1]>=14}
    need(LOW_GATE in cave.distances(HIGH_GATE,north) and LOW_GATE in cave.distances(HIGH_GATE,south),
         "the two independent lanes around the boulder have become a bottleneck")
    ways=[cave.distances(HIGH_GATE,part)[LOW_GATE] for part in (north,south)]
    return walk,len(ring),d[SOUTH],d[BAY_MARK],ways,len(island)


def receipt(root=None,cells=None):
    expect_references()
    cells=build() if cells is None else cells
    dry,ring,end,bay,ways,island=analyze(cells)
    if root is not None:
        mask,prio,tags=cave.verified_native_tables(root)
        need(all((mask[i],prio[i],tags[i])==cave.ROLES[i] for i in (FLOOR,RIM,STONE,SOLID)) and
             cave.dry_cells(*SIZE,cells,mask)==dry,"authentic Kanto Caves roles or collision differ")
    raw=cave.map_bytes(*SIZE,cells,PALETTE)
    a=cave.loads(raw).attrs
    need(a["@tileset_id"]==PALETTE and cave.table_values(a["@data"])[1]==tuple(cells) and
         a["@events"]=={} and a["@encounter_list"]==[] and not a["@autoplay_bgm"] and not a["@autoplay_bgs"],
         "isolated southern corridor may not enable any game state")
    north=north_receipt()
    need(north["sha256"]==NORTH_SHA and not north["southern_exit_authored"] and north["heahea_preserved"],
         "northern tunnel or Heahea layout changed")
    return {"parent_reference":6050,"external_neighbor_reference":6018,"interior_map_allocated":False,
            "size":SIZE,"dry_cells":len(dry),"ring_cells":ring,"around_rock_steps_each_way":ways,
            "to_capped_route9_each_way":end,"to_optional_bay_each_way":bay,"solid_boulder_cells":island,
            "north_preserved":True,"heahea_preserved":True,"palette_cells_audited":SIZE[0]*SIZE[1] if root else 0,
            "stairs_authored":False,"route9_connection":False,"story":False,"team_skull":False,
            "events":0,"transfers":0,"new_ids":0,"native":False,"installed":False,"sha256":sha256(raw).hexdigest()}


class SouthGalleryChecks(unittest.TestCase):
    def setUp(self):
        self.cells=build()

    def put(self,p,t):
        self.cells[p[0]+SIZE[0]*p[1]]=t

    def test_strict_south_geometry_without_new_id(self):
        r=receipt(cells=self.cells)
        self.assertEqual((r["parent_reference"],r["external_neighbor_reference"]),(6050,6018))
        self.assertEqual((r["solid_boulder_cells"],r["dry_cells"],r["ring_cells"]),(12,306,33))
        self.assertEqual((r["to_capped_route9_each_way"],r["to_optional_bay_each_way"],r["around_rock_steps_each_way"]),(47,33,[11,11]))
        self.assertTrue(r["north_preserved"])
        self.assertFalse(r["route9_connection"] or r["interior_map_allocated"] or r["team_skull"] or r["transfers"])

    def test_caps_remain_solid(self):
        for p in (UPPER_CAP,SOUTH_CAP):
            self.cells=build()
            self.put(p,FLOOR)
            with self.assertRaisesRegex(ValueError,"mouth"):
                analyze(self.cells)

    def test_do_not_add_shortcut_through_rock(self):
        self.put((16,14),FLOOR)
        with self.assertRaisesRegex(ValueError,"rock bend"):
            analyze(self.cells)

    def test_do_not_block_optional_bay(self):
        self.put(BAY_MARK,STONE)
        with self.assertRaisesRegex(ValueError,"floor"):
            analyze(self.cells)

    def test_do_not_add_stair_logic(self):
        self.cells[6+SIZE[0]+SIZE[0]*SIZE[1]]=FLOOR
        with self.assertRaisesRegex(ValueError,"layers"):
            analyze(self.cells)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--frlg",type=Path)
    p.add_argument("--self-test",action="store_true")
    a=p.parse_args()
    if a.self_test and not unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(SouthGalleryChecks)).wasSuccessful():
        raise SystemExit(1)
    print("MAPID_ALOLA_DIGLETT_SOUTH_DRY_OK "+json.dumps(receipt(a.frlg),sort_keys=True))
