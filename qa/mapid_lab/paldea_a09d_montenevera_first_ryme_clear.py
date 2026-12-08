"""Ryme first win source comparison, not a badge or item handler."""
from dataclasses import dataclass

import paldea_a09c_montenevera_first_ryme as entry


@dataclass(frozen=True)
class Observation:
    scene: str
    kind: str
    detail: str


AFTER_WIN = (
    Observation("montenevera:ryme_gym_clear", "badge_photo_presentation", "GHOST_BADGE"),
    Observation("montenevera:ryme_gym_clear", "tm_receipt", "TM114_SHADOW_BALL"),
    Observation("montenevera:gym_reception", "later_scene", "GYM_RECEPTION"),
)


def compares_first_win(initial, rounds, entrance, opening, reserves, *, battle, battle_format,
                       outcome, observations):
    return (
        entry.compares_entry(initial, rounds, entrance, opening, reserves,
                             battle=battle, battle_format=battle_format)
        and outcome == "ryme_defeated"
        and type(observations) is tuple
        and all(type(observation) is Observation for observation in observations)
        and observations == AFTER_WIN
    )
