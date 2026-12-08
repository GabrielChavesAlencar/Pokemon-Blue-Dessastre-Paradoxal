"""Observed first Hassel handoff only; no battle, heal, or physical transfer."""
from enum import Enum
from paldea_a14b_first_rika_battle import Combatant
from paldea_a14d_league_larry_handoff import Decision as LarryDecision, compare as compare_larry


class Decision(Enum):
    UNVERIFIED = "unverified"
    ARRIVAL_ONLY = "arrival_only"
    TEAM_ORDER_UNVERIFIED = "team_order_unverified"
    FIRST_BATTLE_WITNESSED = "first_battle_witnessed"


NOIVERN = Combatant("NOIVERN", 60, frozenset(("FLYING", "DRAGON")))
DRAGALGE = Combatant("DRAGALGE", 60, frozenset(("POISON", "DRAGON")))
HAXORUS = Combatant("HAXORUS", 60, frozenset(("DRAGON",)))
FLAPPLE = Combatant("FLAPPLE", 60, frozenset(("GRASS", "DRAGON")))
BAXCALIBUR = Combatant("BAXCALIBUR", 61, frozenset(("DRAGON", "ICE")), tera="DRAGON")

BLACKJACK_TRACE = (NOIVERN, DRAGALGE, HAXORUS, FLAPPLE, BAXCALIBUR)
MARUMEL_TRACE = (NOIVERN, DRAGALGE, FLAPPLE, HAXORUS, BAXCALIBUR)
UNOVIA_TRACE = (NOIVERN, FLAPPLE, DRAGALGE, HAXORUS, BAXCALIBUR)
WITNESSED_TRACES = (BLACKJACK_TRACE, MARUMEL_TRACE, UNOVIA_TRACE)
ARRIVAL = ("first_elite_larry_defeated", "larry_calls_without_response",
           "rika_calls_hassel", "hassel_enters_elite_room")
INTRO = ("hassel_intro_final_elite_member", "hassel_first_elite_battle")


def compare(*, first_larry, handoff, roster=()):
    if compare_larry(**first_larry) is not LarryDecision.FIRST_BATTLE_WITNESSED:
        return Decision.UNVERIFIED
    if handoff == ARRIVAL and not roster:
        return Decision.ARRIVAL_ONLY
    if handoff != (*ARRIVAL, *INTRO):
        return Decision.UNVERIFIED
    if roster in WITNESSED_TRACES:
        return Decision.FIRST_BATTLE_WITNESSED
    if (len(roster) == 5 and roster[0] == NOIVERN and roster[4] == BAXCALIBUR
            and frozenset(roster[1:4]) == frozenset(BLACKJACK_TRACE[1:4])):
        return Decision.TEAM_ORDER_UNVERIFIED
    return Decision.UNVERIFIED
