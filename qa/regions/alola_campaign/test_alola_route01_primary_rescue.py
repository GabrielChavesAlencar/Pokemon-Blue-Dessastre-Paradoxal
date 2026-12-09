import unittest
from alola_route01_primary_home import CLASSES, obj
from alola_route01_primary_mahalo import IKI, IKI_PAD, TRAIL_PORT, trail_event
from alola_route01_primary_nebby import ID, lillie_event
from alola_route01_primary_rescue import CAST, CUES, wire_rescue
from server.ruby_marshal import loads
from stage import serialize


class PrimaryRescueTest(unittest.TestCase):
    def test_authored_stages_add_only_inert_persisted_actors(self):
        original={1:trail_event(1,TRAIL_PORT,(IKI,*IKI_PAD),2),ID:lillie_event()}
        base=serialize(obj("Map",width=26,height=31,events=original),extra_classes=CLASSES)
        floor=set(CUES)|{position for _,position in CAST.values()}
        result=wire_rescue(base,floor)
        events=loads(result).attrs["@events"]
        self.assertEqual(set(events),{1,2,3,4,5,6})
        self.assertEqual({k:events[k] for k in original},original)
        for event_id,(_,pos) in CAST.items():
            a=events[event_id].attrs
            self.assertEqual(pos,(a["@x"],a["@y"]))
            page=a["@pages"][0].attrs
            self.assertTrue(page["@through"])
            self.assertEqual([0],[cmd.attrs["@code"] for cmd in page["@list"]])
        native=loads(wire_rescue(base,floor,native=True)).attrs["@events"]
        self.assertEqual(original[1],native[1])
        commands=native[2].attrs["@pages"][0].attrs["@list"]
        self.assertEqual([355,111]+[225,355,106]*3+[209,210,355]*4+[412,0],
                         [x.attrs["@code"] for x in commands])
        self.assertEqual([0,0]+[1]*21+[0,0],[x.attrs["@indent"] for x in commands])
        moves=[x.attrs["@parameters"] for x in commands if x.attrs["@code"]==209]
        self.assertEqual([-1,5,6,-1],[m[0] for m in moves])
        self.assertEqual([3,1,2,2],[m[1].attrs["@list"][0].attrs["@code"] for m in moves])
        with self.assertRaisesRegex(ValueError,"another actor"):
            wire_rescue(result,floor)
        with self.assertRaisesRegex(ValueError,"walking surface"):
            wire_rescue(base,floor-{(13,15)})
