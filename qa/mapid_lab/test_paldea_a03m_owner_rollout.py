from copy import deepcopy
from pathlib import Path
import unittest

import paldea_a03m_owner_rollout as gate


class PaldeaOwnerRollout(unittest.TestCase):
    def setUp(self):
        here=Path(__file__).resolve().parent
        root=here.parents[1]
        read=lambda rel:gate.cabo.json_read(here/rel)
        self.spec=read("paldea_a03m_owner_receipts.json")
        self.data=(read("extended_registry.json"),read("paldea_lab_candidate.json"),
                   read("paldea_cabo_poco_layout.json"),read("paldea_academy_foyer_palette_receipt.json"),
                   read("paldea_lighthouse_road_receipt.json"))
        self.region=(root/"scripts/battle_polish/RegionStart.rb").read_text(encoding="utf8")
        self.respawn=(root/"scripts/battle_polish/RegionalRespawn.rb").read_text(encoding="utf8")
        self.site=gate.cabo.json_read(root/"site/public/data/regions.json")

    def report(self,**kw):
        return gate.report(self.spec,*self.data,self.region,self.respawn,self.site,**kw)

    def test_only_the_actually_walked_home_landing_survives_design_review(self):
        snap=deepcopy((self.spec,self.data,self.site))
        value=self.report()
        self.assertEqual(value["design_home_candidate_only"],[8027,26,24,8])
        self.assertEqual(value["los_platos_candidate_after_acceptance_only"],[8001,27,11,8])
        self.assertEqual(set(value["required_before_activation"]),set(gate.REQUIRED))
        self.assertFalse(value["runtime_admitted"] or value["native_paldea_owner_proved"] or
                         value["real_blackout_proved"] or value["writes"])
        self.assertEqual(snap,(self.spec,self.data,self.site))
        print(gate.MARKER,"fallback candidate 8027/26/24/8; real New Game and blackout remain closed")

    def test_wrong_or_unproven_recovery_points_fail_closed(self):
        for point in ((282,7,8,2),(8000,10,12,2),(8027,9,6,8),(8027,26,25,2),(8001,27,11,8)):
            with self.subTest(point=point):
                with self.assertRaisesRegex(ValueError,"wrong or foreign"):
                    self.report(home_pos=point)
        with self.assertRaisesRegex(ValueError,"wrong or foreign"):
            self.report(center_pos=(282,7,8,2))

    def test_source_proofs_cannot_be_repurposed_as_genuine_owner_handoff(self):
        for field,fake in (("paldea_owner_verified",True),("current","PALDEA"),("fallback",[282,7,8,2]),
                           ("artifact_digest","0"*64),("scope","installed"),("head","1"*40)):
            with self.subTest(field=field):
                bad=deepcopy(self.spec)
                bad["home_roundtrip"][field]=fake
                with self.assertRaisesRegex(ValueError,"pinned hosted receipts"):
                    gate.report(bad,*self.data,self.region,self.respawn,self.site)

    def test_gates_cannot_be_half_enabled(self):
        wrong=self.respawn.replace("HOENN SINNOH","HOENN SINNOH PALDEA",1)
        with self.assertRaisesRegex(ValueError,"ownership or failure"):
            gate.report(self.spec,*self.data,self.region,wrong,self.site)
        wrong_region=self.region.replace("HOENN SINNOH].include?(region)","HOENN SINNOH PALDEA].include?(region)",1)
        with self.assertRaisesRegex(ValueError,"title admission"):
            gate.report(self.spec,*self.data,wrong_region,self.respawn,self.site)


if __name__=="__main__":
    unittest.main()
