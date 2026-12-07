"""Original dry Heahea City approach, with unmounted city blocks and shut services."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import unittest

from alola_iki_stage import CLIFF_CAP, CLIFF_FACE, DIRT, GRASS, HOUSE, TREE, HERE, need, read
from alola_lush_jungle_outer import receipt as jungle_receipt
from alola_akala_route4 import receipt as route4_receipt
from alola_route06_straight_street import receipt as route6_receipt
from alola_trainers_school import audit_palette, map_bytes, rectangle
from alola_verdant_trial_gallery import distances
from registry import parse, validate
from server.ruby_marshal import loads

SIZE=(62,45)
RES={"heahea_city":6002,"route_04":6013,"route_06":6015,"heahea_beach":6041,"digletts_tunnel":6050}
ENDS={"beach":((0,29),(1,29)), "route4":((61,20),(60,20)),
      "route6":((47,0),(47,1)), "digletts_tunnel":((37,44),(37,43))}
FACADES={
    "hotel":((15,7),13,(21,10),(21,11),(16,11,26,14)),
    "lab":((31,13),13,(37,16),(37,17),(33,17,41,19)),
}
BOARDWALK=(4,34,29,37)
BAY_VIEW=(15,37)
SQUARE=(27,24,40,29)
STREETS=((1,28,14,30),(12,24,49,30),(47,19,60,21),(46,1,48,25),(36,26,38,43),
         (20,13,22,25),(36,17,38,28),(9,29,13,36),(26,28,29,35),BOARDWALK,SQUARE)
TREE_BANKS=((1,1,11,9),(11,1,17,4),(29,1,38,5),(50,1,59,7),(52,9,60,16),
            (1,14,6,19),(17,17,18,22),(25,17,29,22),(1,40,7,43),(42,35,49,43),
            (54,31,60,39),(56,24,60,26),(31,32,33,35))
SEA_CUT=((1,38,27,39),(8,40,27,43))
R4_SHA="2813df5ebfbe6eb83c8ff97b448c22b96b0cf7a660ff9356bff32ba6334848c1"
R6_SHA="867d30825ff7b0eeea5145c97f08f2a26ded9021685a19a04ced0dd690448d21"
LUSH_SHA="571e382963419f6526f550ed6a5e5332c054c3221b17c2c1368aa54ab78431ad"


def owners():
    reg=parse((HERE/"extended_registry.json").read_bytes())
    idx=validate(reg)
    records=json.loads((HERE/"alola_lab_candidate.json").read_text(encoding="utf-8"))["maps"]
    for name,n in RES.items():
        key="alola:usum:"+name
        rows=[r for r in records if r["id"]==n or r["key"]==key]
        need(idx.get(n)==key and reg["maps"][key]["state"]=="reserved" and len(rows)==1 and
             (rows[0]["id"],rows[0]["key"],rows[0]["state"])==(n,key,"reference_only"),
             "required Heahea or neighbor reservation has changed")


def features():
    w,h=SIZE
    full=rectangle((0,0,w-1,h-1))
    rim=full-rectangle((1,1,w-2,h-2))
    road=set().union(*(rectangle(b) for b in STREETS))
    cliff=set().union(*(rectangle(b) for b in SEA_CUT))
    trees=(rim|set().union(*(rectangle(b) for b in TREE_BANKS)))-cliff
    rock={p:CLIFF_CAP if p[1]==38 else CLIFF_FACE for p in cliff}
    buildings={}
    roofs=set()
    for (origin,span,_,_,apron) in FACADES.values():
        x0,y0=origin
        road|=rectangle(apron)
        for dy,row in enumerate(HOUSE):
            wide=row[:2]+(row[2],)*(span-4)+row[3:]
            for dx,t in enumerate(wide):
                p=x0+dx,y0+dy
                need(p not in buildings,"the two buildings overlap")
                buildings[p]=t
                if dy==0:
                    roofs.add(p)
    need(not (road&(trees|rock.keys()|buildings.keys()) or buildings.keys()&(trees|rock.keys())),
         "a city street overlaps a wall or building")
    return full,rim,road,trees,rock,buildings,roofs


def build():
    w,h=SIZE
    _,_,road,trees,rock,buildings,_=features()
    g,o,u=[GRASS]*(w*h),[0]*(w*h),[0]*(w*h)
    for x,y in road:
        g[x+y*w]=DIRT
    for (x,y),t in {**dict.fromkeys(trees,TREE),**rock,**buildings}.items():
        o[x+y*w]=t
    return [g,o,u]


def analyze(layers):
    w,h=SIZE
    full,rim,road,trees,rock,buildings,roofs=features()
    g,o,u=layers
    at=lambda z,p:layers[z][p[0]+w*p[1]]
    need(len(g)==len(o)==len(u)==w*h and not any(u),"unreviewed city overlay or extra tile layer")
    need(all(at(1,p)==TREE for p in rim) and all(edge in rim and stand in road for edge,stand in ENDS.values()),
         "an exterior city border opened")
    for _,_,door,stand,apron in FACADES.values():
        need(door in buildings.keys()-roofs and at(1,door)==buildings[door] and
             (stand[0],stand[1]-1)==door and stand in rectangle(apron),
             "a public building entrance became usable")
    obstacles={**dict.fromkeys(trees,TREE),**rock,**buildings}
    need({p:at(1,p) for p in full if at(1,p)}==obstacles,"coast or exterior city blocks differ")
    need({p for p in full if at(0,p)==DIRT}==road and all(v in (GRASS,DIRT) for v in g),
         "dry streets acquired an unapproved floor role")
    floor=full-(obstacles.keys()-roofs)
    origin=ENDS["beach"][1]
    streets=distances(origin,road)
    need(distances(origin,floor).keys()==floor and streets.keys()==road and
         rectangle(BOARDWALK)|rectangle(SQUARE)<=road and BAY_VIEW in road,"harbor promenade or plaza is disconnected")
    need(all(streets[p]==distances(p,road)[origin] for _,p in ENDS.values()) and
         all(k[3] in streets for k in FACADES.values()),"one of the city approaches is no longer bidirectional")
    return set(obstacles)-roofs,len(floor),len(road),{k:streets[p] for k,(_,p) in ENDS.items() if k!="beach"},\
           {k:streets[v[3]] for k,v in FACADES.items()},streets[BAY_VIEW]


def receipt(source=None,layers=None):
    owners()
    layers=build() if layers is None else layers
    blocked,dry,road,approach,doors,bay=analyze(layers)
    slot=1
    d={"size":SIZE}
    if source is not None:
        source=source.resolve(strict=True)
        index=loads(read(source,"Data/MapInfos.rxdata"))
        need(5 in index and set(RES.values()).isdisjoint(index),"source Kanto role or city reservation differs")
        slot=loads(read(source,"Data/Map005.rxdata")).attrs["@tileset_id"]
        audit_palette(source,loads(read(source,"Data/Tilesets.rxdata")),slot,d,layers,blocked)
    raw=map_bytes(d,layers,slot)
    a=loads(raw).attrs
    need(a["@events"]=={} and a["@encounter_list"]==[] and not a["@autoplay_bgm"] and not a["@autoplay_bgs"],
         "this city geometry cannot add gameplay or ferry operations")
    jungle,r4,r6=jungle_receipt(),route4_receipt(),route6_receipt()
    need(tuple(x["sha256"] for x in (jungle,r4,r6))==(LUSH_SHA,R4_SHA,R6_SHA) and
         all(not x["transfers"] for x in (jungle,r4,r6)),"preceding Akala candidates changed")
    return {"reference":6002,"size":SIZE,"dry":dry,"street_cells":road,"from_beach_steps_each_way":approach,
            "closed_building_fronts_steps":doors,"promenade_view_steps":bay,
            "promenade_cells":len(rectangle(BOARDWALK)),"public_square_cells":len(rectangle(SQUARE)),
            "palette_cells_audited":SIZE[0]*SIZE[1] if source else 0,"jungle_preserved":True,
            "route4_route6_preserved":True,"ferry":False,"services":False,"water_tiles":0,
            "events":0,"transfers":0,"new_ids":0,"native":False,"installed":False,"sha256":sha256(raw).hexdigest()}


class CityChecks(unittest.TestCase):
    def setUp(self):
        self.layers=build()

    def put(self,z,p,t):
        self.layers[z][p[0]+p[1]*SIZE[0]]=t

    def test_urban_public_path_not_services(self):
        r=receipt(layers=self.layers)
        self.assertEqual((r["dry"],r["street_cells"],r["promenade_cells"],r["public_square_cells"]),(1785,684,104,84))
        self.assertEqual(r["from_beach_steps_each_way"],{"route4":68,"route6":74,"digletts_tunnel":50})
        self.assertEqual(r["closed_building_fronts_steps"],{"hotel":38,"lab":48})
        self.assertTrue(r["jungle_preserved"] and r["route4_route6_preserved"])
        self.assertFalse(r["ferry"] or r["services"] or r["events"] or r["transfers"])

    def test_refuse_open_city_border(self):
        for p,_ in ENDS.values():
            self.layers=build()
            self.put(1,p,0)
            with self.assertRaisesRegex(ValueError,"border"):
                analyze(self.layers)

    def test_refuse_ferry_or_ocean_access(self):
        self.put(1,(15,38),0)
        with self.assertRaisesRegex(ValueError,"coast"):
            analyze(self.layers)

    def test_refuse_public_building_opening(self):
        self.put(1,FACADES["lab"][2],0)
        with self.assertRaisesRegex(ValueError,"building"):
            analyze(self.layers)

    def test_preserve_long_dry_promenade(self):
        self.put(0,BAY_VIEW,GRASS)
        with self.assertRaisesRegex(ValueError,"floor role"):
            analyze(self.layers)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--frlg",type=Path)
    p.add_argument("--self-test",action="store_true")
    a=p.parse_args()
    if a.self_test and not unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(CityChecks)).wasSuccessful():
        raise SystemExit(1)
    print("MAPID_ALOLA_HEAHEA_DRY_CITY_OK "+json.dumps(receipt(a.frlg),sort_keys=True))
