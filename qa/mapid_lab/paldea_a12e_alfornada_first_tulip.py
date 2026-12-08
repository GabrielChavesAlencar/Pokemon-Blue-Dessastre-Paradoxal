"""Detached evidence of the first Tulip gym battle, after an A12b observation."""
from dataclasses import dataclass

import paldea_a12b_dendra_esp as esp


@dataclass(frozen=True)
class Beat:
    scene: str
    observation: str


SCENE = (
    Beat("alfornada:gym_reception", "esp_result_acknowledged"),
    Beat("alfornada:gym_court", "tulip_introduction"),
    Beat("alfornada:first_tulip_gym_battle", "battle_begins"),
)


@dataclass(frozen=True)
class Opponent:
    species: str
    level: int
    native_types: tuple[str, ...]
    form: str | None = None
    observed_tera: str | None = None


FARIGIRAF = Opponent("FARIGIRAF", 44, ("NORMAL", "PSYCHIC"))
GARDEVOIR = Opponent("GARDEVOIR", 44, ("PSYCHIC", "FAIRY"))
ESPATHRA = Opponent("ESPATHRA", 44, ("PSYCHIC",))
FLORGES = Opponent("FLORGES", 45, ("FAIRY",), "RED_FLOWER", "PSYCHIC")
OBSERVED_ROSTERS = (
    (FARIGIRAF, GARDEVOIR, ESPATHRA, FLORGES),
    (FARIGIRAF, ESPATHRA, GARDEVOIR, FLORGES),
)


def compares_entry(esp_result, report_at, beats, roster, *, battle):
    if type(esp_result) is not esp.State or esp_result.phase is not esp.Phase.PASSED_AT_OBSERVATORY:
        return False
    reported = esp.report_success(esp_result, report_at)
    return (
        esp.later_gym_handoff_ready(reported, report_at)
        and battle == "first_alfornada_gym_battle"
        and type(beats) is tuple and all(type(v) is Beat for v in beats) and beats == SCENE
        and type(roster) is tuple and all(type(v) is Opponent and type(v.level) is int for v in roster)
        and roster in OBSERVED_ROSTERS
    )
