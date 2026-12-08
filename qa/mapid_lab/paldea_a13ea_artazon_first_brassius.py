"""Detached comparison of the first Artazon gym battle; does not run the game."""
from dataclasses import dataclass

import paldea_a13e_artazon_sunflora as sunflora


@dataclass(frozen=True)
class Beat:
    scene: str
    observation: str


SCENE = (
    Beat("artazon:court_by_windmill", "brassius_windmill_entrance_and_introduction"),
    Beat("artazon:first_brassius_battle", "battle_begins"),
)


@dataclass(frozen=True)
class Opponent:
    species: str
    level: int
    base_types: tuple[str, ...]
    observed_tera_type: str | None = None


ROSTER = (
    Opponent("PETILIL", 16, ("GRASS",)),
    Opponent("SMOLIV", 16, ("GRASS", "NORMAL")),
    Opponent("SUDOWOODO", 17, ("ROCK",), "GRASS"),
)


def compares_first_battle(report, beats, roster, *, battle):
    """Match a source trace after A13e; this is not authority to trigger a battle."""
    return (
        type(report) is sunflora.State
        and sunflora.reception_allows_request(report)
        and battle == "first_gym_battle"
        and type(beats) is tuple and all(type(b) is Beat for b in beats) and beats == SCENE
        and type(roster) is tuple
        and all(type(p) is Opponent and type(p.level) is int for p in roster)
        and roster == ROSTER
    )
