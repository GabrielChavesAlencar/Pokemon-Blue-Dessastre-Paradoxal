"""First Geeta on the League roof; source comparison only."""
from enum import Enum
from paldea_a14b_first_rika_battle import Combatant
from paldea_a14e_league_hassel_handoff import Decision as HasselDecision, compare as compare_hassel


class Decision(Enum):
    UNVERIFIED = "unverified"
    ROOFTOP_ONLY = "rooftop_only"
    TEAM_ORDER_UNVERIFIED = "team_order_unverified"
    FIRST_CHAMPION_BATTLE_WITNESSED = "first_champion_battle_witnessed"


ESPATHRA = Combatant("ESPATHRA", 61, frozenset(("PSYCHIC",)))
GOGOAT = Combatant("GOGOAT", 61, frozenset(("GRASS",)))
VELUZA = Combatant("VELUZA", 61, frozenset(("WATER", "PSYCHIC")))
AVALUGG = Combatant("AVALUGG", 61, frozenset(("ICE",)), "KALOS")
KINGAMBIT = Combatant("KINGAMBIT", 61, frozenset(("DARK", "STEEL")))
GLIMMORA = Combatant("GLIMMORA", 62, frozenset(("ROCK", "POISON")), tera="ROCK")
YUKISIRO_TRACE = (ESPATHRA, GOGOAT, KINGAMBIT, AVALUGG, VELUZA, GLIMMORA)
UNOVIA_TRACE = (ESPATHRA, GOGOAT, AVALUGG, KINGAMBIT, VELUZA, GLIMMORA)
MARUMEL_TRACE = (ESPATHRA, AVALUGG, KINGAMBIT, VELUZA, GOGOAT, GLIMMORA)
WITNESSED_TRACES = (YUKISIRO_TRACE, UNOVIA_TRACE, MARUMEL_TRACE)
ROOFTOP = ("first_elite_hassel_defeated", "rika_declares_elite_test_pass",
           "rika_indicates_final_trial_beyond_door", "player_reaches_league_rooftop")
INTRO = ("geeta_intro_final_assessment", "geeta_first_champion_battle")


def compare(*, first_hassel, handoff, roster=()):
    if compare_hassel(**first_hassel) is not HasselDecision.FIRST_BATTLE_WITNESSED:
        return Decision.UNVERIFIED
    if handoff == ROOFTOP and not roster:
        return Decision.ROOFTOP_ONLY
    if handoff != (*ROOFTOP, *INTRO):
        return Decision.UNVERIFIED
    if roster in WITNESSED_TRACES:
        return Decision.FIRST_CHAMPION_BATTLE_WITNESSED
    if (len(roster) == 6 and roster[0] == ESPATHRA and roster[5] == GLIMMORA
            and frozenset(roster[1:5]) == frozenset(YUKISIRO_TRACE[1:5])):
        return Decision.TEAM_ORDER_UNVERIFIED
    return Decision.UNVERIFIED
