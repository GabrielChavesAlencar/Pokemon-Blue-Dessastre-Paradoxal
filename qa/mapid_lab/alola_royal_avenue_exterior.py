"""Original Royal Avenue: octagonal plaza and two closed Kanto-style landmark facades."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import unittest

from alola_iki_stage import DIRT, GRASS, HOUSE, TREE, HERE, need, read
from alola_route06_straight_street import receipt as route6_receipt
from alola_trainers_school import audit_palette, map_bytes, rectangle
from alola_verdant_trial_gallery import distances
from registry import parse, validate
from server.ruby_marshal import loads

SIZE=(57,43)
IDS={"royal_avenue":6004,"route_06":6015,"route_07":6016,"battle_royal_dome":6056}
WEST,WEST_CAP=(1,26),(0,26)
NE,NE_CAP=(52,1),(52,0)
PLAZA=(26,26)
FRONTAGES={
    "dome": ((18,7),15,(25,10),(25,11),(21,11,29,13)),
    "mart": ((40,9),11,(45,12),(45,13),(42,13,48,16)),
}
PAVING=((1,25,20,27),(24,12,26,20),(34,25,53,27),(51,1,53,26),(45,15,52,17))
GROVES=((1,1,8,8),(12,1,15,5),(34,1,39,5),(1,33,8,41),
        (9,17,13,20),(42,29,47,34),(45,36,55,41),(17,38,25,41),(54,9,55,14))
R6_HASH="867d30825ff7b0eeea5145c97f08f2a26ded9021685a19a04ced0dd690448d21"


def ownership():
    reg=parse((HERE/"extended_registry.json").read_bytes())
    lookup=validate(reg)
    catalog=json.loads((HERE/"alola_lab_candidate.json").read_text(encoding="utf-8"))["maps"]
    for name,n in IDS.items():
        key="alola:usum:"+name
        rows=[r for r in catalog if r["key"]==key or r["id"]==n]
        need(lookup.get(n)==key and reg["maps"][key]["state"]=="reserved" and len(rows)==1 and
             (rows[0]["id"],rows[0]["key"],rows[0]["state"])==(n,key,"reference_only"),
             "Royal Avenue or an adjacent reserved label has moved")


def features():
    w,h=SIZE
    full=rectangle((0,0,w-1,h-1))
    rim=full-rectangle((1,1,w-2,h-2))
    woods=rim|set().union(*(rectangle(b) for b in GROVES))
    # The chamfered plaza is a genuine closed ring around a planted centerpiece;
    # the four sides have a uniform dry walkway without mystery doors.
    cx,cy=PLAZA
    radius=lambda p:max(abs(p[0]-cx),abs(p[1]-cy)) + min(abs(p[0]-cx),abs(p[1]-cy))//2
    plaza={p for p in full if 6<=radius(p)<=10}
    centerpiece={p for p in full if radius(p)<=4}
    facades={}
    roofs=set()
    trail=plaza|set().union(*(rectangle(b) for b in PAVING))
    for name,((x0,y0),span,door,front,apron) in FRONTAGES.items():
        trail|=rectangle(apron)
        for dy,row in enumerate(HOUSE):
            extra=span-5
            # Reuse only audited Kanto roof and wall roles in a new footprint.
            wide=row[:2]+(row[2],)*(extra+1)+row[3:]
            for dx,t in enumerate(wide):
                p=(x0+dx,y0+dy)
                need(p not in facades,"overlapping landmark facades")
                facades[p]=t
                if not dy:
                    roofs.add(p)
    woods|=centerpiece
    need(not (trail&(woods|facades.keys()) or woods&facades.keys()),"street and structure tiles overlap")
    return full,rim,trail,woods,facades,roofs,plaza,centerpiece


def build():
    w,h=SIZE
    _,_,trail,woods,facades,_,_,_=features()
    g,o,u=[GRASS]*(w*h),[0]*(w*h),[0]*(w*h)
    for x,y in trail:
        g[x+y*w]=DIRT
    for (x,y),t in {**dict.fromkeys(woods,TREE),**facades}.items():
        o[x+y*w]=t
    return [g,o,u]


def verify(layers):
    w,h=SIZE
    full,rim,trail,woods,facades,roofs,plaza,centerpiece=features()
    g,o,u=layers
    at=lambda z,p:layers[z][p[0]+w*p[1]]
    need(len(g)==len(o)==len(u)==w*h and not any(u),"unexpected extra layer")
    need(all(at(1,p)==TREE for p in rim) and {WEST_CAP,NE_CAP}<=rim and {WEST,NE}<=trail,
         "an avenue boundary was opened")
    seen_door=set()
    for _,(_,span,door,front,apron) in FRONTAGES.items():
        need(door in facades.keys()-roofs and at(1,door)==facades[door] and (front[0],front[1]-1)==door and
             rectangle(apron)<=trail and front in rectangle(apron),"closed landmark frontage changed")
        seen_door.add(door)
    need(len(seen_door)==2 and FRONTAGES["dome"][2][0]<FRONTAGES["mart"][2][0],"Dome and mart identities drifted")
    need({p:at(1,p) for p in full if at(1,p)}=={**dict.fromkeys(woods,TREE),**facades},
         "plant beds or solid exterior wall changed")
    need({p for p in full if at(0,p)==DIRT}==trail and all(t in (DIRT,GRASS) for t in g),
         "the dry plaza ring or branch changed")
    blocked=woods|(facades.keys()-roofs)
    floor=full-blocked
    road=distances(WEST,trail)
    need(road.keys()==trail and distances(WEST,floor).keys()==floor,"paving or site dry floor is disconnected")
    cx,cy=PLAZA
    gate_l,gate_r=(cx-8,cy),(cx+8,cy)
    lane_top={p for p in plaza if p[1]<=cy}
    lane_bottom={p for p in plaza if p[1]>=cy}
    north,south=(distances(gate_l,lane)[gate_r] for lane in (lane_top,lane_bottom))
    need(NE in road and all(b[3] in road for b in FRONTAGES.values()),"Approach not reachable")
    need(road[NE]==distances(NE,trail)[WEST],"closed entry and exit have asymmetrical paths")
    return blocked,len(floor),len(trail),len(plaza),len(centerpiece),road[NE],(north,south),\
           {key:road[v[3]] for key,v in FRONTAGES.items()}


def receipt(source=None,layers=None):
    ownership()
    layers=build() if layers is None else layers
    walls,dry,path,ring,garden,cross,sides,fronts=verify(layers)
    slot=1
    d={"size":SIZE}
    if source is not None:
        source=source.resolve(strict=True)
        index=loads(read(source,"Data/MapInfos.rxdata"))
        need(5 in index and set(IDS.values()).isdisjoint(index),"Kanto palette or Royal registration changed")
        slot=loads(read(source,"Data/Map005.rxdata")).attrs["@tileset_id"]
        audit_palette(source,loads(read(source,"Data/Tilesets.rxdata")),slot,d,layers,walls)
    payload=map_bytes(d,layers,slot)
    a=loads(payload).attrs
    need(a["@events"]=={} and a["@encounter_list"]==[] and not a["@autoplay_bgm"] and not a["@autoplay_bgs"],
         "exterior may not enable gameplay services")
    earlier=route6_receipt()
    need(earlier["sha256"]==R6_HASH and earlier["ranch_preserved"] and not earlier["transfers"],
         "preceding Route 6 or Ranch source changed")
    return {"reference":6004,"size":SIZE,"connected_dry":dry,"paved_cells":path,
            "plaza_cells":ring,"planted_center_cells":garden,"north_south_ring_steps":sides,
            "route6_to_route7_approach_steps_each_way":cross,"from_west_to_facades_steps":fronts,
            "route6_preserved":True,"ranch_preserved":True,"palette_cells_audited":SIZE[0]*SIZE[1] if source else 0,
            "dome_open":False,"mart_open":False,"events":0,"transfers":0,"new_ids":0,"installed":False,
            "native":False,"sha256":sha256(payload).hexdigest()}


class RoyalChecks(unittest.TestCase):
    def setUp(self):
        self.layers=build()

    def put(self,z,p,t):
        self.layers[z][p[0]+p[1]*SIZE[0]]=t

    def test_two_distinct_landmarks_around_ring(self):
        out=receipt(layers=self.layers)
        self.assertEqual((out["plaza_cells"],out["north_south_ring_steps"],out["paved_cells"],out["connected_dry"]),(220,(28,28),460,1760))
        self.assertEqual(out["from_west_to_facades_steps"],{"dome":39,"mart":79})
        self.assertEqual(out["route6_to_route7_approach_steps_each_way"],86)
        self.assertTrue(out["route6_preserved"] and out["ranch_preserved"])
        self.assertFalse(out["dome_open"] or out["mart_open"] or out["transfers"])

    def test_no_open_dome_or_mart(self):
        for f in FRONTAGES.values():
            self.layers=build()
            self.put(1,f[2],0)
            with self.assertRaisesRegex(ValueError,"frontage"):
                verify(self.layers)

    def test_no_west_or_ne_boundary_activation(self):
        for p in (WEST_CAP,NE_CAP):
            self.layers=build()
            self.put(1,p,0)
            with self.assertRaisesRegex(ValueError,"boundary"):
                verify(self.layers)

    def test_no_planted_center_bypass(self):
        self.put(1,PLAZA,0)
        with self.assertRaisesRegex(ValueError,"plant"):
            verify(self.layers)

    def test_no_ring_erosion(self):
        self.put(0,(26,34),GRASS)
        with self.assertRaisesRegex(ValueError,"ring"):
            verify(self.layers)


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--frlg",type=Path)
    parser.add_argument("--self-test",action="store_true")
    args=parser.parse_args()
    if args.self_test and not unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(RoyalChecks)).wasSuccessful():
        raise SystemExit(1)
    print("MAPID_ALOLA_ROYAL_AVENUE_EXTERIOR_OK "+json.dumps(receipt(args.frlg),sort_keys=True))
