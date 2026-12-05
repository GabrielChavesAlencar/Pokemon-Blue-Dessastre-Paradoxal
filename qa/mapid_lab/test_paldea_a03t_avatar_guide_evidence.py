import unittest
from urllib.request import urlopen

import paldea_a03t_avatar_guide_evidence as a
from paldea_a03s_equipment_contract import PIN


class ReadOnlyAvatarGuide(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        src=f"https://raw.githubusercontent.com/HazyCrazy/Pokemon-Decades/{PIN}/"
        cls.raw={}
        for p,size in [(a.ITEMS_PATH,a.ITEMS_SIZE)]+[("Graphics/Characters/"+n,s) for n,(_,s) in a.GRAPHICS.items()]:
            with urlopen(src+p,timeout=20) as stream:
                cls.raw[p]=stream.read(size+1)

    def test_base_data_and_art_are_independent_read_only_evidence(self):
        r=a.review(self.raw.__getitem__)
        self.assertEqual((r["guide"]["id"],r["guide"]["pocket"],r["guide"]["field_use"]),
                         ("ADVENTUREGUIDE",8,2))
        self.assertTrue(r["guide"]["key_item"])
        self.assertFalse(any(r["guide"][k] for k in ("consumable","inventory_changed","native_bag_tested",
                                                    "guide_granted")))
        self.assertEqual(set(r["known_kanto_references"]),set(a.GRAPHICS))
        self.assertTrue(all(row["frame_grid"]==[4,4] for row in r["known_kanto_references"].values()))
        self.assertTrue(r["art_only"])
        self.assertFalse(any(r[k] for k in ("before_after_equipment_pair_verified","external_protagonist_art_reuse_verified",
                                            "automatic_substitution","owns_paldea","payload_imported","doors_unlocked")))
        print(a.MARKER,r)

    def test_tampered_compiled_catalog_is_never_decoded(self):
        raw=self.raw[a.ITEMS_PATH]
        bad=raw[:-1]+bytes([raw[-1]^1])
        with self.assertRaisesRegex(ValueError,"exact shipped"):
            a.decode_guide(bad)

    def test_wrong_direction_sheet_not_admitted_as_correct_role(self):
        name="trainer_PLAYER_TRAINER_FRLG_Red.png"
        wrong=self.raw["Graphics/Characters/trainer_PLAYER_TRAINER_FRLG_Leaf.png"]
        with self.assertRaisesRegex(ValueError,"unapproved Kanto proposal"):
            a.png_grid(wrong,name)


if __name__=="__main__":
    unittest.main()
