import json
import unittest
from pathlib import Path
from alola_route01_primary_home import CLASSES, obj
from alola_route01_primary_iki import GUARD, IKI_GATE, ROUTE_PAD, gated_event
from alola_route01_primary_mahalo import IKI, MAHALO, wire_mahalo
from server.ruby_marshal import loads
from stage import serialize


class PrimaryMahaloTest(unittest.TestCase):
    def test_reservations_and_compose_only_two_reciprocal_edges(self):
        data=Path(__file__).resolve().parents[2]/"mapid_lab/extended_registry.json"
        registry=json.loads(data.read_text())
        south=gated_event(1,IKI_GATE,(6010,*ROUTE_PAD),2)
        iki=serialize(obj("Map",width=29,height=27,events={1:south}),extra_classes=CLASSES)
        trail=serialize(obj("Map",width=26,height=31,events={}))
        i_f={(14,y) for y in range(1,26)}
        t_f={(18,27),(18,28),(18,29)}
        result=wire_mahalo(iki,trail,i_f,t_f,registry)
        events=loads(result[IKI]).attrs["@events"]
        self.assertEqual(south,events[1])
        self.assertEqual({1,2},set(events))
        trail_events=loads(result[MAHALO]).attrs["@events"]
        self.assertEqual({1},set(trail_events))
        for event, params in ((events[2],[0,6028,18,28,8,0]),(trail_events[1],[0,6000,14,2,2,0])):
            cmds=event.attrs["@pages"][0].attrs["@list"]
            self.assertEqual([12,GUARD],cmds[0].attrs["@parameters"])
            self.assertEqual(params,cmds[1].attrs["@parameters"])
        with self.assertRaisesRegex(ValueError,"existing exit"):
            wire_mahalo(result[IKI],trail,i_f,t_f,registry)
        with self.assertRaisesRegex(ValueError,"unsealed edge"):
            wire_mahalo(iki,trail,i_f,t_f|{(18,30)},registry)
