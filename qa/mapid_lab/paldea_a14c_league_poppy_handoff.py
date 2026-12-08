"""Evidence comparison only: Rika win, Poppy handoff, Poppy's first battle."""
from enum import Enum
from paldea_a14b_first_rika_battle import Combatant, matches_first_rika


class Decision(Enum):
    UNVERIFIED = "unverified"
    ARRIVAL_ONLY = "arrival_only"
    TEAM_ORDER_UNVERIFIED = "team_order_unverified"
    FIRST_BATTLE_WITNESSED = "first_battle_witnessed"


COPPERAJAH = Combatant("COPPERAJAH", 58, frozenset(("STEEL",)))
BRONZONG = Combatant("BRONZONG", 58, frozenset(("STEEL", "PSYCHIC")))
CORVIKNIGHT = Combatant("CORVIKNIGHT", 58, frozenset(("FLYING", "STEEL")))
MAGNEZONE = Combatant("MAGNEZONE", 58, frozenset(("ELECTRIC", "STEEL")))
TINKATON = Combatant("TINKATON", 59, frozenset(("FAIRY", "STEEL")), tera="STEEL")
WITNESSED_ROSTER = (COPPERAJAH, BRONZONG, CORVIKNIGHT, MAGNEZONE, TINKATON)
ARRIVAL = ("first_elite_rika_defeated", "rika_calls_poppy", "poppy_enters_elite_room")
INTRO = ("poppy_first_elite_intro", "poppy_first_elite_battle")
WITH_PREPARATION = ("player_prepares_between_battles", *INTRO)


def compare(*, first_rika, handoff, roster=()):
    if not matches_first_rika(**first_rika):
        return Decision.UNVERIFIED
    if handoff == ARRIVAL and not roster:
        return Decision.ARRIVAL_ONLY
    if handoff not in ((*ARRIVAL, *INTRO), (*ARRIVAL, *WITH_PREPARATION)):
        return Decision.UNVERIFIED
    if roster == WITNESSED_ROSTER:
        return Decision.FIRST_BATTLE_WITNESSED
    if (len(roster) == 5 and roster[0] == COPPERAJAH and roster[4] == TINKATON
            and frozenset(roster[1:4]) == frozenset(WITNESSED_ROSTER[1:4])):
        return Decision.TEAM_ORDER_UNVERIFIED
    return Decision.UNVERIFIED
