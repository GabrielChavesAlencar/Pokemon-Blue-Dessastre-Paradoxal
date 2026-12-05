"""Proposed Route 2 north guard; never a live transfer or new MapID."""
import unittest
from un03_bw1_exact_moves import audit

ROUTE2_WIN = "UNOVA_U08_BIANCA_ROUTE2"

def future_gate(region, side, progress, *, verified_pair=False, rollout=False):
    if region != "UNOVA":
        return False
    if side == "SOUTH_RETURN":
        return True  # Existing reciprocal return to Accumula is not a story gate.
    if side != "NORTH":
        return False
    return (verified_pair is True and rollout is True and
            progress.get("UNOVA_U07_N_FIRST_BATTLE") is True and
            progress.get(ROUTE2_WIN) is True)

class Route2ExitTests(unittest.TestCase):
    def setUp(self):
        self.n = {"UNOVA_U07_N_FIRST_BATTLE":True}
        self.full = {**self.n, ROUTE2_WIN:True}
        self.hypothetical = {"verified_pair":True, "rollout":True}

    def test_battle_evidence_does_not_install_a_path(self):
        self.assertEqual(audit()["bw1_exact_rosters"], 9)
        self.assertFalse(future_gate("UNOVA", "NORTH", self.full))
        self.assertFalse(future_gate("UNOVA", "NORTH", self.full, verified_pair=True))
        self.assertFalse(future_gate("UNOVA", "NORTH", self.full, rollout=True))

    def test_bedroom_and_loss_do_not_open_the_exit(self):
        for state in ({**self.n, "UNOVA_U07_BIANCA_FIRST_BATTLE":True},
                      {**self.n, ROUTE2_WIN:False}, {ROUTE2_WIN:True}):
            self.assertFalse(future_gate("UNOVA", "NORTH", state, **self.hypothetical))

    def test_return_stays_open_with_or_without_a_victory(self):
        for state in ({}, self.n, self.full):
            self.assertTrue(future_gate("UNOVA", "SOUTH_RETURN", state))

    def test_hypothetical_approval_only_after_both_local_wins(self):
        self.assertTrue(future_gate("UNOVA", "NORTH", self.full, **self.hypothetical))
        self.assertFalse(future_gate("KANTO", "NORTH", self.full, **self.hypothetical))
        self.assertFalse(future_gate("UNOVA", "OTHER", self.full, **self.hypothetical))

if __name__ == "__main__":
    unittest.main()
