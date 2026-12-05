from hashlib import sha256
import unittest
from unittest.mock import patch

import paldea_a03r_equipment_desk_stage as desk
import paldea_a03r_equipment_native_stage as native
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

    def test_native_fixture_serializes_return_and_report_only(self):
        original={**self.original,desk.house.ROUTE:desk.cabo.serialize(
            [desk.house.channels(),desk.house.walking_sequences()])}
        with patch.object(desk.intro,"MOM_ART_SHA",sha256(self.mom).hexdigest()):
            staged=native.with_mom(self.read,original)
        wire=desk.cabo.loads(staged[desk.house.ROUTE])
        self.assertEqual(len(wire),4)
        self.assertEqual((len(wire[2]),len(wire[3][0]),len(wire[3][1])),(14,23,20))
        self.assertEqual(wire[3][0][-1],[8,26,4,True])
        self.assertEqual(wire[3][1][-1],[8,9,6,True])
        self.assertEqual(staged["Data/Map8000.rxdata"],original["Data/Map8000.rxdata"])
        nonce="b"*24
        good="\n".join([nonce,native.MARKER,"29","14","23","20","2","4","451,452,453","3 Use",
            "no equipment, save or state mutation","[v21.1 Hotfixes] Misc bug fixes.rb:636","Section088:641",
            "[v21.1 Hotfixes] Misc bug fixes.rb:547 -> Section045:133"])+"\n"
        self.assertEqual(native.verify_witness(good.encode(),nonce)["ordinary_steps"],86)
        for decoy in (good.replace("451,452,453","451,453,452"),good.replace("no equipment","equipment"),
                      good.replace("547 -> Section045:133","547 -> Section045:134")):
            with self.assertRaisesRegex(ValueError,"nonce-bound bedroom"):
                native.verify_witness(decoy.encode(),nonce)

    def test_rejects_passable_desk(self):
        inner,outer,layout=self.fixture
        inner={**inner,"passage":{**inner["passage"],"526":0}}
        with self.assertRaisesRegex(ValueError,"actor tile|desk prop|home furniture must remain solid"):
            desk.return_route(inner,outer,layout)

    def test_rejects_substituting_direct_bedroom_shortcut(self):
        caps=dict(desk.path.PORTS)
        caps["downstairs_stair"]=(8027,(26,4),8,(26,3),(8027,9,6,8))
        with patch.object(desk.path,"PORTS",caps):
            with self.assertRaisesRegex(ValueError,"reciprocal|stair"):
                desk.return_route(*self.fixture)


if __name__=="__main__":
    unittest.main()
