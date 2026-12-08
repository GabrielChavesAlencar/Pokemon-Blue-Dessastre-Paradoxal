"""Detached source comparison for the first Katy invitation and battle."""
from enum import Enum
from typing import NamedTuple

from paldea_a06c_cortondo_olive_test_gate import Evidence as Olive, SCENE as OLIVE, compare as compare_olive


SCENE = "base_story_cortondo_first_katy"
GATE = (
    ("readiness_asked", "cortondo_gym_reception"),
    ("yes_selected", "player_at_gym_reception"),
    ("court_escort_confirmed", "cortondo_gym_staff"),
    ("court_introduction", "katy"),
    ("first_battle_started", "gym_leader_katy"),
)


class Evidence(Enum):
    UNKNOWN = "not_evidenced"
    REPORTED = "olive_result_reported_not_battle"
    PROMPT = "readiness_asked"
    ACCEPTED = "player_yes_observed"
    ESCORT = "staff_court_handoff_observed"
    INTRO = "court_intro_not_battle"
    BATTLE = "first_katy_battle_start_observed"
    PARTIAL_TEAM = "observed_team_prefix"
    TEAM = "observed_first_katy_team"


class Opponent(NamedTuple):
    species: str
    level: int
    base_type: str
    observed_tera: str | None = None


TEAM = (
    Opponent("nymble", 14, "bug"),
    Opponent("tarountula", 14, "bug"),
    Opponent("teddiursa", 15, "normal", "bug"),
)


def compare_gate(scene, olive_trace, next_trace):
    if (scene != SCENE or compare_olive(OLIVE, olive_trace) is not Olive.REPORTED
            or not isinstance(next_trace, tuple)):
        return Evidence.UNKNOWN
    n = len(next_trace)
    if n > len(GATE) or next_trace != GATE[:n]:
        return Evidence.UNKNOWN
    return (Evidence.REPORTED, Evidence.PROMPT, Evidence.ACCEPTED,
            Evidence.ESCORT, Evidence.INTRO, Evidence.BATTLE)[n]


def compare_team(scene, olive_trace, gate_trace, observed):
    """Use only the observed combat roster, not a cutscene Pokémon or AI rule."""
    if compare_gate(scene, olive_trace, gate_trace) is not Evidence.BATTLE or not isinstance(observed, tuple):
        return Evidence.UNKNOWN
    n = len(observed)
    if n > len(TEAM) or observed != TEAM[:n]:
        return Evidence.UNKNOWN
    return Evidence.TEAM if n == len(TEAM) else Evidence.PARTIAL_TEAM
