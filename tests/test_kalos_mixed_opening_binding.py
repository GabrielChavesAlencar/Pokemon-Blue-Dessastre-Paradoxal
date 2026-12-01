import unittest
from qa.kalos_opening.mixed_opening_binding import qa_aliases, verify_readback

class MixedBindingTest(unittest.TestCase):
    def test_protected_and_referenced_slots_never_reused(self):
        occupied=set(range(320,997))
        blocked={1,3,21,31}
        proposed=qa_aliases(occupied,blocked)
        self.assertEqual(len(set(proposed.values())),11)
        self.assertFalse(set(proposed.values()) & (occupied|blocked))
        self.assertEqual(proposed,qa_aliases(set(reversed(sorted(occupied))),blocked))

    def test_too_few_unoccupied_slots_fail_closed(self):
        with self.assertRaisesRegex(ValueError,"onze destinos"):
            qa_aliases(set(range(320,997)),set(range(1,310)))

    def test_missing_payload_is_not_verified(self):
        with self.assertRaisesRegex(ValueError,"vinte ligações"):
            verify_readback({})
