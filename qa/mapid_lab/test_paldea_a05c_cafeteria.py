"""A05c disposable source geometry with authenticated A04x passage/priority bits."""
from copy import deepcopy
import unittest

import paldea_a05c_cafeteria as cafe


class Cafeteria(unittest.TestCase):
    def setUp(self):
        self.school = cafe.cabo.json_read(cafe.cabo.HERE / "paldea_a05a_school_prerequisites.json")
        receipt = cafe.cabo.json_read(cafe.cabo.HERE / "paldea_academy_foyer_palette_receipt.json")
        self.assertEqual(receipt["table_sha256"], cafe.foyer.TABLES)
        self.assertEqual(receipt["proof"]["palette_art_sha256"], cafe.foyer.ART_SHA)
        self.passages, self.priorities = [15] * 568, [0] * 568
        for key, value in receipt["passage"].items():
            self.passages[int(key)] = value
        for key, value in receipt["priority"].items():
            self.priorities[int(key)] = value

    def compose(self, school=None):
        return cafe.compose(school or self.school, self.passages, self.priorities)

    def test_room_public_paths_distinct_from_service_compartment(self):
        school_before = deepcopy(self.school)
        rx, proof = self.compose()
        self.assertEqual((proof["public_cells"], proof["isolated_service_cells"], proof["points"]), (413, 24, 6))
        self.assertEqual((proof["map_id"], proof["mapinfos_written"], proof["event_count"],
                          proof["transfer_count"], proof["installed"], proof["native"]),
                         (None, False, 0, 0, False, False))
        self.assertEqual(self.school, school_before)
        self.assertEqual(self.compose()[0], rx)
        print(cafe.MARKER, proof)

    def test_rejects_unsealed_border(self):
        p = cafe.geometry()
        p[1][17 + (cafe.H - 1) * cafe.W] = 0
        with self.assertRaisesRegex(ValueError, "perimeter"):
            cafe.verify(p, self.passages, self.priorities)

    def test_rejects_break_in_service_counter(self):
        for pos in ((15, 6), (8, 4)):
            with self.subTest(pos=pos):
                p = cafe.geometry()
                p[1][pos[0] + pos[1] * cafe.W] = 0
                with self.assertRaisesRegex(ValueError, "service barrier"):
                    cafe.verify(p, self.passages, self.priorities)

    def test_rejects_passable_furniture_and_blocked_aisle(self):
        p = cafe.geometry()
        bad = self.passages[:]
        bad[525] = 0
        with self.assertRaisesRegex(ValueError, "tables must be solid"):
            cafe.verify(p, bad, self.priorities)
        for x in range(1, cafe.W - 1):
            p[1][x + 8 * cafe.W] = cafe.WALL
        with self.assertRaisesRegex(ValueError, "public aisle"):
            cafe.verify(p, self.passages, self.priorities)

    def test_rejects_room_id_and_forged_early_call(self):
        wrong = deepcopy(self.school)
        wrong["rooms"]["cafeteria"]["reserved_map_id"] = 8031
        with self.assertRaisesRegex(ValueError, "cannot acquire"):
            self.compose(wrong)
        wrong = deepcopy(self.school)
        wrong["graph"]["starfall_call_early"]["after"] = ["first_homeroom"]
        with self.assertRaisesRegex(ValueError, "handoff differs"):
            self.compose(wrong)
        wrong = deepcopy(self.school)
        wrong["roles"]["cassiopeia"]["status"] = "penny_visible"
        with self.assertRaisesRegex(ValueError, "actor identity"):
            self.compose(wrong)


if __name__ == "__main__":
    unittest.main()
