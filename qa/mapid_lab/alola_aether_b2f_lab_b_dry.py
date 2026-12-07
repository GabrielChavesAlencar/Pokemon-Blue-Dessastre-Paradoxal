"""Detached Aether Secret Lab B dry room: only static shelves and a desk."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import unittest

from alola_aether_b2f_east_hall_dry import receipt as corridor_receipt
from alola_aether_docks_dry import reservations
from alola_heahea_dimensional_lab_vestibule import ATLAS_SHA, DESK, FLOOR, TABLES, WALL, WALL_TOP
from alola_iki_stage import need
from alola_trainers_school import rectangle
from alola_verdant_trial_gallery import distances
from galar_postwick_pilot import dry_cells, loads, map_bytes, safe_file, table_values

W,H=SIZE=(30,22)
GRID=rectangle((0,0,W-1,H-1))
RIM=GRID-rectangle((1,1,W-2,H-2))
ENTRY,CAP=(10,20),(10,21)
MEETING=(17,10)
SHELF_APPROACH=(23,5)
DESK_APPROACH=(23,16)
SHELVES=rectangle((20,4,25,4))
WORK_DESK=rectangle((22,15,25,15))
ARCH_CUTS=rectangle((3,3,5,5))|rectangle((23,17,26,18))
SHELF_TILES=(1515,1516,1517)
HALL_SOURCE="2ccda2a474e6f24e04c7d3ea4efcbf1c1be99d0fadeac818ede7e09e6f8e73ca"
HALL_QA="4118177345018ff0809072b720771ede27b24a34094c55269b67f7ccd91c7492"
LANDING_SOURCE="f56418e94efaf60159c7c49cb30d504e2e7235e5a6ffacc1917fbb3b9c94df53"
LANDING_QA="493a39b8170daf8429eb9ac1cf9ca73a2d02f216dd8cc3153249081e9e33f7c7"


def features():
    room=(rectangle((3,3,26,18))|rectangle((9,17,12,20)))-ARCH_CUTS
    needed={ENTRY,MEETING,SHELF_APPROACH,DESK_APPROACH}
    exact_props={**{p:SHELF_TILES[(p[0]-20)%3] for p in SHELVES},
                 **{p:DESK[p[0]%2] for p in WORK_DESK}}
    solid=GRID-room
    tops={p for p in solid if (p[0],p[1]+1) in room}
    dry=room-exact_props.keys()
    need(not room&RIM and CAP in RIM and exact_props.keys()<=room and needed<=dry and
         not SHELVES&WORK_DESK and SHELF_APPROACH[1]<MEETING[1]<DESK_APPROACH[1],
         "the one sealed threshold or distinct right-side furnishings changed")
    return room,solid,tops,exact_props,dry


def build():
    room,_,tops,props,_=features()
    ground=[FLOOR if (x,y) in room else WALL_TOP if (x,y) in tops else WALL
            for y in range(H) for x in range(W)]
    fixtures=[props.get((x,y),0) for y in range(H) for x in range(W)]
    return ground+fixtures+[0]*(W*H)


def analyze(cells):
    need(len(cells)==3*W*H and not any(cells[2*W*H:]),"a service, screen sprite or extra layer was added")
    at=lambda z,p:cells[p[0]+W*p[1]+z*W*H]
    room,solid,tops,props,dry=features()
    need(all(at(0,p) in (WALL,WALL_TOP) for p in RIM|{CAP}),"the single entrance or a hidden exit opened")
    need({p for p in GRID if at(0,p)==FLOOR}==room and
         {p for p in GRID if at(0,p)==WALL_TOP}==tops and
         {p for p in GRID if at(0,p)==WALL}==solid-tops,"room footprint or its circulation moved")
    need({p:at(1,p) for p in GRID if at(1,p)}==props,"north shelf and south desk must stay distinct and inert")
    walking=distances(ENTRY,dry)
    stops=(SHELF_APPROACH,DESK_APPROACH,MEETING)
    need(walking.keys()==dry and all(walking[p]==distances(p,dry)[ENTRY] for p in stops) and
         not (SHELVES|WORK_DESK)&walking.keys(),"this laboratory lost access or can be walked through a fixture")
    return dry,tuple(walking[q] for q in stops)


def palette(source,cells,dry):
    source=source.resolve(strict=True)
    read=lambda path,limit:safe_file(source,path,limit)
    index=loads(read("Data/MapInfos.rxdata",4_000_000))
    need(not {6088,6089,6090}&index.keys(),"Kanto source already has Aether")
    oak,house=(loads(read(f"Data/Map{n:03}.rxdata",4_000_000)).attrs for n in (6,7))
    slot=oak["@tileset_id"]
    t=loads(read("Data/Tilesets.rxdata",8_000_000))[slot].attrs
    art=read("Graphics/Tilesets/Interior general.png",134214)
    need(slot==house["@tileset_id"]==t["@id"] and t["@tileset_name"]==b"Interior general" and
         len(art)==134214 and sha256(art).hexdigest()==ATLAS_SHA and
         all(sha256(t[k].data).hexdigest()==v for k,v in TABLES.items()),
         "the original Kanto Interior General palette changed")
    usage=set(table_values(oak["@data"])[1])|set(table_values(house["@data"])[1])
    used=set(cells)-{0}
    need(used=={FLOOR,WALL,WALL_TOP,*SHELF_TILES,*DESK} and used<=usage and
         dry_cells(W,H,cells,table_values(t["@passages"])[1])==dry,
         "furniture chip provenance or Kanto collision does not match")
    return slot


def receipt(source=None,cells=None):
    reservations()
    cells=build() if cells is None else cells
    dry,steps=analyze(cells)
    slot=palette(source,cells,dry) if source else 2
    corridor=corridor_receipt(source)
    need(corridor["sha256"]==(HALL_SOURCE if source else HALL_QA) and
         corridor["prior_landing_sha256"]==(LANDING_SOURCE if source else LANDING_QA) and
         corridor["hallway_map_id"] is None and corridor["caps_still_closed"]==((0,13),(17,3),(46,12)) and
         not (corridor["lab_a_interior"] or corridor["lab_b_interior"] or corridor["transfers"]),
         "the exact hallway or allocated landing/seals changed")
    mraw=map_bytes(W,H,cells,slot)
    m=loads(mraw)
    a=m.attrs
    need(m.name=="RPG::Map" and a["@tileset_id"]==slot and table_values(a["@data"])[1]==tuple(cells) and
         a["@events"]=={} and a["@encounter_list"]==[] and not a["@autoplay_bgm"] and not a["@autoplay_bgs"],
         "an inert furniture template gained live game state")
    return {"parent_reference":6090,"design_label":"detached_lab_b","registered_map_id":None,
            "size":SIZE,"walkable":len(dry),"shelf_cells":len(SHELVES),"desk_cells":len(WORK_DESK),
            "steps_each_way_shelf_desk_clear_floor":steps,"door_closed":True,"live_computer":False,"reports":0,
            "lab_a_interior":False,"corridor_sha256":corridor["sha256"],
            "independent_6090_landing_sha256":corridor["prior_landing_sha256"],
            "verified_kanto_cells":W*H if source else 0,"services":0,"events":0,"transfers":0,"new_ids":0,
            "installed":False,"native":False,"sha256":sha256(mraw).hexdigest()}


class LabBChecks(unittest.TestCase):
    def setUp(self):
        self.cells=build()

    def put(self,z,p,t):
        self.cells[p[0]+W*p[1]+z*W*H]=t

    def test_upper_right_shelf_and_lower_right_work_desk(self):
        r=receipt(cells=self.cells)
        self.assertEqual((r["walkable"],r["shelf_cells"],r["desk_cells"]),(365,6,4))
        self.assertEqual(r["steps_each_way_shelf_desk_clear_floor"],(28,17,17))
        self.assertIsNone(r["registered_map_id"])
        self.assertTrue(r["door_closed"])
        self.assertFalse(r["live_computer"] or r["reports"] or r["services"] or r["transfers"] or r["installed"])

    def test_single_door_and_hidden_exit_remain_closed(self):
        for p in (CAP,(29,13)):
            self.cells=build()
            self.put(0,p,FLOOR)
            with self.assertRaisesRegex(ValueError,"entrance or a hidden exit"):
                analyze(self.cells)

    def test_no_swapping_shelf_with_desk(self):
        self.put(1,(23,4),DESK[0])
        with self.assertRaisesRegex(ValueError,"shelf and south desk"):
            analyze(self.cells)

    def test_no_designer_scene_terminal(self):
        self.put(2,DESK_APPROACH,1538)
        with self.assertRaisesRegex(ValueError,"extra layer"):
            analyze(self.cells)

    def test_preserve_open_middle(self):
        self.put(0,MEETING,WALL)
        with self.assertRaisesRegex(ValueError,"footprint or its circulation"):
            analyze(self.cells)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--frlg",type=Path)
    a=p.parse_args()
    if a.self_test and not unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(LabBChecks)).wasSuccessful():
        raise SystemExit(1)
    print("MAPID_ALOLA_AETHER_B2F_LAB_B_DRY_OK "+json.dumps(receipt(a.frlg),sort_keys=True))
