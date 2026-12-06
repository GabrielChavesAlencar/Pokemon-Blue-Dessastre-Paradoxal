from copy import deepcopy
import json
import unittest
from urllib.parse import quote
from urllib.request import urlopen

import paldea_a03s_equipment_contract as c


class OriginalEquipmentSource(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source=f"https://raw.githubusercontent.com/HazyCrazy/Pokemon-Decades/{c.PIN}/"
        cls.raw={}
        for p in c.BLOBS:
            with urlopen(source+quote(p,safe="/"),timeout=20) as stream:
                cls.raw[p]=stream.read(300_000)
        cls.trees={}
        for area,pin in c.ASSET_TREES.items():
            url=f"https://api.github.com/repos/HazyCrazy/Pokemon-Decades/git/trees/{pin}"
            with urlopen(url,timeout=20) as stream:
                cls.trees[area]=json.loads(stream.read(2_000_000))

    def lookup(self,area,pin):
        return self.trees[area]

    def test_pinned_sources_and_named_asset_inventory(self):
        proof=c.audit(self.raw.__getitem__,self.lookup)
        self.assertEqual((proof["guide_id"],proof["guide_pocket"],proof["player_metadata_profiles"]),
                         ("ADVENTUREGUIDE",8,14))
        self.assertGreater(proof["graphic_names_checked"],2000)
        self.assertFalse(proof["production_unlock"] or proof["paldea_outfit_supported"])
        self.assertEqual(proof["walkthrough_order"][2],"outfit_hat_bag_and_guide")
        self.assertLess(proof["walkthrough_order"].index("mom_rotom_phone"),
                        proof["walkthrough_order"].index("nemona_exterior_partner_choice"))
        self.assertTrue(proof["starting_suite_may_already_grant_guide"])
        print(c.MARKER,proof)

    def test_pinned_asset_inventory_cannot_hide_or_substitute_rows(self):
        wrong=deepcopy(self.trees["Graphics/Characters"])
        wrong["tree"].pop()
        with self.assertRaisesRegex(ValueError,"inventory bytes"):
            c.assert_authentic_tree(wrong,c.ASSET_TREES["Graphics/Characters"])

    def test_travel_phone_or_wardrobe_cannot_replace_exact_guide(self):
        for wrong in ("PBS/items_Gen_9_Pack.txt","PBS/items_chara_sel_FL.txt"):
            with self.assertRaisesRegex(ValueError,"unverified input"):
                c.audit(lambda p:self.raw[wrong if p=="PBS/items_guide.txt" else p], self.lookup)


class GuidePreview(unittest.TestCase):
    def compute(self,**replacements):
        kwargs=dict(mode=c.MODE,pose=c.POSE,receipt=c.PRIOR,inventory=(("POTION",3),),can_fit_one=True)
        return c.preview_guide(**(kwargs|replacements))

    def test_preview_exact_delta_and_existing_guide_is_unchanged(self):
        initial=(("POTION",3),)
        p=self.compute(inventory=initial)
        self.assertEqual((p.guide_delta,p.inventory_image),(1,initial+((c.GUIDE,1),)))
        self.assertEqual(initial,(("POTION",3),))
        self.assertEqual((p.guide_adopted_as_equipment,p.opens_exit,p.saves_written),(False,False,0))
        replay=self.compute(inventory=p.inventory_image,can_fit_one=False)
        self.assertEqual((replay.guide_delta,replay.inventory_image),(0,p.inventory_image))

    def test_no_capacity_no_effect_no_overflow_or_other_item(self):
        for kw in ({"can_fit_one":False},{"guide_id":"ROTOMPHONE"},{"guide_id":"PORTABLEWARDROBE"},
                   {"inventory":((c.GUIDE,2),)},{"inventory":((c.GUIDE,1),(c.GUIDE,1))}):
            with self.subTest(kw=kw):
                self.assertIsNone(self.compute(**kw))

    def test_correct_order_and_real_prior_no_write_receipt_required(self):
        for kw in ({"mode":"production"},{"pose":(8027,9,6,2,453)},{"pose":(8027,9,6,8,454)},
                   {"pose":(8000,9,6,8,453)},{"receipt":c.PRIOR[:6]+((452,451,453),False,0)},
                   {"receipt":c.PRIOR[:-1]+(1,)}, {"receipt":c.PRIOR[:7]+(True,0)}):
            with self.subTest(kw=kw):
                self.assertIsNone(self.compute(**kw))


if __name__=="__main__":
    unittest.main()
