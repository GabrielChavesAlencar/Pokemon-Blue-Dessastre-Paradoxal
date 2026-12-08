"""Source trace of Grusha's first gym win, never a game-state handler."""
from dataclasses import dataclass

import paldea_a10c_glaseado_first_grusha as entry


@dataclass(frozen=True)
class Observation:
    scene: str
    kind: str
    detail: str


AFTER_WIN = (
    Observation("glaseado:grusha_gym_clear", "badge_photo_presentation", "ICE_BADGE"),
    Observation("glaseado:grusha_gym_clear", "tm_receipt", "TM124_ICE_SPINNER"),
    Observation("glaseado:gym_reception", "later_scene", "GYM_RECEPTION"),
)


def compares_first_win(trial, finish_context, report, entrance, roster, *, battle, outcome,
                       observations):
    return (
        entry.compares_entry(trial, finish_context, report, entrance, roster, battle=battle)
        and outcome == "grusha_defeated"
        and type(observations) is tuple
        and all(type(observation) is Observation for observation in observations)
        and observations == AFTER_WIN
    )
