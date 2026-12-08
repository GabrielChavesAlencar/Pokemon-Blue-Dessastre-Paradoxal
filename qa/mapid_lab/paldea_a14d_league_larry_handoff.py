"""Source evidence only, not an Elite Four battle or runtime gate."""
from enum import Enum
from paldea_a14b_first_rika_battle import Combatant
from paldea_a14c_league_poppy_handoff import Decision as PoppyDecision, compare as compare_poppy


class Decision(Enum):
    UNVERIFIED = "unverified"
    ARRIVAL_ONLY = "arrival_only"
    TEAM_ORDER_UNVERIFIED = "team_order_unverified"
    FIRST_BATTLE_WITNESSED = "first_battle_witnessed"


TROPIUS = Combatant("TROPIUS", 59, frozenset(("GRASS", "FLYING")))
STARAPTOR = Combatant("STARAPTOR", 59, frozenset(("NORMAL", "FLYING")))
ALTARIA = Combatant("ALTARIA", 59, frozenset(("DRAGON", "FLYING")))
ORICORIO = Combatant("ORICORIO", 59, frozenset(("ELECTRIC", "FLYING")), "POM_POM")
FLAMIGO = Combatant("FLAMIGO", 60, frozenset(("FIGHTING", "FLYING")), tera="FLYING")

BLACKJACK_TRACE = (TROPIUS, STARAPTOR, ALTARIA, ORICORIO, FLAMIGO)
YUKISIRO_TRACE = (TROPIUS, ALTARIA, STARAPTOR, ORICORIO, FLAMIGO)
UNOVIA_TRACE = (TROPIUS, ALTARIA, ORICORIO, STARAPTOR, FLAMIGO)
WITNESSED_TRACES = (BLACKJACK_TRACE, YUKISIRO_TRACE, UNOVIA_TRACE)
ARRIVAL = ("first_elite_poppy_defeated", "poppy_calls_larry", "larry_enters_elite_room")
INTRO = ("larry_intro_elite_specialty", "larry_first_elite_battle")


def compare(*, first_poppy, handoff, roster=()):
    if compare_poppy(**first_poppy) is not PoppyDecision.FIRST_BATTLE_WITNESSED:
        return Decision.UNVERIFIED
    if handoff == ARRIVAL and not roster:
        return Decision.ARRIVAL_ONLY
    if handoff != (*ARRIVAL, *INTRO):
        return Decision.UNVERIFIED
    if roster in WITNESSED_TRACES:
        return Decision.FIRST_BATTLE_WITNESSED
    if (len(roster) == 5 and roster[0] == TROPIUS and roster[4] == FLAMIGO
            and frozenset(roster[1:4]) == frozenset(BLACKJACK_TRACE[1:4])):
        return Decision.TEAM_ORDER_UNVERIFIED
    return Decision.UNVERIFIED
