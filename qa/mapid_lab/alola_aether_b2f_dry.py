"""Aether B2F dry elevator room: the separate east hallway stays sealed."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import unittest

from alola_aether_conservation_dry import DOCKS_SHA_DRY, DOCKS_SHA_SOURCE
from alola_aether_entrance_1f_dry import GARDEN_SHA, receipt as lobby_receipt
from alola_aether_docks_dry import reservations
from alola_heahea_dimensional_lab_vestibule import ATLAS_SHA, FLOOR, TABLES, WALL, WALL_TOP
from alola_iki_stage import need
from alola_trainers_school import rectangle
from alola_verdant_trial_gallery import distances
from galar_postwick_pilot import dry_cells, loads, map_bytes, safe_file, table_values

W,H=SIZE=(42,26)
ID=6090
LOBBY_SHA_SYNTHETIC="399a8a7aa1ca3b4f323b399845d4ffb46b078029d1c627195cae3e4461b3876e"
LOBBY_SHA_SOURCE="e516b0e2f5b8df0d3bd25acda04f430572381c3badc9ca150b5997c72bc7d789"
GRID=rectangle((0,0,W-1,H-1))
RIM=GRID-rectangle((1,1,W-2,H-2))
LANDING,LIFT_FACE=(13,11),(13,10)
EAST_STAND,EAST_CAP=(40,13),(41,13)
POINTS=(EAST_STAND,(5,12),(18,22),(19,11))
ELEVATOR_VOLUME=rectangle((10,8,15,10))
PARTITIONS=rectangle((21,7,26,9))|rectangle((18,16,22,17))
ROOM=rectangle((6,5,30,20))|rectangle((4,11,6,14))|rectangle((12,20,24,23))
APPROACH=rectangle((28,12,40,14))


def geometry():
    floor=ROOM|APPROACH
    blockers=ELEVATOR_VOLUME|PARTITIONS
    need(blockers<=ROOM and not floor&RIM and LIFT_FACE in blockers and EAST_CAP in RIM,"invalid B2F structural caps")
    floor-=blockers
    walls=GRID-floor
    tops={p for p in walls if (p[0],p[1]+1) in floor}
    return floor,walls,tops


def build():
    floor,_walls,tops=geometry()
    return [FLOOR if (x,y) in floor else WALL_TOP if (x,y) in tops else WALL
            for y in range(H) for x in range(W)]+[0]*(2*W*H)


def analyze(cells):
    need(len(cells)==3*W*H and not any(cells[W*H:]),"extra actor, terminal or object layer")
    at=lambda p:cells[p[0]+W*p[1]]
    floor,walls,tops=geometry()
    need(all(at(p) in (WALL,WALL_TOP) for p in RIM|{LIFT_FACE,EAST_CAP}),"lift or lab hallway began to open")
    need({p for p in GRID if at(p)==FLOOR}==floor and
         {p for p in GRID if at(p)==WALL_TOP}==tops and
         {p for p in GRID if at(p)==WALL}==walls-tops,"dry B2F runner or partitions changed")
    out=distances(LANDING,floor)
    need(out.keys()==floor and all(out[p]==distances(p,floor)[LANDING] for p in POINTS),
         "B2F east approach or dry room disconnected")
    cut=distances(LANDING,floor-rectangle((31,12,31,14)))
    need(EAST_STAND not in cut and all(p in cut for p in POINTS[1:]),
         "unexpected bypass to the separate lab hallway")
    return floor,tuple(out[q] for q in POINTS)


def palette(source,cells,floor):
    source=source.resolve(strict=True)
    read=lambda path,limit:safe_file(source,path,limit)
    index=loads(read("Data/MapInfos.rxdata",4_000_000))
    need(not {6088,6089,ID}&index.keys() and not any(
        (source/f"Data/Map{n}.rxdata").exists() for n in (6088,6089,ID)),
         "an Aether map was already present in the Kanto input")
    oak,house=(loads(read(f"Data/Map{n:03}.rxdata",4_000_000)).attrs for n in (6,7))
    slot=oak["@tileset_id"]
    t=loads(read("Data/Tilesets.rxdata",8_000_000))[slot].attrs
    art=read("Graphics/Tilesets/Interior general.png",134214)
    need(slot==house["@tileset_id"]==t["@id"] and t["@tileset_name"]==b"Interior general" and
         len(art)==134214 and sha256(art).hexdigest()==ATLAS_SHA and
         all(sha256(t[k].data).hexdigest()==v for k,v in TABLES.items()),"original Kanto maps/art/masks differ")
    usage=set(table_values(oak["@data"])[1])|set(table_values(house["@data"])[1])
    need(set(cells)-{0}=={FLOOR,WALL,WALL_TOP} and set(cells)-{0}<=usage and
         dry_cells(W,H,cells,table_values(t["@passages"])[1])==floor,
         "the dry basement tiles or collision do not match the original Kanto palette")
    return slot


def receipt(source=None,cells=None):
    reservations()
    cells=build() if cells is None else cells
    floor,steps=analyze(cells)
    slot=palette(source,cells,floor) if source else 2
    previous=lobby_receipt(source)
    need(previous["sha256"]==(LOBBY_SHA_SOURCE if source else LOBBY_SHA_SYNTHETIC) and
         previous["b1f_sha256"]==(DOCKS_SHA_SOURCE if source else DOCKS_SHA_DRY) and
         previous["conservation_2f_sha256"]==GARDEN_SHA and previous["map_id"] is None and
         not (previous["active_lift"] or previous["transfers"]),
         "the existing three Aether fixtures or their seals changed")
    raw=map_bytes(W,H,cells,slot)
    m=loads(raw)
    a=m.attrs
    need(m.name=="RPG::Map" and (a["@width"],a["@height"],a["@tileset_id"])==(W,H,slot) and
         table_values(a["@data"])[1]==tuple(cells) and a["@events"]=={} and
         a["@encounter_list"]==[] and not a["@autoplay_bgm"] and not a["@autoplay_bgs"],
         "B2F source-only geometry acquired active state")
    return {"catalog_reference":ID,"floor":"B2F","map_id_allocated":False,
            "size":SIZE,"dry_connected":len(floor),"steps_each_way_east_west_south_room":steps,
            "sealed_lift_face":LIFT_FACE,"sealed_east_hallway_face":EAST_CAP,
            "lab_hallway_built":False,"secret_lab_a_built":False,"secret_lab_b_built":False,
            "b1f_sha256":previous["b1f_sha256"],"lobby_1f_sha256":previous["sha256"],
            "conservation_2f_sha256":previous["conservation_2f_sha256"],
            "verified_kanto_cells":W*H if source else 0,"events":0,"transfers":0,
            "new_ids":0,"actors":0,"installed":False,"native":False,"sha256":sha256(raw).hexdigest()}


class B2FChecks(unittest.TestCase):
    def setUp(self):
        self.cells=build()

    def put(self,z,p,t):
        self.cells[p[0]+W*p[1]+z*W*H]=t

    def test_lift_to_east_dry_approach_no_further(self):
        r=receipt(cells=self.cells)
        self.assertEqual((r["dry_connected"],r["steps_each_way_east_west_south_room"]),(431,(29,9,16,6)))
        self.assertEqual((r["catalog_reference"],r["floor"]),(6090,"B2F"))
        self.assertEqual(r["lobby_1f_sha256"],LOBBY_SHA_SYNTHETIC)
        self.assertFalse(r["lab_hallway_built"] or r["secret_lab_a_built"] or r["secret_lab_b_built"] or
                         r["map_id_allocated"] or r["transfers"] or r["events"] or r["installed"])

    def test_elevator_and_east_hall_remain_closed(self):
        for p in (LIFT_FACE,EAST_CAP):
            self.cells=build()
            self.put(0,p,FLOOR)
            with self.assertRaisesRegex(ValueError,"began to open"):
                analyze(self.cells)

    def test_no_extra_hall_lane(self):
        self.put(0,(34,11),FLOOR)
        with self.assertRaisesRegex(ValueError,"runner or partitions"):
            analyze(self.cells)

    def test_no_shaft_or_partitions_removed(self):
        self.put(0,(22,8),FLOOR)
        with self.assertRaisesRegex(ValueError,"runner or partitions"):
            analyze(self.cells)

    def test_no_terminal_or_scene_art(self):
        self.put(1,LANDING,1538)
        with self.assertRaisesRegex(ValueError,"terminal or object"):
            analyze(self.cells)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--frlg",type=Path)
    a=p.parse_args()
    if a.self_test and not unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(B2FChecks)).wasSuccessful():
        raise SystemExit(1)
    print("MAPID_ALOLA_AETHER_B2F_DRY_OK "+json.dumps(receipt(a.frlg),sort_keys=True))
