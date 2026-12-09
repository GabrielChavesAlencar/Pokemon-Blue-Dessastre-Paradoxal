import json
import unittest
from pathlib import Path
from alola_route01_primary import WIDTH, HEIGHT
from alola_route01_primary_home import obj, wire_home
from alola_route01_primary_hau import wire_hau
from alola_route01_primary_iki import GUARD, wire_iki
from alola_route01_primary_starter import wire_starter
import test_alola_route01_primary_hau as hau_test
from server.ruby_marshal import loads
from stage import serialize


class PrimaryIkiTest(unittest.TestCase):
    def test_reciprocal_persisted_transfers_have_explicit_guard(self):
        sheet=hau_test.PrimaryHauTest.palette()
        home=serialize(obj("Map",width=22,height=16,events={}))
        route=serialize(obj("Map",width=WIDTH,height=HEIGHT,events={}))
        iki=serialize(obj("Map",width=29,height=27,events={}))
        before=wire_hau(wire_starter(wire_home(home,route)[6010]),sheet)
        registry=json.loads((Path(__file__).resolve().parents[2]/"mapid_lab/extended_registry.json").read_text())
        floor={(14,23),(14,24),(14,25)}
        result=wire_iki(before,iki,sheet,floor,registry)
        route_events=loads(result[6010]).attrs["@events"]
        iki_events=loads(result[6000]).attrs["@events"]
        self.assertEqual({1,2,3,4},set(route_events))
        self.assertEqual({1},set(iki_events))
        self.assertEqual(loads(before).attrs["@events"],{k:v for k,v in route_events.items() if k!=4})
        for event, dest in (
            (route_events[4],[0,6000,14,24,8,0]),(iki_events[1],[0,6010,8,4,2,0])
        ):
            page=event.attrs["@pages"][0].attrs
            self.assertEqual(1,page["@trigger"])
            commands=[x.attrs for x in page["@list"]]
            self.assertEqual([111,201,412,0],[x["@code"] for x in commands])
            self.assertEqual([0,1,0,0],[x["@indent"] for x in commands])
            self.assertEqual([12,GUARD],commands[0]["@parameters"])
            self.assertEqual(dest,commands[1]["@parameters"])
        with self.assertRaisesRegex(ValueError,"unexpected event owner"):
            wire_iki(result[6010],iki,sheet,floor,registry)
        registry["maps"]["alola:usum:iki_town"]["owner"]="other"
        with self.assertRaisesRegex(ValueError,"registered owner mismatch"):
            wire_iki(before,iki,sheet,floor,registry)
