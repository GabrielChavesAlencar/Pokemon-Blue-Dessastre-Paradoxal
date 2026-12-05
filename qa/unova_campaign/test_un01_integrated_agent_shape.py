import unittest
from un01_integrated_agent_shape import OPENING, trial_delta, audit

class IntegratedAgentShapeTests(unittest.TestCase):
    def test_count_rejects_naive_splice(self):
        self.assertTrue(audit()["addition_is_incompatible_with_current_exact_agent_guard"])

    def test_no_shadowing(self):
        ids=set(range(1,983))|OPENING|{4078}
        self.assertEqual(len(ids),990)
        with self.assertRaises(ValueError):
            trial_delta(ids)

    def test_never_mount_downstream(self):
        ids=set(range(1,983))|OPENING|{4040}
        with self.assertRaises(ValueError):
            trial_delta(ids)
