"""B07c acceptance trace for Spikemuth Gym Mission, never wired into gameplay.

Order is from the in-game capture and walkthrough:
https://www.youtube.com/watch?v=N1Fo_wluDXs
https://www.gamerguides.com/pokemon-sword-and-shield/guide/story-walkthrough/the-gym-challenge-part-2/spikemuth-dark
https://www.pokeballinsider.com/pokemon-sword-shield/walkthrough/spikemuth-gym/
Four ordered street single bouts, one double inside the detached building,
Marnie's confrontation after that double, then Piers on the street stage.
Dark Badge is audited only after the win. No exact pre-entry League Card
timing, loss/save semantics, NPC/switch/shop/door implementation or unlock
is inferred from the documentary evidence. One uninterrupted QA attempt is
a validation contract, not a claim about how the original game saves.
"""
from dataclasses import dataclass, replace
import json
import unittest

import galar_b07a_spikemuth_dry_alley as street
import galar_b07b_white_hill_dry_station as station
from galar_b05e_ballonlea_stadium_shell import role_observation
from galar_postwick_pilot import check
from galar_route05 import read

EXPECTED = (
    ("mission_uniform_ready", "street_west", "observed", "none"),
    ("street_first_roadblock_win", "street_west", "won", "single"),
    ("street_first_mime_encounter_win", "street_west", "won", "single"),
    ("street_window_ambush_win", "street_west", "won", "single"),
    ("street_second_mime_encounter_win", "street_west", "won", "single"),
    ("joshua_and_grunt_win", "detached_building", "won", "double"),
    ("marnie_confronts_team_yell_observed", "street_east", "observed", "none"),
    ("piers_street_stage_win", "street_stage", "won", "single"),
    ("dark_badge_receipt_observed", "street_stage", "observed", "none"),
)
STREET_SHA = "dbb10edc54cf1f51be50e790b9b60fed544f14b11b7cafd00fc6855c6205b087"
ROOM_SHA = "befa604ceff486af0c1c132c2fd0025181cb32986f7dbca7f9abbf65b10b41f4"
STATION_SHA = "84678d53be3f934b3e67bb1eee6b17837dc67566ebefe682810168e226743d95"


@dataclass(frozen=True)
class Receipt:
    attempt: int
    ordinal: int
    milestone: str
    location_class: str
    result: str
    format: str
    dynamax: bool = False
    live_side_effect: bool = False


def audit_trace(attempt, receipts):
    check(type(attempt) is int and attempt > 0, "a single positive QA attempt identity is required")
    check(type(receipts) in (list, tuple) and len(receipts) == len(EXPECTED),
          "full same-attempt sequence required; no partial trace or resumed splice")
    for n, (r, expected) in enumerate(zip(receipts, EXPECTED), 1):
        check(type(r) is Receipt and type(r.attempt) is int and r.attempt == attempt and
              type(r.ordinal) is int and r.ordinal == n,
              "wrong attempt, repeated receipt, or broken ordering")
        check(r.live_side_effect is False, "a source-only receipt cannot mutate the live game")
        check(r.dynamax is False, "Spikemuth has no Power Spot for Dynamax")
        check((r.milestone, r.location_class, r.result, r.format) == expected,
              "wrong sequence, phase geometry, battle format, or incomplete attempt")
    return {"marker": "MAPID_GALAR_B07C_SPIKEMUTH_PIERS_ORDER_SOURCE_QA_OK",
            "attempt": attempt, "observations_checked": len(EXPECTED), "street_single_bouts": 4,
            "detour_double_bouts": 1, "marnie_scene_between_double_and_piers": True,
            "stage_bouts": 1, "badge_observation_after_win": True, "live_awards": 0,
            "geometry_links": 0, "events_installed": 0, "new_ids": 0, "gameplay": False, "native": False}


def previous_is_sealed(street_receipt, station_receipt):
    check((street_receipt["street_sha"], street_receipt["room_sha"]) == (STREET_SHA, ROOM_SHA) and
          street_receipt["sealed"] == 8 and street_receipt["transfers"] == 0 and
          not street_receipt["power_spot"] and not street_receipt["story"] and
          station_receipt["map_sha256"] == STATION_SHA and station_receipt["closed"] == 3 and
          station_receipt["transfers"] == 0 and not station_receipt["train_service"],
          "Spikemuth and unrelated station geometry must stay exactly sealed")


def case(attempt=17):
    return [Receipt(attempt, n, *e) for n, e in enumerate(EXPECTED, 1)]


class Contract(unittest.TestCase):
    def setUp(self):
        self.trace = case()

    def check_reject(self, i, reason, **change):
        self.trace[i] = replace(self.trace[i], **change)
        with self.assertRaisesRegex(ValueError, reason):
            audit_trace(17, self.trace)

    def test_full_won_sequence_is_repeatable_without_awarding(self):
        frozen = tuple(self.trace)
        a = audit_trace(17, self.trace)
        self.assertEqual(a, audit_trace(17, frozen))
        self.assertEqual(tuple(self.trace), frozen)
        self.assertEqual((a["geometry_links"], a["live_awards"], a["events_installed"]), (0, 0, 0))

    def test_partial_or_interrupted_attempt_never_succeeds(self):
        for n in range(len(self.trace)):
            with self.subTest(prefix=n), self.assertRaisesRegex(ValueError, "full same-attempt"):
                audit_trace(17, self.trace[:n])

    def test_old_attempt_cannot_fill_missing_double_or_badge(self):
        self.check_reject(5, "wrong attempt", attempt=16)
        self.trace = case()
        self.check_reject(8, "wrong attempt", attempt=16)
        self.assertEqual(audit_trace(18, case(18))["attempt"], 18)

    def test_losing_or_aborting_does_not_count_as_winning(self):
        for result in ("lost", "aborted"):
            self.trace = case()
            self.check_reject(7, "incomplete attempt", result=result)

    def test_marnie_scene_cannot_be_skipped_or_reordered(self):
        self.trace[6], self.trace[7] = self.trace[7], self.trace[6]
        self.trace[6] = replace(self.trace[6], ordinal=7)
        self.trace[7] = replace(self.trace[7], ordinal=8)
        with self.assertRaisesRegex(ValueError, "wrong sequence"):
            audit_trace(17, self.trace)

    def test_detour_bout_requires_the_detached_building_and_double_format(self):
        self.check_reject(5, "phase geometry", location_class="street_west")
        self.trace = case()
        self.check_reject(5, "battle format", format="single")

    def test_reject_duplicate_street_win(self):
        self.check_reject(4, "repeated receipt", ordinal=4)

    def test_stage_has_no_dynamax_and_no_early_badge(self):
        self.check_reject(7, "no Power Spot", dynamax=True)
        self.trace = case()
        self.check_reject(7, "wrong sequence", milestone="dark_badge_receipt_observed")

    def test_source_qa_may_not_open_gate_or_grant_badge(self):
        self.check_reject(8, "live game", live_side_effect=True)


if __name__ == "__main__":
    station.reservations(read("extended_registry.json"), read("galar_lab_candidate.json"))
    s = street.compile_layout(street.street(), street.room(), *street.evidence())
    t = station.compile_shell(station.layout(), role_observation(), s)
    previous_is_sealed(s, t)
    print(json.dumps(audit_trace(17, case()), sort_keys=True))
    unittest.main(verbosity=2)
