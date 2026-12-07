"""Aether Paradise 1F: detached physical lobby with no registered map ID."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import unittest

from alola_aether_conservation_dry import (
    DOCKS_SHA_DRY, DOCKS_SHA_SOURCE, receipt as garden_receipt, validate_floors)
from alola_aether_docks_dry import receipt as docks_receipt
from alola_heahea_dimensional_lab_vestibule import ATLAS_SHA, DESK, FLOOR, TABLES, WALL, WALL_TOP
from alola_iki_stage import need
from alola_trainers_school import rectangle
from alola_verdant_trial_gallery import distances
from galar_postwick_pilot import dry_cells, loads, map_bytes, safe_file, table_values

W,H=SIZE=(49,32)
GARDEN_SHA="2705f416a53c0c8caa38648e53dae348b5a86972331273945a6e20257480fbe4"
GRID=rectangle((0,0,W-1,H-1))
RIM=GRID-rectangle((1,1,W-2,H-2))
FRONT,FRONT_CAP=(24,30),(24,31)
BACK,BACK_CAP=(24,1),(24,0)
LANDING,LIFT_CAP=(24,14),(24,13)
WEST_COUNTER,EAST_COUNTER=(11,16),(37,16)
LIFT_MASS=rectangle((22,10,26,13))
WEST_DESK=rectangle((8,15,14,15))
EAST_DESK=rectangle((34,15,40,15))
ROOMS=((21,24,27,30),(9,17,39,24),(5,10,43,20),(11,5,37,10),(21,1,27,5))


def geometry():
    room=set().union(*(rectangle(b) for b in ROOMS))
    desks=WEST_DESK|EAST_DESK
    need((LIFT_MASS|desks)<=room and not room&RIM and not (desks&LIFT_MASS),"blocked lobby role overlaps")
    mass=GRID-room|LIFT_MASS
    tops={p for p in mass if (p[0],p[1]+1) in room-mass}
    walking=room-LIFT_MASS-desks
    return walking,mass,tops,desks


def build():
    _walking,mass,tops,desks=geometry()
    g=[WALL_TOP if (x,y) in tops else WALL if (x,y) in mass else FLOOR for y in range(H) for x in range(W)]
    return g+[DESK[x%2] if (x,y) in desks else 0 for y in range(H) for x in range(W)]+[0]*(W*H)


def analyze(cells):
    need(len(cells)==3*W*H and not any(cells[2*W*H:]),"an unaudited actor or third layer was added")
    p=lambda z,q: cells[q[0]+W*q[1]+z*W*H]
    walking,mass,tops,desks=geometry()
    need({FRONT_CAP,BACK_CAP}<=RIM and LIFT_CAP in LIFT_MASS and all(
         p(0,q) in (WALL,WALL_TOP) for q in RIM|{LIFT_CAP}),
         "lift, front exterior or rear exterior opened")
    need({q for q in GRID if p(0,q)==FLOOR}==GRID-mass and
         {q for q in GRID if p(0,q)==WALL_TOP}==tops and
         {q for q in GRID if p(0,q)==WALL}==mass-tops,"lobby enclosure or central shaft changed")
    need({q:p(1,q) for q in GRID if p(1,q)}=={q:DESK[q[0]%2] for q in desks},
         "a counter disappeared, moved or gained a service object")
    out=distances(LANDING,walking)
    marks=(FRONT,BACK,WEST_COUNTER,EAST_COUNTER)
    need(out.keys()==walking and all(out[q]==distances(q,walking)[LANDING] for q in marks),
         "a wing, counter or closed exterior lost its walkable return")
    # Two disjoint crossings of rows occupied by the central shaft; no cut
    # through the service block and no path around both complete side cuts.
    west=rectangle((1,10,21,13))
    east=rectangle((27,10,W-2,13))
    need(BACK not in distances(FRONT,walking-west-east) and
         all(BACK in distances(FRONT,walking-cut) for cut in (west,east)),
         "both bypass aisles around the closed shaft must be independently walkable")
    return walking,tuple(out[q] for q in marks)


def palette(source,cells,walking):
    source=source.resolve(strict=True)
    read=lambda path, max_len:safe_file(source,path,max_len)
    native=loads(read("Data/MapInfos.rxdata",4_000_000))
    need(not {6088,6089,6090}&native.keys() and not any(
         (source/f"Data/Map{n}.rxdata").exists() for n in (6088,6089,6090)),
         "original source unexpectedly already has Aether content")
    lab,house=(loads(read(f"Data/Map{n:03}.rxdata",4_000_000)).attrs for n in (6,7))
    slot=lab["@tileset_id"]
    t=loads(read("Data/Tilesets.rxdata",8_000_000))[slot].attrs
    png=read("Graphics/Tilesets/Interior general.png",134214)
    need(slot==house["@tileset_id"]==t["@id"] and t["@tileset_name"]==b"Interior general" and
         len(png)==134214 and sha256(png).hexdigest()==ATLAS_SHA and
         all(sha256(t[k].data).hexdigest()==v for k,v in TABLES.items()),
         "wrong original Kanto Interior General sheets or tables")
    native_usage=set(table_values(lab["@data"])[1])|set(table_values(house["@data"])[1])
    need(set(cells)-{0}=={FLOOR,WALL,WALL_TOP,*DESK} and set(cells)-{0}<=native_usage and
         dry_cells(W,H,cells,table_values(t["@passages"])[1])==walking,"original Kanto lobby masks disagree")
    return slot


def receipt(source=None,cells=None):
    validate_floors()
    cells=build() if cells is None else cells
    walk,steps=analyze(cells)
    slot=palette(source,cells,walk) if source else 2
    docs,garden=docks_receipt(source),garden_receipt(source)
    need(docs["sha256"]==(DOCKS_SHA_SOURCE if source else DOCKS_SHA_DRY) and garden["sha256"]==GARDEN_SHA and
         not (docs["elevator"] or garden["lift_active"] or docs["transfers"] or garden["transfers"]) and
         garden["separate_1f_map_id"] is None,"a prior Aether floor changed or gained a premature connection")
    raw=map_bytes(W,H,cells,slot)
    m=loads(raw)
    a=m.attrs
    need(m.name=="RPG::Map" and (a["@width"],a["@height"],a["@tileset_id"])==(W,H,slot) and
         table_values(a["@data"])[1]==tuple(cells) and a["@events"]=={} and a["@encounter_list"]==[] and
         not a["@autoplay_bgm"] and not a["@autoplay_bgs"],"the 1F lobby cannot contain an active service or actor")
    return {"floor":"1F","map_id":None,"installed":False,"native":False,"size":SIZE,"walkable":len(walk),
            "separate_counter_cells":[len(WEST_DESK),len(EAST_DESK)],"steps_each_way_front_rear_west_east":steps,
            "active_lift":False,"front_exit":False,"rear_exit":False,"counters_active":False,
            "b1f_sha256":docs["sha256"],"conservation_2f_sha256":garden["sha256"],
            "tested_b1f_to_2f":False,"events":0,"transfers":0,"new_ids":0,
            "verified_kanto_cells":W*H if source else 0,"sha256":sha256(raw).hexdigest()}


class EntranceChecks(unittest.TestCase):
    def setUp(self):
        self.cells=build()

    def put(self,z,p,t):
        self.cells[p[0]+W*p[1]+z*W*H]=t

    def test_unassigned_lobby_in_between_exact_known_floors(self):
        r=receipt(cells=self.cells)
        self.assertEqual((r["map_id"],r["floor"],r["walkable"]),(None,"1F",724))
        self.assertEqual(r["separate_counter_cells"],[7,7])
        self.assertEqual(r["steps_each_way_front_rear_west_east"],(16,19,15,15))
        self.assertEqual((r["b1f_sha256"],r["conservation_2f_sha256"]),(DOCKS_SHA_DRY,GARDEN_SHA))
        self.assertFalse(r["tested_b1f_to_2f"] or r["active_lift"] or r["counters_active"] or r["installed"])

    def test_no_open_exterior_or_lift(self):
        for p in (FRONT_CAP,BACK_CAP,LIFT_CAP):
            self.cells=build()
            self.put(0,p,FLOOR)
            with self.assertRaisesRegex(ValueError,"opened"):
                analyze(self.cells)

    def test_no_walk_through_lift_block(self):
        self.put(0,(24,11),FLOOR)
        with self.assertRaisesRegex(ValueError,"central shaft"):
            analyze(self.cells)

    def test_both_inert_counters_unchanged(self):
        for p,t in (((11,15),0),((37,15),1569)):
            self.cells=build()
            self.put(1,p,t)
            with self.assertRaisesRegex(ValueError,"counter disappeared"):
                analyze(self.cells)

    def test_no_scene_sprites(self):
        self.put(2,LANDING,1569)
        with self.assertRaisesRegex(ValueError,"actor or third layer"):
            analyze(self.cells)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--frlg",type=Path)
    a=p.parse_args()
    if a.self_test and not unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(EntranceChecks)).wasSuccessful():
        raise SystemExit(1)
    print("MAPID_ALOLA_AETHER_ENTRANCE_1F_DRY_OK "+json.dumps(receipt(a.frlg),sort_keys=True))
