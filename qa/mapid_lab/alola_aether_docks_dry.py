"""Aether Paradise B1F: authored dry circulation only, with sealed lift/ferry."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import unittest

from alola_hano_dry_seam import EXPECTED as HANO_SHA, receipt as hano_receipt
from alola_heahea_dimensional_lab_vestibule import ATLAS_SHA, FLOOR, TABLES, WALL, WALL_TOP
from alola_iki_stage import HERE, need
from alola_trainers_school import rectangle
from alola_verdant_trial_gallery import distances
from galar_postwick_pilot import dry_cells, loads, map_bytes, safe_file, table_values
from registry import parse, validate

W,H=SIZE=(52,34)
RESERVATIONS={6088:"aether_paradise_docks",6089:"aether_paradise_conservation",6090:"aether_paradise_labs"}
DOCKS=6088
WEST,WEST_CAP=(1,25),(0,25)
MEETING=(18,22)
LIFT,LIFT_CAP=(29,5),(29,4)
EAST,EAST_CAP=(47,19),(50,19)
SOUTH=(22,29)
DECK=(1,24,13,27)
NECK=(13,22,17,25)
AREAS=(DECK,NECK,(16,12,43,26),(25,8,33,12),(24,5,34,9),(42,16,49,22),(19,25,24,30))
DIVIDERS=((21,16,23,20),(34,16,37,20))
GRID=rectangle((0,0,W-1,H-1))
RIM=GRID-rectangle((1,1,W-2,H-2))


def reservations():
    reg=parse((HERE/"extended_registry.json").read_bytes())
    index=validate(reg)
    rows=json.loads((HERE/"alola_lab_candidate.json").read_text(encoding="utf-8"))["maps"]
    for n,name in RESERVATIONS.items():
        key="alola:usum:"+name
        candidates=[r for r in rows if r["id"]==n or r["key"]==key]
        need(index.get(n)==key and reg["maps"][key]["state"]=="reserved" and len(candidates)==1 and
             (candidates[0]["key"],candidates[0]["id"],candidates[0]["state"])==(key,n,"reference_only"),
             "B1F, conservation and secret labs must remain separate inactive references")


def shape():
    div=set().union(*(rectangle(box) for box in DIVIDERS))
    covered=set().union(*(rectangle(box) for box in AREAS))
    need(div<=covered and not covered&RIM,"dock geometry overlaps map boundary")
    floor=covered-div
    # Wall caps face the named north lift and the west landing, but are never removed.
    tops={p for p in GRID-floor if (p[0],p[1]+1) in floor and p!=WEST_CAP}
    return floor,div,tops


def build():
    floor,_div,tops=shape()
    g=[FLOOR if (x,y) in floor else WALL_TOP if (x,y) in tops else WALL
       for y in range(H) for x in range(W)]
    return g+[0]*(2*W*H)


def review(cells):
    floor,div,tops=shape()
    p=lambda q:cells[q[0]+W*q[1]]
    need(len(cells)==3*W*H and not any(cells[W*H:]),"extra object, event-like furniture or terrain layer")
    need(all(p(q) in (WALL,WALL_TOP) for q in RIM|{WEST_CAP,LIFT_CAP,EAST_CAP}),
         "ferry landing, lift, future loading wing or outer boundary was opened")
    need({q for q in GRID if p(q)==FLOOR}==floor and
         {q for q in GRID if p(q)==WALL_TOP}==tops and
         {q for q in GRID if p(q)==WALL}==GRID-floor-tops,"dry cargo partitions or floor changed")
    out=distances(WEST,floor)
    points=(MEETING,LIFT,EAST,SOUTH)
    need(out.keys()==floor and all(out[q]==distances(q,floor)[WEST] for q in points),
         "dock circulation lost an approach or its return")
    no_neck=distances(WEST,floor-{(14,y) for y in range(22,26)})
    need(not set(points)&no_neck.keys() and rectangle(DECK)<=no_neck.keys(),
         "landside bypass or west staging deck no longer independent")
    return floor,tuple(out[q] for q in points),len(div)


def palette(source,cells,floor):
    source=source.resolve(strict=True)
    read=lambda name,limit:safe_file(source,name,limit)
    infos=loads(read("Data/MapInfos.rxdata",4_000_000))
    need(not set(RESERVATIONS)&infos.keys() and not any(
         (source/f"Data/Map{n}.rxdata").exists() for n in RESERVATIONS),"real Kanto input has foreign Alola maps")
    lab,house=(loads(read(f"Data/Map{n:03}.rxdata",4_000_000)).attrs for n in (6,7))
    pid=lab["@tileset_id"]
    t=loads(read("Data/Tilesets.rxdata",8_000_000))[pid].attrs
    art=read("Graphics/Tilesets/Interior general.png",134214)
    need(pid==house["@tileset_id"]==t["@id"] and t["@tileset_name"]==b"Interior general" and
         len(art)==134214 and sha256(art).hexdigest()==ATLAS_SHA and
         all(sha256(t[k].data).hexdigest()==v for k,v in TABLES.items()),
         "exact Kanto Interior General files changed")
    used=set(cells)-{0}
    lab_tiles,home_tiles=(set(table_values(room["@data"])[1]) for room in (lab,house))
    need(used=={WALL,WALL_TOP,FLOOR} and used<=lab_tiles|home_tiles and
         dry_cells(W,H,cells,table_values(t["@passages"])[1])==floor,
         "used tiles or collision differ from actual Kanto palette")
    return pid


def receipt(source=None,cells=None):
    reservations()
    cells=build() if cells is None else cells
    floor,steps,divider=review(cells)
    earlier=hano_receipt()
    need(earlier["strict_closed_map_sha256"]==HANO_SHA and not earlier["active_connections"],
         "separate Hano resort and beach changed")
    slot=palette(source,cells,floor) if source else 2
    raw=map_bytes(W,H,cells,slot)
    m=loads(raw)
    a=m.attrs
    need(m.name=="RPG::Map" and (a["@width"],a["@height"],a["@tileset_id"])==(W,H,slot) and
         table_values(a["@data"])[1]==tuple(cells) and a["@events"]=={} and
         a["@encounter_list"]==[] and not a["@autoplay_bgm"] and not a["@autoplay_bgs"],
         "B1F design leaked active events, encounters or audio")
    return {"reference":DOCKS,"size":SIZE,"dry_connected":len(floor),
            "steps_each_way_meeting_lift_east_south":steps,"dry_cargo_divider_cells":divider,
            "sealed_faces":{"west_landing":WEST_CAP,"north_lift":LIFT_CAP,"east_wing":EAST_CAP},
            "palette_checked_cells":W*H if source else 0,"hano_preserved":True,
            "other_aether_floors_built":False,"story":False,"ferry":False,"elevator":False,
            "events":0,"new_ids":0,"transfers":0,"installed":False,"native":False,
            "sha256":sha256(raw).hexdigest()}


class DocksChecks(unittest.TestCase):
    def setUp(self):
        self.cells=build()

    def put(self,p,t,z=0):
        self.cells[p[0]+W*p[1]+z*W*H]=t

    def test_west_landing_and_north_lift(self):
        r=receipt(cells=self.cells)
        self.assertEqual(r["steps_each_way_meeting_lift_east_south"],(20,48,52,25))
        self.assertEqual((r["dry_connected"],r["dry_cargo_divider_cells"]),(586,35))
        self.assertTrue(r["hano_preserved"])
        self.assertFalse(r["ferry"] or r["elevator"] or r["other_aether_floors_built"] or
                         r["story"] or r["events"] or r["transfers"] or r["new_ids"] or r["installed"])

    def test_no_face_opens(self):
        for face in (WEST_CAP,LIFT_CAP,EAST_CAP):
            with self.subTest(face=face):
                self.cells=build()
                self.put(face,FLOOR)
                with self.assertRaisesRegex(ValueError,"was opened"):
                    review(self.cells)

    def test_no_new_landside_bypass(self):
        self.put((14,26),FLOOR)
        with self.assertRaisesRegex(ValueError,"partitions or floor"):
            review(self.cells)

    def test_no_removed_cargo_walls(self):
        self.put((22,19),FLOOR)
        with self.assertRaisesRegex(ValueError,"partitions or floor"):
            review(self.cells)

    def test_no_ferry_or_actors_drawn_as_objects(self):
        self.put(WEST,1538,z=1)
        with self.assertRaisesRegex(ValueError,"extra object"):
            review(self.cells)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--frlg",type=Path)
    a=p.parse_args()
    if a.self_test and not unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(DocksChecks)).wasSuccessful():
        raise SystemExit(1)
    print("MAPID_ALOLA_AETHER_DOCKS_DRY_OK "+json.dumps(receipt(a.frlg),sort_keys=True))
