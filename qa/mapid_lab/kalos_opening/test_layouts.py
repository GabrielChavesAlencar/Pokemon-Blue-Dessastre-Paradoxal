"""Shape and isolated connector contract; does not exercise the regional engine."""
from collections import deque
import json
from pathlib import Path
import unittest

DOC = Path(__file__).resolve().parent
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

    def test_route_two_and_forest_have_distinct_borders_and_safe_clearing(self):
        layouts=json.loads((DOC/"KA02_ROTA2_FLORESTA_TILES.json").read_bytes())
        masks={"R02":{810,811,806,807},"FLORESTA":{865,866,873,874}}
        self.assertEqual(set(layouts),set(masks))
        for name,(w,h) in {"R02":(12,14),"FLORESTA":(19,17)}.items():
            with self.subTest(name=name):
                d,spec=layouts[name],SYMBOLS[name]
                self.assertEqual(d["layout_role"],name)
                self.assertEqual(d["sheet_role"],"Outside")
                self.assertIs(d["allocates_ids"],False)
                self.assertIsNone(d["new_game_spawn"])
                data=d["local_tile_slots"]
                self.assertEqual(len(data),h)
                walk=set()
                for y,row in enumerate(data):
                    self.assertEqual(len(row),w)
                    for x,pair in enumerate(row):
                        tile,over=pair
                        self.assertEqual(over,0)
                        self.assertIn(tile,{385,390}|masks[name])
                        self.assertEqual(tile in (385,390),spec["grid"][y][x]!="#")
                        if tile in (385,390):
                            walk.add((x,y))
                self.assertEqual(d["links"],{n:{**p,"enabled":False} for n,p in spec["ports"].items()})
                ports={tuple(p["trigger"]) for p in d["links"].values()}
                anchors={tuple(p["standing"]) for p in d["links"].values()}
                self.assertEqual({(x,y) for x,y in walk if x in (0,w-1) or y in (0,h-1)},ports)
                self.assertEqual(d["optional_milestone"],spec["optional_milestone"])
                if d["optional_milestone"]:
                    anchors.add(tuple(d["optional_milestone"]))
                self.assertTrue(anchors<=(walk-ports))
                for p in anchors:
                    self.assertTrue(anchors<=component(p,walk-ports))

    def test_santalune_route_city_and_two_relevant_buildings(self):
        rows=json.loads((DOC/"KA02_ROTA3_SANTALUNE_TILES.json").read_bytes())
        expected={
            "R03":(15,11,"Outside",{385,390},{806,807,810,811}),
            "SANTALUNE":(21,15,"Outside",{385,401},{808,809}),
            "CENTRO":(11,8,"Poke Centre interior",{448,457,465},{387}),
            "GINASIO":(15,12,"Gyms interior",{434,442,452},{384}),
        }
        self.assertEqual(set(rows),set(expected))
        for name,(w,h,sheet,floor,solid) in expected.items():
            with self.subTest(name=name):
                d,spec=rows[name],SYMBOLS[name]
                self.assertEqual((d["layout_role"],d["sheet_role"]),(name,sheet))
                self.assertIs(d["allocates_ids"],False)
                self.assertIsNone(d["new_game_spawn"])
                self.assertEqual(d["links"],{n:{**p,"enabled":False} for n,p in spec["ports"].items()})
                ports={tuple(p["trigger"]) for p in d["links"].values()}
                stands={tuple(p["standing"]) for p in d["links"].values()}
                self.assertEqual(d["optional_milestone"],spec["optional_milestone"])
                if d["optional_milestone"]:
                    stands.add(tuple(d["optional_milestone"]))
                walk=set()
                self.assertEqual(len(d["local_tile_slots"]),h)
                for y,row in enumerate(d["local_tile_slots"]):
                    self.assertEqual(len(row),w)
                    for x,(tile,overlay) in enumerate(row):
                        self.assertIn(tile,floor|solid)
                        self.assertEqual(tile in floor,spec["grid"][y][x]!="#")
                        self.assertIn(overlay,{0,1960,1961,1962,1968,1969,1970,1992,1994} if name=="SANTALUNE" else {0})
                        if tile in floor:
                            self.assertEqual(overlay,0)
                            walk.add((x,y))
                self.assertTrue(ports<=walk)
                self.assertTrue(stands<=(walk-ports))
                self.assertTrue({(x,y) for x,y in walk if x in (0,w-1) or y in (0,h-1)}<=ports)
                for p in stands:
                    self.assertTrue(stands<=component(p,walk-ports))

    def test_whole_symbolic_route_has_reciprocal_connections_from_bedroom(self):
        edges = (
            ("QUARTO", "TERREO"), ("TERREO", "VANIVILLE"),
            ("VANIVILLE", "R01"), ("R01", "AQUACORDE"), ("AQUACORDE", "R02"),
            ("R02", "FLORESTA"), ("FLORESTA", "R03"), ("R03", "SANTALUNE"),
            ("SANTALUNE", "CENTRO"), ("SANTALUNE", "GINASIO"),
        )
        nodes = {x for edge in edges for x in edge}
        self.assertEqual(set(SYMBOLS), nodes)
        self.assertIsNotNone(SYMBOLS["QUARTO"]["new_game_spawn"])
        for name, node in SYMBOLS.items():
            with self.subTest(name=name):
                grid = node["grid"]
                ports = node["ports"]
                neighbors = {other for a, b in edges for local, other in ((a, b), (b, a)) if local == name}
                self.assertEqual(set(ports), neighbors)
                walk = {(x, y) for y, row in enumerate(grid) for x, tile in enumerate(row) if tile != "#"}
                blocked = {tuple(port["trigger"]) for port in ports.values()}
                self.assertEqual(len(blocked), len(ports))
                anchors = {tuple(port["standing"]) for port in ports.values()}
                for port in ports.values():
                    x, y = port["trigger"]
                    sx, sy = port["standing"]
                    self.assertEqual(abs(x-sx)+abs(y-sy), 1)
                for key in ("new_game_spawn", "optional_milestone"):
                    if node.get(key) is not None:
                        anchors.add(tuple(node[key]))
                if name != "QUARTO":
                    self.assertIsNone(node.get("new_game_spawn"))
                self.assertTrue(blocked <= walk)
                self.assertTrue(anchors <= walk - blocked)
                self.assertTrue(anchors <= component(min(anchors), walk - blocked))


if __name__ == "__main__":
    unittest.main()
