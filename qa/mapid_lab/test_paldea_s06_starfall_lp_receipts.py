import unittest
from dataclasses import replace

import paldea_s06_starfall_lp_receipts as lp


FIRST_SEGIN = lp.Receipt("AI_05", "VIOLET", ("SEGIN",), 5000, lp.TRACE)
SECOND_SCHEDAR = lp.Receipt("AI_06", "VIOLET", ("SEGIN", "SCHEDAR"), 6000, lp.TRACE)
FIRST_SCHEDAR = lp.Receipt("HOSHI_DACHI_04", "VIOLET", ("SCHEDAR",), 5000, lp.TRACE)


class PayoutObservations(unittest.TestCase):
    def test_same_schedar_different_lp_with_same_edition(self):
        self.assertTrue(lp.same_base_different_positions(FIRST_SCHEDAR, SECOND_SCHEDAR))
        self.assertFalse(lp.same_base_different_positions(SECOND_SCHEDAR, FIRST_SCHEDAR))
        self.assertFalse(lp.same_base_different_positions(FIRST_SEGIN, SECOND_SCHEDAR))

    def test_two_different_first_squads_had_same_lp(self):
        self.assertTrue(lp.distinct_bases_same_first_position(FIRST_SCHEDAR, FIRST_SEGIN))
        self.assertFalse(lp.distinct_bases_same_first_position(FIRST_SEGIN, FIRST_SEGIN))

    def test_second_schedar_is_also_described_in_scarlet(self):
        scarlet = replace(SECOND_SCHEDAR, source="HOSHI_DACHI_04", edition="SCARLET")
        self.assertTrue(lp.witnessed(scarlet))
        self.assertFalse(lp.same_base_different_positions(FIRST_SCHEDAR, scarlet))

    def test_no_extrapolated_formula_or_unwitnessed_order(self):
        for record in (replace(SECOND_SCHEDAR, clears=("SEGIN", "NAVI", "SCHEDAR"), lp=7000),
                       replace(SECOND_SCHEDAR, clears=("SCHEDAR", "SEGIN")),
                       replace(SECOND_SCHEDAR, clears=("SCHEDAR", "SCHEDAR")),
                       replace(SECOND_SCHEDAR, lp=5000), replace(FIRST_SEGIN, lp=5000.0),
                       replace(FIRST_SCHEDAR, source="UNKNOWN")):
            with self.subTest(record=record):
                self.assertFalse(lp.witnessed(record))

    def test_recipe_and_material_delivery_not_lp_or_boss_tm(self):
        for trace in (lp.TRACE[:-1], lp.TRACE[::-1],
                      (*lp.TRACE[:2], "mela_gives_tm038_flame_charge"),
                      (*lp.TRACE, lp.TRACE[-1])):
            with self.subTest(trace=trace):
                self.assertFalse(lp.witnessed(replace(SECOND_SCHEDAR, trace=trace)))
