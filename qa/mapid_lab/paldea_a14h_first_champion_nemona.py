"""Read-only original Nemona battle evidence, not an implementation."""
from enum import Enum
from paldea_a14b_first_rika_battle import Combatant
from paldea_a14g_geeta_first_recognition import Decision as GeetaDecision, compare as compare_rank


class Decision(Enum):
    UNVERIFIED = "unverified"
    PLAZA_INTRO_ONLY = "plaza_intro_only"
    WITNESSED_TEAM_ORDER_UNVERIFIED = "witnessed_team_order_unverified"
    WITNESSED_TEAM_AND_ORDER = "witnessed_team_and_order"


LYCANROC = Combatant("LYCANROC", 65, frozenset(("ROCK",)), "MIDDAY")
GOODRA = Combatant("GOODRA", 65, frozenset(("DRAGON",)), "KALOS")
DUDUNSPARCE = Combatant("DUDUNSPARCE", 65, frozenset(("NORMAL",)), "THREE_SEGMENT")
ORTHWORM = Combatant("ORTHWORM", 65, frozenset(("STEEL",)))
PAWMOT = Combatant("PAWMOT", 65, frozenset(("ELECTRIC", "FIGHTING")))
QUAQUAVAL = Combatant("QUAQUAVAL", 66, frozenset(("WATER", "FIGHTING")), tera="WATER")
MEOWSCARADA = Combatant("MEOWSCARADA", 66, frozenset(("GRASS", "DARK")), tera="GRASS")
SKELEDIRGE = Combatant("SKELEDIRGE", 66, frozenset(("FIRE", "GHOST")), tera="FIRE")
ACE = {"SPRIGATITO": QUAQUAVAL, "FUECOCO": MEOWSCARADA, "QUAXLY": SKELEDIRGE}
COMMON_MIDDLE = frozenset((GOODRA, DUDUNSPARCE, ORTHWORM, PAWMOT))
UNOVIA_TRACE = (LYCANROC, PAWMOT, DUDUNSPARCE, ORTHWORM, GOODRA, MEOWSCARADA)
DANAMIC_TRACE = (LYCANROC, PAWMOT, GOODRA, DUDUNSPARCE, ORTHWORM, SKELEDIRGE)
WITNESSED_TRACES = (UNOVIA_TRACE, DANAMIC_TRACE)
INTRO = ("player_reaches_mesagoza_central_court", "nemona_greets_for_champion_rival_battle")
BATTLE = (*INTRO, "first_champion_nemona_battle")


def compare(*, rank, handoff, roster=()):
    if compare_rank(**rank) is not GeetaDecision.RIVAL_APPOINTMENT_ONLY:
        return Decision.UNVERIFIED
    if handoff == INTRO and not roster:
        return Decision.PLAZA_INTRO_ONLY
    if handoff != BATTLE or len(roster) != 6:
        return Decision.UNVERIFIED
    # The starter of this same campaign, not a species in the active party.
    rika = rank["first_geeta"]["first_hassel"]["first_larry"]["first_poppy"]["first_rika"]
    starter = rika["assessment"][2]
    if (roster[0] != LYCANROC or roster[-1] != ACE[starter]
            or frozenset(roster[1:-1]) != COMMON_MIDDLE):
        return Decision.UNVERIFIED
    if roster in WITNESSED_TRACES:
        return Decision.WITNESSED_TEAM_AND_ORDER
    return Decision.WITNESSED_TEAM_ORDER_UNVERIFIED
