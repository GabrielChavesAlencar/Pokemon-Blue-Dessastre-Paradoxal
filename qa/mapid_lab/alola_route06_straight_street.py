"""Original Route 6 'Straight Street' exterior, separated from game registration."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import unittest

from alola_iki_stage import CLIFF_CAP, DIRT, GRASS, TREE, HERE, need, read
from alola_paniola_ranch import receipt as ranch_receipt
from alola_trainers_school import audit_palette, map_bytes, rectangle
from alola_verdant_trial_gallery import distances
from registry import parse, validate
from server.ruby_marshal import loads

SIZE=(46,42)
IDS={"route_06":6015,"paniola_ranch":6043,"heahea_city":6002,"royal_avenue":6004,"paniola_town":6003}
CAPS={
    "paniola_ranch":((22,0),(22,1)), "heahea_city":((22,41),(22,40)),
    "royal_avenue":((45,24),(44,24)), "paniola_west_pocket":((0,16),(1,16)),
}
SPINE=(21,1,23,40)
ROYAL=(23,23,44,25)
SIDE=(1,15,21,17)
LIP_UP,LIP_DOWN=(36,32),(36,34)
LOOP_WING=((23,29,37,31),(35,31,37,32),(23,35,37,37),(35,34,37,35))
LOOP_RIM=(34,33,38,33)
POCKETS=((6,8,13,12),(5,21,14,28),(26,9,34,15))
FOREST=((1,1,10,4),(1,5,3,12),(35,1,44,7),(39,8,44,16),(1,20,3,34),
        (5,34,13,40),(26,39,35,40),(40,28,44,37),(24,32,34,34),(38,31,40,35))
RANCH_HASH="4749ea7a7bac4027f190b9dab3d8c75cda2960a47bd039947e6960744bf3b6ca"


def verify_owners():
    reg=parse((HERE/"extended_registry.json").read_bytes())
    lookup=validate(reg)
    catalog=json.loads((HERE/"alola_lab_candidate.json").read_text(encoding="utf-8"))["maps"]
    for name,n in IDS.items():
        key="alola:usum:"+name
        rows=[r for r in catalog if r["id"]==n or r["key"]==key]
        need(lookup.get(n)==key and reg["maps"][key]["state"]=="reserved" and len(rows)==1 and
             (rows[0]["id"],rows[0]["key"],rows[0]["state"])==(n,key,"reference_only"),
             "existing Route 6 identity or separate references changed")


def features():
    w,h=SIZE
    full=rectangle((0,0,w-1,h-1))
    rim=full-rectangle((1,1,w-2,h-2))
    path=set().union(*(rectangle(q) for q in (SPINE,ROYAL,SIDE,*LOOP_WING)))
    rocks=rectangle(LOOP_RIM)
    woods=(rim|set().union(*(rectangle(q) for q in FOREST)))-rocks
    blocks=woods|rocks
    need(not path&blocks and not set().union(*(rectangle(q) for q in POCKETS))&(blocks|path),
         "forest or rock occupies the path or meadow")
    return full,rim,path,rocks,woods


def build():
    w,h=SIZE
    _,_,path,rocks,woods=features()
    g,o,u=[GRASS]*(w*h),[0]*(w*h),[0]*(w*h)
    for x,y in path:
        g[x+y*w]=DIRT
    for x,y in woods:
        o[x+y*w]=TREE
    for x,y in rocks:
        o[x+y*w]=CLIFF_CAP
    return [g,o,u]


def check(layers):
    w,h=SIZE
    full,rim,path,rocks,woods=features()
    g,o,u=layers
    at=lambda z,p:layers[z][p[0]+w*p[1]]
    need(len(g)==len(o)==len(u)==w*h and not any(u),"unexpected overlay or bad layer size")
    need(all(at(1,p)==TREE for p in rim) and
         all(edge in rim and stand in path for edge,stand in CAPS.values()),"an adjacent cap opened")
    need(all(at(1,p)==CLIFF_CAP for p in rocks),"closed southern rock loop became passable")
    need({p:at(1,p) for p in full if at(1,p)}=={**dict.fromkeys(woods,TREE),**dict.fromkeys(rocks,CLIFF_CAP)},
         "an authorized terrain feature was changed")
    need({p for p in full if at(0,p)==DIRT}==path and all(v in (DIRT,GRASS) for v in g),
         "dust road or meadow continuity changed")
    start,end,right,left=(CAPS[k][1] for k in ("paniola_ranch","heahea_city","royal_avenue","paniola_west_pocket"))
    floor=full-woods-rocks
    walk=distances(start,path)
    need(distances(start,floor).keys()==floor and walk.keys()==path,"route is not fully connected on dry land")
    need(all(walk[p]==distances(p,path)[start] for p in (end,right,left)),
         "a branch lost its reciprocal walk within the map")
    spine=rectangle(SPINE)
    need(distances(start,spine)[end]==walk[end] and walk[end]==end[1]-start[1],
         "the travel spine is no longer a straight dry connector")
    need(LIP_DOWN not in distances(LIP_UP,floor-spine) and any(p[1]==33 for p in rocks),
         "the southern dead-end lanes now let a player bypass the main spine")
    need(right in distances(start,path-{left}) and left in distances(start,path-{right}),
         "the Royal and west pockets were joined or made mandatory")
    return woods|rocks,len(floor),len(path),(walk[end],walk[right],walk[left])


def receipt(source=None,layers=None):
    verify_owners()
    layers=build() if layers is None else layers
    blocked,dry,path,steps=check(layers)
    d={"size":SIZE}
    slot=1
    if source is not None:
        source=source.resolve(strict=True)
        idx=loads(read(source,"Data/MapInfos.rxdata"))
        need(5 in idx and set(IDS.values()).isdisjoint(idx),"Kanto palette or a reserved source ID changed")
        slot=loads(read(source,"Data/Map005.rxdata")).attrs["@tileset_id"]
        audit_palette(source,loads(read(source,"Data/Tilesets.rxdata")),slot,d,layers,blocked)
    raw=map_bytes(d,layers,slot)
    a=loads(raw).attrs
    need(a["@events"]=={} and a["@encounter_list"]==[] and not a["@autoplay_bgm"] and not a["@autoplay_bgs"],
         "isolated route contains active gameplay")
    ranch=ranch_receipt()
    need(ranch["sha256"]==RANCH_HASH and not ranch["transfers"],"previous Paniola Ranch exterior changed")
    return {"reference":6015,"size":SIZE,"dry_cells":dry,"dirt_road_cells":path,
            "from_ranch_view_to_heahea_royal_west_steps_each_way":steps,
            "closed_rock_count":len(rectangle(LOOP_RIM)),"dry_meadow_count":len(POCKETS),
            "palette_cells_audited":SIZE[0]*SIZE[1] if source else 0,
            "ranch_preserved":True,"closed_references":sorted(CAPS),"water_cells":0,
            "events":0,"new_ids":0,"transfers":0,"ride_changed":False,"installed":False,
            "native":False,"sha256":sha256(raw).hexdigest()}


class Route6Tests(unittest.TestCase):
    def setUp(self):
        self.layers=build()

    def put(self,z,p,tile):
        self.layers[z][p[0]+p[1]*SIZE[0]]=tile

    def test_straight_street_and_branch_harbors(self):
        r=receipt(layers=self.layers)
        self.assertEqual(r["from_ranch_view_to_heahea_royal_west_steps_each_way"],(39,45,36))
        self.assertEqual((r["closed_rock_count"],r["dry_cells"],r["dirt_road_cells"]),(5,1348,333))
        self.assertTrue(r["ranch_preserved"])
        self.assertFalse(r["ride_changed"] or r["events"] or r["transfers"] or r["new_ids"])

    def test_do_not_erase_south_rocks(self):
        self.put(1,(36,33),0)
        with self.assertRaisesRegex(ValueError,"rock loop"):
            check(self.layers)

    def test_do_not_open_royal_or_west_pocket(self):
        for name in ("royal_avenue","paniola_west_pocket"):
            self.layers=build()
            self.put(1,CAPS[name][0],0)
            with self.assertRaisesRegex(ValueError,"cap"):
                check(self.layers)

    def test_do_not_erase_side_road(self):
        self.put(0,(18,16),GRASS)
        with self.assertRaisesRegex(ValueError,"continuity"):
            check(self.layers)

    def test_do_not_grow_a_wall_on_the_main_lane(self):
        self.put(1,(22,21),TREE)
        with self.assertRaisesRegex(ValueError,"terrain"):
            check(self.layers)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--frlg",type=Path)
    p.add_argument("--self-test",action="store_true")
    args=p.parse_args()
    if args.self_test and not unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(Route6Tests)).wasSuccessful():
        raise SystemExit(1)
    print("MAPID_ALOLA_ROUTE6_STRAIGHT_STREET_OK "+json.dumps(receipt(args.frlg),sort_keys=True))
