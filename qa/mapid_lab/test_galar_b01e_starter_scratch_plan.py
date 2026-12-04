"""Source-only checks of gift sprite/move identity and absent runtime mounting."""
import json
from pathlib import Path
import unittest
import galar_b01d_terrain as terrains

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


class ScratchStarterPlan(unittest.TestCase):
    def test_exact_decades_art_person_and_court(self):
        plan = terrains.read_doc("galar_b01e_starter_scratch_plan.json")
        donor = terrains.read_doc("galar_b01e_postwick_cast_source.json")
        for s in ("GROOKEY","SCORBUNNY","SOBBLE"):
            row = plan["starters"][s]
            self.assertEqual(row["level"],5)
            self.assertEqual(row["blobs"],donor["species"][s]["blobs"])
            self.assertEqual(row["moves"],donor["first_battle"][s]["moves"])
        self.assertEqual(plan["actor"]["blob"],donor["speaker_blobs"]["Graphics/Characters/NPC_SWSH_Leon.png"])
        post = terrains.read_doc("galar_postwick_layout.json")
        self.assertEqual(post["rows"][18][27],"C")
        self.assertEqual(post["anchor_points"]["training_court"],plan["actor"]["from"])
        self.assertIs(plan["runtime_registered"],False)
        self.assertIs(plan["no_save"],True)
        self.assertEqual(plan["predecessor"]["role"],"route_and_sprite_regression_only_not_offer_authority")

    def test_no_persistent_map_gift_or_windows_registration(self):
        self.assertFalse((ROOT/".github/workflows/mapid-lab-galar-b01e-starter-scratch-native.yml").exists())
        rb = (HERE/"galar_b01e_starter_scratch.rb").read_text("utf-8")
        self.assertIn("BlueMapIDGalarLeonMeetingActor.contact",rb)
        self.assertIn("pbAddToPartySilent(partner)",rb)
        self.assertIn("pbConfirmMessage",rb)
        for forbidden in ("$game_switches","$game_variables","pbAddPokemonSilent(","File.","Game.save",
                          "load_data(","pbStorePokemon(","pbTransferPlayer"):
            self.assertNotIn(forbidden,rb)
