"""Original Route 5 terrain: separate lower road and upper ridge, all crossings closed."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import unittest

from alola_iki_stage import CLIFF_CAP, CLIFF_FACE, DIRT, GRASS, HOUSE, TREE, HERE, need, read
from alola_paniola_ranch import receipt as ranch_receipt
from alola_trainers_school import audit_palette, map_bytes, rectangle
from alola_verdant_trial_gallery import distances
from registry import parse, validate
from server.ruby_marshal import loads

SIZE=(54,45)
RES={"route_05":6014,"paniola_ranch":6043,"brooklet_hill":6045,"route_08":6017,"lush_jungle":6048}
CAP={
    "paniola_ranch":((16,44),(16,43)), "brooklet_hill":((0,27),(1,27)),
    "route_08":((12,0),(12,1)), "lush_jungle":((41,0),(41,1)),
}
CENTER=(9,23)
DOOR,FRONT=(12,26),(12,27)
LOW_APRON=(9,27,15,29)
GLADE=(22,31,28,35)
LOW_SPANS=((15,38,17,43),(15,37,26,39),(24,31,26,38),GLADE,
           (24,28,26,31),(14,27,25,29),(1,26,8,28),LOW_APRON)
HIGH_SPANS=((11,1,13,9),(12,8,21,10),(19,9,21,19),(21,14,35,16),
            (33,11,35,19),(34,9,42,12),(40,1,42,10))
GROVE=((1,1,6,5),(33,2,36,5),(44,3,52,7),(2,13,7,18),(40,15,47,18),
       (1,33,7,43),(4,29,6,30),(29,38,37,43),(41,25,50,31),(8,34,12,38))
LIPS={(20,20),(34,20)}
ROCK=(35,27,39,35)
RANCH_HASH="4749ea7a7bac4027f190b9dab3d8c75cda2960a47bd039947e6960744bf3b6ca"


def verify_owners():
    reg=parse((HERE/"extended_registry.json").read_bytes())
    ids=validate(reg)
    catalog=json.loads((HERE/"alola_lab_candidate.json").read_text(encoding="utf-8"))["maps"]
    for name,n in RES.items():
        key="alola:usum:"+name
        rows=[r for r in catalog if r["id"]==n or r["key"]==key]
        need(ids.get(n)==key and reg["maps"][key]["state"]=="reserved" and len(rows)==1 and
             (rows[0]["id"],rows[0]["key"],rows[0]["state"])==(n,key,"reference_only"),
             "Route 5 or an adjacent reference changed ownership")


def features():
    w,h=SIZE
    full=rectangle((0,0,w-1,h-1))
    rim=full-rectangle((1,1,w-2,h-2))
    lower=set().union(*(rectangle(b) for b in LOW_SPANS))
    upper=set().union(*(rectangle(b) for b in HIGH_SPANS))
    trees=rim|set().union(*(rectangle(b) for b in GROVE))
    cliffs={(x,y):CLIFF_CAP if y==20 and (x,y) not in LIPS else CLIFF_FACE
            for x,y in rectangle((1,20,w-2,21))}
    cliffs.update({p:CLIFF_CAP if p[1]==ROCK[1] else CLIFF_FACE for p in rectangle(ROCK)})
    facade={}
    x0,y0=CENTER
    roof=rectangle((x0,y0,x0+6,y0))
    for dy,row in enumerate(HOUSE):
        for dx,tile in enumerate(row[:2]+(row[2],)*3+row[3:]):
            facade[x0+dx,y0+dy]=tile
    need(not ((trees|cliffs.keys()|facade.keys())&(lower|upper) or trees&cliffs.keys() or
              trees&facade.keys() or cliffs.keys()&facade.keys()),"route geometry overlaps a ledge, roof or path")
    return full,rim,lower,upper,trees,cliffs,facade,roof


def compile_layers():
    w,h=SIZE
    g,o,u=[GRASS]*(w*h),[0]*(w*h),[0]*(w*h)
    _,_,lower,upper,trees,cliffs,facade,_=features()
    for x,y in lower|upper:
        g[x+y*w]=DIRT
    obstacles={**dict.fromkeys(trees,TREE),**cliffs,**facade}
    for (x,y),tile in obstacles.items():
        o[x+y*w]=tile
    return [g,o,u]


def check(layers):
    w,h=SIZE
    full,rim,lower,upper,trees,cliffs,facade,roof=features()
    g,o,u=layers
    tile=lambda z,p:layers[z][p[0]+w*p[1]]
    need(len(g)==len(o)==len(u)==w*h and not any(u),"unexpected object layer")
    need(all(tile(1,p)==TREE for p in rim) and
         all(edge in rim and stand in lower|upper for edge,stand in CAP.values()),"a regional cap opened")
    need(all(tile(1,p)==v for p,v in cliffs.items()),"the high escarpment or rock crescent opened")
    need(DOOR in facade.keys()-roof and tile(1,DOOR)==facade[DOOR] and (FRONT[0],FRONT[1]-1)==DOOR,
         "Center doorway not solid")
    need({p:tile(1,p) for p in full if tile(1,p)}=={**dict.fromkeys(trees,TREE),**cliffs,**facade},
         "unexpected vegetation or terrain")
    need({p for p in full if tile(0,p)==DIRT}==lower|upper and all(t in (DIRT,GRASS) for t in g),
         "one of the two path bands changed")
    blocked=trees|cliffs.keys()|(facade.keys()-roof)
    floor=full-blocked
    start,west,top,north=(CAP[k][1] for k in ("paniola_ranch","brooklet_hill","route_08","lush_jungle"))
    lo,hi=distances(start,floor),distances(top,floor)
    need(not (lo.keys()&hi.keys()) and lo.keys()|hi.keys()==floor and
         max(y for x,y in hi)<min(y for x,y in lo),"upper and lower terrain are no longer two disjoint reachable bands")
    lowpath=distances(start,lower)
    highpath=distances(top,upper)
    need(lowpath.keys()==lower and highpath.keys()==upper and FRONT in lowpath and
         west in lowpath and north in highpath and rectangle(GLADE)<=lower and rectangle(LOW_APRON)<=lower,
         "a closed-port approach or dry glade is unreachable")
    need(all((x,y-1) in highpath and (x,y+2) in lo and (x,y) not in hi|lo for x,y in LIPS),
         "a future descent shelf is not aligned or became walkable")
    return blocked,(len(lo),len(hi)),(len(lower),len(upper)),(lowpath[west],lowpath[FRONT],highpath[north])


def receipt(src=None,layers=None):
    verify_owners()
    layers=compile_layers() if layers is None else layers
    blocked,floors,path,steps=check(layers)
    d={"size":SIZE}
    slot=1
    if src is not None:
        src=src.resolve(strict=True)
        index=loads(read(src,"Data/MapInfos.rxdata"))
        need(5 in index and set(RES.values()).isdisjoint(index),"route or palette ownership changed")
        slot=loads(read(src,"Data/Map005.rxdata")).attrs["@tileset_id"]
        audit_palette(src,loads(read(src,"Data/Tilesets.rxdata")),slot,d,layers,blocked)
    raw=map_bytes(d,layers,slot)
    a=loads(raw).attrs
    need(a["@events"]=={} and not a["@encounter_list"] and not a["@autoplay_bgm"] and not a["@autoplay_bgs"],
         "detached terrain may not add encounters, actors or audio")
    old=ranch_receipt()
    need(old["sha256"]==RANCH_HASH and not old["transfers"],"original ranch candidate changed")
    return {"reference":6014,"size":SIZE,"dry_lower_upper":floors,"trail_lower_upper":path,
            "lower_to_brooklet_center_and_upper_to_lush_steps":steps,
            "palette_cells_audited":SIZE[0]*SIZE[1] if src else 0,"glade_cells":len(rectangle(GLADE)),
            "closed_descent_shelves":len(LIPS),"closed_neighbor_references": sorted(CAP),
            "ranch_preserved":True,"events":0,"transfers":0,"encounters":0,"new_ids":0,
            "center_open":False,"trial_active":False,"installed":False,"native":False,"sha256":sha256(raw).hexdigest()}


class Route5Checks(unittest.TestCase):
    def setUp(self):
        self.layers=compile_layers()

    def put(self,z,p,value):
        self.layers[z][p[0]+p[1]*SIZE[0]]=value

    def test_distinct_low_and_high_paths(self):
        r=receipt(layers=self.layers)
        self.assertEqual(r["glade_cells"],35)
        self.assertEqual(r["closed_descent_shelves"],2)
        self.assertEqual((r["dry_lower_upper"],r["trail_lower_upper"],r["lower_to_brooklet_center_and_upper_to_lush_steps"]),((846,829),(166,196),(47,36,55)))
        self.assertTrue(r["ranch_preserved"])
        self.assertFalse(r["transfers"] or r["trial_active"] or r["center_open"])

    def test_no_climb_shortcut(self):
        self.put(1,(20,20),0)
        with self.assertRaisesRegex(ValueError,"escarpment"):
            check(self.layers)

    def test_refuse_brooklet_port_activation(self):
        self.put(1,CAP["brooklet_hill"][0],0)
        with self.assertRaisesRegex(ValueError,"cap"):
            check(self.layers)

    def test_no_open_center_service(self):
        self.put(1,DOOR,0)
        with self.assertRaisesRegex(ValueError,"doorway"):
            check(self.layers)

    def test_keep_dry_glade_surface(self):
        self.put(0,(23,34),GRASS)
        with self.assertRaisesRegex(ValueError,"bands"):
            check(self.layers)


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--frlg",type=Path)
    parser.add_argument("--self-test",action="store_true")
    args=parser.parse_args()
    if args.self_test and not unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(Route5Checks)).wasSuccessful():
        raise SystemExit(1)
    print("MAPID_ALOLA_ROUTE5_EXTERIOR_OK "+json.dumps(receipt(args.frlg),sort_keys=True))
