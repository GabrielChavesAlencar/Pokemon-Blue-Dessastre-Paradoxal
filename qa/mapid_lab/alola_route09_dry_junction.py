"""Original Route 9 coastal junction: dry streets around isolated inert landmarks."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import unittest

from alola_iki_stage import CLIFF_CAP, CLIFF_FACE, DIRT, GRASS, HOUSE, TREE, HERE, need, read
from alola_diglett_north_dry import receipt as north_receipt
from alola_diglett_south_dry import receipt as south_receipt
from alola_trainers_school import audit_palette, map_bytes, rectangle
from alola_verdant_trial_gallery import distances
from registry import parse, validate
from server.ruby_marshal import loads

SIZE=(42,29)
RES={"route_09":6018,"digletts_tunnel":6050,"konikoni_city":6005,"memorial_hill":6051}
APPROACHES={"diglett":((18,0),(18,1)),"konikoni":((0,14),(1,14)),"memorial":((41,13),(40,13))}
STATION,STATION_FACE,STATION_STAND=(23,4),(26,7),(26,8)
STATION_YARD=(23,8,30,10)
OVERLOOK=(18,24)
TRAIL=((17,1,19,14),(1,13,21,15),(19,12,40,14),(25,8,27,13),STATION_YARD,
       (11,14,13,22),(11,21,24,23),(22,14,24,22),(17,22,22,24))
WOODS=((1,1,7,5),(11,1,14,6),(23,1,29,2),(34,1,40,5),(29,17,39,21),
       (3,17,6,21),(32,22,37,25),(7,7,10,9))
CAPE=((1,25,28,27),(1,22,9,24),(24,24,29,26),(10,24,15,24),(34,26,40,27))
RIM_ROCK=((18,16),(18,17),(18,18),(19,18))
DG_NORTH_SHA="941533bbdd080e0e6709138b546cd8dc6346aa57dacbed1c6308ddcb979d4d74"
DG_SOUTH_SHA="bfff3d2f737e016c527ebad41fb10c452c88b3fa20f861a6a01e6e1d661dd62d"


def verify_owners():
    reg=parse((HERE/"extended_registry.json").read_bytes())
    lookup=validate(reg)
    rows=json.loads((HERE/"alola_lab_candidate.json").read_text(encoding="utf-8"))["maps"]
    for name,n in RES.items():
        key="alola:usum:"+name
        records=[r for r in rows if r["key"]==key or r["id"]==n]
        need(lookup.get(n)==key and reg["maps"][key]["state"]=="reserved" and len(records)==1 and
             (records[0]["id"],records[0]["key"],records[0]["state"])==(n,key,"reference_only"),
             "Route 9 and adjacent exterior reservations changed")


def geometry():
    w,h=SIZE
    grid=rectangle((0,0,w-1,h-1))
    rim=grid-rectangle((1,1,w-2,h-2))
    path=set().union(*(rectangle(b) for b in TRAIL))
    forest=rim|set().union(*(rectangle(b) for b in WOODS))
    cape=set().union(*(rectangle(b) for b in CAPE))|set(RIM_ROCK)
    rock={p:CLIFF_CAP if p[1] in (24,25) else CLIFF_FACE for p in cape}
    x0,y0=STATION
    shell={}
    roof=rectangle((x0,y0,x0+6,y0))
    for dy,row in enumerate(HOUSE):
        for dx,t in enumerate(row[:2]+(row[2],)*3+row[3:]):
            shell[x0+dx,y0+dy]=t
    need(not(path&(forest|rock.keys()|shell.keys()) or forest&rock.keys() or
             shell.keys()&(forest|rock.keys())),"shore, station or path geometry overlaps")
    return grid,rim,path,forest,rock,shell,roof


def build():
    w,h=SIZE
    _,_,path,forest,rock,shell,_=geometry()
    g,o,u=[GRASS]*(w*h),[0]*(w*h),[0]*(w*h)
    for x,y in path:
        g[x+y*w]=DIRT
    for (x,y),t in {**dict.fromkeys(forest,TREE),**rock,**shell}.items():
        o[x+y*w]=t
    return [g,o,u]


def check(layers):
    w,h=SIZE
    grid,rim,path,forest,rock,shell,roof=geometry()
    g,o,u=layers
    at=lambda z,p:layers[z][p[0]+w*p[1]]
    need(len(g)==len(o)==len(u)==w*h and not any(u),"unrecognized overlay on dry exterior")
    need(all(at(1,p)==TREE for p in rim) and
         all(edge in rim and stand in path for edge,stand in APPROACHES.values()),"one of the three caps opened")
    need(STATION_FACE in shell.keys()-roof and at(1,STATION_FACE)==shell[STATION_FACE] and
         (STATION_STAND[0],STATION_STAND[1]-1)==STATION_FACE,"police exterior door became open")
    walls={**dict.fromkeys(forest,TREE),**rock,**shell}
    need({p:at(1,p) for p in grid if at(1,p)}==walls,"dry bluff or closed obstacle changed")
    need({p for p in grid if at(0,p)==DIRT}==path and all(v in (GRASS,DIRT) for v in g),"water or foreign floor")
    floor=grid-(walls.keys()-roof)
    entry=APPROACHES["diglett"][1]
    way=distances(entry,path)
    need(way.keys()==path and distances(entry,floor).keys()==floor and
         {STATION_STAND,OVERLOOK}<=way.keys(),"coastal trail, facade or fork is disconnected")
    # Perimeter loop is optional: both landlocked ends are reachable without
    # entering the southern overlook, but the overlook has both return paths.
    coastward={p for p in path if p[1]>=18}
    need(all(stand in distances(entry,path-coastward) for _,stand in APPROACHES.values()),
         "an external approach became tied to the optional coast loop")
    for cut in (rectangle((11,17,13,17)),rectangle((22,17,24,17))):
        need(OVERLOOK in distances(entry,path-cut),"one of the dry return legs is missing")
    k,m=(APPROACHES[k][1] for k in ("konikoni","memorial"))
    need(way[k]==distances(k,path)[entry] and way[m]==distances(m,path)[entry],"an approach no longer returns")
    return set(walls)-roof,len(floor),len(path),(way[k],way[m],way[STATION_STAND],way[OVERLOOK])


def receipt(root=None,layers=None):
    verify_owners()
    layers=build() if layers is None else layers
    blocked,dry,road,steps=check(layers)
    d={"size":SIZE}
    slot=1
    if root is not None:
        root=root.resolve(strict=True)
        index=loads(read(root,"Data/MapInfos.rxdata"))
        need(5 in index and set(RES.values()).isdisjoint(index),"native palette or ID reservation differs")
        slot=loads(read(root,"Data/Map005.rxdata")).attrs["@tileset_id"]
        audit_palette(root,loads(read(root,"Data/Tilesets.rxdata")),slot,d,layers,blocked)
    raw=map_bytes(d,layers,slot)
    a=loads(raw).attrs
    need(a["@events"]=={} and not a["@encounter_list"] and not a["@autoplay_bgm"] and not a["@autoplay_bgs"],
         "Route 9 dry source cannot add story, actors or services")
    ns,ss=north_receipt(),south_receipt()
    need(ns["sha256"]==DG_NORTH_SHA and ns["heahea_preserved"] and ss["sha256"]==DG_SOUTH_SHA and
         not ss["route9_connection"] and not ss["transfers"],"previous Diglett galleries or Heahea have changed")
    return {"reference":6018,"size":SIZE,"dry_connected":dry,"trail_cells":road,
            "from_tunnel_west_east_station_and_coast_steps_each_way":steps,
            "closed_neighbors":[6050,6005,6051],"two_coastal_return_lanes":True,
            "diglett_both_preserved":True,"heahea_preserved":True,
            "palette_cells_audited":SIZE[0]*SIZE[1] if root else 0,
            "water":False,"station_open":False,"police_actors":False,"story":False,
            "events":0,"transfers":0,"new_ids":0,"installed":False,"native":False,
            "sha256":sha256(raw).hexdigest()}


class Route9Checks(unittest.TestCase):
    def setUp(self):
        self.layers=build()

    def put(self,z,p,t):
        self.layers[z][p[0]+SIZE[0]*p[1]]=t

    def test_three_sealed_approaches_and_two_returns(self):
        r=receipt(layers=self.layers)
        self.assertEqual(r["closed_neighbors"],[6050,6005,6051])
        self.assertEqual((r["dry_connected"],r["trail_cells"],r["from_tunnel_west_east_station_and_coast_steps_each_way"]),(697,266,(30,34,23,31)))
        self.assertTrue(r["two_coastal_return_lanes"] and r["diglett_both_preserved"] and r["heahea_preserved"])
        self.assertFalse(r["water"] or r["station_open"] or r["police_actors"] or r["transfers"])

    def test_no_open_konikoni_or_other_caps(self):
        for edge,_ in APPROACHES.values():
            self.layers=build()
            self.put(1,edge,0)
            with self.assertRaisesRegex(ValueError,"caps"):
                check(self.layers)

    def test_no_police_interior(self):
        self.put(1,STATION_FACE,0)
        with self.assertRaisesRegex(ValueError,"door"):
            check(self.layers)

    def test_no_water_tiles(self):
        self.put(0,OVERLOOK,94)
        with self.assertRaisesRegex(ValueError,"water"):
            check(self.layers)

    def test_no_shore_wall_bypass(self):
        self.put(1,(18,25),0)
        with self.assertRaisesRegex(ValueError,"bluff"):
            check(self.layers)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--frlg",type=Path)
    p.add_argument("--self-test",action="store_true")
    a=p.parse_args()
    if a.self_test and not unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(Route9Checks)).wasSuccessful():
        raise SystemExit(1)
    print("MAPID_ALOLA_ROUTE9_DRY_JUNCTION_OK "+json.dumps(receipt(a.frlg),sort_keys=True))
