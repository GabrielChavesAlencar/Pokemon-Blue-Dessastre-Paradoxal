"""Original Konikoni market street and lighthouse bluff, both exterior-only."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import unittest

from alola_iki_stage import CLIFF_CAP, CLIFF_FACE, DIRT, GRASS, HOUSE, TREE, HERE, need, read
from alola_route09_dry_junction import receipt as route9_receipt
from alola_trainers_school import audit_palette, map_bytes, rectangle
from alola_verdant_trial_gallery import distances
from registry import parse, validate
from server.ruby_marshal import loads

SIZE=(59,44)
REF={"konikoni_city":6005,"route_09":6018}
ENTRY,ENTRY_CAP=(57,31),(58,31)
LIGHT_TOP=(19,3,24,7)
LIGHT_STAND=(21,8)
UPPER_FRONT=(16,8,27,12)
MARKET_AISLE=(10,27,37,30)
DOCK_LOOK=(4,22)
FACADES={
    "jewelry":((12,18),9,(16,21),(16,22),(12,22,20,23)),
    "center":((12,32),9,(16,35),(16,36),(12,36,20,38)),
}
STALLS=((10,24),(19,24),(27,24),(32,24))
DUST=((29,29,57,32),MARKET_AISLE,(21,29,23,38),(17,36,23,38),(15,22,17,27),
      (6,21,11,23),(11,22,12,23),(3,21,7,23),(23,22,25,27),(22,10,25,23),UPPER_FRONT)
BANK=((1,1,9,7),(11,1,14,4),(28,1,35,6),(40,1,46,8),(51,1,57,8),(38,9,48,12),
      (1,9,8,13),(1,31,8,42),(24,35,33,41),(42,35,54,42),(36,16,42,23),(48,16,56,23))
SOUTHERN_ROCK=((1,24,5,28),(2,16,4,20),(20,1,24,2),(9,37,9,40))
R9_SHA="a618b325e7c850881f95381f66f6073a3b745cb82ea22e7f75cce220b3f87b52"


def identities():
    r=parse((HERE/"extended_registry.json").read_bytes())
    ids=validate(r)
    candidates=json.loads((HERE/"alola_lab_candidate.json").read_text(encoding="utf-8"))["maps"]
    for name,n in REF.items():
        key="alola:usum:"+name
        rows=[q for q in candidates if q["key"]==key or q["id"]==n]
        need(ids.get(n)==key and r["maps"][key]["state"]=="reserved" and len(rows)==1 and
             (rows[0]["id"],rows[0]["key"],rows[0]["state"])==(n,key,"reference_only"),
             "Konikoni or Route 9 reserved content changed")


def geometry():
    w,h=SIZE
    everything=rectangle((0,0,w-1,h-1))
    rim=everything-rectangle((1,1,w-2,h-2))
    paved=set().union(*(rectangle(b) for b in DUST))
    forest=rim|set().union(*(rectangle(b) for b in BANK))
    rocks={p:CLIFF_FACE for b in SOUTHERN_ROCK for p in rectangle(b)}
    rocks.update({p:CLIFF_CAP for p in rectangle(LIGHT_TOP)})
    shapes={}
    roofs=set()

    def add(origin,rows):
        ox,oy=origin
        for dy,row in enumerate(rows):
            for dx,t in enumerate(row):
                p=ox+dx,oy+dy
                need(p not in shapes,"duplicate market exterior footprint")
                shapes[p]=t
                if dy==0:
                    roofs.add(p)
    for x0,y0 in STALLS:
        add((x0,y0),tuple(row[:4] for row in HOUSE[:3]))
    for origin,span,_,_,apron in FACADES.values():
        paved|=rectangle(apron)
        add(origin,tuple(row[:2]+(row[2],)*(span-4)+row[3:] for row in HOUSE))
    need(not (paved&(forest|rocks.keys()|shapes.keys()) or forest&rocks.keys() or
              shapes.keys()&(forest|rocks.keys())),"market paving, roofs or coastal cliff overlap")
    return everything,rim,paved,forest,rocks,shapes,roofs


def build():
    w,h=SIZE
    _,_,path,forest,rock,shapes,_=geometry()
    g,o,u=[GRASS]*(w*h),[0]*(w*h),[0]*(w*h)
    for x,y in path:
        g[x+y*w]=DIRT
    for (x,y),t in {**dict.fromkeys(forest,TREE),**rock,**shapes}.items():
        o[x+y*w]=t
    return [g,o,u]


def check(layers):
    w,h=SIZE
    full,rim,path,forest,rocks,shapes,roofs=geometry()
    g,o,u=layers
    at=lambda z,p:layers[z][p[0]+w*p[1]]
    need(len(g)==len(o)==len(u)==w*h and not any(u),"unsupported additional object layer")
    need(ENTRY_CAP in rim and all(at(1,p)==TREE for p in rim),"Konikoni's Route 9 cap or town rim opened")
    for _,_,door,stand,apron in FACADES.values():
        need(door in shapes.keys()-roofs and at(1,door)==shapes[door] and (stand[0],stand[1]-1)==door and
             stand in rectangle(apron),"market or healing frontage opened")
    obstacle={**dict.fromkeys(forest,TREE),**rocks,**shapes}
    need({p:at(1,p) for p in full if at(1,p)}==obstacle and all(at(1,p)==CLIFF_CAP for p in rectangle(LIGHT_TOP)),
         "solid lighthouse base, market berth or shore cliff changed")
    need({p for p in full if at(0,p)==DIRT}==path and all(t in (GRASS,DIRT) for t in g),
         "street or market track has an unexpected floor tile")
    floor=full-(obstacle.keys()-roofs)
    road=distances(ENTRY,path)
    need(road.keys()==path and distances(ENTRY,floor).keys()==floor and
         {LIGHT_STAND,DOCK_LOOK,*[q[3] for q in FACADES.values()]}<=road.keys(),"street or civic location isolated")
    checks={key:v[3] for key,v in FACADES.items()}|{"lighthouse":LIGHT_STAND,"dock_view":DOCK_LOOK}
    need(all(road[p]==distances(p,path)[ENTRY] for p in checks.values()),"public street cannot offer a safe return")
    need(all((sx+2,sy+3) in road and (sx+2,sy+2) not in floor for sx,sy in STALLS),
         "storefront stalls are not separate sealed exterior silhouettes")
    return set(obstacle)-roofs,len(floor),len(path),{k:road[p] for k,p in checks.items()}


def receipt(source=None,layers=None):
    identities()
    layers=build() if layers is None else layers
    walls,dry,road,steps=check(layers)
    d={"size":SIZE}
    slot=1
    if source is not None:
        source=source.resolve(strict=True)
        index=loads(read(source,"Data/MapInfos.rxdata"))
        need(5 in index and set(REF.values()).isdisjoint(index),"native Kanto palette or regional ownership differs")
        slot=loads(read(source,"Data/Map005.rxdata")).attrs["@tileset_id"]
        audit_palette(source,loads(read(source,"Data/Tilesets.rxdata")),slot,d,layers,walls)
    raw=map_bytes(d,layers,slot)
    a=loads(raw).attrs
    need(a["@events"]=={} and a["@encounter_list"]==[] and not a["@autoplay_bgm"] and not a["@autoplay_bgs"],
         "exterior may not host service, items or story")
    old=route9_receipt()
    need(old["sha256"]==R9_SHA and old["heahea_preserved"] and not old["transfers"],"Route 9 or Heahea source changed")
    return {"reference":6005,"size":SIZE,"dry_connected":dry,"street_cells":road,
            "market_stalls":len(STALLS),"paved_market_cells":len(rectangle(MARKET_AISLE)),
            "solid_lighthouse_base_cells":len(rectangle(LIGHT_TOP)),"steps_each_way":steps,
            "route9_preserved":True,"heahea_preserved":True,"palette_cells_audited":SIZE[0]*SIZE[1] if source else 0,
            "closed_route9_reference":6018,"water":False,"interiors":False,"services":False,
            "story":False,"items":0,"events":0,"transfers":0,"new_ids":0,"installed":False,"native":False,
            "sha256":sha256(raw).hexdigest()}


class KonikoniChecks(unittest.TestCase):
    def setUp(self):
        self.layers=build()

    def put(self,z,p,t):
        self.layers[z][p[0]+SIZE[0]*p[1]]=t

    def test_market_and_north_outlook(self):
        r=receipt(layers=self.layers)
        self.assertEqual((r["market_stalls"],r["paved_market_cells"],r["solid_lighthouse_base_cells"]),(4,112,30))
        self.assertEqual((r["dry_connected"],r["street_cells"]),(1503,428))
        self.assertEqual(r["steps_each_way"],{"jewelry":50,"center":48,"lighthouse":59,"dock_view":62})
        self.assertTrue(r["route9_preserved"] and r["heahea_preserved"])
        self.assertFalse(r["water"] or r["services"] or r["events"] or r["transfers"])

    def test_no_route9_transfer(self):
        self.put(1,ENTRY_CAP,0)
        with self.assertRaisesRegex(ValueError,"cap"):
            check(self.layers)

    def test_no_jewelry_service(self):
        self.put(1,FACADES["jewelry"][2],0)
        with self.assertRaisesRegex(ValueError,"frontage"):
            check(self.layers)

    def test_no_light_access(self):
        self.put(1,(21,7),0)
        with self.assertRaisesRegex(ValueError,"lighthouse"):
            check(self.layers)

    def test_no_water_at_dock_edge(self):
        self.put(0,DOCK_LOOK,94)
        with self.assertRaisesRegex(ValueError,"floor"):
            check(self.layers)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--frlg",type=Path)
    p.add_argument("--self-test",action="store_true")
    a=p.parse_args()
    if a.self_test and not unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(KonikoniChecks)).wasSuccessful():
        raise SystemExit(1)
    print("MAPID_ALOLA_KONIKONI_MARKET_EXTERIOR_OK "+json.dumps(receipt(a.frlg),sort_keys=True))
