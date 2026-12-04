from pathlib import Path
import os
import unittest

from alola_bridge_rescue_rule import Refused
from alola_iki_stock_record_evidence import capsule, read_source


class IkiStockEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = read_source(os.environ["ALOLA_IKI_STOCK"])
        cls.layout=(Path(__file__).parent/"alola_iki_layout.json").read_bytes()

    def test_source_proves_kukui_and_dex_but_not_actual_passport(self):
        r=capsule(*self.inputs,self.layout)
        self.assertEqual((r["iki_id"],r["sheet_frame"],r["plugins_audited"]),(6000,[64,64],57))
        self.assertEqual((r["core_sections_audited"],r["plugin_files_audited"]),(405,358))
        self.assertEqual(r["pokedex_storage"],"Player.has_pokedex")
        self.assertTrue(r["preserve_pokedex_object"])
        self.assertTrue(r["requires_accessible_dex_for_menu"])
        for flag in ("automatic_dex_unlock_allowed","stock_card_is_passport","passport_award_verified",
                     "scene_bound","native","installed"):
            with self.subTest(flag=flag):
                self.assertFalse(r[flag])

    def test_each_asset_rejects_same_length_substitution(self):
        for pos,original in enumerate((*self.inputs,self.layout)):
            inputs=list((*self.inputs,self.layout))
            inputs[pos]=bytes([original[0]^1])+original[1:]
            with self.subTest(asset=pos),self.assertRaises(Refused):
                capsule(*inputs)
