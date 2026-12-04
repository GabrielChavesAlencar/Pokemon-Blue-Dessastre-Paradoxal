import unittest

import un02_bianca_house_draft as h


class BiancaHouseDraft(unittest.TestCase):
    def test_path_isolate_and_return(self):
        walk = h.validate_layout()
        self.assertIn(h.DOOR, walk)
        self.assertIn(h.ARRIVAL, walk)
        self.assertNotIn(h.DOOR, h.ACTORS.values())
        self.assertIn(h.PLAYER_SCENE, h.connected(h.ARRIVAL, walk - set(h.ACTORS.values())))

    def test_reject_second_exit(self):
        rows = list(h.ROWS)
        rows[0] = "." + rows[0][1:]
        with self.assertRaisesRegex(ValueError, "exactly one"):
            h.validate_layout(rows)

    def test_reject_replaced_source(self):
        with self.assertRaisesRegex(ValueError, "FRLG palette pin"):
            h.materialize_from_fr_lg(lambda _: b"wrong file")
        with self.assertRaisesRegex(ValueError, "placeholder bytes changed"):
            h.verify_placeholder_assets(lambda path, size: b"x"*size)

    def test_reject_actor_on_return_tile(self):
        actors = dict(h.ACTORS)
        actors["UNOVA_NPC_BIANCA_FATHER"] = h.ARRIVAL
        with self.assertRaisesRegex(ValueError, "blocks critical tile"):
            h.validate_layout(actors=actors)
