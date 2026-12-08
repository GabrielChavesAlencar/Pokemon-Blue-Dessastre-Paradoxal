"""Compare witnessed Navi gate/Barrage events; not live phase or party data."""
from dataclasses import dataclass
from enum import Enum


class Decision(Enum):
    UNVERIFIED = "unverified"
    GATE_WIN = "gate_win"
    BRIEFED = "briefed"
    BARRAGE_STARTED = "barrage_started"
    BARRAGE_CLEAR = "barrage_clear"


ACTOR = ("YOUSSEF", "ACADEMY_STUDENT_NON_MEMBER")
GATE = ("youssef_talks_to_navi_grunt_at_gate", "youssef_volunteers_and_battles",
        "player_defeats_youssef")
BRIEFING = (*GATE, "clive_offers_to_hear_youssef",
            "cassiopeia_briefs_poison_navi_and_gate_bell")
START = (*BRIEFING, "navi_gate_challenge_confirmed", "navi_star_barrage_started")
SLOTS = (1, 2, 3)
RULES = (30, 600)


@dataclass(frozen=True)
class Clear:
    defeated: int
    positive_time_remaining: bool
    clear_seen: bool


def compare(*, edition, squad, gate_opponent, trace, slots=(), rules=None,
            mode=None, result=None):
    if edition != "VIOLET" or squad != "NAVI" or gate_opponent != ACTOR:
        return Decision.UNVERIFIED
    if slots == () and rules is None and mode is None and result is None:
        if trace == GATE:
            return Decision.GATE_WIN
        if trace == BRIEFING:
            return Decision.BRIEFED
    if trace != START or slots != SLOTS or rules != RULES or mode != "LETS_GO_AUTO_BATTLE":
        return Decision.UNVERIFIED
    if result is None:
        return Decision.BARRAGE_STARTED
    if (isinstance(result, Clear) and type(result.defeated) is int and result.defeated == 30
            and result.positive_time_remaining is True and result.clear_seen is True):
        return Decision.BARRAGE_CLEAR
    return Decision.UNVERIFIED
