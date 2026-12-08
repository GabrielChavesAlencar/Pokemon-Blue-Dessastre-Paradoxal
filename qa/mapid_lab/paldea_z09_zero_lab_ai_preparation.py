"""Observed Zero Lab interior preparation, stopping before book placement."""
from enum import Enum, auto
import paldea_z08_zero_lab_exterior_entry as exterior


class Decision(Enum):
    UNVERIFIED = auto()
    AI_DISCLOSURE = auto()
    LOWEST_CHAMBER = auto()
    PREPARATION_ONLY = auto()


DISCLOSURE = ("other_legendary_recalled_by_copy", "copy_discloses_it_is_ai",
              "copy_explains_original_professor_died_in_station_4_incident",
              "ai_asks_player_to_stop_time_machine")
LOWEST = (*DISCLOSURE, "take_elevator_with_ai", "discuss_time_machine_on_elevator",
          "reach_lowest_chamber")
PREPARATION = (*LOWEST, "ai_explains_professor_id_in_edition_book",
               "ai_explains_book_goes_on_pedestal", "ai_warns_system_can_override_it",
               "ai_asks_player_to_prepare_before_placing_book")
VARIANTS = {
    "SCARLET": ("AI_SADA", "KORAIDON", "SCARLET_BOOK", "ANCIENT"),
    "VIOLET": ("AI_TURO", "MIRAIDON", "VIOLET_BOOK", "FUTURE"),
}


def compare(*, prior, edition, trace, identity, era=None, preparation=None):
    variant = VARIANTS.get(edition)
    if variant is None or prior.get("edition") != edition:
        return Decision.UNVERIFIED
    if exterior.compare(**prior) is not exterior.Decision.PLAYER_ENTRY:
        return Decision.UNVERIFIED
    ai, other, book, expected_era = variant
    if identity != (ai, ("OTHER_INDIVIDUAL", other), "ORIGINAL_PROFESSOR"):
        return Decision.UNVERIFIED
    if trace == DISCLOSURE and era is None and preparation is None:
        return Decision.AI_DISCLOSURE
    if era != expected_era:
        return Decision.UNVERIFIED
    if trace == LOWEST and preparation is None:
        return Decision.LOWEST_CHAMBER
    if trace == PREPARATION and preparation == (book, "TIME_MACHINE_PEDESTAL", "NOT_PLACED"):
        return Decision.PREPARATION_ONLY
    return Decision.UNVERIFIED
