"""Original first Larry gym-battle observation; not an engine adapter."""
from dataclasses import dataclass

import paldea_a08c_medali_secret_order as order


@dataclass(frozen=True)
class Beat:
    scene: str
    observation: str


SCENE = (
    Beat("medali:treasure_eatery", "battle_court_revealed"),
    Beat("medali:treasure_eatery_counter", "talk_to_attendant_again"),
    Beat("medali:treasure_eatery_court", "larry_introduction"),
    Beat("medali:first_larry_gym_battle", "battle_begins"),
)


@dataclass(frozen=True)
class Opponent:
    species: str
    level: int
    native_types: tuple[str, ...]
    form: str | None = None
    observed_tera: str | None = None


ROSTER = (
    Opponent("KOMALA", 35, ("NORMAL",)),
    Opponent("DUDUNSPARCE", 35, ("NORMAL",), form="TWO_SEGMENT"),
    Opponent("STARAPTOR", 36, ("NORMAL", "FLYING"), observed_tera="NORMAL"),
)


def compares_entry(phase, submit_mode, choices, followup_mode, beats, roster, *, battle):
    """Apply the narrow A08c evidence step once and compare the distinct battle scene."""
    if type(phase) is not order.Phase or type(submit_mode) is not order.Mode:
        return False
    decision = order.submit(phase, submit_mode, choices)
    return (
        decision.result is order.OrderResult.PASSED
        and order.followup_ready(decision.phase, followup_mode)
        and battle == "first_medali_gym_battle"
        and type(beats) is tuple and all(type(x) is Beat for x in beats) and beats == SCENE
        and type(roster) is tuple
        and all(type(v) is Opponent and type(v.level) is int for v in roster)
        and roster == ROSTER
    )
