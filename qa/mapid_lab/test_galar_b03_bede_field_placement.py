from copy import deepcopy
from hashlib import sha256
import os
from pathlib import Path
import unittest

import galar_mine01 as mine
from galar_b03_field_aliases import read_plan
from galar_b03_bede_field_placement import (
    APPROACH, AT, CLASSES, EVENT_ID, FIELD, authored_event, fixture, loads, project, serialize, verify_overlay,
)


class DetachedBede(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root=Path(os.environ["BLUE_GALAR_B03_BEDE_SOURCE"])
        cls.plan=read_plan()
        cls.cells,cls.dry=fixture()
        cls.clean=mine.serialize(cls.cells,6)
        cls.raw,cls.report=project(cls.clean,cls.root,cls.plan)

    def test_real_rmxp_map_one_owned_local_inert_event(self):
        world=loads(self.raw)
        e=world.attrs["@events"]
        self.assertEqual(e,{EVENT_ID:authored_event(FIELD)})
        event=e[EVENT_ID].attrs
        self.assertEqual((event["@id"],event["@name"],event["@x"],event["@y"]),(1,b"Bede",*AT))
        p=event["@pages"][0].attrs
        self.assertEqual(len(event["@pages"]),1)
        self.assertFalse(any(v for k,v in p["@condition"].attrs.items() if k.endswith("_valid")))
        self.assertTrue(p["@direction_fix"])
        self.assertFalse(p["@through"] or p["@step_anime"])
        self.assertEqual(p["@trigger"],0)
        self.assertEqual(p["@graphic"].attrs["@direction"],2)
        self.assertEqual([c.attrs for c in p["@list"]],[{"@parameters":[],"@indent":0,"@code":0}])
        self.assertEqual([c.attrs["@code"] for c in p["@move_route"].attrs["@list"]],[0])

    def test_exact_byte_reversal_and_all_three_seals(self):
        self.assertTrue(verify_overlay(self.raw,self.clean,FIELD))
        after=loads(self.raw)
        after.attrs["@events"]={}
        self.assertEqual(serialize(after,CLASSES),self.clean)
        self.assertNotEqual(sha256(self.raw).digest(),sha256(self.clean).digest())
        self.assertTrue({AT,APPROACH}<=self.dry)
        self.assertTrue({tuple(p) for p in mine.SEALED.values()}.isdisjoint(self.dry))

    def test_refuse_duplicate_overlay_or_different_preimage(self):
        with self.assertRaisesRegex(ValueError,"event-free 7026"):
            project(self.raw,self.root,self.plan)
        changed=loads(self.clean)
        changed.attrs["@autoplay_bgm"]=True
        with self.assertRaisesRegex(ValueError,"event-free 7026"):
            project(serialize(changed),self.root,self.plan)

    def test_refuse_command_or_invisible_through_actor_mutation(self):
        for k in ("@list","@through"):
            mutated=loads(self.raw)
            p=mutated.attrs["@events"][1].attrs["@pages"][0].attrs
            if k=="@list":
                p[k][0].attrs["@code"]=101
            else:
                p[k]=True
            with self.subTest(k=k),self.assertRaisesRegex(ValueError,"only inert event"):
                verify_overlay(serialize(mutated,CLASSES),self.clean,FIELD)

    def test_low_guard_roles_and_no_battle_save_or_integration(self):
        self.assertEqual(self.report["event_commands"],[0])
        self.assertEqual(self.report["script_codes"],[])
        for key in ("doors_opened","story_receipts_written","saves_written","trainer_types_written"):
            self.assertEqual(self.report[key],0)
        self.assertIsNone(self.report["battle_sprite"])
        self.assertFalse(any(self.report[k] for k in ("battle_started","native","integrated")))

    def test_no_fallback_if_someone_swaps_the_actor_or_art_provenance(self):
        plan=deepcopy(self.plan)
        plan["rows"][0]["actor"]="Milo"
        with self.assertRaisesRegex(ValueError,"scope"):
            project(self.clean,self.root,plan)


if __name__=="__main__":
    unittest.main(verbosity=2)
