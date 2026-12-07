"""Author the dry northern Diglett's Tunnel approach on Akala, not Kanto Diglett's Cave."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import unittest

from alola_iki_stage import HERE, need
from alola_heahea_beach_dry import receipt as beach_receipt
import alola_verdant_trial_gallery as cave
from alola_verdant_trial_gallery import distances
from alola_trainers_school import rectangle
from registry import parse, validate

SIZE=(44,34)
IDS={"digletts_tunnel":6050,"heahea_city":6002}
ENTRY,ENTRY_CAP=(13,1),(13,0)
RAMP_BASE,RAMP_TOP=(26,16),(26,13)
RAMP_BAND=(25,13,27,16)
HIGH_VIEW,LOW_VIEW=(34,10),(13,25)
SIDE_RECESS,SIDE_FACE=(31,25),(32,25)
BASE=((10,1,16,4),(12,4,14,9),(13,7,27,10),(23,9,28,12),
      (26,7,35,11),(31,8,36,13),(RAMP_BAND),(23,17,28,23),(16,21,26,26),
      (11,23,17,28),(9,24,13,28),(27,22,31,27))
CUT=((25,17,27,17),(25,12,27,12))
RECESS_WALL={(31,24),(32,24),(32,25),(32,26),(31,26)}
UPPER_COLUMN=(30,8,31,9)
LOWER_COLUMN=(19,23,20,24)
SLOT=6
FLOOR,RIM,ROCK,RECESS=(610,494,557,565)
BEACH_SHA="c07992cfe4705426a35ed61f61a177340736ffb1b3dde33cd8950fd80469ecc3"


def reservations():
    reg=parse((HERE/"extended_registry.json").read_bytes())
    owner=validate(reg)
    candidates=json.loads((HERE/"alola_lab_candidate.json").read_text(encoding="utf-8"))["maps"]
    for name,n in IDS.items():
        key="alola:usum:"+name
        entries=[r for r in candidates if r["key"]==key or r["id"]==n]
        need(owner.get(n)==key and reg["maps"][key]["state"]=="reserved" and len(entries)==1 and
             (entries[0]["id"],entries[0]["key"],entries[0]["state"])==(n,key,"reference_only"),
             "Heahea and Alola Diglett's Tunnel must remain distinct references")


def geometry():
    w,h=SIZE
    full=rectangle((0,0,w-1,h-1))
    rim=full-rectangle((1,1,w-2,h-2))
    columns=rectangle(UPPER_COLUMN)|rectangle(LOWER_COLUMN)
    solid=columns|RECESS_WALL
    # The two sections narrow to a single corridor. The proof does not mark
    # elevation, staircase art, ledge jumping, or a live ability as implemented.
    floor=(set().union(*(rectangle(r) for r in BASE),*(rectangle(r) for r in CUT)))-solid
    need(not (rim&floor or rim&solid or columns&RECESS_WALL) and
         {ENTRY,RAMP_BASE,RAMP_TOP,HIGH_VIEW,LOW_VIEW,SIDE_RECESS}<=floor,
         "authored approach or corridor drifted")
    return full,rim,floor,columns,solid


def build():
    w,h=SIZE
    full,rim,floor,columns,solid=geometry()
    ground=[RIM if p in rim else FLOOR if p in floor else RECESS if p in solid else ROCK
            for y in range(h) for x in range(w) for p in ((x,y),)]
    return ground+[0]*(w*h*2)


def verify(cells):
    w,h=SIZE
    full,rim,floor,columns,solid=geometry()
    p=lambda q:cells[q[0]+w*q[1]]
    need(len(cells)==w*h*3 and not any(cells[w*h:]),"unapproved third layer")
    need(ENTRY_CAP in rim and all(p(q)==RIM for q in rim),"north mouth or outside rim opened")
    need(p(SIDE_FACE)==RECESS and (SIDE_RECESS[0]+1,SIDE_RECESS[1])==SIDE_FACE,
         "an inert side rock face was opened")
    need({q for q in full if p(q)==FLOOR}==floor and {q for q in full if p(q)==RECESS}==solid and
         all(p(q)==ROCK for q in full-rim-floor-solid),"dry tunnel wall or rock shelf changed")
    d=distances(ENTRY,floor)
    need(d.keys()==floor,"dry northern chamber has an isolated pocket")
    narrow=rectangle(RAMP_BAND)
    disconnected=distances(ENTRY,floor-narrow)
    need(HIGH_VIEW in disconnected and {LOW_VIEW,SIDE_RECESS}.isdisjoint(disconnected),
         "a side bypass now skips the narrow divide between galleries")
    need(all(d[q]==distances(q,floor)[ENTRY] for q in (HIGH_VIEW,LOW_VIEW,SIDE_RECESS)) and
         d[HIGH_VIEW]<d[LOW_VIEW] and d[RAMP_TOP]<d[RAMP_BASE],
         "the two sections are not traversable in the authored order")
    return floor,(d[HIGH_VIEW],d[LOW_VIEW],d[SIDE_RECESS]),len(narrow),len(columns)


def receipt(source=None,cells=None):
    reservations()
    cells=build() if cells is None else cells
    floor,steps,narrow,columns=verify(cells)
    if source is not None:
        passages,prio,tags=cave.verified_native_tables(source)
        need(all((passages[i],prio[i],tags[i])==cave.ROLES[i] for i in (FLOOR,RIM,ROCK,RECESS)) and
             cave.dry_cells(*SIZE,cells,passages)==floor,"Kanto Caves roles or actual collision mask changed")
    raw=cave.map_bytes(*SIZE,cells,SLOT)
    a=cave.loads(raw).attrs
    need(a["@tileset_id"]==SLOT and cave.table_values(a["@data"])[1]==tuple(cells) and
         a["@events"]=={} and a["@encounter_list"]==[] and not a["@autoplay_bgm"] and not a["@autoplay_bgs"],
         "northern approach must not allocate a game actor or script")
    prior=beach_receipt()
    need(prior["sha256"]==BEACH_SHA and prior["city_preserved"] and not prior["transfers"],
         "Heahea exterior or its preceding beach was modified")
    return {"reference":6050,"size":SIZE,"dry_connected":len(floor),
            "dry_neck_cells":narrow,"column_cells":columns,"from_north_to_views_and_recess_steps_each_way":steps,
            "heahea_preserved":True,"palette_cells_audited":SIZE[0]*SIZE[1] if source else 0,
            "southern_exit_authored":False,"rock_breaking":False,"team_skull":False,
            "events":0,"transfers":0,"new_ids":0,"native":False,"installed":False,"sha256":sha256(raw).hexdigest()}


class NorthTunnelChecks(unittest.TestCase):
    def setUp(self):
        self.cells=build()

    def put(self,p,t):
        self.cells[p[0]+SIZE[0]*p[1]]=t

    def test_north_only_terrain(self):
        r=receipt(cells=self.cells)
        self.assertEqual((r["dry_neck_cells"],r["column_cells"],r["dry_connected"]),(12,8,332))
        self.assertEqual(r["from_north_to_views_and_recess_steps_each_way"],(30,48,42))
        self.assertTrue(r["heahea_preserved"])
        self.assertFalse(r["southern_exit_authored"] or r["rock_breaking"] or r["team_skull"] or r["transfers"])

    def test_not_a_live_city_warp(self):
        self.put(ENTRY_CAP,FLOOR)
        with self.assertRaisesRegex(ValueError,"north mouth"):
            verify(self.cells)

    def test_no_future_hidden_item_pocket(self):
        self.put(SIDE_FACE,FLOOR)
        with self.assertRaisesRegex(ValueError,"side rock"):
            verify(self.cells)

    def test_no_flattened_separation_between_galleries(self):
        self.put((21,14),FLOOR)
        with self.assertRaisesRegex(ValueError,"wall"):
            verify(self.cells)

    def test_no_fake_south_exit(self):
        self.put((25,33),FLOOR)
        with self.assertRaisesRegex(ValueError,"outer|outside"):
            verify(self.cells)


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--frlg",type=Path)
    parser.add_argument("--self-test",action="store_true")
    a=parser.parse_args()
    if a.self_test and not unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(NorthTunnelChecks)).wasSuccessful():
        raise SystemExit(1)
    print("MAPID_ALOLA_DIGLETT_NORTH_DRY_OK "+json.dumps(receipt(a.frlg),sort_keys=True))
