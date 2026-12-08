"""QA interpretation of observed first Katy clear, not an award controller."""
from enum import Enum

from paldea_a06d_cortondo_first_katy import Evidence as Battle, compare_gate


class Evidence(Enum):
    UNKNOWN = "not_evidenced"
    AWAITING_WIN = "started_no_win_observed"
    WIN = "first_katy_win_observed"
    BADGE = "bug_badge_presentation_observed"
    PHOTO = "cortondo_clear_photo_observed"
    TM = "pounce_tm_obtained_observed"
    LOBBY = "cortondo_reception_area_observed"


TRACE = (
    ("victory_shown", "first_katy_battle", "player_won"),
    ("badge_presented", "katy", "cortondo_bug_badge"),
    ("gym_clear_photo_shown", "cortondo", "player_and_katy_cake"),
    ("tm_obtained_shown", "in_game_message", "tm021_pounce"),
    ("post_reward_scene_shown", "cortondo_gym_lobby", "reception_counter"),
)


def compare(scene, olive_trace, gate_trace, finish_trace):
    if compare_gate(scene, olive_trace, gate_trace) is not Battle.BATTLE:
        return Evidence.UNKNOWN
    if not isinstance(finish_trace, tuple):
        return Evidence.UNKNOWN
    n = len(finish_trace)
    if n > len(TRACE) or finish_trace != TRACE[:n]:
        return Evidence.UNKNOWN
    return (Evidence.AWAITING_WIN, Evidence.WIN, Evidence.BADGE, Evidence.PHOTO,
            Evidence.TM, Evidence.LOBBY)[n]
