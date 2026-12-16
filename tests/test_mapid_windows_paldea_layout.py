"""Exact MapID ownership in the two supported Windows candidates."""
import unittest

from scripts.mapid_windows.audit_regional_candidate import (
    KOFU_IDS,
    WEST_IDS,
    LEGENDS_IDS,
    KITAKAMI_CRYSTAL_IDS,
    KITAKAMI_DEN_IDS,
    KITAKAMI_EAST_IDS,
    KITAKAMI_THIRD_IDS,
    PALDEA_EXTENSION_IDS,
    PALDEA_OPENING_IDS,
    paldea_layout,
    validate_provider_ids,
)


class PaldeaMapLayoutTest(unittest.TestCase):
    def setUp(self):
        self.base = PALDEA_OPENING_IDS
        self.full = self.base | PALDEA_EXTENSION_IDS
        self.index = self.full | {650, 651, 652}

    def test_existing_candidate(self):
        self.assertEqual(self.base, paldea_layout(self.base | {652}))

    def test_expanded_candidate(self):
        self.assertEqual(self.full, paldea_layout(self.index))

    def test_eastern_kitakami_layout(self):
        self.assertEqual(self.full | KITAKAMI_EAST_IDS,
                         paldea_layout(self.index | KITAKAMI_EAST_IDS))

    def test_east_requires_western_fieldwork_layout(self):
        with self.assertRaisesRegex(ValueError, r"missing \[8004, 8065, 8075\]"):
            paldea_layout(self.base | KITAKAMI_EAST_IDS)

    def test_partial_eastern_pair_is_rejected(self):
        with self.assertRaisesRegex(ValueError, r"missing \[8074\]"):
            paldea_layout(self.full | {8073})

    def test_den_layout_requires_complete_eastern_pair(self):
        with self.assertRaisesRegex(ValueError, r"missing \[8073, 8074\]"):
            paldea_layout(self.full | KITAKAMI_DEN_IDS)

    def test_partial_den_pair_is_rejected(self):
        with self.assertRaisesRegex(ValueError, r"missing \[8078\]"):
            paldea_layout(self.full | KITAKAMI_EAST_IDS | {8076})

    def test_complete_den_layout(self):
        expected = self.full | KITAKAMI_EAST_IDS | KITAKAMI_DEN_IDS
        self.assertEqual(expected, paldea_layout(expected))

    def test_third_board_requires_den(self):
        with self.assertRaisesRegex(ValueError, r"missing \[8076, 8078\]"):
            paldea_layout(self.full | KITAKAMI_EAST_IDS | KITAKAMI_THIRD_IDS)

    def test_partial_third_board_pair_is_rejected(self):
        with self.assertRaisesRegex(ValueError, r"missing \[8069\]"):
            paldea_layout(self.full | KITAKAMI_EAST_IDS | KITAKAMI_DEN_IDS | {8066})

    def test_complete_third_board_layout(self):
        expected=self.full | KITAKAMI_EAST_IDS | KITAKAMI_DEN_IDS | KITAKAMI_THIRD_IDS
        self.assertEqual(expected,paldea_layout(expected))

    def test_crystal_requires_final_board_pair(self):
        with self.assertRaisesRegex(ValueError, r"missing \[8066, 8069\]"):
            paldea_layout(self.full | KITAKAMI_EAST_IDS | KITAKAMI_DEN_IDS | KITAKAMI_CRYSTAL_IDS)

    def test_complete_crystal_layout(self):
        expected=self.full | KITAKAMI_EAST_IDS | KITAKAMI_DEN_IDS | KITAKAMI_THIRD_IDS | KITAKAMI_CRYSTAL_IDS
        self.assertEqual(expected,paldea_layout(expected))

    def test_partially_mounted_trip_is_rejected(self):
        with self.assertRaisesRegex(ValueError, r"missing \[8065, 8075\]"):
            paldea_layout(self.base | {8004})

    def test_count_preserving_substitution_is_rejected(self):
        with self.assertRaisesRegex(ValueError, r"unexpected \[8020\]"):
            paldea_layout((self.base - {8031}) | {8020})

    def test_regional_provider_cannot_claim_kanto(self):
        with self.assertRaisesRegex(ValueError, r"unexpected \[650\]"):
            validate_provider_ids("Paldea", list((self.base - {8031}) | {650}),
                                  13, set(), self.index, self.base)

    def test_unsorted_full_candidate_is_rejected(self):
        wrong_order = sorted(self.full) + sorted(KITAKAMI_EAST_IDS)
        with self.assertRaisesRegex(ValueError, "provider IDs are not sorted"):
            validate_provider_ids("Paldea", wrong_order, len(wrong_order),
                                  set(), self.index | KITAKAMI_EAST_IDS,
                                  self.full | KITAKAMI_EAST_IDS)

    def test_kofu_requires_all_three_owners_and_previous_layout(self):
        prior = (self.full | KITAKAMI_EAST_IDS | KITAKAMI_DEN_IDS |
                 KITAKAMI_THIRD_IDS | KITAKAMI_CRYSTAL_IDS)
        self.assertEqual(paldea_layout(prior | KOFU_IDS), prior | KOFU_IDS)
        for missing in prior | KOFU_IDS:
            with self.subTest(missing=missing), self.assertRaises(ValueError):
                paldea_layout((prior | KOFU_IDS) - {missing})

    def test_west_requires_complete_kofu_and_kitakami(self):
        all_ids = (self.full | KITAKAMI_EAST_IDS | KITAKAMI_DEN_IDS | KITAKAMI_THIRD_IDS |
                   KITAKAMI_CRYSTAL_IDS | KOFU_IDS | WEST_IDS)
        self.assertEqual(paldea_layout(all_ids), all_ids)
        for mid in all_ids - WEST_IDS:
            with self.subTest(mid=mid), self.assertRaises(ValueError):
                paldea_layout(all_ids - {mid})

    def test_legends_layout_is_atomic(self):
        all_ids = (self.full | KITAKAMI_EAST_IDS | KITAKAMI_DEN_IDS | KITAKAMI_THIRD_IDS |
                   KITAKAMI_CRYSTAL_IDS | KOFU_IDS | WEST_IDS | LEGENDS_IDS)
        self.assertEqual(paldea_layout(all_ids), all_ids)
        for mid in all_ids:
            with self.subTest(mid=mid), self.assertRaises(ValueError):
                paldea_layout(all_ids - {mid})

    def test_duplicate_inside_provider_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "unique IDs"):
            validate_provider_ids("Paldea", [*self.base - {8031}, 8000],
                                  13, set(), self.index, self.base)

    def test_duplicate_between_providers_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicate provider ownership"):
            validate_provider_ids("Paldea", sorted(self.base), 13, {8000},
                                  self.index, self.base)

    def test_unindexed_provider_entry_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "unindexed IDs"):
            validate_provider_ids("Kanto", [650, 651, 699], 3, set(), self.index)


if __name__ == "__main__":
    unittest.main()
