"""Station 2 story observations, with no game flags or route constraints."""
from enum import Enum, auto
import paldea_z04_first_research_station as first


class Decision(Enum):
    UNVERIFIED = auto()
    STATION_2_ENCOUNTER = auto()
    STATION_2_LOCK = auto()
    EDITION_BOOK_HANDOFF = auto()


ENCOUNTER = ("first_lock_seen_released_at_station_1", "walk_to_station_2",
             "penny_approaches_lookalike", "player_and_penny_battle_outside_station_2")
LOCK = (*ENCOUNTER, "defeat_encounter", "enter_station_2", "arven_opens_book",
        "professor_explains_origin_and_time_machine", "use_station_2_panel",
        "another_zero_lab_lock_released")
HANDOFF = (*LOCK, "arven_hands_book_to_player")
VARIANTS = {
    "SCARLET": ("JIGGLYPUFF", "SCREAM_TAIL", 62, "SADA", "ANCIENT", "SCARLET_BOOK"),
    "VIOLET": ("DELIBIRD", "IRON_BUNDLE", 62, "TURO", "FUTURE", "VIOLET_BOOK"),
}


def compare(*, edition, trace, encounter, partner, prior=None, explanation=None, book=None):
    variant = VARIANTS.get(edition)
    if variant is None or partner != ("PENNY", "UMBREON"):
        return Decision.UNVERIFIED
    # Z04 is a Violet-only contract. The Scarlet witness includes its own
    # observed Station 1 panel before Station 2, without borrowing Violet facts.
    if edition == "VIOLET":
        if prior is None or first.compare(**prior) is not first.Decision.FIRST_LOCK:
            return Decision.UNVERIFIED
    elif prior is not None:
        return Decision.UNVERIFIED
    lookalike, opponent, level, professor, era, edition_book = variant
    if encounter != (lookalike, opponent, level):
        return Decision.UNVERIFIED
    if trace == ENCOUNTER and explanation is None and book is None:
        return Decision.STATION_2_ENCOUNTER
    if explanation != (professor, era, "ZERO_LAB_TIME_MACHINE"):
        return Decision.UNVERIFIED
    if trace == LOCK and book is None:
        return Decision.STATION_2_LOCK
    if trace == HANDOFF and book == ("ARVEN", edition_book):
        return Decision.EDITION_BOOK_HANDOFF
    return Decision.UNVERIFIED
