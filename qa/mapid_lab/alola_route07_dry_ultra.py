"""Original dry Route 7: a coastal trail, volcanic approach, and unopened USUM tunnel."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import unittest

from alola_iki_stage import CLIFF_CAP, CLIFF_FACE, DIRT, GRASS, STAIRS, TREE, HERE, need, read
from alola_royal_avenue_exterior import receipt as royal_receipt
from alola_trainers_school import audit_palette, map_bytes, rectangle
from alola_verdant_trial_gallery import distances
from registry import parse, validate
from server.ruby_marshal import loads

SIZE=(53,41)
RES={"route_07":6016,"royal_avenue":6004,"wela_volcano_park":6046,"dividing_peak_tunnel":6047}
ROYAL,ROYAL_CAP=(23,39),(23,40)
WELA,WELA_CAP=(1,18),(0,18)
TUNNEL,TUNNEL_CAP=(38,1),(38,0)
SAND=(540,541,542,543)  # Pinned Kanto Outside sand roles, as at Big Wave Beach.
TRAIL=((22,29,24,39),(22,27,31,29),(30,18,32,29),(20,17,32,19),
       (1,17,20,19),(30,15,40,17),(37,1,39,16),(30,27,36,29),(26,34,34,36))
BEACH=((37,24,45,33),(39,32,49,36),(44,18,47,23),(45,20,48,25),(34,27,40,36))
FOOTHILL_STAIR=((9,10),(9,11))  # 3 tiles west-east on each of two rows.
WELA_LANE=((8,10,10,18),(2,8,10,10),(1,18,9,19))
WEST_RIM=((1,8,1,16),(1,7,11,7),(11,8,11,16),(1,20,20,20))
SHRUB=((1,1,14,5),(18,1,28,6),(20,8,29,10),(4,23,9,30),(11,30,15,39),
       (3,34,6,39),(38,37,47,39),(41,1,51,5),(45,10,51,14))
COAST=((49,16,51,27),(50,28,51,35),(47,15,51,16))
SHORELINE=((47,23),(45,30),(45,35))
ROYAL_HASH="f964e893d9f4c3b24a7c880965179d1a9123e558297f55c316f9b589a34691c3"


def verify_owners():
    reg=parse((HERE/"extended_registry.json").read_bytes())
    by_id=validate(reg)
    cat=json.loads((HERE/"alola_lab_candidate.json").read_text(encoding="utf-8"))["maps"]
    for name,n in RES.items():
        key="alola:usum:"+name
        rows=[r for r in cat if r["id"]==n or r["key"]==key]
        need(by_id.get(n)==key and reg["maps"][key]["state"]=="reserved" and len(rows)==1 and
             (rows[0]["id"],rows[0]["key"],rows[0]["state"])==(n,key,"reference_only"),
             "Route 7 and the three Ultra exterior reservations must remain distinct")


def features():
    w,h=SIZE
    full=rectangle((0,0,w-1,h-1))
    rim=full-rectangle((1,1,w-2,h-2))
    paths=set().union(*(rectangle(b) for b in (*TRAIL,*WELA_LANE)))
    sands=set().union(*(rectangle(b) for b in BEACH))-paths
    coast=set().union(*(rectangle(b) for b in COAST))
    foothill=set().union(*(rectangle(b) for b in WEST_RIM))
    trees=rim|set().union(*(rectangle(b) for b in SHRUB))
    stairs={(x0+i-1,y):tile for (x0,y),row in zip(FOOTHILL_STAIR,STAIRS,strict=True) for i,tile in enumerate(row)}
    blocks={p:CLIFF_FACE for p in coast}
    blocks.update({p:CLIFF_CAP for p in foothill})
    need(stairs.keys()<=paths and not ((paths|sands)&(trees|blocks.keys()) or trees&blocks.keys()),
         "sand or road overlaps a vegetation/rock barrier")
    return full,rim,paths,sands,trees,blocks,stairs


def build():
    w,h=SIZE
    _,_,paths,sands,trees,blocks,stairs=features()
    g,o,u=[GRASS]*(w*h),[0]*(w*h),[0]*(w*h)
    for x,y in paths:
        g[x+y*w]=stairs.get((x,y),DIRT)
    for x,y in sands:
        g[x+y*w]=SAND[(x+y)%len(SAND)]
    for (x,y),t in {**dict.fromkeys(trees,TREE),**blocks}.items():
        o[x+y*w]=t
    # The north boundary is the USUM tunnel, not Route 8. Its terminal
    # face is an authored cap rather than an active campaign barricade.
    o[TUNNEL_CAP[0]+TUNNEL_CAP[1]*w]=CLIFF_FACE
    return [g,o,u]


def check(layers):
    w,h=SIZE
    full,rim,path,sand,trees,blocks,stairs=features()
    g,o,u=layers
    at=lambda z,p:layers[z][p[0]+p[1]*w]
    need(len(g)==len(o)==len(u)==w*h and not any(u),"unexpected terrain layer")
    need({ROYAL_CAP,WELA_CAP,TUNNEL_CAP}<=rim and all(at(1,p)==(CLIFF_FACE if p==TUNNEL_CAP else TREE) for p in rim),
         "one of the three Ultra borders opened")
    obstacles={**dict.fromkeys(trees,TREE),**blocks,TUNNEL_CAP:CLIFF_FACE}
    need({p:at(1,p) for p in full if at(1,p)}==obstacles,"foothill or rocky shore cut altered")
    need({p for p in full if at(0,p) in SAND}==sand and
         {p for p in full if at(0,p) not in SAND+(GRASS,)}==path and
         all(at(0,p)==t for p,t in stairs.items()) and all(at(0,p)==DIRT for p in path-stairs.keys()),
         "some sand or stairs have unauthorized terrain")
    floor=full-obstacles.keys()
    trail=path|sand
    d=distances(ROYAL,floor)
    track=distances(ROYAL,trail)
    need(d.keys()==floor and track.keys()==trail and {TUNNEL,WELA,*SHORELINE}<=track.keys(),
         "disconnected approach or dry beach pocket")
    need(all(track[p]==distances(p,trail)[ROYAL] for p in (WELA,TUNNEL,*SHORELINE)),
         "approach does not permit a dry return")
    need(set(SHORELINE)<=sand and TUNNEL not in sand and WELA not in sand,
         "coastal sand cannot act as a route boundary")
    return set(obstacles),len(floor),len(path),len(sand),(track[WELA],track[TUNNEL]),tuple(track[p] for p in SHORELINE)


def receipt(src=None,layers=None):
    verify_owners()
    layers=build() if layers is None else layers
    blocked,dry,road,sand,steps,shore=check(layers)
    d={"size":SIZE}
    slot=1
    if src is not None:
        src=src.resolve(strict=True)
        index=loads(read(src,"Data/MapInfos.rxdata"))
        need(5 in index and set(RES.values()).isdisjoint(index),"native Kanto palette or reserved identity differs")
        slot=loads(read(src,"Data/Map005.rxdata")).attrs["@tileset_id"]
        audit_palette(src,loads(read(src,"Data/Tilesets.rxdata")),slot,d,layers,blocked)
    raw=map_bytes(d,layers,slot)
    a=loads(raw).attrs
    need(a["@events"]=={} and a["@encounter_list"]==[] and not a["@autoplay_bgm"] and not a["@autoplay_bgs"],
         "unmounted source asserted gameplay")
    royal=royal_receipt()
    need(royal["sha256"]==ROYAL_HASH and royal["route6_preserved"] and not royal["transfers"],
         "Royal Avenue or prior source changed")
    return {"reference":6016,"size":SIZE,"connected_dry":dry,"road_cells":road,"sand_cells":sand,
            "to_wela_and_tunnel_each_way":steps,"three_dry_overlooks":shore,
            "sealed_north_reference":6047,"direct_route8":False,"royal_preserved":True,
            "palette_cells_audited":SIZE[0]*SIZE[1] if src else 0,"ride_changed":False,"water_cells":0,
            "events":0,"transfers":0,"new_ids":0,"installed":False,"native":False,"sha256":sha256(raw).hexdigest()}


class Route7Checks(unittest.TestCase):
    def setUp(self):
        self.layers=build()

    def put(self,z,p,t):
        self.layers[z][p[0]+SIZE[0]*p[1]]=t

    def test_ultra_tunnel_and_dry_beach(self):
        r=receipt(layers=self.layers)
        self.assertEqual(r["sealed_north_reference"],6047)
        self.assertEqual((r["connected_dry"],r["road_cells"],r["sand_cells"],r["to_wela_and_tunnel_each_way"]),(1473,336,189,(57,53)))
        self.assertTrue(r["royal_preserved"])
        self.assertFalse(r["direct_route8"] or r["water_cells"] or r["ride_changed"] or r["transfers"])

    def test_do_not_reopen_wela_park_or_tunnel(self):
        for p in (WELA_CAP,TUNNEL_CAP):
            self.layers=build()
            self.put(1,p,0)
            with self.assertRaisesRegex(ValueError,"borders"):
                check(self.layers)

    def test_do_not_replace_sand(self):
        self.put(0,SHORELINE[1],GRASS)
        with self.assertRaisesRegex(ValueError,"sand"):
            check(self.layers)

    def test_do_not_change_dry_slopes(self):
        self.put(0,(9,10),DIRT)
        with self.assertRaisesRegex(ValueError,"stairs"):
            check(self.layers)

    def test_no_open_coastal_gap(self):
        self.put(1,(50,24),0)
        with self.assertRaisesRegex(ValueError,"rocky"):
            check(self.layers)


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--frlg",type=Path)
    parser.add_argument("--self-test",action="store_true")
    args=parser.parse_args()
    if args.self_test and not unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(Route7Checks)).wasSuccessful():
        raise SystemExit(1)
    print("MAPID_ALOLA_USUM_ROUTE7_DRY_OK "+json.dumps(receipt(args.frlg),sort_keys=True))
