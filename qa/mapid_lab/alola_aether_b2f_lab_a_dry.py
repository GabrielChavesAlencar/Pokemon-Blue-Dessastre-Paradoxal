"""Detached Aether Secret Lab A: one dry right-side workbench and no live content."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import unittest

from alola_aether_b2f_lab_b_dry import (
    HALL_QA, HALL_SOURCE, LANDING_QA, LANDING_SOURCE, receipt as lab_b_receipt)
from alola_aether_docks_dry import reservations
from alola_heahea_dimensional_lab_vestibule import ATLAS_SHA, DESK, FLOOR, TABLES, WALL, WALL_TOP
from alola_iki_stage import need
from alola_trainers_school import rectangle
from alola_verdant_trial_gallery import distances
from galar_postwick_pilot import dry_cells, loads, map_bytes, safe_file, table_values

W,H=SIZE=(24,18)
GRID=rectangle((0,0,W-1,H-1))
RIM=GRID-rectangle((1,1,W-2,H-2))
ENTRY,CAP=(5,16),(5,17)
BENCH=rectangle((16,12,18,12))
WORK_FACE=(17,13)
RIGHT_CLEARANCE=rectangle((19,12,21,14))
RIGHT_FRONT,RIGHT_ADJACENT=(20,13),(19,12)
ROOM=((2,3,21,13),(3,12,8,16),(13,11,21,15),(19,6,22,10))
B_SHA_DRY="46960fd681442c0fe22617c58ab5bdcd16e9336f4c63f96c3312379e9ae97686"
B_SHA_SOURCE="8c8381692e34cd9a9420a04a5f3be34815714d3070bb20cf23b9209f4aa21c60"


def geometry():
    room=set().union(*(rectangle(b) for b in ROOM))-rectangle((2,3,5,5))
    dry=room-BENCH
    solid=GRID-room
    tops={p for p in solid if (p[0],p[1]+1) in room}
    need(not room&RIM and CAP in RIM and BENCH<=room and RIGHT_CLEARANCE<=dry and
         {ENTRY,WORK_FACE,RIGHT_FRONT,RIGHT_ADJACENT}<=dry and
         min(x for x,_ in RIGHT_CLEARANCE)>max(x for x,_ in BENCH),
         "the furniture or reserved empty floor moved")
    return room,solid,tops,dry


def build():
    room,_solid,tops,_dry=geometry()
    base=[FLOOR if (x,y) in room else WALL_TOP if (x,y) in tops else WALL
          for y in range(H) for x in range(W)]
    furniture=[DESK[x%2] if (x,y) in BENCH else 0 for y in range(H) for x in range(W)]
    return base+furniture+[0]*(W*H)


def analyze(cells):
    need(len(cells)==3*W*H and not any(cells[2*W*H:]),"extra screen, actor or object layer")
    at=lambda z,p:cells[p[0]+W*p[1]+z*W*H]
    room,solid,tops,dry=geometry()
    need(all(at(0,p) in (WALL,WALL_TOP) for p in RIM|{CAP}),"the entrance or another exterior opened")
    need({p for p in GRID if at(0,p)==FLOOR}==room and
         {p for p in GRID if at(0,p)==WALL_TOP}==tops and
         {p for p in GRID if at(0,p)==WALL}==solid-tops,"compact room footprint drifted")
    need(all(at(1,p)==0 for p in RIGHT_CLEARANCE),"the right-front patch must be free of props and items")
    need({p:at(1,p) for p in GRID if at(1,p)}=={p:DESK[p[0]%2] for p in BENCH},"static right-hand bench moved")
    walk=distances(ENTRY,dry)
    marks=(WORK_FACE,RIGHT_FRONT,RIGHT_ADJACENT)
    need(walk.keys()==dry and all(walk[p]==distances(p,dry)[ENTRY] for p in marks) and
         not BENCH&walk.keys() and walk[WORK_FACE]<walk[RIGHT_FRONT],
         "bench collision or the right-side return route changed")
    return dry,tuple(walk[p] for p in marks)


def palette(source,cells,dry):
    source=source.resolve(strict=True)
    read=lambda path,limit:safe_file(source,path,limit)
    index=loads(read("Data/MapInfos.rxdata",4_000_000))
    need(not {6088,6089,6090}&index.keys(),"not the detached Kanto source")
    lab,home=(loads(read(f"Data/Map{n:03}.rxdata",4_000_000)).attrs for n in (6,7))
    slot=lab["@tileset_id"]
    pal=loads(read("Data/Tilesets.rxdata",8_000_000))[slot].attrs
    atlas=read("Graphics/Tilesets/Interior general.png",134214)
    need(slot==home["@tileset_id"]==pal["@id"] and pal["@tileset_name"]==b"Interior general" and
         len(atlas)==134214 and sha256(atlas).hexdigest()==ATLAS_SHA and
         all(sha256(pal[k].data).hexdigest()==v for k,v in TABLES.items()),"Kanto original art or masks changed")
    usage=set(table_values(lab["@data"])[1])|set(table_values(home["@data"])[1])
    used=set(cells)-{0}
    need(used=={FLOOR,WALL,WALL_TOP,*DESK} and used<=usage and
         dry_cells(W,H,cells,table_values(pal["@passages"])[1])==dry,"workbench footprint differs from real Kanto")
    return slot


def receipt(source=None,cells=None):
    reservations()
    cells=build() if cells is None else cells
    dry,steps=analyze(cells)
    slot=palette(source,cells,dry) if source else 2
    lab_b=lab_b_receipt(source)
    need(lab_b["sha256"]==(B_SHA_SOURCE if source else B_SHA_DRY) and lab_b["registered_map_id"] is None and
         lab_b["corridor_sha256"]==(HALL_SOURCE if source else HALL_QA) and
         lab_b["independent_6090_landing_sha256"]==(LANDING_SOURCE if source else LANDING_QA) and
         lab_b["door_closed"] and not (lab_b["transfers"] or lab_b["events"] or lab_b["new_ids"]),
         "the earlier B room, hallway or B2F landing changed")
    raw=map_bytes(W,H,cells,slot)
    obj=loads(raw)
    a=obj.attrs
    need(obj.name=="RPG::Map" and a["@tileset_id"]==slot and table_values(a["@data"])[1]==tuple(cells) and
         a["@events"]=={} and a["@encounter_list"]==[] and not a["@autoplay_bgm"] and not a["@autoplay_bgs"],
         "the isolated A room gained an active event or service")
    return {"parent_reference":6090,"fixture_only":"detached_lab_a","registered_map_id":None,"size":SIZE,
            "dry_connected":len(dry),"bench_cells":len(BENCH),"right_front_clear_cells":len(RIGHT_CLEARANCE),
            "steps_each_way_bench_front_clearance":steps,"door_closed":True,"items":0,"services":0,"actors":0,
            "events":0,"transfers":0,"new_ids":0,"installed":False,"native":False,
            "b_sha256":lab_b["sha256"],"hallway_sha256":lab_b["corridor_sha256"],
            "landing_6090_sha256":lab_b["independent_6090_landing_sha256"],
            "palette_cells_audited":W*H if source else 0,"sha256":sha256(raw).hexdigest()}


class LabAChecks(unittest.TestCase):
    def setUp(self):
        self.cells=build()

    def put(self,z,p,t):
        self.cells[p[0]+W*p[1]+z*W*H]=t

    def test_right_bench_right_front_floor_and_b_unchanged(self):
        r=receipt(cells=self.cells)
        self.assertEqual((r["dry_connected"],r["bench_cells"],r["right_front_clear_cells"]),(246,3,9))
        self.assertEqual(r["steps_each_way_bench_front_clearance"],(15,18,18))
        self.assertEqual(r["b_sha256"],B_SHA_DRY)
        self.assertIsNone(r["registered_map_id"])
        self.assertTrue(r["door_closed"])
        self.assertFalse(r["events"] or r["items"] or r["services"] or r["transfers"] or r["installed"])

    def test_single_cap_stays_closed(self):
        self.put(0,CAP,FLOOR)
        with self.assertRaisesRegex(ValueError,"exterior opened"):
            analyze(self.cells)

    def test_right_front_without_item_or_clutter(self):
        self.put(1,RIGHT_FRONT,DESK[0])
        with self.assertRaisesRegex(ValueError,"right-front patch"):
            analyze(self.cells)

    def test_workbench_cannot_slide_into_left_wing(self):
        self.put(1,(16,12),0)
        self.put(1,(8,10),DESK[0])
        with self.assertRaisesRegex(ValueError,"bench moved"):
            analyze(self.cells)

    def test_no_computer_or_scene_layer(self):
        self.put(2,WORK_FACE,1538)
        with self.assertRaisesRegex(ValueError,"extra screen"):
            analyze(self.cells)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--frlg",type=Path)
    a=p.parse_args()
    if a.self_test and not unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(LabAChecks)).wasSuccessful():
        raise SystemExit(1)
    print("MAPID_ALOLA_AETHER_B2F_LAB_A_DRY_OK "+json.dumps(receipt(a.frlg),sort_keys=True))
