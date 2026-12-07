"""B08q east Wyndon residential street, crossings and fenced park, source only.

Primary Game footage identifies the second north-end house opposite the park:
https://www.youtube.com/watch?v=JwBpD3YYmTI
https://www.youtube.com/watch?v=NS1UhoXNSo8
Firsthand screenshots show the small marked court, fence, benches and hedge maze:
https://media.vandal.net/m/12-2019/201912915393196_2.jpg.webp
https://static1-br.millenium.gg/articles/4/54/%40/489-2019110816270000-3c66b776db1aa06323037049facd96d3-orig-1-full-1.jpeg
Guide corroborates dry north-south avenue, two zebra crossings, northern mini
court, north-east maze entry, lower path round trees and southern benches:
https://www.gamerguides.com/pokemon-sword-and-shield/guide/story-walkthrough/the-champion-cup/wyndon/
Only Kanto palette roles, not screenshot content. There is no item, tutor,
battle, door, other house identity, indoor plan, or world seam.
"""
from copy import deepcopy
import json
import unittest

import galar_b07a_spikemuth_dry_alley as model
import galar_b08c_wyndon_stadium_forecourt as stadium
import galar_b08p_wyndon_west_commerce as west
from galar_b04b_hulbury_sealed import rectangle
from galar_b05a_route06_terraces import AUTHOR_ARCHIVE_SHA, OUTSIDE_SHA, walk
from galar_b06c_outer_spikemuth_sealed import change
from galar_postwick_pilot import check
from galar_route05 import read

SIZE=(74,51)
REF=7010
CAP={"stadium_street":(26,0),"south_plaza":(26,50),"second_house_facade":(21,14)}
MARK={"stadium_street":(26,1),"south_plaza":(26,49),"second_house_facade":(22,14),
      "north_crossing":(41,28),"south_crossing":(41,40),"court":(53,14),
      "maze_ne":(59,20),"maze_center":(54,26),"south_benches":(54,41)}
HOUSES=tuple(rectangle(10,a,21,b) for a,b in ((6,9),(12,15),(19,22),(26,29)))
HOUSES_UNION=set().union(*HOUSES)
SOUTH_BENCHES=rectangle(47,42,50,42)|rectangle(53,42,56,42)|rectangle(59,42,62,42)
SPINE=rectangle(22,1,30,49)
CROSS_N=rectangle(31,27,41,29)
CROSS_S=rectangle(31,39,41,41)
PARK=rectangle(42,8,66,43)
FENCE=(rectangle(41,7,67,7)|rectangle(41,44,67,44)|rectangle(41,8,41,43)|
       rectangle(67,8,67,43)) - (CROSS_N|CROSS_S)
MAZE=rectangle(48,21,61,35)
MAZE_GATE=rectangle(58,21,60,21)
INNER_PASS=rectangle(58,21,60,33)|rectangle(50,31,57,33)|rectangle(50,25,52,30)|rectangle(53,25,55,27)
HEDGES=MAZE-INNER_PASS
COURT=rectangle(46,10,60,18)
COURT_MARK={p for p in COURT if 9 <= (p[0]-53)**2+(p[1]-14)**2 <= 15}
FIX=HOUSES_UNION|SOUTH_BENCHES|FENCE|HEDGES
GROUND=(SPINE|CROSS_N|CROSS_S|PARK)-FIX
ROLES={"B":(808,15,0),"X":(1668,15,0),"H":(809,15,0),".":(385,0,0),",":(386,0,0),
       "P":(484,0,0),"L":(485,0,0),"C":(487,0,0)}
ANCHORS=("088187fc649e8e90d0a07d52c8d6db7670db7a21a5bed458325d8775e87a9826",
         "0afd8f34a35b3c2609c24a92a59a8b86986090a5d477cf1cd6675c5adadeaf71")


def layout():
    w,h=SIZE
    def at(p):
        if p in FENCE|HEDGES: return "H"
        if p in FIX: return "X"
        if p not in GROUND: return "B"
        if p in CROSS_N|CROSS_S: return "C"
        if p in COURT_MARK: return "L"
        if p in SPINE|COURT: return "P"
        return "," if (p[0]+p[1])%3==0 else "."
    return ["".join(at((x,y)) for x in range(w)) for y in range(h)]


def reservations(reg,cat):
    west.reservations(reg,cat)
    check(not any(k.startswith("galar:") and "wyndon" in k and
                  any(t in k for t in ("east_park","residential","rotom","isaac")) for k in
                  (set(reg["maps"])|{m["key"] for m in cat["maps"]})), "no residential or park ID")


