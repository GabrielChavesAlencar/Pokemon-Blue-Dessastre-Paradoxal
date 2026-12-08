"""Station 3 observations for Scarlet and Violet; no actual game state."""
from enum import Enum, auto
import paldea_z05_second_research_station as second


class Decision(Enum):
    UNVERIFIED = auto()
    ENCOUNTER = auto()
    MOUNT_EXPLAINED = auto()
    THIRD_LOCK = auto()


BATTLE = ("leave_station_2_after_book_handoff", "arrive_at_station_3_exterior",
          "player_and_arven_battle_paradox_pokemon")
EXPLANATION = (*BATTLE, "defeat_encounter", "enter_station_3",
               "professor_explains_player_mount_as_first_transfer_and_cyclizar_form")
LOCK = (*EXPLANATION, "use_station_3_panel", "third_zero_lab_lock_released")
PARTNER = ("ARVEN", "MABOSSTIFF")
VARIANTS = {
    "SCARLET": (("GREAT_TUSK", 62), ("SADA", "KORAIDON", "ANCIENT", "CYCLIZAR")),
    "VIOLET": (("IRON_TREADS", 62), ("TURO", "MIRAIDON", "FUTURE", "CYCLIZAR")),
}


def compare(*, prior, edition, trace, opponent, partner, explanation=None, lock_stations=None):
    variant = VARIANTS.get(edition)
    if variant is None or prior.get("edition") != edition or partner != PARTNER:
        return Decision.UNVERIFIED
    if second.compare(**prior) is not second.Decision.EDITION_BOOK_HANDOFF:
        return Decision.UNVERIFIED
    if opponent != variant[0]:
        return Decision.UNVERIFIED
    if trace == BATTLE and explanation is None and lock_stations is None:
        return Decision.ENCOUNTER
    if explanation != variant[1]:
        return Decision.UNVERIFIED
    if trace == EXPLANATION and lock_stations is None:
        return Decision.MOUNT_EXPLAINED
    if trace == LOCK and lock_stations == (1, 2, 3):
        return Decision.THIRD_LOCK
    return Decision.UNVERIFIED
