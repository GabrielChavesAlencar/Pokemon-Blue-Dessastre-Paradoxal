"""Normalize one first-base Segin proof; never change the game or a timer."""
from dataclasses import dataclass
from enum import Enum


class Decision(Enum):
    UNVERIFIED = "unverified"
    GATE_GUARD_ONLY = "gate_guard_only"
    BARRAGE_STARTED = "barrage_started"
    BARRAGE_CLEAR_WITNESSED = "barrage_clear_witnessed"


@dataclass(frozen=True)
class Result:
    defeated: int
    elapsed_ms: int
    clear_seen: bool


GUARD = ("cassiopeia_contacts_near_segin", "clive_arrives",
         "gate_grunt_murkrow_lv19", "player_defeats_gate_grunt")
START = (*GUARD, "cassiopeia_barrage_instructions", "player_rings_segin_gate_bell",
         "star_barrage_started")
RULES = (30, 600_000)
PARTY_SLOTS = (1, 2, 3)


def compare(*, squad, trace, party_slots=(), announced_rules=None, result=None):
    if squad != "SEGIN":
        return Decision.UNVERIFIED
    if trace == GUARD and party_slots == () and announced_rules is None and result is None:
        return Decision.GATE_GUARD_ONLY
    if trace != START or party_slots != PARTY_SLOTS or announced_rules != RULES:
        return Decision.UNVERIFIED
    if result is None:
        return Decision.BARRAGE_STARTED
    # This is witnessed success evidence, not a conclusion about timeout,
    # retries, over-counting or the exact status at the deadline.
    if (isinstance(result, Result) and type(result.defeated) is int
            and type(result.elapsed_ms) is int and result.defeated == RULES[0]
            and 0 < result.elapsed_ms < RULES[1] and result.clear_seen is True):
        return Decision.BARRAGE_CLEAR_WITNESSED
    return Decision.UNVERIFIED
