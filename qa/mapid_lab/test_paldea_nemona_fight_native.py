"""A04n detached command assertions, never launch battle or a map."""
import os
from pathlib import Path
import unittest

import paldea_nemona_fight_native as qa


class BattleNativeProofDraft(unittest.TestCase):
    def setUp(self):
        self.pose,self.story,self.gate,self.area,self.reg,self.catalog=qa.detached.local_inputs()
        p=qa.donor
        self.asset_metadata=dict(marker=p.MARKER,commit=p.LOCKED["commit"],verified_roles=p.LOCKED["assets"],
            files_written=0,images_redistributed=0,battle_or_overworld_actor_activated=False,license_inferred=False)

    def test_three_starters_two_real_results_requested_without_patching_any_tables(self):
        expected=qa.detached.roster(self.story,self.gate)
        rows=qa.case_rows(expected)
        self.assertEqual([r[1] for r in rows],[b"FUECOCO",b"QUAXLY",b"SPRIGATITO"])
        self.assertEqual([r[4] for r in rows],[1,2,1])
        for r in rows:
            self.assertEqual(r[5][1],[b"PAWMI",9,b"STATIC",[b"THUNDERSHOCK"],b"ELECTRIC"])

    def test_escaped_hp_bypass_duplicate_and_pawmi_without_tera_will_not_pass(self):
        c=qa.CASES[0]
        base=[c["case"],"1","2","PAWMI_ELECTRIC","revisit_once","cap_held_twice","270","wallet_restored"]
        self.assertEqual(qa.verify_observed(base,c)["native_decision"],1)
        for i,value in enumerate(["quaxly_loss","3","0","PAWMI_NOT_SENT","replayed","cap_removed","540","not_restored"]):
            bad=base[:]
            bad[i]=value
            with self.subTest(i=i), self.assertRaises(ValueError):
                qa.verify_observed(bad,c)

    @unittest.skipUnless(os.getenv("BLUE_PALDEA_FRLG_ROOT"),"official Kanto extraction not provided")
    def test_exact_source_fight_only_appends_native_call_and_scratch_once_page(self):
        root=Path(os.environ["BLUE_PALDEA_FRLG_ROOT"])
        raw,_=qa.detached.compose(lambda rel:qa.cabo.read(root,rel),"source",self.pose,self.asset_metadata,
                  self.story,self.gate,self.area,self.reg,self.catalog)
        e=qa.cabo.loads(qa.stage_events(raw)).attrs["@events"]
        call,quiet=e[2].attrs["@pages"]
        ops=call.attrs["@list"]
        self.assertEqual([v.attrs["@code"] for v in ops],[209,210,209,210,355,123,0])
        self.assertEqual(ops[4].attrs["@parameters"],[qa.ONE_CALL])
        self.assertEqual(ops[5].attrs["@parameters"],[b"A",0])
        self.assertTrue(quiet.attrs["@condition"].attrs["@self_switch_valid"])
        self.assertEqual([c.attrs["@code"] for c in quiet.attrs["@list"]],[0])
        self.assertEqual(quiet.attrs["@trigger"],0)


if __name__=="__main__":
    unittest.main()
