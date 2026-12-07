"""Original dry Hano Grand Resort forecourt; facades only, no hotel or ship."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import unittest

from alola_iki_stage import CLIFF_CAP, CLIFF_FACE, DIRT, GRASS, HERE, HOUSE, PLANK, TREE, need, read
from alola_heahea_dry_city import receipt as city_receipt
from alola_heahea_beach_dry import receipt as heahea_beach_receipt
from alola_trainers_school import audit_palette, map_bytes, rectangle
from alola_verdant_trial_gallery import distances
from registry import parse, validate
from server.ruby_marshal import loads

SIZE = (46, 31)
RES = {"heahea_city":6002, "hano_grand_resort":6054, "hano_beach":6055}
WEST, EAST = (1,16), (44,16)
WEST_EDGE, EAST_EDGE = (0,16), (45,16)
DOOR, DOOR_STAND, LANDING = (24,9), (24,10), (30,25)
DOCK_WALL = (30,26)
W,H=SIZE
CITY_SHA = "e4bad67b80680fc924d99adb42861bee65fe0f7f279ddba5637ed19e9f541d2e"
HEAHEA_BEACH_SHA = "c07992cfe4705426a35ed61f61a177340736ffb1b3dde33cd8950fd80469ecc3"
ROAD = rectangle((1,15,44,17))
BRIDGE = rectangle((5,15,11,17))
APRON = rectangle((17,10,32,14)) | rectangle((20,14,28,17))
DOCK = rectangle((28,17,32,23)) | rectangle((27,23,33,25))
GARDENS = rectangle((13,11,16,14)) | rectangle((33,11,37,14)) | rectangle((34,18,39,21))
ROCK_CROWN = rectangle((23,26,39,26))
ROCK_FACE = rectangle((23,27,39,28)) | rectangle((4,18,12,20))
GRID = rectangle((0,0,W-1,H-1))
RIM = GRID - rectangle((1,1,W-2,H-2))


def identities():
    data = parse((HERE/"extended_registry.json").read_bytes())
    index = validate(data)
    entries = json.loads((HERE/"alola_lab_candidate.json").read_text(encoding="utf-8"))["maps"]
    for name, n in RES.items():
        key = "alola:usum:" + name
        rows = [e for e in entries if e["key"] == key or e["id"] == n]
        need(index.get(n) == key and data["maps"][key]["state"] == "reserved" and len(rows)==1 and
             (rows[0]["id"], rows[0]["key"], rows[0]["state"]) == (n,key,"reference_only"),
             "Hano or Heahea reservation changed")


def geometry():
    house, roof = {}, set()
    for dy,row in enumerate(HOUSE):
        wide=row[:2]+(row[2],)*11+row[3:]
        for dx,t in enumerate(wide):
            p=(17+dx, 6+dy)
            house[p]=t
            if dy==0:
                roof.add(p)
    dock_lip = {**dict.fromkeys(ROCK_CROWN, CLIFF_CAP), **dict.fromkeys(ROCK_FACE, CLIFF_FACE)}
    dry_ground = ROAD | APRON | DOCK | GARDENS
    need(not dry_ground&(house.keys()|dock_lip.keys()|RIM), "frontage overlaps rock, hotel or rim")
    # The roof is priority-layer art, but no approach meets it.
    background = GRID - dry_ground - house.keys() - dock_lip.keys()
    stones={**dict.fromkeys(background, TREE),**dock_lip,**house}
    paved=(ROAD|APRON|DOCK)-BRIDGE
    planks={p:PLANK[p[1]-15] for p in BRIDGE}
    return dry_ground, stones, roof, paved, planks


def build():
    _, stones, _, paved, planks = geometry()
    g,o,u = [GRASS]*(W*H),[0]*(W*H),[0]*(W*H)
    for (x,y),v in {**dict.fromkeys(paved,DIRT),**planks}.items():
        g[x+y*W]=v
    for (x,y),v in stones.items():
        o[x+y*W]=v
    return [g,o,u]


def inspect(layers):
    g,o,u = layers
    need(len(g)==len(o)==len(u)==W*H and not any(u), "unreviewed layer")
    dry, stones, roof, paved, planks = geometry()
    at=lambda z,p:layers[z][p[0]+p[1]*W]
    need(all(at(1,p)==TREE for p in RIM) and {WEST_EDGE,EAST_EDGE}<=RIM, "external cap opened")
    need(at(1,DOOR)==stones[DOOR] and at(1,DOCK_WALL)==CLIFF_CAP, "hotel face or landing was opened")
    need({p:at(1,p) for p in GRID if at(1,p)}==stones, "garden, hotel or coast wall changed")
    need({p:at(0,p) for p in GRID if at(0,p)!=GRASS}=={**dict.fromkeys(paved,DIRT),**planks},
         "dry bridge or trail role drift")
    steps=distances(WEST,dry)
    need(steps.keys()==dry and {EAST,DOOR_STAND,LANDING}<=dry and
         all(steps[p]==distances(p,dry)[WEST] for p in (EAST,DOOR_STAND,LANDING)),
         "disconnected resort approach or landing")
    need(EAST not in distances(WEST,dry-BRIDGE) and EAST in distances(WEST,dry-(DOCK-ROAD)-{DOOR_STAND}),
         "bridge bypass or optional services required")
    return stones.keys()-roof,len(dry),len(paved),tuple(steps[p] for p in (EAST,DOOR_STAND,LANDING))


def receipt(source=None,layers=None):
    identities()
    layers = build() if layers is None else layers
    blocked,dry,road,steps = inspect(layers)
    slot = 1
    if source is not None:
        source=source.resolve(strict=True)
        index=loads(read(source,"Data/MapInfos.rxdata"))
        need(5 in index and set(RES.values()).isdisjoint(index),"Kanto role or reservation changed")
        slot=loads(read(source,"Data/Map005.rxdata")).attrs["@tileset_id"]
        audit_palette(source,loads(read(source,"Data/Tilesets.rxdata")),slot,{"size":SIZE},layers,blocked)
    raw=map_bytes({"size":SIZE},layers,slot)
    a=loads(raw).attrs
    need(not a["@events"] and not a["@encounter_list"] and not a["@autoplay_bgm"] and not a["@autoplay_bgs"],
         "dormant geometry has gameplay state")
    old, old_beach = city_receipt(source), heahea_beach_receipt(source)
    need(old["sha256"]==CITY_SHA and old_beach["sha256"]==HEAHEA_BEACH_SHA and
         not (old["transfers"] or old_beach["transfers"]),"Heahea City or Heahea Beach changed")
    return {"reference":6054,"size":SIZE,"neighbor_refs_still_closed":[6002,6055],"dry_connected":dry,
            "paved_cells":road,"required_bridge_deck_cells":len(BRIDGE),
            "forecourt_cells":len(APRON),"landing_cells":len(DOCK-ROAD),"heahea_preserved":True,
            "steps_each_way_to_east_hotel_dock":steps,"palette_cells_audited":W*H if source else 0,
            "hano_beach_built":False,"water":False,"ship_or_hotel_service":False,
            "installed":False,"native":False,"events":0,"transfers":0,"new_ids":0,"sha256":sha256(raw).hexdigest()}


class HanoChecks(unittest.TestCase):
    def setUp(self):
        self.layers=build()

    def put(self,z,p,v):
        self.layers[z][p[0]+p[1]*W]=v

    def test_hotel_and_docks_remain_optional(self):
        r=receipt(layers=self.layers)
        self.assertEqual(r["steps_each_way_to_east_hotel_dock"],(43,29,38))
        self.assertEqual((r["required_bridge_deck_cells"],r["dry_connected"],r["forecourt_cells"],r["landing_cells"]),(21,318,107,46))
        self.assertEqual(r["neighbor_refs_still_closed"],[6002,6055])
        self.assertTrue(r["heahea_preserved"])
        self.assertFalse(r["hano_beach_built"] or r["ship_or_hotel_service"] or r["new_ids"] or r["transfers"])

    def test_no_actual_exit(self):
        for p in (WEST_EDGE,EAST_EDGE):
            self.layers=build()
            self.put(1,p,0)
            with self.assertRaisesRegex(ValueError,"cap"):
                inspect(self.layers)

    def test_no_hotel_or_ship_trigger_opening(self):
        for p in (DOOR,DOCK_WALL):
            self.layers=build()
            self.put(1,p,0)
            with self.assertRaisesRegex(ValueError,"landing"):
                inspect(self.layers)

    def test_no_bridge_shortcut(self):
        self.put(1,(7,14),0)
        with self.assertRaisesRegex(ValueError,"wall"):
            inspect(self.layers)

    def test_no_water_floor_inserted(self):
        self.put(0,LANDING,94)
        with self.assertRaisesRegex(ValueError,"role"):
            inspect(self.layers)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--frlg",type=Path)
    a=p.parse_args()
    if a.self_test and not unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(HanoChecks)).wasSuccessful():
        raise SystemExit(1)
    print("MAPID_ALOLA_HANO_RESORT_DRY_OK "+json.dumps(receipt(a.frlg),sort_keys=True))
