"""Read-only comparison of the league's first Champion Rank recognition."""
from enum import Enum
from paldea_a14f_league_geeta_handoff import Decision as GeetaDecision, compare as compare_geeta


class Decision(Enum):
    UNVERIFIED = "unverified"
    BATTLE_WON_ONLY = "battle_won_only"
    CHAMPION_RANK_RECOGNIZED = "champion_rank_recognized"
    RIVAL_APPOINTMENT_ONLY = "rival_appointment_only"


WON = ("first_assessment_geeta_defeated",)
RECOGNIZED = (*WON, "geeta_recognizes_player_as_champion_rank")
APPOINTMENT = (*RECOGNIZED, "nemona_meets_player_outside_league",
               "nemona_and_player_are_champion_rank_rivals",
               "later_rival_battle_agreed_in_mesagoza")


def compare(*, first_geeta, post_battle):
    if compare_geeta(**first_geeta) is not GeetaDecision.FIRST_CHAMPION_BATTLE_WITNESSED:
        return Decision.UNVERIFIED
    if post_battle == WON:
        return Decision.BATTLE_WON_ONLY
    if post_battle == RECOGNIZED:
        return Decision.CHAMPION_RANK_RECOGNIZED
    if post_battle == APPOINTMENT:
        return Decision.RIVAL_APPOINTMENT_ONLY
    return Decision.UNVERIFIED
