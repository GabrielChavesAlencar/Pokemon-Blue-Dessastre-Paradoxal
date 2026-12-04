"""AP03 light checks: no archives, game or engine downloaded."""
import unittest

from alola_route01_stage import ID, layout, terrain, verify


class RouteTest(unittest.TestCase):
    def setUp(self):
        self.d,kanto = layout()
        self.assertEqual((6010,276),(ID,kanto))
        self.layers,self.blocked,self.path = terrain(self.d)

    def test_walk_to_iki_through_main_ascent(self):
        self.assertEqual((self.layers,self.blocked,self.path),terrain(self.d))
        self.assertGreater(verify(self.d,self.layers,self.blocked,self.path),0)
        self.assertEqual(0,self.d["enabled_events"])

    def test_refuse_open_north_port(self):
        self.blocked.discard((7,0))
        with self.assertRaisesRegex(ValueError,"sealed"):
            verify(self.d,self.layers,self.blocked,self.path)

    def test_refuse_around_stairs(self):
        self.blocked.discard((9,3))
        with self.assertRaisesRegex(ValueError,"bypass"):
            verify(self.d,self.layers,self.blocked,self.path)

    def test_refuse_wrong_anchor(self):
        self.d["anchors"]["bay_overlook"] = [28,14]
        with self.assertRaisesRegex(ValueError,"isolated"):
            verify(self.d,self.layers,self.blocked,self.path)


if __name__ == "__main__":
    unittest.main()
