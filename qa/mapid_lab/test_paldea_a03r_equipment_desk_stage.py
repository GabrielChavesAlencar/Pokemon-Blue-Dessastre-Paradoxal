from hashlib import sha256
import unittest
from unittest.mock import patch

import paldea_a03r_equipment_desk_stage as desk
from test_paldea_a03q_clavell_living_stage import ClavellLivingSource as Base


class EquipmentDeskSource(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Base.setUpClass()
        cls.exact_clavell=Base.exact_clavell

    def setUp(self):
        Base.setUp(self)

    def read(self,path):
        return Base.read(self,path)

    def test_only_453_added_to_proved_house_no_items(self):
        with patch.object(desk.intro,"MOM_ART_SHA",sha256(self.mom).hexdigest()):
            prior,_=desk.prior.prepare(self.read,self.original,*self.fixture)
            got,proof=desk.prepare(self.read,self.original,*self.fixture)
        self.assertEqual([k for k in prior if prior[k]!=got[k]],[desk.ROOM])
        before,after=[desk.cabo.loads(t[desk.ROOM]).attrs for t in (prior,got)]
        self.assertEqual(set(after["@events"]),{401,402,403,451,452,453})
        self.assertTrue(all(after["@events"][i]==entry for i,entry in before["@events"].items()))
        event=after["@events"][453].attrs
        self.assertEqual((event["@x"],event["@y"]),(9,5))
        cold,hot=[p.attrs for p in event["@pages"]]
        self.assertEqual(cold["@graphic"].attrs["@tile_id"],0)
        self.assertEqual(hot["@graphic"].attrs["@tile_id"],526)
        self.assertEqual(hot["@graphic"].attrs["@character_name"],b"")
        self.assertEqual([c.attrs["@code"] for c in hot["@list"]],[355,0])
        self.assertEqual(hot["@list"][0].attrs["@parameters"],[b"PaldeaA03nPhysicalIntro.contact(453)"])
        self.assertEqual(proof["movement"]["moves"],43)
        self.assertEqual(proof["movement"]["qa_native_reverse_cap"],402)
        self.assertEqual(proof["movement"]["upstairs_reverse"][-1],[8,9,6,True])
        self.assertFalse(any(proof[k] for k in ("starter","equipment_granted","native_verified","installed",
                                               "title_owner_or_checkpoint_changed","save_writes","new_ids")))
        print(desk.MARKER,"43 static return steps via reverse staircase; tile 526; third cold Action; text only")

    def test_rejects_passable_desk(self):
        inner,outer,layout=self.fixture
        inner={**inner,"passage":{**inner["passage"],"526":0}}
        with self.assertRaisesRegex(ValueError,"actor tile|desk prop"):
            desk.return_route(inner,outer,layout)

    def test_rejects_substituting_direct_bedroom_shortcut(self):
        caps=dict(desk.path.PORTS)
        caps["downstairs_stair"]=(8027,(26,4),8,(26,3),(8027,9,6,8))
        with patch.object(desk.path,"PORTS",caps):
            with self.assertRaisesRegex(ValueError,"reciprocal|stair"):
                desk.return_route(*self.fixture)


if __name__=="__main__":
    unittest.main()
