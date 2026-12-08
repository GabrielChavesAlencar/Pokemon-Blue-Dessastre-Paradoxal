"""Witness comparison for the Caph gate and Barrage, no runtime effects."""
from dataclasses import dataclass
from enum import Enum


class Decision(Enum):
    UNVERIFIED = "unverified"
    GATE_WIN = "gate_win"
    BRIEFED = "briefed"
    BARRAGE_STARTED = "barrage_started"
    BARRAGE_CLEAR = "barrage_clear"


GATE = ("player_arrives_at_eri_and_clive_gate_encounter",
        "carmen_offers_to_take_eris_place", "eri_withdraws_inside",
        "carmen_battles_player_solo", "player_defeats_carmen")
BRIEFING = (*GATE, "cassiopeia_hears_eri_withdrew_and_briefs_caph_and_gate_bell")
START = (*BRIEFING, "caph_gate_challenge_confirmed", "caph_star_barrage_started")
ACTOR = "CARMEN"
ROSTER = (("CROAGUNK", 54), ("PRIMEAPE", 55))


@dataclass(frozen=True)
class Clear:
    defeated: int
    positive_time_remaining: bool
    clear_seen: bool


def compare(*, edition, squad, gate_opponent, gate_roster, trace,
            slots=(), rules=None, mode=None, result=None):
    if (edition != "VIOLET" or squad != "CAPH" or gate_opponent != ACTOR
            or gate_roster != ROSTER):
        return Decision.UNVERIFIED
    if slots == () and rules is None and mode is None and result is None:
        if trace == GATE:
            return Decision.GATE_WIN
        if trace == BRIEFING:
            return Decision.BRIEFED
    if trace != START or slots != (1, 2, 3) or rules != (30, 600) or mode != "LETS_GO":
        return Decision.UNVERIFIED
    if result is None:
        return Decision.BARRAGE_STARTED
    if (isinstance(result, Clear) and type(result.defeated) is int and result.defeated == 30
            and result.positive_time_remaining is True and result.clear_seen is True):
        return Decision.BARRAGE_CLEAR
    return Decision.UNVERIFIED
