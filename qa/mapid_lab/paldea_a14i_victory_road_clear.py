"""Original Victory Road close; no runtime progression or state mutation."""
from enum import Enum
from paldea_a14h_first_champion_nemona import Decision as NemonaDecision, compare as compare_nemona


class Decision(Enum):
    UNVERIFIED = "unverified"
    WIN_ONLY = "win_only"
    ROUTE_CLEAR_WITNESSED = "route_clear_witnessed"
    ROUTE_CLEAR_WITH_LATER_SCENE = "route_clear_with_later_scene"


WIN = ("first_champion_nemona_defeated_in_mesagoza",)
CLEAR = (*WIN, "nemona_and_player_shake_hands", "victory_road_complete_marker")
LATER_SCENES = ("later_mesagoza_exterior", "later_academy_dorm_room")


def compare(*, first_nemona, post_battle, later_scene=None):
    # Complete roster evidence can anchor the encounter with or without a proven
    # per-slot middle order; the exact order is unrelated to the story marker.
    encounter = compare_nemona(**first_nemona)
    if encounter not in (NemonaDecision.WITNESSED_TEAM_AND_ORDER,
                         NemonaDecision.WITNESSED_TEAM_ORDER_UNVERIFIED):
        return Decision.UNVERIFIED
    if post_battle == WIN and later_scene is None:
        return Decision.WIN_ONLY
    if post_battle != CLEAR:
        return Decision.UNVERIFIED
    if later_scene is None:
        return Decision.ROUTE_CLEAR_WITNESSED
    if later_scene in LATER_SCENES:
        return Decision.ROUTE_CLEAR_WITH_LATER_SCENE
    return Decision.UNVERIFIED
