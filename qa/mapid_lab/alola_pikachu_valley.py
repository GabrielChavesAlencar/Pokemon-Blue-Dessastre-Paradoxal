"""Author Pikachu Valley's unmounted Akala exterior using the pinned Kanto Outside palette."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import unittest

from alola_iki_stage import DIRT, GRASS, HERE, HOUSE, TREE, need, read
from alola_trainers_school import audit_palette, map_bytes, rectangle
from alola_verdant_trial_gallery import distances
from registry import parse, validate
from server.ruby_marshal import loads

ID, ROUTE = 6042, 6013
KEY, ROUTE_KEY = "alola:usum:pikachu_valley", "alola:usum:route_04"
SIZE = (43,31)
MOUTH, CAP = (41,26), (42,26)
TRAILER, DOOR, FRONT = (18,9), (21,12), (21,13)
FIELDS = {"west":(7,13,14,19),"east":(28,9,35,16)}
FIELD_STANDS = {"west":(14,17),"east":(28,14)}
APRON = (18,13,24,16)
THREADS = ((40,24,41,26),(29,23,41,25),(27,18,30,24),
           (20,16,28,19),(14,16,21,18),(23,13,28,15),APRON)
TREES = ((1,1,7,5),(1,6,4,9),(1,21,7,29),(8,25,13,29),
         (13,1,18,4),(24,1,32,4),(35,1,41,7),(38,8,41,16),
         (35,27,41,29),(18,25,22,29),(11,6,13,9),(31,19,33,22))


def verify_catalog():
    primary=parse((HERE/"extended_registry.json").read_bytes())
    lookup=validate(primary)
    refs=json.loads((HERE/"alola_lab_candidate.json").read_text(encoding="utf-8"))["maps"]
    for id_,key in ((ID,KEY),(ROUTE,ROUTE_KEY)):
        entries=[r for r in refs if r["id"]==id_ or r["key"]==key]
        need(lookup.get(id_)==key and primary["maps"][key]["state"]=="reserved" and len(entries)==1 and
             (entries[0]["id"],entries[0]["key"],entries[0]["state"])==(id_,key,"reference_only"),
             "Valley and Route 4 must be separate existing inactive reservations")


def build():
    w,h=SIZE
    full=rectangle((0,0,w-1,h-1))
    rim=full-rectangle((1,1,w-2,h-2))
    layers=[[GRASS]*(w*h),[0]*(w*h),[0]*(w*h)]
    for x,y in rim|set().union(*(rectangle(b) for b in TREES)):
        layers[1][x+y*w]=TREE
    for x,y in set().union(*(rectangle(b) for b in THREADS)) - set().union(*(rectangle(b) for b in FIELDS.values())):
        need(layers[1][x+y*w]==0,"tree strays into the author path")
        layers[0][x+y*w]=DIRT
    x0,y0=TRAILER
    for dy,row in enumerate(HOUSE):
        # Wide roof + closed compact facade. Kanto tiles, no donor layout or trailer interior.
        wide=row[:2]+(row[2],)*3+row[3:]
        for dx,tile in enumerate(wide):
            i=x0+dx+(y0+dy)*w
            need(layers[1][i]==0 and layers[0][i]==GRASS,"trailer overlaps forest or path")
            layers[1][i]=tile
    return layers


def analyze(layers):
    w,h=SIZE
    d={"size":SIZE}
    g,obs,top=layers
    need(len(g)==len(obs)==len(top)==w*h and not any(top),"bad tile layer dimensions or inserted overlay")
    full=rectangle((0,0,w-1,h-1))
    rim=full-rectangle((1,1,w-2,h-2))
    x0,y0=TRAILER
    facade=rectangle((x0,y0,x0+6,y0+3))
    roof=rectangle((x0,y0,x0+6,y0))
    t_at=lambda p,z: layers[z][p[0]+p[1]*w]
    forest=rim|set().union(*(rectangle(b) for b in TREES))
    need({p for p in full if t_at(p,1)==TREE}==forest and CAP in forest,"forest silhouette or Route 4 cap changed")
    actual_facade={p for p in full if t_at(p,1) not in (0,TREE)}
    need(facade==actual_facade and DOOR in facade-roof and (FRONT[0],FRONT[1]-1)==DOOR,
         "closed trailer facade changed")
    blocked=forest|facade-roof
    floor=full-blocked
    seen=distances(MOUTH,floor)
    need(set(seen)==floor,"one or more Valley pockets are disconnected")
    dirt={p for p in floor if t_at(p,0)==DIRT}
    need(set(distances(MOUTH,dirt))==dirt and FRONT in dirt and rectangle(APRON)<=dirt,
         "continuous switchback or trailer apron lost")
    walk=distances(MOUTH,dirt)
    backwards=distances(FRONT,dirt)
    need(walk[FRONT]==backwards[MOUTH],"trailer approach has no symmetric return")
    for key,coords in FIELDS.items():
        patch=rectangle(coords)
        need(FIELD_STANDS[key] in patch and patch<=floor and
             all(t_at(p,0)==GRASS and t_at(p,1)==0 for p in patch) and
             any((px+dx,py+dy) in dirt for px,py in patch for dx,dy in ((0,-1),(-1,0),(0,1),(1,0))),
             "one meadow must stay clear while remaining next to the dry footpath")
    return d,blocked,len(floor),walk[FRONT],len(dirt)


def receipt(game=None,layers=None):
    verify_catalog()
    layers=build() if layers is None else layers
    d,blocked,dry,steps,tread=analyze(layers)
    slot=1
    if game is not None:
        game=game.resolve(strict=True)
        index=loads(read(game,"Data/MapInfos.rxdata"))
        need(5 in index and ID not in index and ROUTE not in index,"source identifier or proof role was replaced")
        slot=loads(read(game,"Data/Map005.rxdata")).attrs["@tileset_id"]
        audit_palette(game,loads(read(game,"Data/Tilesets.rxdata")),slot,d,layers,blocked)
    raw=map_bytes(d,layers,slot)
    a=loads(raw).attrs
    need(a["@events"]=={} and a["@encounter_list"]==[] and not a["@autoplay_bgm"] and not a["@autoplay_bgs"],
         "unmounted Valley may not enable gameplay")
    return {"reference":ID,"neighbor_reference":ROUTE,"size":SIZE,"connected_dry":dry,
            "footpath_cells":tread,"trailer_footpath_steps_each_way":steps,"two_lawns_cells":
            {k:len(rectangle(v)) for k,v in FIELDS.items()},"verified_palette_cells":SIZE[0]*SIZE[1] if game else 0,
            "events":0,"transfers":0,"encounters":0,
            "rewards":0,"new_ids":0,"installed":False,"native":False,"sha256":sha256(raw).hexdigest()}


class ValleyChecks(unittest.TestCase):
    def setUp(self):
        self.layers=build()

    def set(self,pos,layer,tile):
        self.layers[layer][pos[0]+pos[1]*SIZE[0]]=tile

    def test_two_lawns_and_closed_trailer(self):
        got=receipt(layers=self.layers)
        self.assertEqual(got["two_lawns_cells"],{"west":56,"east":64})
        self.assertEqual((got["reference"],got["neighbor_reference"]),(6042,6013))
        self.assertEqual((got["trailer_footpath_steps_each_way"],got["footpath_cells"],got["connected_dry"]),(33,141,809))
        self.assertFalse(got["transfers"] or got["encounters"] or got["installed"])

    def test_refuse_border_opening(self):
        self.set(CAP,1,0)
        with self.assertRaisesRegex(ValueError,"cap"):
            analyze(self.layers)

    def test_refuse_trailer_door_hole(self):
        self.set(DOOR,1,0)
        with self.assertRaisesRegex(ValueError,"facade"):
            analyze(self.layers)

    def test_refuse_path_in_meadow(self):
        self.set(FIELD_STANDS["west"],0,DIRT)
        with self.assertRaisesRegex(ValueError,"meadow"):
            analyze(self.layers)

    def test_no_disconnected_footpath_tiles(self):
        self.set((25,6),0,DIRT)
        with self.assertRaisesRegex(ValueError,"switchback"):
            analyze(self.layers)


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--frlg",type=Path)
    parser.add_argument("--self-test",action="store_true")
    args=parser.parse_args()
    if args.self_test and not unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(ValleyChecks)).wasSuccessful():
        raise SystemExit(1)
    print("MAPID_ALOLA_PIKACHU_VALLEY_SOURCE_OK "+json.dumps(receipt(args.frlg),sort_keys=True))
