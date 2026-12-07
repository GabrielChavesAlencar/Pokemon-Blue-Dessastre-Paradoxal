"""Original Ultra Route 8 coastal dry road; no shore water or land linking."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import unittest

from alola_iki_stage import CLIFF_CAP, CLIFF_FACE, DIRT, GRASS, HOUSE, TREE, HERE, need, read
from alola_dividing_peak_dry_tunnel import receipt as tunnel_receipt
from alola_trainers_school import audit_palette, map_bytes, rectangle
from alola_verdant_trial_gallery import distances
from registry import parse, validate
from server.ruby_marshal import loads

SIZE=(58,42)
IDS={"route_08":6017,"dividing_peak_tunnel":6047,"route_05":6014}
TUNNEL,TUNNEL_CAP=(8,40),(8,41)
ROUTE5,ROUTE5_CAP=(49,40),(49,41)
CENTER=(35,17)
CENTER_DOOR,CENTER_STAND=(38,20),(38,21)
FOSSIL_SPUR,FOSSIL_CAP=(55,12),(56,12)
COAST_OVERLOOK=((13,6),(23,6),(31,6))
ROAD=((7,24,9,40),(8,23,26,25),(24,16,26,24),(25,15,32,17),(30,15,32,23),
      (31,22,49,24),(48,22,50,40),(35,21,42,24),(44,11,46,22),(45,11,55,13),
      (12,5,14,23),(13,6,31,8))
GROVES=((1,1,7,10),(1,31,5,40),(15,29,23,36),(28,28,44,33),(52,16,56,23),
        (28,35,37,40),(50,4,56,9),(18,13,20,19),(33,8,39,11),(52,34,56,40))
SHORE=((1,1,56,3),(1,4,10,6),(35,4,49,5))
GRASS_TONGUES=((15,9,17,14),(21,9,23,12),(28,9,31,12))
TUNNEL_HASH="3606f76a8c3829d75173350bfe8fe5f68a8b2c542feb5f72fd1b17f827988850"


def check_labels():
    root=parse((HERE/"extended_registry.json").read_bytes())
    lookup=validate(root)
    rows=json.loads((HERE/"alola_lab_candidate.json").read_text(encoding="utf-8"))["maps"]
    for label,n in IDS.items():
        key="alola:usum:"+label
        match=[r for r in rows if r["key"]==key or r["id"]==n]
        need(lookup.get(n)==key and root["maps"][key]["state"]=="reserved" and len(match)==1 and
             (match[0]["id"],match[0]["key"],match[0]["state"])==(n,key,"reference_only"),
             "Ultra Route 8 or exterior identities changed")


def geometry():
    w,h=SIZE
    whole=rectangle((0,0,w-1,h-1))
    rim=whole-rectangle((1,1,w-2,h-2))
    path=set().union(*(rectangle(r) for r in ROAD))
    shore=set().union(*(rectangle(r) for r in SHORE))|{FOSSIL_CAP}
    trees=(rim|set().union(*(rectangle(r) for r in GROVES)))-shore
    x0,y0=CENTER
    facade={}
    for dy,row in enumerate(HOUSE):
        for dx,t in enumerate(row[:2]+(row[2],)*3+row[3:]):
            facade[x0+dx,y0+dy]=t
    roof=rectangle((x0,y0,x0+6,y0))
    need(not(path&(shore|trees|facade.keys()) or facade.keys()&(shore|trees)),
         "coastal road crosses a barrier or building")
    rocks={p:CLIFF_CAP if p[1]<=3 else CLIFF_FACE for p in shore}
    return whole,rim,path,trees,rocks,facade,roof


def compile_layers():
    w,h=SIZE
    _,_,path,trees,rocks,facade,_=geometry()
    a,b,c=[GRASS]*(w*h),[0]*(w*h),[0]*(w*h)
    for x,y in path:
        a[x+y*w]=DIRT
    for (x,y),t in {**dict.fromkeys(trees,TREE),**rocks,**facade}.items():
        b[x+y*w]=t
    return [a,b,c]


def validate_terrain(layers):
    w,h=SIZE
    full,rim,path,trees,rocks,facade,roof=geometry()
    g,o,u=layers
    at=lambda z,p:layers[z][p[0]+w*p[1]]
    need(len(g)==len(o)==len(u)==w*h and not any(u),"unknown overlay for dry source")
    need({TUNNEL_CAP,ROUTE5_CAP}<=rim and all(at(1,p)==TREE for p in rim),"external approach cap opened")
    need(at(1,FOSSIL_CAP)==CLIFF_FACE,"woodland side approach is not solid")
    need(at(1,CENTER_DOOR)==facade[CENTER_DOOR] and CENTER_DOOR in facade.keys()-roof
          and CENTER_STAND==(CENTER_DOOR[0],CENTER_DOOR[1]+1),"Center facade was opened")
    expected={**dict.fromkeys(trees,TREE),**rocks,**facade}
    need({p:at(1,p) for p in full if at(1,p)}==expected,"dry shore or terrain obstruction changed")
    need({p for p in full if at(0,p)==DIRT}==path and all(v in (GRASS,DIRT) for v in g),
         "no beach water or foreign tile roles may be used")
    blocked=trees|rocks.keys()|(facade.keys()-roof)
    floor=full-blocked
    paths=distances(TUNNEL,path)
    need(distances(TUNNEL,floor).keys()==floor and paths.keys()==path and
         {ROUTE5,CENTER_STAND,FOSSIL_SPUR,*COAST_OVERLOOK}<=paths.keys(),"road or lookout no longer reachable")
    need(set().union(*(rectangle(r) for r in GRASS_TONGUES))<=floor-path,"coastal grass was overwritten")
    need(paths[ROUTE5]==distances(ROUTE5,path)[TUNNEL] and
         FOSSIL_SPUR not in distances(TUNNEL,path-{(x,14) for x in range(44,47)}),
         "main road return or cul-de-sac ownership changed")
    return blocked,len(floor),len(path),{k:paths[p] for k,p in
                                         (("r5",ROUTE5),("center",CENTER_STAND),("wooded_end",FOSSIL_SPUR))},\
           tuple(paths[p] for p in COAST_OVERLOOK)


def receipt(root=None,layers=None):
    check_labels()
    layers=compile_layers() if layers is None else layers
    blocked,dry,road,steps,overlooks=validate_terrain(layers)
    d={"size":SIZE}
    slot=1
    if root is not None:
        root=root.resolve(strict=True)
        index=loads(read(root,"Data/MapInfos.rxdata"))
        need(5 in index and set(IDS.values()).isdisjoint(index),"Kanto donor or Route 8 reservation changed")
        slot=loads(read(root,"Data/Map005.rxdata")).attrs["@tileset_id"]
        audit_palette(root,loads(read(root,"Data/Tilesets.rxdata")),slot,d,layers,blocked)
    raw=map_bytes(d,layers,slot)
    a=loads(raw).attrs
    need(a["@events"]=={} and not a["@encounter_list"] and not a["@autoplay_bgm"] and not a["@autoplay_bgs"],
         "coastal geometry must not activate gameplay")
    prev=tunnel_receipt()
    need(prev["sha256"]==TUNNEL_HASH and not prev["transfers"] and prev["route7_preserved"],
         "Dividing Peak Tunnel or prior Route 7 changed")
    return {"reference":6017,"size":SIZE,"dry":dry,"path_cells":road,"from_tunnel_steps":steps,
            "overlooks_steps":overlooks,"closed_neighbor_ids":[6047,6014],"tunnel_preserved":True,
            "palette_cells_audited":SIZE[0]*SIZE[1] if root else 0,"water_cells":0,
            "events":0,"transfers":0,"new_ids":0,"fossil_service":False,"center_service":False,
            "trial_active":False,"installed":False,"native":False,"sha256":sha256(raw).hexdigest()}


class Route8Checks(unittest.TestCase):
    def setUp(self):
        self.layers=compile_layers()

    def put(self,z,p,v):
        self.layers[z][p[0]+SIZE[0]*p[1]]=v

    def test_true_ultra_coastal_adjacency_only(self):
        r=receipt(layers=self.layers)
        self.assertEqual(r["closed_neighbor_ids"],[6047,6014])
        self.assertEqual((r["dry"],r["path_cells"]),(1512,440))
        self.assertEqual(r["from_tunnel_steps"],{"r5":87,"center":59,"wooded_end":85})
        self.assertEqual(r["overlooks_steps"],(39,49,57))
        self.assertTrue(r["tunnel_preserved"])
        self.assertFalse(r["water_cells"] or r["fossil_service"] or r["trial_active"] or r["transfers"])

    def test_sealed_tunnel_and_route5(self):
        for p in (TUNNEL_CAP,ROUTE5_CAP):
            self.layers=compile_layers()
            self.put(1,p,0)
            with self.assertRaisesRegex(ValueError,"cap"):
                validate_terrain(self.layers)

    def test_no_entering_wooded_side_approach(self):
        self.put(1,FOSSIL_CAP,0)
        with self.assertRaisesRegex(ValueError,"side approach"):
            validate_terrain(self.layers)

    def test_no_service_at_center(self):
        self.put(1,CENTER_DOOR,0)
        with self.assertRaisesRegex(ValueError,"Center"):
            validate_terrain(self.layers)

    def test_no_navigable_ocean_tile(self):
        self.put(0,COAST_OVERLOOK[0],94)
        with self.assertRaisesRegex(ValueError,"water"):
            validate_terrain(self.layers)


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--frlg",type=Path)
    parser.add_argument("--self-test",action="store_true")
    args=parser.parse_args()
    if args.self_test and not unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(Route8Checks)).wasSuccessful():
        raise SystemExit(1)
    print("MAPID_ALOLA_USUM_ROUTE8_DRY_COAST_OK "+json.dumps(receipt(args.frlg),sort_keys=True))