def compile_park(rows,proof,prior):
    check((proof["palette_slot"],proof["archive_sha256"],proof["receipt"]["atlas_sha256"]) ==
          (1,AUTHOR_ARCHIVE_SHA,OUTSIDE_SHA),"wrong Kanto Outside palette")
    for tid,mask,tag in ROLES.values():
        check(proof["roles"].get(str(tid))==[mask,0,tag],"recorded native tile role drift")
    f,dry,digest=model.render(rows,SIZE,ROLES,1)
    w,h=SIZE
    check(all(r=="B" for (x,y),r in f.items() if x in (0,w-1) or y in (0,h-1)) and
          f[CAP["second_house_facade"]]=="X","three approaches must remain capped")
    check({p for p,r in f.items() if r=="H"} == HEDGES|FENCE and
          {p for p,r in f.items() if r=="X"} == HOUSES_UNION|SOUTH_BENCHES and
          exact_house_line() and dry==GROUND, "row of facades, benches, fence and hedge footprints changed")
    check({p for p,r in f.items() if r=="C"}==CROSS_N|CROSS_S and
          {p for p,r in f.items() if r=="L"}==COURT_MARK and (CROSS_N|CROSS_S|COURT)<=dry,
          "two dry crossings and the small court are preserved")
    origin=MARK["south_plaza"]
    steps=walk(origin,dry)
    check(set(steps)==dry and set(MARK.values())<=dry and
          all(walk(p,dry)[origin]==steps[p] for p in MARK.values()) and
          all(p not in dry and sum(abs(a-b) for a,b in zip(p,MARK[k]))==1 for k,p in CAP.items()),
          "native dry approach and reciprocal walks must not strand anyone")
    park_marks=("court","maze_center","south_benches")
    for one in (CROSS_N,CROSS_S):
        check(all(MARK[k] in walk(origin,dry-one) for k in park_marks),
              "each registered road crossing independently reaches the park")
    no_cross=walk(origin,dry-CROSS_N-CROSS_S)
    check(MARK["stadium_street"] in no_cross and MARK["second_house_facade"] in no_cross and
          not any(MARK[k] in no_cross for k in park_marks),"a third park shortcut was introduced")
    only_gate=walk(origin,dry-MAZE_GATE)
    check(GROUND&MAZE==INNER_PASS and MARK["maze_ne"] in only_gate and
          MARK["maze_center"] not in only_gate and MARK["court"] in only_gate,
          "north-east entry must be the only maze approach")
    maze_turn=rectangle(50,31,52,31)
    check(maze_turn<=dry and MARK["maze_center"] not in walk(MARK["maze_ne"],dry-maze_turn) and
          walk(MARK["maze_ne"],dry)[MARK["maze_center"]]>12,
          "maze route must go around the lower hedge bend before reaching the center")
    a,b=prior
    check((a["map_sha256"],b["map_sha256"])==ANCHORS and a["closed_approaches"]==3 and b["closed_caps"]==5 and
          a["events"]==b["events"]==a["transfers"]==b["transfers"]==0 and not b["plaza_link"],
          "preserve exact detached stadium forecourt and western commerce")
    return {"marker":"MAPID_GALAR_B08Q_WYNDON_EAST_RESIDENTIAL_PARK_SOURCE_OK",
            "wyndon_reference_only":REF,"size":SIZE,"dry":len(dry),"closed_caps":3,
            "crossings":[len(CROSS_N),len(CROSS_S)],"decorative_facades":len(HOUSES),
            "second_house_reference_only":True,"maze_connected_inner":len(INNER_PASS),
            "dry_steps_each_way":{k:steps[p] for k,p in MARK.items() if k!="south_plaza"},
            "maze_entry_to_center_steps":walk(MARK["maze_ne"],dry)[MARK["maze_center"]],
            "actor":False,"rotom_door":False,"tutor":False,"items":0,"encounters":0,
            "new_ids":0,"events":0,"transfers":0,"native":False,"installed":False,"map_sha256":digest}


def exact_house_line():
    cap=CAP["second_house_facade"]
    return cap in HOUSES[1] and all(cap not in row for i,row in enumerate(HOUSES) if i!=1) and \
           all(max(y for _,y in a)<min(y for _,y in b) for a,b in zip(HOUSES,HOUSES[1:]))


def neighbors(p):
    a=stadium.compile_forecourt(stadium.layout(),p,stadium.prior(p))
    b=west.compile_avenue(west.layout(),p,west.neighbor(p))
    return a,b


class Contract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proof=read("galar_route05_source_roles.json")
        cls.prior=neighbors(cls.proof)

    def run_case(self,r,proof=None,prior=None):
        return compile_park(r,proof or self.proof,prior or self.prior)

    def test_deterministic_sealed_park_only(self):
        a=self.run_case(layout())
        self.assertEqual(a,self.run_case(layout()))
        self.assertEqual((a["closed_caps"],a["crossings"],a["events"],a["new_ids"]),(3,[33,33],0,0))
        self.assertTrue(a["second_house_reference_only"])
        self.assertFalse(a["rotom_door"] or a["tutor"] or a["installed"])

    def test_no_stadium_plaza_or_second_house_opening(self):
        for p in CAP.values():
            rows=layout()
            change(rows,p,".")
            with self.subTest(p=p),self.assertRaisesRegex(ValueError,"stay|remain capped"):
                self.run_case(rows)

    def test_no_fence_maze_or_bench_shortcut(self):
        for p in ((41,23),(48,26),(54,42)):
            rows=layout()
            change(rows,p,".")
            with self.subTest(p=p),self.assertRaisesRegex(ValueError,"hedge footprints"):
                self.run_case(rows)

    def test_court_and_crossings_are_unmodified(self):
        for p in ((53,11),(31,27)):
            rows=layout()
            change(rows,p,".")
            with self.subTest(p=p),self.assertRaisesRegex(ValueError,"small court"):
                self.run_case(rows)

    def test_pinned_masks_and_existing_neighbors(self):
        p=deepcopy(self.proof)
        p["roles"]["809"][0]=0
        with self.assertRaisesRegex(ValueError,"role drift"):
            self.run_case(layout(),proof=p)
        a,b=self.prior
        with self.assertRaisesRegex(ValueError,"preserve exact"):
            self.run_case(layout(),prior=(a,{**b,"plaza_link":True}))

    def test_no_external_reservation(self):
        r,c=read("extended_registry.json"),read("galar_lab_candidate.json")
        reservations(r,c)
        r["maps"]["galar:swsh:wyndon_east_park"]={"id":7088,"owner":"galar","state":"reserved"}
        with self.assertRaisesRegex(ValueError,"no residential or park ID"):
            reservations(r,c)


if __name__=="__main__":
    reservations(read("extended_registry.json"),read("galar_lab_candidate.json"))
    Contract.setUpClass()
    print(json.dumps(Contract().run_case(layout()),sort_keys=True))
    unittest.main(verbosity=2)
