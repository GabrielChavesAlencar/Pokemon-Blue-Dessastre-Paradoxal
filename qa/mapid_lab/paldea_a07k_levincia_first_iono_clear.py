"""Pure transcript comparison for the first Levincia win; no award or game I/O."""
from dataclasses import dataclass
from enum import Enum

from paldea_a07j_levincia_first_iono import Evidence as Entry, FIRST_BATTLE, compare_gate


@dataclass(frozen=True)
class Observed:
    beat: str
    source: str
    detail: str


class Evidence(Enum):
    UNKNOWN = "not_evidenced"
    AWAITING_VICTORY = "battle_started_no_win_observed"
    VICTORY = "first_iono_win_observed"
    BADGE = "electric_badge_observed"
    TM = "volt_switch_tm_observed"
    LOBBY = "gym_lobby_after_rewards_observed"


TRACE = (
    Observed("victory_shown", "first_iono_battle", "player_won"),
    Observed("badge_presented", "iono", "levincia_electric_badge"),
    Observed("item_obtained", "in_game_message", "tm048_volt_switch"),
    Observed("postbattle_scene_shown", "scene", "levincia_gym_lobby"),
)


def compare(scene, gym_test_trace, gate_trace, postbattle_trace):
    """Recognize an ordered, nonduplicated proof prefix, not stock replay behavior."""
    if (compare_gate(scene, gym_test_trace, gate_trace) is not Entry.BATTLE
            or scene != FIRST_BATTLE or not isinstance(postbattle_trace, tuple)):
        return Evidence.UNKNOWN
    n = len(postbattle_trace)
    if n > len(TRACE) or postbattle_trace != TRACE[:n]:
        return Evidence.UNKNOWN
    return (Evidence.AWAITING_VICTORY, Evidence.VICTORY, Evidence.BADGE,
            Evidence.TM, Evidence.LOBBY)[n]
