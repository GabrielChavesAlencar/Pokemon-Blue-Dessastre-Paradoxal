"""Source-only Cascarrafa Kofu entry comparison; no battle start or market I/O."""
from dataclasses import dataclass

import paldea_a11c_kofu_tutorial as tutorial


@dataclass(frozen=True)
class Beat:
    scene: str
    observation: str


SCENE = (
    Beat("cascarrafa:gym_court", "kofu_introduction"),
    Beat("cascarrafa:first_kofu_gym_battle", "start"),
)


@dataclass(frozen=True)
class Opponent:
    species: str
    level: int
    native_types: tuple[str, ...]
    observed_tera: str | None = None


ROSTER = (
    Opponent("VELUZA", 29, ("WATER", "PSYCHIC")),
    Opponent("WUGTRIO", 29, ("WATER",)),
    Opponent("CRABOMINABLE", 30, ("FIGHTING", "ICE"), "WATER"),
)


def compares_entry(receipts, beats, roster, *, battle):
    """Match the earlier ordered A11c trail and the distinct scene of the gym battle."""
    if type(receipts) is not tuple:
        return False
    phase = tutorial.Phase.NOT_STARTED
    for receipt in receipts:
        new = tutorial.apply(phase, receipt)
        if new is phase:
            return False
        phase = new
    return (
        tutorial.gym_handoff_ready(phase, tutorial.Source.GYM_RECEPTION)
        and battle == "first_cascarrafa_gym_battle"
        and type(beats) is tuple and all(type(beat) is Beat for beat in beats)
        and beats == SCENE
        and type(roster) is tuple
        and all(type(member) is Opponent and type(member.level) is int for member in roster)
        and roster == ROSTER
    )
