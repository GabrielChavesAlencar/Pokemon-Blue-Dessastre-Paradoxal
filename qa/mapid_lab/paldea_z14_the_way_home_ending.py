"""Compare the observed base-story return, close card, and credits, no gameplay."""
from dataclasses import dataclass
from enum import Enum, auto

import paldea_z13_zero_lab_machine_shutdown as machine


class Decision(Enum):
    UNVERIFIED = auto()
    ZERO_LAB_CLOSED_ONLY = auto()
    RETURN_SCENE = auto()
    DETOUR_SHOWN = auto()
    CHAPTER_CLEAR_CARD_SHOWN = auto()
    CREDITS_SHOWN = auto()


@dataclass(frozen=True)
class Observation:
    beat: str
    actor: str
    detail: str


RETURN = Observation("return_scene", "player_nemona_penny_arven", "outside_lab")
DETOUR = Observation("detour_suggested", "nemona", "on_the_way_home")
CLEAR = Observation("completion_card", "the_way_home", "clear")
CREDITS = Observation("credits", "base_game", "staff_roll")
# Sparse witnesses, not a claim that Scarlet omits a card.
CREDITS_BY_EDITION = {
    "SCARLET": (RETURN, DETOUR, CREDITS),
    "VIOLET": (RETURN, DETOUR, CLEAR, CREDITS),
}


def compare(*, prior, edition, observations=()):
    if (edition not in CREDITS_BY_EDITION or prior.get("edition") != edition or
            machine.compare(**prior) is not machine.Decision.MACHINE_SHUTDOWN_OBSERVED or
            type(observations) is not tuple):
        return Decision.UNVERIFIED
    stages = {
        (): Decision.ZERO_LAB_CLOSED_ONLY,
        (RETURN,): Decision.RETURN_SCENE,
        (RETURN, DETOUR): Decision.DETOUR_SHOWN,
        CREDITS_BY_EDITION[edition]: Decision.CREDITS_SHOWN,
    }
    if edition == "VIOLET":
        stages[(RETURN, DETOUR, CLEAR)] = Decision.CHAPTER_CLEAR_CARD_SHOWN
    if any(type(note) is not Observation or type(note.beat) is not str or
           type(note.actor) is not str or type(note.detail) is not str for note in observations):
        return Decision.UNVERIFIED
    return stages.get(observations, Decision.UNVERIFIED)
