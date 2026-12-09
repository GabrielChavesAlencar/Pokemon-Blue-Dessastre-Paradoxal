import unittest
from alola_route01_primary_home import CLASSES,obj
from alola_route01_primary_iki import IKI_GATE,ROUTE_PAD,gated_event
from alola_route01_primary_mahalo import IKI_PORT,MAHALO,TRAIL_PAD,trail_event
from alola_route01_primary_hala import CALL,HALA,LILLIE,wire_hala
from server.ruby_marshal import loads
from stage import serialize


class PrimaryHalaTest(unittest.TestCase):
    def test_add_listeners_without_replacing_iki_ports(self):
        old={1:gated_event(1,IKI_GATE,(6010,*ROUTE_PAD),2),
             2:trail_event(2,IKI_PORT,(MAHALO,*TRAIL_PAD),8)}
        base=serialize(obj("Map",width=29,height=27,events=old),extra_classes=CLASSES)
        floor={HALA,LILLIE,(14,1),(14,2),(14,3)}
        result=wire_hala(base,floor)
        events=loads(result).attrs["@events"]
        self.assertEqual({1,2,3,4},set(events))
        self.assertEqual(old,{k:events[k] for k in old})
        a=events[3].attrs
        self.assertEqual(HALA,(a["@x"],a["@y"]))
        self.assertEqual([CALL],a["@pages"][0].attrs["@list"][0].attrs["@parameters"])
        b=events[4].attrs
        self.assertEqual(LILLIE,(b["@x"],b["@y"]))
        self.assertEqual([0],[x.attrs["@code"] for x in b["@pages"][0].attrs["@list"]])
        with self.assertRaisesRegex(ValueError,"ownership"):
            wire_hala(result,floor)
