"""Original isolated Paniola Town exterior, shaped with the verified Kanto Outside palette."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
import unittest

from alola_iki_stage import DIRT, GRASS, HOUSE, TREE, HERE, need, read
from alola_trainers_school import audit_palette, map_bytes, rectangle
from alola_verdant_trial_gallery import distances
from alola_akala_route4 import receipt as route4_receipt
from registry import parse, validate
from server.ruby_marshal import loads

SIZE=(45,33)
RESERVATIONS={"paniola_town":6003,"route_04":6013,"paniola_ranch":6043,"route_05":6014}
ROUTE4_HASH="2813df5ebfbe6eb83c8ff97b448c22b96b0cf7a660ff9356bff32ba6334848c1"
SOUTH,SOUTH_CAP=(21,31),(21,32)
NORTH,NORTH_CAP=(22,1),(22,0)
CENTER, CENTER_FACE, CENTER_STAND=(30,8),(34,11),(34,12)
CENTER_APRON=(30,12,38,16)
COMMONS=(19,17,24,21)
LOWER_SQUARE=(17,22,27,24)
UPPER_SQUARE=(17,14,27,16)
WEST_WALK=(15,16,18,22)
EAST_WALK=(25,16,28,22)
PATHS=((20,24,22,31),(21,1,23,14),(27,14,38,16),
       LOWER_SQUARE,UPPER_SQUARE,WEST_WALK,EAST_WALK,CENTER_APRON)
GROVE=((1,1,9,5),(1,26,13,31),(12,2,16,6),(30,1,43,4),(40,5,43,10),
       (38,26,43,31),(26,29,31,31),(1,10,4,17),(36,21,39,24))


def identities():
    reg=parse((HERE/"extended_registry.json").read_bytes())
    own=validate(reg)
    rows=json.loads((HERE/"alola_lab_candidate.json").read_text(encoding="utf-8"))["maps"]
    for label,n in RESERVATIONS.items():
        key="alola:usum:"+label
        matches=[r for r in rows if r["key"]==key or r["id"]==n]
        need(own.get(n)==key and reg["maps"][key]["state"]=="reserved" and len(matches)==1 and
             (matches[0]["id"],matches[0]["key"],matches[0]["state"])==(n,key,"reference_only"),
             "Paniola reservation or neighboring identities changed")


def features():
    w,h=SIZE
    full=rectangle((0,0,w-1,h-1))
    rim=full-rectangle((1,1,w-2,h-2))
    path=set().union(*(rectangle(b) for b in PATHS))
    # Four ground bushes form the middle commons axis. They are scenery, not events.
    middle={(21,18),(22,18),(21,20),(22,20)}
    trees=rim|middle|set().union(*(rectangle(r) for r in GROVE))
    ox,oy=CENTER
    roof=rectangle((ox,oy,ox+8,oy))
    facade={}
    for j,row in enumerate(HOUSE):
        wide=row[:2]+(row[2],)*5+row[3:]
        facade.update({(ox+i,oy+j):tile for i,tile in enumerate(wide)})
    need(not (path&trees or path&facade.keys() or trees&facade.keys()),
         "a town obstacle occupies the reviewed plaza or lane")
    return full,rim,path,trees,facade,roof


def build():
    w,h=SIZE
    g,o,u=[GRASS]*(w*h),[0]*(w*h),[0]*(w*h)
    _,_,path,trees,facade,_=features()
    for x,y in path:
        g[x+y*w]=DIRT
    for x,y in trees:
        o[x+y*w]=TREE
    for (x,y),t in facade.items():
        o[x+y*w]=t
    return [g,o,u]


def proof(layers):
    w,h=SIZE
    full,rim,path,trees,facade,roof=features()
    g,o,u=layers
    get=lambda z,p: layers[z][p[0]+w*p[1]]
    need(len(g)==len(o)==len(u)==w*h and not any(u),"extra overlay or invalid map size")
    need(all(get(1,p)==TREE for p in rim) and {SOUTH_CAP,NORTH_CAP}<=rim and
         CENTER_FACE in facade.keys()-roof and get(1,CENTER_FACE)==facade[CENTER_FACE],
         "opened a door or regional cap")
    need({p for p in full if get(0,p)==DIRT}==path and all(v in (GRASS,DIRT) for v in g),
         "dusty town spine or apron changed")
    need({p for p in full if get(1,p)==TREE}==trees and
         {p:get(1,p) for p in full if get(1,p) not in (0,TREE)}==facade,
         "town landscape has extra or substituted features")
    blocked=trees|(facade.keys()-roof)
    floor=full-blocked
    need(set(distances(SOUTH,floor))==floor and CENTER_STAND in path and rectangle(CENTER_APRON)<=path,
         "town pockets or front apron are cut off")
    # Test each longitudinal path independently, rather than assuming wide streets
    # remain navigable along both sides of the center common after future edits.
    lower,upper=(21,23),(22,15)
    split=rectangle(COMMONS)
    west=distances(lower,path-(rectangle(EAST_WALK)&{p for p in full if p[1] in range(17,22)})-split)
    east=distances(lower,path-(rectangle(WEST_WALK)&{p for p in full if p[1] in range(17,22)})-split)
    need(upper in west and upper in east, "only one side of the town square still passes")
    trail=distances(SOUTH,path)
    need(set(trail)==path and trail[NORTH]==distances(NORTH,path)[SOUTH],
         "dusty spine does not join both sealed approaches")
    return blocked, len(floor),len(path),trail[NORTH],trail[CENTER_STAND],(west[upper],east[upper])


def receipt(root=None,layers=None):
    identities()
    layers=build() if layers is None else layers
    blocked,dry,walk,north,center,sides=proof(layers)
    d={"size":SIZE}
    slot=1
    if root is not None:
        root=root.resolve(strict=True)
        index=loads(read(root,"Data/MapInfos.rxdata"))
        need(5 in index and set(RESERVATIONS.values()).isdisjoint(index),"Kanto palette or reserved ID differs")
        slot=loads(read(root,"Data/Map005.rxdata")).attrs["@tileset_id"]
        audit_palette(root,loads(read(root,"Data/Tilesets.rxdata")),slot,d,layers,blocked)
    raw=map_bytes(d,layers,slot)
    a=loads(raw).attrs
    need(a["@events"]=={} and a["@encounter_list"]==[] and not a["@autoplay_bgm"] and not a["@autoplay_bgs"],
         "a terrain-only source cannot contain live gameplay")
    r4=route4_receipt()
    need(r4["sha256"]==ROUTE4_HASH and not r4["transfers"],"reviewed Route 4 changed")
    return {"reference":6003,"size":SIZE,"connected_dry":dry,"dust_street_cells":walk,
            "sealed_ranch_approach_steps_each_way":north,"steps_to_center_facade":center,
            "commons_bypass_steps":sides,"center_apron_cells":len(rectangle(CENTER_APRON)),
            "palette_cells_audited":SIZE[0]*SIZE[1] if root else 0,
            "route4_preserved":True,"route5_access":False,"ranch_access":False,"ride_changed":False,
            "center_entrance":False,"events":0,"transfers":0,"new_ids":0,"installed":False,"native":False,
            "sha256":sha256(raw).hexdigest()}


class PaniolaChecks(unittest.TestCase):
    def setUp(self):
        self.layers=build()

    def put(self,z,p,t):
        self.layers[z][p[0]+p[1]*SIZE[0]]=t

    def test_walkable_square_and_service_facade(self):
        out=receipt(layers=self.layers)
        self.assertEqual(out["center_apron_cells"],45)
        self.assertEqual((out["steps_to_center_facade"],out["sealed_ranch_approach_steps_each_way"]),(32,37))
        self.assertEqual((out["connected_dry"],out["dust_street_cells"],out["commons_bypass_steps"]),(972,222,(15,15)))
        self.assertTrue(out["route4_preserved"])
        self.assertFalse(out["ranch_access"] or out["route5_access"] or out["center_entrance"])

    def test_refuse_unreviewed_center_door(self):
        self.put(1,CENTER_FACE,0)
        with self.assertRaisesRegex(ValueError,"door"):
            proof(self.layers)

    def test_refuse_road4_or_ranch_opening(self):
        for p in (SOUTH_CAP,NORTH_CAP):
            self.layers=build()
            self.put(1,p,0)
            with self.assertRaisesRegex(ValueError,"cap"):
                proof(self.layers)

    def test_refuse_erasure_of_dusty_street(self):
        self.put(0,(16,19),GRASS)
        with self.assertRaisesRegex(ValueError,"dusty"):
            proof(self.layers)

    def test_refuse_unsupported_added_object(self):
        self.put(1,(38,15),TREE)
        with self.assertRaisesRegex(ValueError,"extra"):
            proof(self.layers)


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--frlg",type=Path)
    parser.add_argument("--self-test",action="store_true")
    args=parser.parse_args()
    if args.self_test and not unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(PaniolaChecks)).wasSuccessful():
        raise SystemExit(1)
    print("MAPID_ALOLA_PANIOLA_TOWN_EXTERIOR_OK "+json.dumps(receipt(args.frlg),sort_keys=True))
