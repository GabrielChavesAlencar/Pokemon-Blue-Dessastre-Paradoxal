"""The recorded path to Station 1; no universal path or mechanic assertions."""
from enum import Enum, auto
import paldea_z03_first_area_zero_descent as descent


class Decision(Enum):
    UNVERIFIED = auto()
    BRIEFED = auto()
    FIRST_EXTERIOR = auto()
    FIRST_ENCOUNTER = auto()
    FIRST_LOCK = auto()


BRIEFING = ("turo_explains_four_research_stations_and_zero_lab_locks",)
EXTERIOR = (*BRIEFING, "group_walks_downhill_on_foot", "party_talks_during_walk",
            "reach_research_station_1_exterior")
ENCOUNTER = (*EXTERIOR, "player_and_nemona_battle_glimmora")
LOCK = (*ENCOUNTER, "glimmora_defeated", "enter_research_station_1",
        "use_station_1_panel", "one_zero_lab_lock_released")
PARTNER = ("NEMONA", ("GLIMMORA", 62))


def compare(*, prior, trace, station=None, encounter=None, locks_released=None):
    if descent.compare(**prior) is not descent.Decision.FIRST_GROUND_ARRIVAL:
        return Decision.UNVERIFIED
    if trace == BRIEFING and (station, encounter, locks_released) == (None, None, None):
        return Decision.BRIEFED
    if type(station) is not int or station != 1:
        return Decision.UNVERIFIED
    if trace == EXTERIOR and encounter is None and locks_released is None:
        return Decision.FIRST_EXTERIOR
    if encounter != PARTNER:
        return Decision.UNVERIFIED
    if trace == ENCOUNTER and locks_released is None:
        return Decision.FIRST_ENCOUNTER
    if trace == LOCK and type(locks_released) is int and locks_released == 1:
        return Decision.FIRST_LOCK
    return Decision.UNVERIFIED
