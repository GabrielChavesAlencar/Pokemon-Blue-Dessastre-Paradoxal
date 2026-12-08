"""The witnessed fourth panel; no arrival or door event is credited."""
from enum import Enum, auto
import paldea_z06_third_research_station as third


class Decision(Enum):
    UNVERIFIED = auto()
    FOURTH_STATION_INTERIOR = auto()
    INTERRUPTED_CALL = auto()
    FOURTH_PANEL_ALL_LOCKS_RELEASED = auto()


INTERIOR = ("leave_station_3_after_third_lock", "walk_into_lower_crystal_cavern",
            "reach_station_4_exterior", "enter_station_4_without_scripted_fight",
            "find_station_4_interior_in_disarray")
CALL = (*INTERIOR, "professor_calls_inside_station_4", "professor_mentions_reboot",
        "communication_cuts_out")
PANEL = (*CALL, "use_station_4_panel", "all_four_zero_lab_locks_reported_released")
PROFESSOR = {"SCARLET": "SADA", "VIOLET": "TURO"}


def compare(*, prior, edition, trace, caller=None, released=None):
    expected = PROFESSOR.get(edition)
    if expected is None or prior.get("edition") != edition:
        return Decision.UNVERIFIED
    if third.compare(**prior) is not third.Decision.THIRD_LOCK:
        return Decision.UNVERIFIED
    if trace == INTERIOR and caller is None and released is None:
        return Decision.FOURTH_STATION_INTERIOR
    if trace == CALL and caller == expected and released is None:
        return Decision.INTERRUPTED_CALL
    if trace == PANEL and caller == expected and released == (1, 2, 3, 4):
        return Decision.FOURTH_PANEL_ALL_LOCKS_RELEASED
    return Decision.UNVERIFIED
