from __future__ import annotations

import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts/regions"))
from k06_game_corner_event_overlay import CITY, CORNER, ENTRY, GUARD, POSTER, ROUTES, compose
from server.ruby_marshal import RubyObject


def event(x, y):
    graphic = RubyObject("RPG::Event::Page::Graphic", {"@character_name": b"foreign", "@tile_id": 73})
    condition = RubyObject("RPG::Event::Page::Condition", {"@switch1_valid": True, "@switch1_id": 777})
    page = RubyObject("RPG::Event::Page", {"@condition": condition, "@graphic": graphic, "@list": ["foreign-command"]})
    return RubyObject("RPG::Event", {"@x": x, "@y": y, "@name": b"foreign-event", "@pages": [page, page]})


class GameCornerOverlayTests(unittest.TestCase):
    def setUp(self):
        self.maps = {i: RubyObject("RPG::Map", {"@width": 20, "@height": 20, "@events": {}}) for i in (CITY, CORNER, ENTRY)}
        self.routes = []
        for n, ((source, eid), target) in enumerate(ROUTES.items(), 1):
            self.maps[source].attrs["@events"][eid] = event(n, n)
            self.routes.append({"source": source, "event": eid, "destination": target,
                                "at": [n, n], "xy": [n, 9], "direction": 0})
        self.maps[CORNER].attrs["@events"][GUARD] = event(10, 10)
        self.city = copy.deepcopy(self.maps[CITY])
        self.city.attrs["@events"] = {1: event(19, 19)}
        self.ids = {CITY: 901, CORNER: 280, ENTRY: 281}  # only fixture data

    def run_compose(self):
        return compose(self.city, self.maps, self.routes, self.ids, b"AuthorFixture")

    def test_native_pages_only_and_existing_city_unchanged(self):
        before = copy.deepcopy(self.city)
        donor_before = copy.deepcopy(self.maps)
        result = self.run_compose()
        self.assertEqual(self.city, before)
        self.assertEqual(self.maps, donor_before)
        self.assertEqual(result[CITY][1], before.attrs["@events"][1])
        self.assertEqual(tuple(map(len, result.values())), (3, 4, 1))
        for source, eid in ROUTES.keys() | {(CORNER, GUARD)}:
            output = result[source][eid].attrs
            self.assertEqual(len(output["@pages"]), 1)
            page = output["@pages"][0].attrs
            self.assertFalse(page["@condition"].attrs["@switch1_valid"])
            self.assertNotEqual(output["@name"], b"foreign-event")
            commands = page["@list"]
            self.assertTrue(all(isinstance(c, RubyObject) for c in commands))
            if eid == POSTER:
                self.assertEqual([c.attrs["@code"] for c in commands], [111, 201, 412, 0])
                self.assertEqual(commands[1].attrs["@indent"], 1)
                self.assertEqual(commands[1].attrs["@parameters"][1], self.ids[ENTRY])
            elif eid == GUARD:
                self.assertIn(b"BlueKantoGameCorner.challenge(get_self)", commands[0].attrs["@parameters"])
            else:
                self.assertEqual(commands[0].attrs["@parameters"][1], self.ids[ROUTES[source, eid]])

    def test_rejects_loop_colliding_event_and_same_id(self):
        self.routes[0]["xy"] = self.routes[2]["at"]
        with self.assertRaisesRegex(ValueError, "arrival"):
            self.run_compose()
        self.routes[0]["xy"] = [1, 9]
        self.city.attrs["@events"][77] = event(*self.routes[0]["at"])
        with self.assertRaisesRegex(ValueError, "conflicts"):
            self.run_compose()
        del self.city.attrs["@events"][77]
        self.ids[ENTRY] = self.ids[CORNER]
        with self.assertRaisesRegex(ValueError, "distinct"):
            self.run_compose()


if __name__ == "__main__":
    unittest.main()
