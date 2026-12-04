import unittest
from dataclasses import replace

import legendary_pair_contract as m

PRIOR = (m.Slot("pokemon-fixture:starter", "SNIVY", "party"),)
ADVENTURE = "fixture:alice"
CLIMAX = m.Visit(ADVENTURE, m.UNOVA, m.CLIMAX_STAGE, 4040, m.SYMBOLIC_ANCHOR)
RETURN = replace(CLIMAX, chapter=m.POSTGAME_STAGE)
LEAGUE = m.LeagueReceipt(ADVENTURE, m.UNOVA, "league-fixture:a1",
                         ("GRIMSLEY", "SHAUNTAL", "MARSHAL", "CAITLIN"), "ALDER", True, True)


def token(n):
    return f"attempt-fixture:{n}"


def instance(n):
    return f"pokemon-fixture:dragon-{n}"


def capture(state, visit, n, species, owned=PRIOR, box="party", league=None):
    active, status = m.begin(state, visit, token(n), instance(n), owned, league)
    assert status == "simulated_attempt"
    inventory = owned + (m.Slot(instance(n), species, box),)
    return m.finish(active, visit, token(n), 4, inventory, league=league), inventory


class TestPair(unittest.TestCase):
    def chosen(self, species="ZEKROM"):
        return m.choose(m.State(ADVENTURE), CLIMAX, species)[0]

    def test_both_full_branch_permutations_no_replay(self):
        for expected in m.SPECIES:
            with self.subTest(chosen=expected):
                state = self.chosen(expected)
                self.assertEqual(m.choose(state, CLIMAX, next(s for s in m.SPECIES if s != expected))[0], state)
                (state, status), owned = capture(state, CLIMAX, "first", expected)
                self.assertEqual(status, "qa_candidate_needs_native_proof")
                self.assertEqual(state.caught, (expected,))
                other = next(s for s in m.SPECIES if s != expected)
                self.assertIsNone(m.eligible(state, RETURN))
                self.assertEqual(m.eligible(state, RETURN, LEAGUE), other)
                (state, status), _ = capture(state, RETURN, "other", other, owned, box="box", league=LEAGUE)
                self.assertEqual(status, "qa_candidate_needs_native_proof")
                self.assertEqual(state.caught, (expected, other))
                self.assertIsNone(m.eligible(state, RETURN, LEAGUE))
                self.assertEqual(m.finish(state, RETURN, token("other"), 4, owned, LEAGUE), (state, "denied"))

    def test_other_not_unlocked_by_credits_elite_only_or_foreign_champion(self):
        (state, _), _ = capture(self.chosen(), CLIMAX, 1, "ZEKROM")
        cases = [
            None, replace(LEAGUE, champion=""), replace(LEAGUE, champion="LANCE"),
            replace(LEAGUE, region="JOHTO"), replace(LEAGUE, adventure="fixture:elsewhere"),
            replace(LEAGUE, credits_before_rematch=False), replace(LEAGUE, victory=1),
            replace(LEAGUE, elite_in_same_run=("SHAUNTAL",) * 4),
            replace(LEAGUE, elite_in_same_run=("SHAUNTAL", "GRIMSLEY", "CAITLIN")),
            replace(LEAGUE, pokemon_league_receipt="UNOVA_G023_CREDITS_SIMULATED"),
        ]
        for bad in cases:
            with self.subTest(bad=bad):
                self.assertIsNone(m.eligible(state, RETURN, bad))
        self.assertEqual(m.eligible(state, RETURN, LEAGUE), "RESHIRAM")

    def test_same_castle_point_same_adventure(self):
        (state, _), _ = capture(self.chosen(), CLIMAX, 1, "ZEKROM")
        for bad in [replace(RETURN, map_ref=4017), replace(RETURN, map_ref=4040.0),
                    replace(RETURN, anchor="different-spot"), replace(RETURN, region="KALOS"),
                    replace(RETURN, adventure="fixture:wrong-save")]:
            self.assertIsNone(m.eligible(state, bad, LEAGUE))
        self.assertIsNone(m.eligible(self.chosen(), RETURN, LEAGUE))

    def test_flee_knockout_failure_and_malformed_results_are_retries(self):
        for result in (1, 2, 3, 5, 0, 4.0, "4", True, None):
            with self.subTest(result=result):
                state = self.chosen()
                active, _ = m.begin(state, CLIMAX, token(1), instance(1), PRIOR)
                next_state, status = m.finish(active, CLIMAX, token(1), result, PRIOR)
                self.assertEqual((status, next_state.caught, next_state.active), ("retry", (), None))
                self.assertEqual(m.begin(next_state, CLIMAX, token(1), instance(1), PRIOR)[1], "denied")
                self.assertEqual(m.begin(next_state, CLIMAX, token(2), instance(2), PRIOR)[1], "simulated_attempt")

    def test_raw_capture_but_boxes_full_missing_or_wrong_observation(self):
        usable = m.Slot(instance(1), "ZEKROM", "party")
        for occupied in (
            PRIOR,  # Original team/storage unchanged (full/failed replacement).
            PRIOR + (replace(usable, instance="pokemon-fixture:different"),),
            PRIOR + (replace(usable, species="RESHIRAM"),),
            PRIOR + (replace(usable, container="unknown"),),
            PRIOR + (usable, usable),
            PRIOR + (usable, m.Slot(instance(2), "ZEKROM", "box")),
            (usable,),  # Unrelated Pokémon lost instead of a valid +1.
        ):
            with self.subTest(owned=occupied):
                active, _ = m.begin(self.chosen(), CLIMAX, token(1), instance(1), PRIOR)
                next_state, status = m.finish(active, CLIMAX, token(1), 4, occupied)
                self.assertEqual((status, next_state.caught), ("capture_unproven_retry", ()))

    def test_existing_legendary_cannot_be_reused_as_observation(self):
        already = PRIOR + (m.Slot(instance(1), "ZEKROM", "box"),)
        self.assertEqual(m.begin(self.chosen(), CLIMAX, token(1), instance(1), already)[1], "denied")

    def test_result_scope_and_attempt_token_are_rechecked(self):
        active, _ = m.begin(self.chosen(), CLIMAX, token(1), instance(1), PRIOR)
        owned = PRIOR + (m.Slot(instance(1), "ZEKROM", "box"),)
        self.assertEqual(m.finish(active, CLIMAX, token(2), 4, owned), (active, "denied"))
        closed, status = m.finish(active, replace(CLIMAX, anchor="moved"), token(1), 4, owned)
        self.assertEqual((closed.active, closed.caught, status), (None, (), "stale_retry"))

    def test_local_league_receipt_required_again_when_rematch_capture_returns(self):
        (state, _), owned = capture(self.chosen(), CLIMAX, 1, "ZEKROM")
        active, _ = m.begin(state, RETURN, token(2), instance(2), owned, LEAGUE)
        after = owned + (m.Slot(instance(2), "RESHIRAM", "box"),)
        new, status = m.finish(active, RETURN, token(2), 4, after, replace(LEAGUE, victory=False))
        self.assertEqual((new.caught, status), (("ZEKROM",), "stale_retry"))

    def test_model_has_no_runtime_binding_even_after_success(self):
        data = m.report()
        self.assertFalse(data["runtime_enabled"])
        self.assertFalse(data["install_allowed"])
        self.assertIsNone(data["authoritative_same_location"])
        self.assertIsNone(data["coordinates"])
        self.assertIsNone(data["native_event"])
        self.assertEqual(data["native_added"], 0)
