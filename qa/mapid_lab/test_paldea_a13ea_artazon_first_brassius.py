import itertools
import unittest
from dataclasses import replace

import paldea_a13e_artazon_sunflora as sunflora
import paldea_a13ea_artazon_first_brassius as gate


def states():
    C = sunflora.Context
    fresh = sunflora.State()
    registered = sunflora.register(fresh, C.GYM_REQUEST)
    start = sunflora.start_at_lawn(registered, C.LAWN_START, ready=True)
    before = start
    for i in range(10):
        before = sunflora.record_follower(
            before, C.ARTAZON_SEARCH,
            sunflora.FollowerReceipt(f"sample_{i}", sunflora.Outcome.FOLLOWER_CONFIRMED),
        )
    returned = sunflora.return_at_lawn(before, C.LAWN_FINISH, staff_acknowledged=True)
    reported = sunflora.report_at_gym(returned, C.GYM_REPORT)
    return fresh, registered, start, before, returned, reported


class FirstBrassius(unittest.TestCase):
    def setUp(self):
        self.report = states()[-1]
        self.beats = (
            gate.Beat("artazon:court_by_windmill", "brassius_windmill_entrance_and_introduction"),
            gate.Beat("artazon:first_brassius_battle", "battle_begins"),
        )
        self.team = (
            gate.Opponent("PETILIL", 16, ("GRASS",)),
            gate.Opponent("SMOLIV", 16, ("GRASS", "NORMAL")),
            gate.Opponent("SUDOWOODO", 17, ("ROCK",), "GRASS"),
        )

    def match(self, beats=None, roster=None, *, battle="first_gym_battle"):
        return gate.compares_first_battle(
            self.report, self.beats if beats is None else beats,
            self.team if roster is None else roster, battle=battle,
        )

    def test_report_then_windmill_court_then_first_battle(self):
        self.assertTrue(self.match())
        self.assertEqual(len(self.report.followers), 10)

    def test_no_battle_credit_without_reception_report(self):
        for stage in (*states()[:-1], "reported_at_gym", None):
            self.assertFalse(gate.compares_first_battle(
                stage, self.beats, self.team, battle="first_gym_battle",
            ))

    def test_refuses_wrong_scene_missing_beat_or_duplicate_action(self):
        intro, start = self.beats
        for candidate in (
            (start, intro), (intro,), (start,), (),
            (intro, intro, start), (intro, start, start),
            (replace(intro, scene="artazon:lawn_start"), start),
            (intro, replace(start, scene="artazon:rematch")),
        ):
            self.assertFalse(self.match(candidate))

    def test_exact_roster_order_and_count(self):
        for p in itertools.permutations(self.team):
            self.assertIs(self.match(roster=p), p == self.team)
        self.assertFalse(self.match(roster=self.team[:2]))
        self.assertFalse(self.match(roster=(*self.team, self.team[-1])))

    def test_levels_and_rock_to_grass_tera(self):
        petilil, smoliv, ace = self.team
        for team in (
            (replace(petilil, level=16.0), smoliv, ace),
            (petilil, replace(smoliv, level=15), ace),
            (petilil, replace(smoliv, base_types=("GRASS",)), ace),
            (petilil, smoliv, replace(ace, level=18)),
            (petilil, smoliv, replace(ace, observed_tera_type="ROCK")),
            (petilil, smoliv, replace(ace, base_types=("GRASS",))),
        ):
            self.assertFalse(self.match(roster=team))

    def test_refuses_rematch_lawn_battle_or_completion_claim(self):
        for kind in ("postgame_rematch", "sunflora_battle", "won", "badge", None):
            self.assertFalse(self.match(battle=kind))


if __name__ == "__main__":
    unittest.main(verbosity=2)
