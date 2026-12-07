"""Hano Beach dry shore, original and unmounted: no water or gameplay."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import unittest

from alola_hano_resort_dry import identities, receipt as resort_receipt
from alola_heahea_beach_dry import SAND
from alola_iki_stage import CLIFF_CAP, CLIFF_FACE, DIRT, GRASS, HOUSE, TREE, need, read
from alola_trainers_school import audit_palette, map_bytes, rectangle
from alola_verdant_trial_gallery import distances
from server.ruby_marshal import loads

W, H = SIZE = (48, 34)
GRID = rectangle((0,0,W-1,H-1))
RIM = GRID - rectangle((1,1,W-2,H-2))
WEST_CAP, WEST_STAND = (0,16), (1,16)
BOULEVARD = rectangle((1,15,10,17))
BAYS = ((9,12,44,21), (13,20,42,25), (23,24,36,29), (25,6,41,15), (32,4,38,6))
TOWER = {(34+x,9+y): t for y,row in enumerate(HOUSE) for x,t in enumerate(row)}
ROOF = {(x,9) for x in range(34,39)}
TOWER_FACE = (36,12)
LANDMARKS = ((36,5), (36,8), (36,13), (43,20), (29,28))
RESORT_SHA = "e95e69e0f3ee4c74e9da4bfd892a485dd307f612da1fb0a85bc58a40ed2f54b6"


def geometry():
    sand = set().union(*(rectangle(box) for box in BAYS)) - BOULEVARD - TOWER.keys()
    dry = sand | BOULEVARD
    # A continuous inland limit: no ocean is drawn outside the accessible shore.
    ends = {y: max(x for x, row in sand if row == y) for y in {p[1] for p in sand}}
    coast_steps = {(x,y) for y,x in ends.items()}  # sand closest to the sea
    coast = {(x+1,y):CLIFF_CAP for y,x in ends.items()}
    foam_side = {(x+2,y):CLIFF_FACE for y,x in ends.items()}
    need(not ((coast.keys()|foam_side.keys()) & (dry|TOWER.keys()|RIM)), "shore limit overlaps sand, tower, or rim")
    trees = GRID - dry - TOWER.keys() - coast.keys() - foam_side.keys()
    walls = {**dict.fromkeys(trees,TREE),**coast,**foam_side,**TOWER}
    need(walls.keys()==GRID-dry and len(coast_steps)==26,"incomplete shoreline")
    return dry,sand,walls,coast,coast_steps


def build():
    _,sand,walls,_,_=geometry()
    layers=[[GRASS]*(W*H),[0]*(W*H),[0]*(W*H)]
    for x,y in BOULEVARD:
        layers[0][x+y*W]=DIRT
    for x,y in sand:
        layers[0][x+y*W]=SAND[(x+2*y)%4]
    for (x,y),t in walls.items():
        layers[1][x+y*W]=t
    return layers


def inspect(layers):
    g,o,u=layers
    need(len(g)==len(o)==len(u)==W*H and not any(u),"unexpected map size or top layer")
    at=lambda z,p: layers[z][p[0]+p[1]*W]
    dry,sand,walls,coast,shore=geometry()
    need(all(at(1,p)==TREE for p in RIM) and at(1,WEST_CAP)==TREE,"a boundary cap opened")
    need(all(at(1,p)==t for p,t in coast.items()),"a coastal barrier opened")
    need(at(1,TOWER_FACE)==TOWER[TOWER_FACE],"lifeguard tower is not enterable")
    need({p:at(1,p) for p in GRID if at(1,p)}==walls,"tower or collision changed")
    need(all(at(0,(x,y))==SAND[(x+2*y)%4] for x,y in sand) and
         all(at(0,p)==DIRT for p in BOULEVARD) and all(at(0,p)==GRASS for p in walls),
         "only dry Kanto sand, dirt and grass are allowed")
    reach=distances(WEST_STAND,dry)
    need(reach.keys()==dry and shore<=reach.keys() and set(LANDMARKS)<=sand,
         "a shoreline arm is cut off or a landmark is not sandy")
    # Two independent approaches around the footprint; the original northern
    # back-of-tower landmark must not rely on entering the building.
    west_turn=rectangle((1,9,33,12))
    east_turn=rectangle((39,9,W-2,12))
    need(LANDMARKS[1] not in distances(WEST_STAND,dry-west_turn-east_turn),
         "tower traverse has an unreviewed third path")
    for cut in (west_turn,east_turn):
        need(LANDMARKS[1] in distances(WEST_STAND,dry-cut),"rear of tower has only one approach")
    need(all(distances(p,dry)[WEST_STAND]==reach[p] for p in LANDMARKS),"one-way beach route")
    return walls.keys()-ROOF,len(dry),len(sand),len(shore),tuple(reach[p] for p in LANDMARKS)


def receipt(source=None,layers=None):
    identities()  # Exact Hano Beach/Resort dormant references, not allocations.
    layers=build() if layers is None else layers
    blocked,dry,sand,shore,steps=inspect(layers)
    slot=1
    if source is not None:
        source=source.resolve(strict=True)
        index=loads(read(source,"Data/MapInfos.rxdata"))
        need(5 in index and 6054 not in index and 6055 not in index,"official reference or ID changed")
        slot=loads(read(source,"Data/Map005.rxdata")).attrs["@tileset_id"]
        audit_palette(source,loads(read(source,"Data/Tilesets.rxdata")),slot,{"size":SIZE},layers,blocked)
    raw=map_bytes({"size":SIZE},layers,slot)
    a=loads(raw).attrs
    need(a["@events"]=={} and a["@encounter_list"]==[] and not a["@autoplay_bgm"] and not a["@autoplay_bgs"],
         "dry shore introduced live state")
    previous=resort_receipt(source)
    need(previous["sha256"]==RESORT_SHA and previous["neighbor_refs_still_closed"]==[6002,6055] and
         not previous["transfers"] and not previous["hano_beach_built"],
         "neighbor beach cap opened or resort bytes changed")
    return {"reference":6055,"size":SIZE,"dry_connected":dry,"sand_cells":sand,"sealed_shore_steps":shore,
            "steps_each_way_north_behind_front_east_south":steps,"west_contact":{"local":WEST_STAND,
            "toward_reserved_map":6054,"enabled":False},"resort_sha256":previous["sha256"],
            "palette_cells_audited":W*H if source else 0,"water_cells":0,"encounters":0,
            "events":0,"transfers":0,"new_ids":0,"installed":False,"native":False,
            "sha256":sha256(raw).hexdigest()}


class HanoBeachChecks(unittest.TestCase):
    def setUp(self):
        self.layers=build()

    def put(self,z,p,t):
        self.layers[z][p[0]+W*p[1]]=t

    def test_sand_and_optional_landmarks(self):
        r=receipt(layers=self.layers)
        self.assertEqual((r["dry_connected"],r["sand_cells"],r["sealed_shore_steps"]),(656,626,26))
        self.assertEqual(r["steps_each_way_north_behind_front_east_south"],(46,43,38,46,40))
        self.assertEqual(r["resort_sha256"],RESORT_SHA)
        self.assertFalse(r["west_contact"]["enabled"] or r["installed"] or r["native"])
        self.assertEqual(sum(r[x] for x in ("events","encounters","transfers","new_ids","water_cells")),0)

    def test_no_resort_exit(self):
        self.put(1,WEST_CAP,0)
        with self.assertRaisesRegex(ValueError,"boundary cap"):
            inspect(self.layers)

    def test_no_tide_opening(self):
        for p in ((39,4),(45,20),(37,29)):
            self.layers=build()
            self.put(1,p,0)
            with self.assertRaisesRegex(ValueError,"coastal barrier"):
                inspect(self.layers)

    def test_tower_not_a_house_event(self):
        self.put(1,TOWER_FACE,0)
        with self.assertRaisesRegex(ValueError,"not enterable"):
            inspect(self.layers)

    def test_sand_no_water_or_encounter_floor(self):
        self.put(0,LANDMARKS[0],94)
        with self.assertRaisesRegex(ValueError,"dry Kanto"):
            inspect(self.layers)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--frlg",type=Path)
    a=p.parse_args()
    if a.self_test and not unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(HanoBeachChecks)).wasSuccessful():
        raise SystemExit(1)
    print("MAPID_ALOLA_HANO_BEACH_DRY_OK "+json.dumps(receipt(a.frlg),sort_keys=True))
