"""Compare two visible Kofu victory rewards and a later lobby scene in a source trace."""
from dataclasses import dataclass

import paldea_a11d_cascarrafa_first_kofu as entry


@dataclass(frozen=True)
class Observation:
    scene: str
    kind: str
    detail: str


AFTER_WIN = (
    Observation("cascarrafa:kofu_gym_clear", "badge_photo_presentation", "WATER_BADGE"),
    Observation("cascarrafa:kofu_gym_clear", "tm_receipt", "TM022_CHILLING_WATER"),
    Observation("cascarrafa:gym_lobby_reception", "later_scene", "GYM_RECEPTION"),
)


def compares_first_win(receipts, entrance, roster, *, battle, outcome, observations):
    """This comparison cannot award items or change any game state."""
    return (
        entry.compares_entry(receipts, entrance, roster, battle=battle)
        and outcome == "kofu_defeated"
        and type(observations) is tuple
        and all(type(beat) is Observation for beat in observations)
        and observations == AFTER_WIN
    )
