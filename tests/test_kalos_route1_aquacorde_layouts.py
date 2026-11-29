"""Shape and isolated connector contract; does not exercise the regional engine."""
from collections import deque
import json
from pathlib import Path
import unittest

DOC = Path(__file__).resolve().parents[1] / "docs/kalos"
ROWS = json.loads((DOC/"KA02_ROTA1_AQUACORDE_TILES.json").read_bytes())
SYMBOLS = json.loads((DOC/"KA02_CORREDOR_PROTOTIPO.json").read_bytes())
OPAQUE_BASE = {808,809}
OPEN_BASE = {385,401}
OVERLAYS = {0,1681,808,809,1960,1961,1962,1968,1969,1970,1992,1994}


def component(origin,cells):
    queue = deque([origin])
    found = {origin}
    while queue:
        x,y = queue.popleft()
        for p in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
            if p in cells and p not in found:
                found.add(p)
                queue.append(p)
    return found


class NorthernLayoutTests(unittest.TestCase):
    def test_route_and_town_have_only_symbolic_walkable_edges(self):
        self.assertEqual(set(ROWS),{"R01","AQUACORDE"})
        for name,(w,h) in {"R01":(12,10),"AQUACORDE":(17,13)}.items():
            with self.subTest(name=name):
                d=ROWS[name]
                self.assertEqual(d["layout_role"],name)
                self.assertEqual(d["sheet_role"],"Outside")
                self.assertIs(d["allocates_ids"],False)
                self.assertIsNone(d["new_game_spawn"])
                self.assertEqual(set(d["links"]),set(SYMBOLS[name]["ports"]))
                self.assertEqual(len(d["local_tile_slots"]),h)
                walk=set()
                for y,row in enumerate(d["local_tile_slots"]):
                    self.assertEqual(len(row),w)
                    for x,(tile,over) in enumerate(row):
                        self.assertIn(tile,OPEN_BASE|OPAQUE_BASE)
                        self.assertIn(over,OVERLAYS)
                        opened=tile in OPEN_BASE and over==0
                        self.assertEqual(opened,SYMBOLS[name]["grid"][y][x]!="#")
                        if opened: walk.add((x,y))
                ports,anchors=set(),set()
                for dest,p in d["links"].items():
                    self.assertIs(p["enabled"],False)
                    self.assertEqual({k:v for k,v in p.items() if k!="enabled"},SYMBOLS[name]["ports"][dest])
                    a,b=tuple(p["trigger"]),tuple(p["standing"])
                    self.assertEqual(abs(a[0]-b[0])+abs(a[1]-b[1]),1)
                    ports.add(a)
                    anchors.add(b)
                if name=="AQUACORDE":
                    anchors.add(tuple(d["plaza_point"]))
                    self.assertTrue(all(tuple(p) not in walk for p in d["fountain_placeholder"]))
                self.assertEqual({(x,y) for x,y in walk if x in (0,w-1) or y in (0,h-1)},ports)
                self.assertTrue(anchors<=walk and all(anchors<=component(a,walk-ports) for a in anchors))
