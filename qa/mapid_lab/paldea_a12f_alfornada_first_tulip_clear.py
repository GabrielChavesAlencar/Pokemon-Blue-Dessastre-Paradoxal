"""Compare first Tulip rewards and later scene; never award or mutate anything."""
from dataclasses import dataclass

import paldea_a12e_alfornada_first_tulip as entry


@dataclass(frozen=True)
class Observation:
    scene: str
    kind: str
    detail: str
    photo: str | None = None


AFTER_WIN = (
    Observation("alfornada:tulip_gym_clear", "badge_presentation", "PSYCHIC_BADGE",
                photo="TULIP_VICTORY_PHOTO"),
    Observation("alfornada:tulip_gym_clear", "tm_receipt", "TM120_PSYCHIC"),
    Observation("alfornada:gym_reception", "later_scene", "GYM_RECEPTION"),
)


def compares_first_win(esp_result, report_at, entrance, roster, *, battle, outcome, observations):
    return (
        entry.compares_entry(esp_result, report_at, entrance, roster, battle=battle)
        and outcome == "tulip_defeated"
        and type(observations) is tuple
        and all(type(beat) is Observation for beat in observations)
        and observations == AFTER_WIN
    )
