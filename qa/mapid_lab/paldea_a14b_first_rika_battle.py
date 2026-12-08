"""Compare witnessed first-Elite Rika traces; no runtime admission or battle."""
from dataclasses import dataclass
from paldea_a14a_league_assessment import Decision, compare as compare_assessment


@dataclass(frozen=True)
class Combatant:
    species: str
    level: int
    types: frozenset
    form: str = "default"
    tera: str | None = None


WHISCASH = Combatant("WHISCASH", 57, frozenset(("WATER", "GROUND")))
CAMERUPT = Combatant("CAMERUPT", 57, frozenset(("FIRE", "GROUND")))
DONPHAN = Combatant("DONPHAN", 57, frozenset(("GROUND",)))
DUGTRIO = Combatant("DUGTRIO", 57, frozenset(("GROUND",)), "KANTO")
CLODSIRE = Combatant("CLODSIRE", 58, frozenset(("POISON", "GROUND")), tera="GROUND")
MARUMEL_TRACE = (WHISCASH, CAMERUPT, DONPHAN, DUGTRIO, CLODSIRE)
YUKISIRO_TRACE = (WHISCASH, DONPHAN, DUGTRIO, CAMERUPT, CLODSIRE)
WITNESSED_TRACES = (MARUMEL_TRACE, YUKISIRO_TRACE)
HANDOFF = ("room_behind_rikas_desk", "rika_intro_first_elite", "rika_first_elite_battle")


def matches_first_rika(*, assessment, handoff, roster):
    return (
        compare_assessment(*assessment) is Decision.READY_FOR_ELITE_TEST
        and handoff == HANDOFF
        and roster in WITNESSED_TRACES
    )
