import unittest
from alola_route01_primary_starter import ACTOR, EVENT_ID, OFFER, SITE, path, wire_starter
from alola_route01_primary_home import obj, wire_home
from alola_route01_primary import WIDTH, HEIGHT
from server.ruby_marshal import loads
from stage import serialize


class PrimaryStarterTest(unittest.TestCase):
    def test_right_event_only_and_home_preserved(self):
        home = serialize(obj("Map",width=22,height=16,events={}))
        route = serialize(obj("Map",width=WIDTH,height=HEIGHT,events={}))
        before = wire_home(home,route)[6010]
        output = wire_starter(before)
        new=loads(output).attrs["@events"]
        self.assertEqual(list(new), [1,EVENT_ID])
        self.assertEqual(new[1],loads(before).attrs["@events"][1])
        event=new[EVENT_ID].attrs
        self.assertEqual((event["@x"],event["@y"]),OFFER)
        self.assertEqual((SITE[0],SITE[1]-1),OFFER)
        self.assertEqual(event["@name"],ACTOR)
        page=event["@pages"][0].attrs
        self.assertEqual(page["@trigger"],0)
        self.assertEqual(page["@list"][0].attrs["@parameters"],[b"AlolaStarterEvent.run_primary"])
        with self.assertRaises(ValueError):
            wire_starter(output)

    def test_disconnected_path_is_never_silently_joined(self):
        with self.assertRaisesRegex(ValueError,"disconnected"):
            path((0,0),(1,1),{(0,0),(1,1)})
