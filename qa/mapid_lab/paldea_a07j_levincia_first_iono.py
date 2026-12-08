"""Detached observations of Iono's first challenge; no game I/O."""
from dataclasses import dataclass
from enum import Enum

from paldea_a07i_levincia_walksabout import Evidence as GymTest, SCENE as GYM_TEST, compare as compare_test


FIRST_BATTLE = "base_story_levincia_first_iono"


class Evidence(Enum):
    UNKNOWN = "not_evidenced"
    INCOMPLETE = "prefix_only"
    READY_OFFER = "readiness_offer_observed"
    ACCEPTED = "yes_observed"
    COURT = "court_arrival_observed"
    INTRO = "iono_stream_intro_observed"
    BATTLE = "first_iono_battle_start_observed"
    HEAL_AND_RETURN = "healed_and_returned_before_challenge"
    ROSTER = "observed_first_roster_trace"


GATE = (
    ("ask_if_ready", "levincia_reception"),
    ("yes", "player_at_reception"),
    ("escorted_to_battle_court", "levincia_gym_staff"),
    ("first_battle_stream_intro", "iono"),
    ("battle_started", "gym_leader_iono"),
)


def compare_gate(scene, gym_test_trace, gate_trace):
    """The proven Yes path. Do not treat No/return as a verified transition."""
    if (scene != FIRST_BATTLE or compare_test(GYM_TEST, gym_test_trace) is not GymTest.REPORTED
            or not isinstance(gate_trace, tuple)):
        return Evidence.UNKNOWN
    n = len(gate_trace)
    if n > len(GATE) or gate_trace != GATE[:n]:
        return Evidence.UNKNOWN
    return (Evidence.INCOMPLETE, Evidence.READY_OFFER, Evidence.ACCEPTED,
            Evidence.COURT, Evidence.INTRO, Evidence.BATTLE)[n]


def compare_detour(edition, gym_test_trace, detour):
    """One Violet play log: the test passed, the player healed and came back."""
    if (edition == "violet" and compare_test(GYM_TEST, gym_test_trace) is GymTest.PASSED
            and detour == ("heal_after_clear", "return_before_first_challenge")):
        return Evidence.HEAL_AND_RETURN
    return Evidence.UNKNOWN


@dataclass(frozen=True)
class Opponent:
    species: str
    level: int
    base_types: tuple
    tera_observed: str | None = None


WATTREL = Opponent("wattrel", 23, ("electric", "flying"))
BELLIBOLT = Opponent("bellibolt", 23, ("electric",))
LUXIO = Opponent("luxio", 23, ("electric",))
MISMAGIUS = Opponent("mismagius", 24, ("ghost",), "electric")
ROSTERS = (
    (WATTREL, BELLIBOLT, LUXIO, MISMAGIUS),
    (WATTREL, LUXIO, BELLIBOLT, MISMAGIUS),
)


def compare_roster(scene, roster):
    """Two recorded send-out traces, not a rule predicting the next opponent."""
    if scene != FIRST_BATTLE or not isinstance(roster, tuple):
        return Evidence.UNKNOWN
    if roster in ROSTERS:
        return Evidence.ROSTER
    if any(roster == full[:len(roster)] for full in ROSTERS):
        return Evidence.INCOMPLETE
    return Evidence.UNKNOWN
