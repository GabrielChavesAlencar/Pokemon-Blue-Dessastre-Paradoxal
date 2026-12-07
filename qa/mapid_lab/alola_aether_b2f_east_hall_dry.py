"""Detached Aether B2F east hallway: side Lab A, terminal Lab B, all sealed."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import unittest

from alola_aether_b2f_dry import receipt as landing_receipt
from alola_aether_docks_dry import reservations
from alola_heahea_dimensional_lab_vestibule import ATLAS_SHA, FLOOR, TABLES, WALL, WALL_TOP
from alola_iki_stage import need
from alola_trainers_school import rectangle
from alola_verdant_trial_gallery import distances
from galar_postwick_pilot import dry_cells, loads, map_bytes, safe_file, table_values

W,H=SIZE=(47,21)
GRID=rectangle((0,0,W-1,H-1))
RIM=GRID-rectangle((1,1,W-2,H-2))
WEST,WEST_CAP=(1,13),(0,13)
LAB_A,A_CAP=(17,4),(17,3)
LAB_B,B_CAP=(45,12),(46,12)
A_JUNCTION=(17,13)
SPINE=((1,12,8,14),(8,11,35,15),(34,10,45,14))
SIDE_A=((13,6,21,11),(15,4,19,6))
A_RECESS=rectangle((13,4,21,10))
LANDING_DRY="493a39b8170daf8429eb9ac1cf9ca73a2d02f216dd8cc3153249081e9e33f7c7"
LANDING_KANTO="f56418e94efaf60159c7c49cb30d504e2e7235e5a6ffacc1917fbb3b9c94df53"
CAPS=(WEST_CAP,A_CAP,B_CAP)


def shape():
    dry=set().union(*(rectangle(box) for box in SPINE+SIDE_A))
    solid=GRID-dry
    need(not dry&RIM and set(CAPS)<=solid and RIM>=set((WEST_CAP,B_CAP)),
         "waiting faces must remain solid")
    # Northern fronts use the stock upper wall graphic. East and west ends are
    # sealed side faces only, not new graphics or event doors.
    tops={p for p in solid if (p[0],p[1]+1) in dry}
    return dry,solid,tops


def build():
    dry,_solid,tops=shape()
    ground=[FLOOR if (x,y) in dry else WALL_TOP if (x,y) in tops else WALL
            for y in range(H) for x in range(W)]
    return ground+[0]*(2*W*H)


def analyze(cells):
    need(len(cells)==3*W*H and not any(cells[W*H:]),"unexpected object, actor or auxiliary layer")
    at=lambda q:cells[q[0]+W*q[1]]
    dry,solid,tops=shape()
    need(all(at(p) in (WALL,WALL_TOP) for p in RIM|set(CAPS)),
         "a west, A, B or perimeter face opened")
    need({p for p in GRID if at(p)==FLOOR}==dry and
         {p for p in GRID if at(p)==WALL_TOP}==tops and
         {p for p in GRID if at(p)==WALL}==solid-tops,"hallway path, side recess or terminal changed")
    walked=distances(WEST,dry)
    need(walked.keys()==dry and all(walked[p]==distances(p,dry)[WEST] for p in (LAB_A,LAB_B,A_JUNCTION)),
         "one of the two laboratory contacts lost its dry return")
    # A is the earlier optional side recess. B terminates the main east run.
    direct=distances(WEST,dry-A_RECESS)
    early=distances(WEST,dry-rectangle((31,11,31,15)))
    need(LAB_A not in direct and direct.get(LAB_B)==walked[LAB_B] and
         LAB_A in early and LAB_B not in early and
         walked[A_JUNCTION] < walked[LAB_A] < walked[LAB_B],
         "route swaps the first side bay and far end or incorrectly requires entering A")
    return dry,(walked[LAB_A],walked[LAB_B],walked[A_JUNCTION])


def palette(source,cells,dry):
    source=source.resolve(strict=True)
    read=lambda path,limit:safe_file(source,path,limit)
    index=loads(read("Data/MapInfos.rxdata",4_000_000))
    need(not {6088,6089,6090}&index.keys() and not any(
         (source/f"Data/Map{n}.rxdata").exists() for n in (6088,6089,6090)),
         "original donor unexpectedly contains Aether maps")
    oak,home=(loads(read(f"Data/Map{n:03}.rxdata",4_000_000)).attrs for n in (6,7))
    slot=oak["@tileset_id"]
    data=loads(read("Data/Tilesets.rxdata",8_000_000))[slot].attrs
    art=read("Graphics/Tilesets/Interior general.png",134214)
    need(slot==home["@tileset_id"]==data["@id"] and data["@tileset_name"]==b"Interior general"
         and len(art)==134214 and sha256(art).hexdigest()==ATLAS_SHA and
         all(sha256(data[k].data).hexdigest()==v for k,v in TABLES.items()),
         "the original Kanto art/tables do not match")
    usage=set(table_values(oak["@data"])[1])|set(table_values(home["@data"])[1])
    need(set(cells)-{0}=={FLOOR,WALL,WALL_TOP} and set(cells)-{0}<=usage and
         dry_cells(W,H,cells,table_values(data["@passages"])[1])==dry,
         "this corridor uses a nonoriginal Kanto tile or collision")
    return slot


def receipt(source=None,cells=None):
    reservations()
    cells=build() if cells is None else cells
    dry,steps=analyze(cells)
    slot=palette(source,cells,dry) if source else 2
    landing=landing_receipt(source)
    need(landing["sha256"]==(LANDING_KANTO if source else LANDING_DRY) and
         landing["sealed_east_hallway_face"]==(41,13) and
         not (landing["transfers"] or landing["lab_hallway_built"] or landing["new_ids"]),
         "6090 existing landing changed or an east transfer was added")
    raw=map_bytes(W,H,cells,slot)
    m=loads(raw)
    a=m.attrs
    need(m.name=="RPG::Map" and (a["@width"],a["@height"],a["@tileset_id"])==(W,H,slot) and
         table_values(a["@data"])[1]==tuple(cells) and a["@events"]=={} and
         a["@encounter_list"]==[] and not a["@autoplay_bgm"] and not a["@autoplay_bgs"],
         "closed hallway gained story/encounters or tile drift")
    return {"parent_reference":6090,"hallway_map_id":None,"size":SIZE,"walkable":len(dry),
            "steps_each_way_lab_a_lab_b_side_branch":steps,
            "door_role_order":["side_lab_a","terminal_east_lab_b"],"caps_still_closed":CAPS,
            "tiles_audited":W*H if source else 0,"prior_landing_sha256":landing["sha256"],
            "lab_a_interior":False,"lab_b_interior":False,"events":0,"transfers":0,"new_ids":0,
            "installed":False,"native":False,"services":0,"sha256":sha256(raw).hexdigest()}


class EastHallChecks(unittest.TestCase):
    def setUp(self):
        self.cells=build()

    def put(self,z,p,t):
        self.cells[p[0]+W*p[1]+z*W*H]=t

    def test_side_a_then_end_b_without_entering_a(self):
        r=receipt(cells=self.cells)
        self.assertEqual((r["walkable"],r["steps_each_way_lab_a_lab_b_side_branch"]),(268,(25,45,16)))
        self.assertEqual(r["door_role_order"],["side_lab_a","terminal_east_lab_b"])
        self.assertEqual(r["prior_landing_sha256"],LANDING_DRY)
        self.assertIsNone(r["hallway_map_id"])
        self.assertFalse(r["transfers"] or r["events"] or r["lab_a_interior"] or r["lab_b_interior"] or r["installed"])

    def test_refuse_any_open_contact(self):
        for cap in CAPS:
            self.cells=build()
            self.put(0,cap,FLOOR)
            with self.assertRaisesRegex(ValueError,"face opened"):
                analyze(self.cells)

    def test_near_a_and_far_b_are_not_interchangeable(self):
        for p in (LAB_A,LAB_B):
            self.cells=build()
            self.put(0,p,WALL)
            with self.assertRaisesRegex(ValueError,"side recess or terminal"):
                analyze(self.cells)

    def test_no_third_route_around_east_hall(self):
        self.put(0,(32,10),FLOOR)
        with self.assertRaisesRegex(ValueError,"side recess or terminal"):
            analyze(self.cells)

    def test_no_battle_sign_or_terminal_object(self):
        self.put(1,A_JUNCTION,1538)
        with self.assertRaisesRegex(ValueError,"actor or auxiliary"):
            analyze(self.cells)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--frlg",type=Path)
    a=p.parse_args()
    if a.self_test and not unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(EastHallChecks)).wasSuccessful():
        raise SystemExit(1)
    print("MAPID_ALOLA_AETHER_B2F_EAST_HALL_DRY_OK "+json.dumps(receipt(a.frlg),sort_keys=True))
