import unittest
from struct import pack
from types import SimpleNamespace
from alola_route01_primary import WIDTH, HEIGHT
from alola_route01_primary_home import obj, wire_home
from alola_route01_primary_starter import wire_starter
from alola_route01_primary_hau import (ACTOR_POS, APPROACH, CALLBACK, CHARACTER,
                                      EVENT_ID, hau_walk, wire_hau)
from server.ruby_marshal import loads
from stage import serialize


class PrimaryHauTest(unittest.TestCase):
    @staticmethod
    def fixture():
        home = serialize(obj("Map", width=22, height=16, events={}))
        route = serialize(obj("Map", width=WIDTH, height=HEIGHT, events={}))
        return wire_starter(wire_home(home, route)[6010])

    @staticmethod
    def palette(blocked=None):
        def table(value):
            return SimpleNamespace(data=bytes(20)+b"".join(
                pack("<H", value if i==blocked else 0) for i in range(4400)))
        return SimpleNamespace(attrs={"@passages":table(15), "@priorities":table(0),
                                      "@terrain_tags":table(0)})

    def test_only_hau_added_and_action_owned(self):
        base = self.fixture()
        result = wire_hau(base, self.palette())
        events = loads(result).attrs["@events"]
        self.assertEqual({1, 2, 3}, set(events))
        self.assertEqual(loads(base).attrs["@events"], {k:v for k,v in events.items() if k!=2})
        ev = events[EVENT_ID].attrs
        self.assertEqual(ACTOR_POS, (ev["@x"], ev["@y"]))
        self.assertEqual(ACTOR_POS, (APPROACH[0]+1, APPROACH[1]))
        page = ev["@pages"][0].attrs
        self.assertEqual(0, page["@trigger"])
        self.assertFalse(page["@through"])
        self.assertEqual(CHARACTER, page["@graphic"].attrs["@character_name"])
        self.assertEqual([355, 0], [cmd.attrs["@code"] for cmd in page["@list"]])
        self.assertEqual([CALLBACK], page["@list"][0].attrs["@parameters"])
        self.assertEqual(APPROACH, hau_walk(self.palette())[-1][1:])
        with self.assertRaisesRegex(ValueError, "ownership mismatch"):
            wire_hau(result, self.palette())

    def test_blocked_actor_rejects_build(self):
        with self.assertRaisesRegex(ValueError, "off dry terrain"):
            wire_hau(self.fixture(), self.palette(482))
