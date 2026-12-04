"""A03 placement stays visualization/geometry-only."""
from copy import deepcopy
import unittest

import paldea_inlet_grotto_actor_marks as actors


class ActorMarks(unittest.TestCase):
    def setUp(self):
        self.spec=actors.cabo.json_read(actors.cabo.HERE/actors.SPEC)
        self.gruta=actors.cabo.json_read(actors.cabo.HERE/"paldea_inlet_grotto_layout.json")
        self.model=[15 if i in {96,*actors.grotto.ROCK} else 0 for i in range(4400)]

    def test_occupied_proposals_do_not_block_player(self):
        j=actors.audit(self.spec,self.gruta,self.model)
        self.assertEqual((j["proposals"],j["unplaced"]),(9,2))
        self.assertEqual((j["approved_field_sprites"],j["active_events"],j["warps"],j["weather_changes"]),(0,0,0,0))

    def test_no_guessed_sprite_or_placement(self):
        guessed=deepcopy(self.spec)
        guessed["proposals"][0]["sprite"]="placeholder_koraidon"
        with self.assertRaisesRegex(ValueError,"unapproved actor sprite"):
            actors.audit(guessed,self.gruta,self.model)
        guessed=deepcopy(self.spec)
        guessed["unresolved_roles"][0]["point"]=[33,18]
        with self.assertRaisesRegex(ValueError,"placement was fabricated"):
            actors.audit(guessed,self.gruta,self.model)

    def test_do_not_place_on_player(self):
        guessed=deepcopy(self.spec)
        guessed["proposals"][0]["tile"]=[11,16]
        with self.assertRaisesRegex(ValueError,"not safely in its own chamber"):
            actors.audit(guessed,self.gruta,self.model)


if __name__=="__main__":
    unittest.main()
