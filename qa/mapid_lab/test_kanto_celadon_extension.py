import unittest
from kanto_celadon_extension import available, EXPECTED

class FourExistingCeladonMaps(unittest.TestCase):
    def test_celadon_legacy_ids_are_not_candidate_pallet(self):
        base=list(range(276,452))+[596,597]
        slots=[r[3] for r in EXPECTED.values()]
        stock=set(range(1,276))-{74,75}
        available(base,slots,stock)
        self.assertEqual(EXPECTED[125][2:],(276,598))
        self.assertNotIn(276,slots)
        with self.assertRaises(ValueError):
            available(base,slots,stock|{74})
        with self.assertRaises(ValueError):
            available(base,[598,599,74,74],stock)
