"""Original northeast Rota 2 recess for the reserved Verdant gallery, entirely sealed."""
import argparse
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import unittest

import alola_route02 as route
import alola_verdant_trial_gallery as cave
from alola_route02_route03_boundary import ENDS
from alola_trainers_school import map_bytes
from server.ruby_marshal import loads

START, LIP, FACE = (23,5), (36,3), (36,2)
TAIL = (36,4)
PATH = {(x,5) for x in range(23,37)} | {TAIL,LIP}
ROCK = {(35,2), FACE, (37,2), (35,3), (37,3)}
CAVE_DIGEST = "5560634ae43eb13ae940aa650c71056e68a442966cbd1bf6c72fde93d8f979a0"
DIRS = ((0,-1), (0,1), (-1,0), (1,0))


def scan(start, floor):
    route.need(start in floor, "standing point is blocked")
    seen = {start:0}
    q = deque([start])
    while q:
        x,y = q.popleft()
        for dx,dy in DIRS:
            n = x+dx, y+dy
            if n in floor and n not in seen:
                seen[n] = seen[(x,y)] + 1
                q.append(n)
    return seen


def validate(doc, old, prior_walls, layers, walls):
    w,h = doc["size"]
    pos = lambda marker: marker[0]+w*marker[1]
    pts = {(x,y) for x in range(w) for y in range(h)}
    floor = pts-walls
    route.need(walls==prior_walls|ROCK and not any(layers[2]), "unexpected rock or removed wall")
    route.need(all(layers[z][pos(p)]==old[z][pos(p)]
                   for p in pts-PATH-ROCK for z in range(3)), "unrelated layer changed")
    route.need(all(p in floor and layers[0][pos(p)] in route.EARTH for p in PATH), "not a dry path")
    route.need(all(layers[1][pos(p)] == (route.CLIFF_CAP if p in {(35,2),(37,2)} else route.CLIFF_FACE)
                   for p in ROCK), "wrong closed rock palette")
    neighbors = {(LIP[0]+dx,LIP[1]+dy) for dx,dy in DIRS}
    route.need(neighbors&floor=={TAIL}, "the closed recess must have only a south approach")
    main = tuple(doc["anchors"]["hauoli_approach"])
    older, current = scan(main,pts-prior_walls), scan(main,floor)
    route.need(set(current)==floor and all(older[tuple(p)]==current[tuple(p)] for p in doc["anchors"].values()),
               "an existing access was interrupted or rerouted")
    other = ENDS[route.ID]
    other_edge,other_pos = tuple(other["boundary"]),tuple(other["approach"])
    route.need(other["other"]==6012 and other_edge in walls and other_pos in floor
               and {other_edge,other_pos}.isdisjoint(PATH|ROCK) and LIP[0]>other_pos[0],
               "Route 3 no longer stands apart from Verdant")
    candidate, reverse = scan(START,PATH),scan(LIP,PATH)
    route.need(candidate[LIP]==reverse[START]==15, "authored trail length changed")
    return len(floor),candidate[LIP],current[LIP]


def edit():
    d=route.load_plan()
    base,past_walls,_=route.geometry(d)
    old=tuple(tuple(layer) for layer in base)
    aft=[list(layer) for layer in old]
    prior=frozenset(past_walls)
    w,_=d["size"]
    route.need((ROCK|PATH).isdisjoint(prior),"an existing scene occupies the candidate pocket")
    for x,y in PATH:
        aft[0][x+y*w]=route.EARTH[(x+2*y)%4]
    for x,y in ROCK:
        aft[1][x+y*w]=route.CLIFF_CAP if y==2 and (x,y)!=FACE else route.CLIFF_FACE
    walls=prior|ROCK
    return d,old,prior,aft,walls,validate(d,old,prior,aft,walls)


def receipt(source=None):
    d,_,_,layers,walls,(dry,approach,full)=edit()
    c=json.loads(cave.LAYOUT.read_text(encoding="utf-8"))
    inside=cave.compile_preview(c,cave.verified_native_tables(source) if source else None)
    route.need(inside["sha256"]==CAVE_DIGEST and inside["catalog_reference"]==6032 and
               inside["sealed_caps"]==2 and inside["transfers"]==0, "the verified cave is no longer unchanged")
    actual=route.exact(source,d,layers,walls) if source else {"actual_slot":1,"cells_audited":0}
    raw=map_bytes(d,layers,actual["actual_slot"])
    attrs=loads(raw).attrs
    route.need(attrs["@events"]=={} and attrs["@encounter_list"]==[], "closed approach acquired gameplay")
    return {"external_reference":6011,"interior_reference":6032,"size":d["size"],"dry":dry,
            "trail_steps_each_way":approach,"steps_from_south":full,"closed_face":FACE,"standing":LIP,
            "route_3_cap_unchanged":True,"interior_unchanged":True,"exterior_cells_audited":actual["cells_audited"],
            "interior_cells_rechecked":inside["cells_with_verified_palette"],"sha256":sha256(raw).hexdigest(),
            "cliff_tiles":len(ROCK),"events":0,"transfers":0,"new_ids":0,"installed":False,"native":False}


class QA(unittest.TestCase):
    def setUp(self):
        self.d,self.old,self.prior,self.aft,self.walls,_=edit()

    def test_preserves_two_separate_reservations(self):
        out=receipt()
        self.assertEqual((out["external_reference"],out["interior_reference"],out["trail_steps_each_way"]),(6011,6032,15))
        self.assertFalse(out["installed"] or out["transfers"])
        self.assertTrue(out["interior_unchanged"])

    def test_reject_open_cave_and_route_3_caps(self):
        for cap in (FACE,tuple(ENDS[6011]["boundary"])):
            with self.subTest(cap=cap),self.assertRaisesRegex(ValueError,"removed wall"):
                validate(self.d,self.old,self.prior,self.aft,self.walls-{cap})

    def test_reject_wrong_face_art(self):
        self.aft[1][36+2*40]=0
        with self.assertRaisesRegex(ValueError,"closed rock"):
            validate(self.d,self.old,self.prior,self.aft,self.walls)

    def test_reject_edit_at_a_different_approach(self):
        self.aft[0][13+34*40]=route.EARTH[0] if self.aft[0][13+34*40]!=route.EARTH[0] else route.EARTH[1]
        with self.assertRaisesRegex(ValueError,"unrelated"):
            validate(self.d,self.old,self.prior,self.aft,self.walls)

    def test_reject_a_wet_or_unproved_path_role(self):
        self.aft[0][36+5*40]=0
        with self.assertRaisesRegex(ValueError,"dry path"):
            validate(self.d,self.old,self.prior,self.aft,self.walls)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--frlg",type=Path)
    p.add_argument("--self-test",action="store_true")
    a=p.parse_args()
    if a.self_test and not unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(QA)).wasSuccessful():
        raise SystemExit(1)
    print("MAPID_ALOLA_ROUTE2_VERDANT_CLOSED_OK "+
          json.dumps(receipt(a.frlg.resolve(strict=True) if a.frlg else None),sort_keys=True))
