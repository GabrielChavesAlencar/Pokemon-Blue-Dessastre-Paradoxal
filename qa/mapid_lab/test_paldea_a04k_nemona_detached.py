"""Check detached Nemona command records, roster binding policy and witness shape."""
from copy import deepcopy
import os
from pathlib import Path
import unittest

import paldea_a04k_nemona_detached as qa


class DetachedScene(unittest.TestCase):
    def setUp(self):
        self.pose,self.story,self.gate,self.area,self.reg,self.catalog=qa.local_inputs()
        p=qa.binding.provenance
        self.asset_metadata=dict(marker=p.MARKER,commit=p.LOCKED["commit"],verified_roles=p.LOCKED["assets"],
         files_written=0,images_redistributed=0,battle_or_overworld_actor_activated=False,license_inferred=False)

    def test_only_exact_move_commands_no_battle_or_transfer(self):
        ev=qa.build(self.pose,self.asset_metadata,self.story,self.gate)
        touch=ev[qa.TOUCH].attrs["@pages"][0].attrs["@list"]
        self.assertEqual([x.attrs["@code"] for x in touch],[209,210,209,210,0])
        self.assertEqual(ev[qa.ACTOR].attrs["@pages"][0].attrs["@graphic"].attrs["@character_name"],b"NPC_SV_Nemona")
        visual=qa.binding.inspect(self.pose,self.asset_metadata,self.story,self.gate)
        touch[0].attrs["@code"]=201
        with self.assertRaisesRegex(ValueError,"non-choreography"):
            qa.validate_events(ev,self.pose,visual)

    def test_canonical_abilities_not_guessed_from_raw_decades(self):
        rows=qa.roster(self.story,self.gate)
        seen={m for members in rows.values() for mon in members for m in mon["moves"]}
        abilities={"QUAXLY":["TORRENT"],"SPRIGATITO":["OVERGROW"],"FUECOCO":["BLAZE"],"PAWMI":["STATIC"]}
        with self.assertRaisesRegex(ValueError,"raw Decades"):
            qa.bind_restored(rows,abilities,"raw_decades",seen)
        with self.assertRaisesRegex(ValueError,"canonical ability"):
            qa.bind_restored(rows,qa.RAW_DONOR_ABILITIES,"verified_official_rules_restored",seen)
        self.assertNotIn("ability_index",rows["SPRIGATITO"][0])
        why=qa.bind_restored(rows,abilities,"verified_official_rules_restored",seen)
        self.assertEqual(why["SPRIGATITO"][0]["ability_index"],0)
        with self.assertRaisesRegex(ValueError,"canonical ability or move"):
            qa.bind_restored(rows,abilities,"verified_official_rules_restored",seen-{"THUNDERSHOCK"})

    def fixture(self):
        r=qa.roster(self.story,self.gate)
        e=dict(scope="synthetic_shape_only",nonce="d"*24,observer="native_battle_callback_expected",
               map_id=8012,starter="QUAXLY",party=r["QUAXLY"],native_decision=1,native_turns=4,
               field_visits=1,battle_starts=1,blackout=False,pawmi_sent=True,
               tera_used=dict(species="PAWMI",type="ELECTRIC",real_activation_expected=True),
               before_cap_closed=True,after_cap_closed=True,save_writes=0,forced_decision=False)
        return r,e

    def test_outcome_schema_tolerates_two_genuine_classes_and_early_loss_only(self):
        r,e=self.fixture()
        for decision,label in ((1,"win"),(2,"loss")):
            z=qa.check_outcome_shape(dict(e,native_decision=decision),"d"*24,r)
            self.assertEqual(z,dict(outcome=label,schema_only=True,gate_receipt=None,can_activate=False))
        early=dict(e,native_decision=2,pawmi_sent=False,tera_used=None)
        self.assertEqual(qa.check_outcome_shape(early,"d"*24,r)["outcome"],"loss")
        with self.assertRaisesRegex(ValueError,"only loss"):
            qa.check_outcome_shape(dict(early,native_decision=1),"d"*24,r)

    def test_no_forced_result_blackout_grant_save_wrong_nonce_or_rematch(self):
        r,e=self.fixture()
        for changes in ({"forced_decision":True},{"blackout":True},{"native_decision":3},{"native_decision":5},
                        {"after_cap_closed":False},{"battle_starts":2},{"nonce":"b"*24},{"save_writes":1},
                        {"scope":"claimed_native"},{"tera_used":None}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                qa.check_outcome_shape(dict(e,**changes),"d"*24,r)

    @unittest.skipUnless(os.getenv("BLUE_PALDEA_FRLG_ROOT"),"official Kanto extraction not provided")
    def test_detached_records_do_not_change_exact_sealed_terrain(self):
        root=Path(os.environ["BLUE_PALDEA_FRLG_ROOT"])
        out,receipt=qa.compose(lambda n:qa.cabo.read(root,n),"source",self.pose,self.asset_metadata,self.story,
                               self.gate,self.area,self.reg,self.catalog)
        self.assertEqual(receipt["input_map_sha256"],self.pose["map_pin"])
        self.assertEqual(receipt["detached_events"],2)
        self.assertEqual(receipt["files_written"],0)
        self.assertEqual(receipt["transfer_commands"],0)
        self.assertEqual(receipt["real_battle_calls"],0)
        self.assertFalse(receipt["active"])
        self.assertIn(b"NPC_SV_Nemona",out)


if __name__=="__main__":
    unittest.main()
