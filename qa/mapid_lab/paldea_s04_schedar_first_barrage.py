"""Classify the documented Violet first raid of Schedar, without game state."""
from dataclasses import dataclass
from enum import Enum


class Decision(Enum):
    UNVERIFIED = "unverified"
    GUARD_WIN_WITNESSED = "guard_win_witnessed"
    GATE_BRIEFING_WITNESSED = "gate_briefing_witnessed"
    BARRAGE_STARTED = "barrage_started"
    BARRAGE_CLEAR_WITNESSED = "barrage_clear_witnessed"


GUARD = ("schedar_gate_grunt_battle", "player_defeats_schedar_gate_grunt")
BRIEFING = (*GUARD, "charcadet_arrives_and_clive_responds",
            "cassiopeia_briefs_schedar_and_instructs_gate_bell")
START = (*BRIEFING, "player_accepts_gate_challenge", "star_barrage_started")
LINEUP = (("HOUNDOUR", 25),)
SLOTS = (1, 2, 3)
RULES = (30, 600)
MODE = "LETS_GO_AUTO_BATTLE"


@dataclass(frozen=True)
class Proof:
    defeated: int
    time_remaining_positive: bool
    clear_seen: bool


def compare(*, edition, squad, trace, guard_lineup, slots=(), rules=None,
            mode=None, result=None):
    if edition != "VIOLET" or squad != "SCHEDAR" or guard_lineup != LINEUP:
        return Decision.UNVERIFIED
    if slots == () and rules is None and mode is None and result is None:
        if trace == GUARD:
            return Decision.GUARD_WIN_WITNESSED
        if trace == BRIEFING:
            return Decision.GATE_BRIEFING_WITNESSED
    if trace != START or slots != SLOTS or rules != RULES or mode != MODE:
        return Decision.UNVERIFIED
    if result is None:
        return Decision.BARRAGE_STARTED
    if (isinstance(result, Proof) and type(result.defeated) is int
            and result.defeated == RULES[0] and result.time_remaining_positive is True
            and result.clear_seen is True):
        return Decision.BARRAGE_CLEAR_WITNESSED
    return Decision.UNVERIFIED
