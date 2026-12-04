"""A04i donated asset authenticity and inert authored positioning."""
from copy import deepcopy
import hashlib
import os
from pathlib import Path
import unittest

import paldea_a04i_nemona_binding as b
import paldea_a04i_nemona_provenance as p


class PaldeaNemonaAssets(unittest.TestCase):
    def setUp(self):
        self.s,self.story,self.gate,self.area,self.reg,self.cat=b.local_inputs()
        self.report=dict(marker=p.MARKER,commit=p.LOCKED["commit"],
          verified_roles=p.LOCKED["assets"],files_written=0,images_redistributed=0,
          battle_or_overworld_actor_activated=False,license_inferred=False)

    def test_provenance_and_exact_role_mapping_while_npcs_remain_unbound(self):
        p.validate(p.local_inputs())
        q=b.inspect(self.s,self.report,self.story,self.gate)
        self.assertEqual(q["overworld_sprite_stem"],"NPC_SV_Nemona")
        self.assertEqual(q["portrait_stem"],"PALDEAN_SV_NEMONA")
        self.assertIsNone(q["placeholder"])
        self.assertIsNone(self.s["player_action_or_touch_condition"])
        self.assertFalse(self.s["mount_scene"])

    def test_does_not_accept_a_wrong_donor_type_or_reconfigured_actor(self):
        for attr,value in (("tested_scene",True),("redistribute",True),("commit","wrong revision")):
            bad=deepcopy(p.local_inputs())
            bad[attr]=value
            with self.assertRaisesRegex(ValueError,"permission scope"):
                p.validate(bad)
        bad=deepcopy(self.s)
        bad["story_receipt"]="invented"
        with self.assertRaisesRegex(ValueError,"mutable battle scope"):
            b.inspect(bad,self.report,self.story,self.gate)
        bad=deepcopy(self.report)
        bad["verified_roles"][0]["sha256"]="a"*64
        with self.assertRaisesRegex(ValueError,"unverified assets"):
            b.inspect(self.s,bad,self.story,self.gate)

    def test_real_digest_parser_rejects_tampered_bytes_and_duplicate_type(self):
        raw=b"BLUE"
        g=b"blob 4\0"+raw
        row=dict(bytes=4,sha256=hashlib.sha256(raw).hexdigest(),git_blob=hashlib.sha1(g).hexdigest())
        p.verify_digest(raw,row)
        with self.assertRaisesRegex(ValueError,"pinned Decades"):
            p.verify_digest(b"WRNG",row)
        two=b"[PALDEAN_SV_NEMONA]\n[PALDEAN_SV_NEMONA]\n"
        with self.assertRaisesRegex(ValueError,"duplicated"):
            p.verify_type(two,"PALDEAN_SV_NEMONA")
        with self.assertRaisesRegex(ValueError,"PNG"):
            p.verify_png(p.PNG_SIGNATURE+b"\x00"*12,256,256)

    @unittest.skipUnless(os.getenv("BLUE_PALDEA_FRLG_ROOT"),"official Kanto extraction not provided")
    def test_real_mask_meeting_candidate_has_no_events_and_the_gate_stays_locked(self):
        root=Path(os.environ["BLUE_PALDEA_FRLG_ROOT"])
        r=b.audit_pose(lambda n:b.handoff.cabo.read(root,n),"source",
            self.s,self.report,self.story,self.gate,self.area,self.reg,self.cat)
        self.assertEqual(r["files_written"],0)
        self.assertEqual(r["new_events"],r["new_transfers"])
        self.assertFalse(r["scene_active"])


if __name__=="__main__":
    unittest.main()
