"""Original Paniola Ranch paddocks and dirt fork, without a game or event mount."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import unittest

from alola_iki_stage import DIRT, GRASS, HOUSE, TREE, HERE, need, read
from alola_paniola_town import receipt as town_receipt
from alola_trainers_school import audit_palette, map_bytes, rectangle
from alola_verdant_trial_gallery import distances
from registry import parse, validate
from server.ruby_marshal import loads

SIZE=(52,38)
IDS={"paniola_ranch":6043,"paniola_town":6003,"pokemon_nursery":6044,"route_05":6014,"route_06":6015}
PORTS={"paniola_town":((8,37),(8,36)),"route_05":((44,0),(44,1)),
       "route_06":((48,37),(48,36))}
GROVES=((1,1,12,4),(18,1,29,3),(36,1,39,6),(1,33,3,36),
        (12,30,21,36),(26,27,29,34),(38,33,41,36),(48,4,50,10),(1,12,3,19))
# Use solid Kanto hedge tiles around each authored pasture; the single gates
# here are merely geometrical gaps, not a stable entry, NPC, ride gate, or event.
PENS={"moomoo":((5,7,20,19),(12,19)), "east_pen":((31,23,42,32),(36,23))}
NURSERY=(34,7)
NURSERY_DOOR,NURSERY_FRONT=(37,10),(37,11)
FRONT_APRON=(34,11,40,14)
FORK=(44,17)
ROAD=((7,22,9,36),(8,21,45,22),(36,23,36,23),(11,20,13,21),(12,19,12,19),(24,17,26,21),
      (25,16,45,18),(43,1,45,22),(45,20,49,22),(47,21,49,36),
      FRONT_APRON,(36,14,38,16))
TOWN_HASH="8ba9d7ef6a7ed828218399deff6fe4f5adb9b15f3132d76893c61de10af79100"


def verify_reservations():
    root=parse((HERE/"extended_registry.json").read_bytes())
    owners=validate(root)
    cat=json.loads((HERE/"alola_lab_candidate.json").read_text(encoding="utf-8"))["maps"]
    for name,n in IDS.items():
        key="alola:usum:"+name
        rows=[r for r in cat if r["id"]==n or r["key"]==key]
        need(owners.get(n)==key and root["maps"][key]["state"]=="reserved" and len(rows)==1 and
             (rows[0]["id"],rows[0]["key"],rows[0]["state"])==(n,key,"reference_only"),
             "ranch or neighboring reservation changed")


def features():
    w,h=SIZE
    full=rectangle((0,0,w-1,h-1))
    rim=full-rectangle((1,1,w-2,h-2))
    trail=set().union(*(rectangle(b) for b in ROAD))
    forest=rim|set().union(*(rectangle(b) for b in GROVES))
    pens={}
    for name,((x0,y0,x1,y1),gate) in PENS.items():
        pasture=rectangle((x0+1,y0+1,x1-1,y1-1))
        edge=rectangle((x0,y0,x1,y1))-pasture
        need(gate in edge and not (edge&forest),"enclosures collide or lack their gate")
        forest|=edge-{gate}
        pens[name]=pasture
    ox,oy=NURSERY
    facade={}
    roof=rectangle((ox,oy,ox+6,oy))
    for y,row in enumerate(HOUSE):
        wide=row[:2]+(row[2],)*3+row[3:]
        facade.update({(ox+x,oy+y):t for x,t in enumerate(wide)})
    need(not (forest&trail or forest&facade.keys() or trail&facade.keys() or
              trail&set().union(*pens.values())),"path overlaps a hedge, pasture or nursery")
    return full,rim,trail,forest,pens,facade,roof


def build():
    w,h=SIZE
    g,o,u=[GRASS]*(w*h),[0]*(w*h),[0]*(w*h)
    _,_,trail,forest,_,facade,_=features()
    for x,y in trail:
        g[x+y*w]=DIRT
    for x,y in forest:
        o[x+y*w]=TREE
    for (x,y),t in facade.items():
        o[x+y*w]=t
    return [g,o,u]


def verify_geometry(layers):
    w,h=SIZE
    full,rim,trail,forest,pens,facade,roof=features()
    g,o,u=layers
    get=lambda z,p:layers[z][p[0]+w*p[1]]
    need(len(g)==len(o)==len(u)==w*h and not any(u),"new overlay or wrong dimensions")
    need(all(get(1,p)==TREE for p in rim) and all(cap in rim and point in trail for cap,point in PORTS.values()),
         "end cap is open")
    need((NURSERY_FRONT[0],NURSERY_FRONT[1]-1)==NURSERY_DOOR and NURSERY_DOOR in facade.keys()-roof and
         get(1,NURSERY_DOOR)==facade[NURSERY_DOOR],"nursery is a closed facade only")
    need({p for p in full if get(1,p)==TREE}==forest and
         {p:get(1,p) for p in full if get(1,p) not in (0,TREE)}==facade,"unreviewed enclosure or landmark")
    need({p for p in full if get(0,p)==DIRT}==trail and all(v in (GRASS,DIRT) for v in g),
         "linear path or ground cover changed")
    blocked=forest|(facade.keys()-roof)
    floor=full-blocked
    s=PORTS["paniola_town"][1]
    seen=distances(s,floor)
    dirt=distances(s,trail)
    need(set(seen)==floor and set(dirt)==trail and rectangle(FRONT_APRON)<=trail,
         "a dry lane or pasture was disconnected")
    for name,pasture in pens.items():
        gate=PENS[name][1]
        need(gate in seen and pasture<=floor and all(get(0,p)==GRASS for p in pasture) and
             not pasture.intersection(distances(s,floor-{gate})),
             "pasture is not exclusively accessible from its penned gate")
    upper,lower=(PORTS[k][1] for k in ("route_05","route_06"))
    need(dirt[upper]==distances(upper,trail)[s] and dirt[lower]==distances(lower,trail)[s] and
         dirt[NURSERY_FRONT]==distances(NURSERY_FRONT,trail)[s] and
         upper in distances(FORK,trail-{lower}) and lower in distances(FORK,trail-{upper}),
         "ranch fork no longer has separate dry ways and return paths")
    return blocked,len(floor),len(trail),(dirt[upper],dirt[lower],dirt[NURSERY_FRONT]),{k:len(v) for k,v in pens.items()}


def receipt(root=None,layers=None):
    verify_reservations()
    layers=build() if layers is None else layers
    blocked,dry,path,steps,pens=verify_geometry(layers)
    d={"size":SIZE}
    slot=1
    if root is not None:
        root=root.resolve(strict=True)
        index=loads(read(root,"Data/MapInfos.rxdata"))
        need(5 in index and set(IDS.values()).isdisjoint(index),"Kanto palette or ranch reservation differs")
        slot=loads(read(root,"Data/Map005.rxdata")).attrs["@tileset_id"]
        audit_palette(root,loads(read(root,"Data/Tilesets.rxdata")),slot,d,layers,blocked)
    raw=map_bytes(d,layers,slot)
    a=loads(raw).attrs
    need(a["@events"]=={} and a["@encounter_list"]==[] and not a["@autoplay_bgm"] and not a["@autoplay_bgs"],
         "standalone ranch physics cannot add live gameplay")
    town=town_receipt()
    need(town["sha256"]==TOWN_HASH and not town["transfers"] and not town["ranch_access"],
         "previous Paniola exterior or closed border changed")
    return {"reference":6043,"size":SIZE,"connected_dry":dry,"trail_cells":path,"paddock_cells":pens,
            "route5_route6_nursery_steps_each_way":steps,"palette_cells_audited":SIZE[0]*SIZE[1] if root else 0,
            "paniola_preserved":True,"closed_endpoints":["paniola_town","route_05","route_06","nursery"],
            "ride_changed":False,"new_ids":0,"events":0,"transfers":0,"breeding":False,"stable":False,
            "trials":False,"installed":False,"native":False,"sha256":sha256(raw).hexdigest()}


class RanchTests(unittest.TestCase):
    def setUp(self):
        self.layers=build()

    def put(self,z,p,tile):
        self.layers[z][p[0]+p[1]*SIZE[0]]=tile

    def test_two_pastures_and_dry_fork(self):
        r=receipt(layers=self.layers)
        self.assertEqual(r["paddock_cells"],{"moomoo":154,"east_pen":80})
        self.assertEqual((r["connected_dry"],r["trail_cells"],r["route5_route6_nursery_steps_each_way"]),(1404,331,(71,68,54)))
        self.assertTrue(r["paniola_preserved"])
        self.assertFalse(r["events"] or r["transfers"] or r["ride_changed"] or r["breeding"])

    def test_no_side_trespass_through_paddock(self):
        self.put(1,(5,13),0)
        with self.assertRaisesRegex(ValueError,"enclosure"):
            verify_geometry(self.layers)

    def test_no_lost_paddock_gate(self):
        self.put(1,PENS["moomoo"][1],TREE)
        with self.assertRaisesRegex(ValueError,"enclosure"):
            verify_geometry(self.layers)

    def test_closed_nursery_facade(self):
        self.put(1,NURSERY_DOOR,0)
        with self.assertRaisesRegex(ValueError,"closed facade"):
            verify_geometry(self.layers)

    def test_sealed_three_external_caps(self):
        for cap,_ in PORTS.values():
            self.layers=build()
            self.put(1,cap,0)
            with self.assertRaisesRegex(ValueError,"end cap"):
                verify_geometry(self.layers)


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--frlg",type=Path)
    parser.add_argument("--self-test",action="store_true")
    args=parser.parse_args()
    if args.self_test and not unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(RanchTests)).wasSuccessful():
        raise SystemExit(1)
    print("MAPID_ALOLA_PANIOLA_RANCH_SOURCE_OK "+json.dumps(receipt(args.frlg),sort_keys=True))
