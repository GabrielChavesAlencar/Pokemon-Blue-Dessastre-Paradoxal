"""Independent Mahalo terrain controls; no engine or installations."""
import unittest

from alola_mahalo_stage import ID, draw, load_plan, verify


class MahaloTest(unittest.TestCase):
    def setUp(self):
        self.d,self.donor = load_plan()
        self.layers,self.blocked,self.tread = draw(self.d)

    def test_original_route_and_two_climbs(self):
        self.assertEqual((6028,276),(ID,self.donor))
        self.assertGreater(verify(self.d,self.layers,self.blocked,self.tread),0)
        self.assertEqual((self.layers,self.blocked,self.tread),draw(self.d))
        self.assertFalse(self.d["events"])

    def test_bridge_exit_stays_closed(self):
        self.blocked.remove((13,0))
        with self.assertRaisesRegex(ValueError,"sealed"):
            verify(self.d,self.layers,self.blocked,self.tread)

    def test_no_second_side_access(self):
        self.blocked.remove((14,9))
        with self.assertRaisesRegex(ValueError,"bypass"):
            verify(self.d,self.layers,self.blocked,self.tread)

    def test_bridge_claim_not_substituted_for_ruins(self):
        self.d["anchors"]["plank_bridge_approach"] = [23,1]
        self.blocked.add((23,0))
        with self.assertRaisesRegex(ValueError,"isolated"):
            verify(self.d,self.layers,self.blocked,self.tread)


if __name__ == "__main__":
    unittest.main()
