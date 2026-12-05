"""A04ac scope and artifact checks; no PC, trainer generation or Game.exe."""
from copy import deepcopy
import unittest

import paldea_a04ac_los_platos_respawn as proof


class StockRespawnReceipt(unittest.TestCase):
    def setUp(self):
        self.nonce="012345678901234567890123"
        self.receipt=[self.nonce,proof.MARKER,"8001,27,11,8","8012,36,27","17","2",
                      "one_stock_blackout","seeded_faint_no_battle","no_save","no_regional_policy"]
        self.road=[[[8,21,1]]*16,deepcopy(proof.ROAD_OUT[0]),[],[],[],[]]

    def test_exact_nurse_and_road_predecessor(self):
        proof.check_route(self.road)
        for idx,new in ((2,4),(5,[27,10])):
            with self.subTest(idx=idx):
                changed=deepcopy(self.road)
                changed[1][idx]=new
                with self.assertRaisesRegex(ValueError,"witnessed Los Platos nurse"):
                    proof.check_route(changed)

    def test_native_proof_not_confused_with_policy_or_battle(self):
        p=proof.verify("\n".join(self.receipt),self.nonce)
        self.assertEqual(p["point"],[8001,27,11,8])
        self.assertEqual(p["blackout_origin"],[8012,36,27])
        self.assertEqual((p["physical_walk_steps"],p["physical_touch_steps"]),(18,1))
        self.assertTrue(p["faint_seeded_by_qa"])
        self.assertFalse(p["regional_policy_validated"] or p["production_nurse_changed"])
        self.assertEqual(p["save_files_written"],0)

    def test_wrong_nonce_arrival_no_save_or_policy_marker_rejected(self):
        for idx in (0,2,3,4,5,6,7,8,9):
            with self.subTest(idx=idx):
                other=self.receipt[:]
                other[idx]="not the proof this run produced"
                with self.assertRaisesRegex(ValueError,"invalid Los Platos stock checkpoint"):
                    proof.verify("\n".join(other),self.nonce)


if __name__=="__main__":
    unittest.main()
