from copy import deepcopy
from hashlib import sha256
import os
from pathlib import Path
import unittest

from galar_b03_field_aliases import (
    SLOT, qa_field_alias, read_plan, verify_manifest, verify_png, witness,
)


class Fields(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root=Path(os.environ["BLUE_GALAR_QA_FIELD_ROOT"])
        cls.manifest=read_plan()

    def get(self,actor,mid,phase,slot=SLOT):
        return qa_field_alias(self.root,self.manifest,actor=actor,map_context=mid,phase=phase,slot=slot)

    def raw(self,row):
        return (self.root/"Graphics"/"Characters"/(row["graphic"]+".png")).read_bytes()

    def test_existing_actor_labels_resolve_to_distinct_kanto_graphics(self):
        self.assertEqual(self.get("Bede",7026,"bede_mine_victory"),"trainer_PSYCHIC_M")
        self.assertEqual(self.get("Milo",7014,"milo_wooloo_scene"),"trainer_POKEMONRANGER_M")

    def test_no_battle_alias_and_no_fallback_for_hop_wooloo_or_unknown_actor(self):
        self.assertIsNone(self.get("Bede",7026,"bede_mine_victory","trainer_front"))
        self.assertIsNone(self.get("Milo",7014,"milo_wooloo_scene","trainer_front"))
        self.assertIsNone(self.get("Hop",7003,"hop_turffield_welcome"))
        self.assertIsNone(self.get("Wooloo",7014,"milo_wooloo_scene"))

    def test_wrong_mine_or_a_later_milo_battle_cannot_reuse_a_qa_alias(self):
        self.assertIsNone(self.get("Bede",7027,"bede_mine_victory"))
        self.assertIsNone(self.get("Bede",7026,"Bede_later"))
        self.assertIsNone(self.get("Milo",7003,"milo_wooloo_scene"))
        self.assertIsNone(self.get("Milo",7014,"Milo_badge_victory"))

    def test_manifest_cannot_swap_actors_or_disable_placeholder_label(self):
        for field,val in (("graphic","trainer_HIKER"),("actor","Hop"),("placeholder",False)):
            bad=deepcopy(self.manifest)
            bad["rows"][0][field]=val
            with self.subTest(field=field),self.assertRaisesRegex(ValueError,"scope"):
                verify_manifest(bad)

    def test_pixel_or_compression_change_refused_by_pin(self):
        row=self.manifest["rows"][0]
        raw=self.raw(row)
        with self.assertRaisesRegex(ValueError,"replaced or edited"):
            verify_png(raw[:-1]+bytes([raw[-1]^1]),row)

    def test_xp_walk_shape_with_no_new_files_events_or_bindings(self):
        originals=[sha256(self.raw(r)).hexdigest() for r in self.manifest["rows"]]
        receipt=witness(self.root,self.manifest)
        self.assertEqual(originals,[sha256(self.raw(r)).hexdigest() for r in self.manifest["rows"]])
        self.assertEqual(set(receipt["qa_walk_aliases"]),{"Bede","Milo"})
        for row in receipt["qa_walk_aliases"].values():
            self.assertEqual(row["frame_size"],[32,48])
            self.assertTrue(row["placeholder"] and row["unchanged_existing_asset"])
        self.assertFalse(receipt["production"] or receipt["native"])
        for item in ("game_events_activated","trainer_types_written","asset_files_redistributed","battle_graphics_bound"):
            self.assertEqual(receipt[item],0)


if __name__=="__main__":
    unittest.main(verbosity=2)
