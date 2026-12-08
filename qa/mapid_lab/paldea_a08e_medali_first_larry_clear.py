"""Compare Larry's first Medali win; no item or state-changing operations."""
from dataclasses import dataclass

import paldea_a08d_medali_first_larry as entry


@dataclass(frozen=True)
class Observation:
    scene: str
    kind: str
    detail: str


AFTER_WIN = (
    Observation("medali:treasure_eatery_clear", "badge_meal_photo_presentation", "NORMAL_BADGE"),
    Observation("medali:treasure_eatery_clear", "tm_receipt", "TM025_FACADE"),
    Observation("medali:gym_building_reception", "later_scene", "GYM_RECEPTION"),
)


def compares_first_win(phase, submit_mode, choices, followup_mode, entrance, roster,
                       *, battle, outcome, observations):
    """A08d owns order/battle evidence; this covers only later recorded observations."""
    return (
        entry.compares_entry(phase, submit_mode, choices, followup_mode, entrance, roster,
                             battle=battle)
        and outcome == "larry_defeated"
        and type(observations) is tuple
        and all(type(beat) is Observation for beat in observations)
        and observations == AFTER_WIN
    )
