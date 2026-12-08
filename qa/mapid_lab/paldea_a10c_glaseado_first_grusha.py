"""Detached evidence of first Grusha entry; preserves the separate A10b trial."""
from dataclasses import dataclass

import paldea_a10b_glaseado_trial_rules as slope


@dataclass(frozen=True)
class Beat:
    scene: str
    observation: str


SCENE = (
    Beat("glaseado:gym_reception", "slope_result_acknowledged"),
    Beat("glaseado:gym_court", "grusha_introduction"),
    Beat("glaseado:first_grusha_gym_battle", "battle_begins"),
)


@dataclass(frozen=True)
class Opponent:
    species: str
    level: int
    native_types: tuple[str, ...]
    visible_tera: str | None = None


ROSTER = (
    Opponent("FROSMOTH", 47, ("ICE", "BUG")),
    Opponent("BEARTIC", 47, ("ICE",)),
    Opponent("CETITAN", 47, ("ICE",)),
    Opponent("ALTARIA", 48, ("DRAGON", "FLYING"), "ICE"),
)


def compares_entry(trial, finish_context, report, beats, roster, *, battle):
    if type(trial) is not slope.Trial or trial.result is not None:
        return False
    scored = slope.finish(trial, finish_context, report)
    return (
        slope.later_reception_ready(scored, slope.Context.GYM_RECEPTION)
        and battle == "first_glaseado_gym_battle"
        and type(beats) is tuple and all(type(v) is Beat for v in beats) and beats == SCENE
        and type(roster) is tuple and all(type(v) is Opponent and type(v.level) is int for v in roster)
        and roster == ROSTER
    )
