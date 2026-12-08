"""Compare witnessed Zero Lab approach/entry; never simulate the interior."""
from enum import Enum, auto
import paldea_z07_fourth_research_station as fourth


class Decision(Enum):
    UNVERIFIED = auto()
    EXTERIOR_REACHED = auto()
    DOOR_OPEN = auto()
    EXTERIOR_CLEARED = auto()
    PLAYER_ENTRY = auto()


ARRIVAL = ("leave_station_4_after_final_panel", "continue_down_to_zero_lab_exterior",
           "professor_warns_about_opening_door")
OPEN = (*ARRIVAL, "player_opens_zero_lab_door")
WAVE = (*OPEN, "other_legendary_confronts_player_mount_then_enters_lab",
        "paradox_pokemon_emerge", "win_with_nemona", "win_with_penny",
        "nemona_and_penny_go_after_escapees", "win_with_arven",
        "arven_sends_player_ahead")
ENTER = (*WAVE, "player_enters_zero_lab_with_own_mount")
VARIANTS = {
    "SCARLET": ("KORAIDON", ("GREAT_TUSK", "BRUTE_BONNET", "FLUTTER_MANE")),
    "VIOLET": ("MIRAIDON", ("IRON_TREADS", "IRON_HANDS", "IRON_JUGULIS")),
}
PARTNERS = ("NEMONA", "PENNY", "ARVEN")


def compare(*, prior, edition, trace, mounts=None, encounters=()):
    variant = VARIANTS.get(edition)
    if variant is None or prior.get("edition") != edition:
        return Decision.UNVERIFIED
    if fourth.compare(**prior) is not fourth.Decision.FOURTH_PANEL_ALL_LOCKS_RELEASED:
        return Decision.UNVERIFIED
    if mounts is None and encounters == ():
        if trace == ARRIVAL:
            return Decision.EXTERIOR_REACHED
        if trace == OPEN:
            return Decision.DOOR_OPEN
    mount, foes = variant
    if mounts != (("PLAYER_MOUNT", mount), ("OTHER_INDIVIDUAL", mount)):
        return Decision.UNVERIFIED
    expected = tuple((partner, foe, 64) for partner, foe in zip(PARTNERS, foes))
    if encounters != expected:
        return Decision.UNVERIFIED
    if trace == WAVE:
        return Decision.EXTERIOR_CLEARED
    if trace == ENTER:
        return Decision.PLAYER_ENTRY
    return Decision.UNVERIFIED
