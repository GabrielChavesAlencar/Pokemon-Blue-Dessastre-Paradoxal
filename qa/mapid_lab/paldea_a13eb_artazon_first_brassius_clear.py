"""Detached first Brassius win: visible rewards and a later scene, never grants them."""
from dataclasses import dataclass

import paldea_a13ea_artazon_first_brassius as entry


@dataclass(frozen=True)
class Observation:
    scene: str
    kind: str
    detail: str


AFTER_WIN = (
    Observation("artazon:brassius_gym_clear", "badge_photo_presentation", "GRASS_BADGE"),
    Observation("artazon:brassius_gym_clear", "tm_receipt", "TM020_TRAILBLAZE"),
    Observation("artazon:gym_lobby_desk", "later_scene", "GYM_RECEPTION"),
)


def compares_first_win(report, entrance, roster, *, battle, outcome, observations):
    """Compare one captured completion; this cannot open the arena or mutate game state."""
    return (
        entry.compares_first_battle(report, entrance, roster, battle=battle)
        and outcome == "brassius_defeated"
        and type(observations) is tuple
        and all(type(o) is Observation for o in observations)
        and observations == AFTER_WIN
    )
