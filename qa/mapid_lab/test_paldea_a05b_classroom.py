"""A05b light tests use the exact A04x indoor palette receipt, not a mock clearance."""
from copy import deepcopy
import unittest

import paldea_a05b_classroom as room


class Classroom(unittest.TestCase):
    def setUp(self):
        cabo = room.cabo
        self.school = cabo.json_read(cabo.HERE / "paldea_a05a_school_prerequisites.json")
        receipt = cabo.json_read(cabo.HERE / "paldea_academy_foyer_palette_receipt.json")
        self.assertEqual(receipt["table_sha256"], room.foyer.TABLES)
        self.assertEqual(receipt["proof"]["palette_art_sha256"], room.foyer.ART_SHA)
        self.passage, self.priority = [15] * 568, [0] * 568
        for key, value in receipt["passage"].items():
            self.passage[int(key)] = value
        for key, value in receipt["priority"].items():
            self.priority[int(key)] = value

    def test_roundtrip_and_real_serializer_with_no_world_writes(self):
        before = deepcopy(self.school)
        raw, proof = room.compose(self.school, self.passage, self.priority)
        self.assertEqual((proof["walkable_cells"], proof["walk_points"], proof["student_desks"]),
                         (268, 7, 9))
        self.assertEqual((proof["map_id"], proof["mapinfos_written"], proof["live_events"],
                          proof["transfers"], proof["native"], proof["installed"]),
                         (None, False, 0, 0, False, False))
        self.assertEqual(raw, room.compose(self.school, self.passage, self.priority)[0])
        self.assertEqual(self.school, before)
        print(room.MARKER, proof)

    def test_rejects_open_perimeter(self):
        p = room.geometry()
        p[1][room.WIDTH * (room.HEIGHT - 1) + 11] = 0
        with self.assertRaisesRegex(ValueError, "perimeter"):
            room.verify(p, self.passage, self.priority)

    def test_rejects_walk_through_desks(self):
        self.passage[525] = 0
        with self.assertRaisesRegex(ValueError, "furniture"):
            room.verify(room.geometry(), self.passage, self.priority)

    def test_rejects_disconnected_aisle(self):
        p = room.geometry()
        for x in range(1, room.WIDTH - 1):
            p[1][x + 10 * room.WIDTH] = room.WALL
        with self.assertRaisesRegex(ValueError, "floor disconnected"):
            room.verify(p, self.passage, self.priority)

    def test_rejects_any_unreviewed_id_or_wrong_scene(self):
        for key, value in (("reserved_map_id", 8031), ("physical_school_binding", True)):
            with self.subTest(key=key):
                wrong = deepcopy(self.school)
                wrong["rooms"][room.ROOM][key] = value
                with self.assertRaisesRegex(ValueError, "cannot acquire"):
                    room.compose(wrong, self.passage, self.priority)
        wrong = deepcopy(self.school)
        wrong["graph"]["first_homeroom"]["at"] = "entrance_hall"
        with self.assertRaisesRegex(ValueError, "ownership differs"):
            room.compose(wrong, self.passage, self.priority)


if __name__ == "__main__":
    unittest.main()
