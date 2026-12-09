import unittest
from alola_route01_primary_home import HOME, ROUTE, HOME_DOOR, ROUTE_DOOR, obj, wire_home
from alola_route01_primary import WIDTH, HEIGHT
from server.ruby_marshal import loads
from stage import serialize


class PrimaryAlolaHomeTest(unittest.TestCase):
    def maps(self):
        return (serialize(obj("Map", width=22,height=16,events={},data=[])),
                serialize(obj("Map", width=WIDTH,height=HEIGHT,events={},data=[])))

    def test_roundtrip_is_native_player_touch_with_only_two_destinations(self):
        source = self.maps()
        output = wire_home(*source)
        for mid, from_pos, expected, base in (
            (HOME, HOME_DOOR, [0,6010,42,37,2,0],source[0]),
            (ROUTE, ROUTE_DOOR, [0,6027,11,13,8,0],source[1]),
        ):
            actual = loads(output[mid]).attrs
            events = actual.pop("@events")
            self.assertEqual(actual,{k:v for k,v in loads(base).attrs.items() if k!="@events"})
            self.assertEqual(list(events),[1])
            e=events[1].attrs
            page=e["@pages"][0].attrs
            self.assertEqual((e["@x"],e["@y"]),from_pos)
            self.assertEqual(page["@trigger"],1)
            self.assertEqual(page["@list"][0].attrs["@parameters"],expected)

    def test_existing_event_is_never_overwritten(self):
        home, route = self.maps()
        route = serialize(obj("Map", width=WIDTH,height=HEIGHT,events={9:None}))
        with self.assertRaisesRegex(ValueError,"existing events"):
            wire_home(home,route)
