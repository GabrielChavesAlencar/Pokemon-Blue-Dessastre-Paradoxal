"""Read-only proof of recorded geometry; do not stage warps or narrative state."""
import copy
import unittest

import galar_b01d_terrain as terrains
import galar_postwick_pilot as postwick

DOOR = {"state":"proposed", "mode":"future_guarded_local_door",
        "from":{"id":7000,"approach":[8,12],"threshold":[8,11],"facing":8},
        "to":{"id":7021,"approach":[12,11],"threshold":[12,12],"facing":2}}
GATE = {"state":"sealed", "mode":"future_story_owned_gate",
        "from":{"id":7000,"approach":[1,18],"threshold":[0,18],"facing":4},
        "to":{"id":7022,"approach":[33,17],"threshold":[34,17],"facing":6}}
FACES = {2:(0,1),4:(-1,0),6:(1,0),8:(0,-1)}


def verify(doc):
    expect = {"schema":"blue-mapid-galar-b01d-inert-thresholds-v1","windows_evidence":"pending",
              "integration":False,"active_transfers":0,"home":DOOR,"weald":GATE}
    if doc != expect or doc["integration"] is not False or type(doc["active_transfers"]) is not int:
        raise ValueError("B01d gate is inert or no longer the exact owned proposal")
    terrains.validate_ids(terrains.read_doc("extended_registry.json"),
                          terrains.read_doc("galar_lab_candidate.json"))
    post = terrains.read_doc("galar_postwick_layout.json")
    inner = terrains.read_doc("galar_b01d_terrain_layouts.json")
    postwick.terrain(post)
    terrains.geometry(inner)
    grids = {7000:post,7021:inner["maps"]["home"],7022:inner["maps"]["weald"]}
    for name, expected in (("home",("P","v","2","B")),("weald",("P","B","P","B"))):
        chars = []
        for side in ("from","to"):
            endpoint = doc[name][side]
            x,y = endpoint["approach"]
            X,Y = endpoint["threshold"]
            dx,dy = FACES[endpoint["facing"]]
            rows = grids[endpoint["id"]]["rows"]
            if (X,Y) != (x+dx,y+dy):
                raise ValueError("proposal approach and facing drifted")
            chars += (rows[y][x],rows[Y][X])
        if tuple(chars) != expected or postwick.FACADE["v"] != 1993:
            raise ValueError("door artwork, cap or approach drifted")
    return 2


class ThresholdTests(unittest.TestCase):
    def setUp(self):
        self.doc = terrains.read_doc("galar_b01d_inert_thresholds.json")

    def test_exact_inert_geometry(self):
        self.assertEqual(verify(self.doc),2)

    def test_refuse_open_gate_or_implicit_progression(self):
        for name,value in (("active_transfers",1),("integration",True),("windows_evidence","passed")):
            candidate = dict(self.doc,**{name:value})
            with self.subTest(name=name), self.assertRaises(ValueError):
                verify(candidate)

    def test_refuse_swapped_foreign_or_unreviewed_endpoint(self):
        for field,value in (("id",7023),("threshold",[33,17]),("facing",4)):
            candidate = copy.deepcopy(self.doc)
            candidate["weald"]["to"][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                verify(candidate)

    def test_parked_native_waypoints_match_sealed_croquis(self):
        import json

        rb = (terrains.HERE/"galar_b01d_native_terrain.rb").read_text("utf-8")
        table = rb.split("SCENARIOS = [\n",1)[1].split("  ].freeze",1)[0]
        expected = {7021:(72,2,".123"),7022:(84,3,"PH")}
        specs = {doc["id"]:doc for doc in
                 terrains.read_doc("galar_b01d_terrain_layouts.json")["maps"].values()}
        total = 0
        for snippet in table.split("    ]],")[:-1]:
            hd,*points = snippet.strip().splitlines()
            mid,size,pos,steps,blocks = json.loads(hd[:-2]+"]")
            e_steps,e_blocks,allowed = expected.pop(mid)
            self.assertEqual((steps,blocks),(e_steps,e_blocks))
            self.assertEqual(size,specs[mid]["size"])
            rows = specs[mid]["rows"]
            start = tuple(pos)
            moves = caps = 0
            for point in points:
                _,stop,directions,cap = json.loads(point.strip().rstrip(",").replace(",nil]",",null]"))
                for direction in directions:
                    dx,dy = FACES[int(direction)]
                    pos[0] += dx
                    pos[1] += dy
                    self.assertTrue(0 <= pos[0] < size[0] and 0 <= pos[1] < size[1])
                    self.assertIn(rows[pos[1]][pos[0]],allowed)
                    moves += 1
                self.assertEqual(pos,stop)
                if cap:
                    direction,(x,y) = cap
                    dx,dy = FACES[direction]
                    self.assertEqual((x,y),(pos[0]+dx,pos[1]+dy))
                    self.assertIn(rows[y][x],"BTR")
                    caps += 1
            self.assertEqual(tuple(pos),start)
            self.assertEqual((moves,caps),(e_steps,e_blocks))
            total += moves
        self.assertEqual(expected,{})
        self.assertLess(total,300)
