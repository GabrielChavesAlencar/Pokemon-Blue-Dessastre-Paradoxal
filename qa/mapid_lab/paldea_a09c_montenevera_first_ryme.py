"""Compare original Montenevera post-warm-up handoff and the first Ryme doubles."""
from dataclasses import dataclass

import paldea_a09b_ryme_warmup as warm


@dataclass(frozen=True)
class Beat:
    scene: str
    observation: str


SCENE = (
    Beat("montenevera:gym_reception", "warmup_result_acknowledged"),
    Beat("montenevera:show_stage", "ryme_introduction"),
    Beat("montenevera:show_stage", "gym_battle_selected"),
    Beat("montenevera:first_ryme_gym_battle", "double_battle_begins"),
)


@dataclass(frozen=True)
class Opponent:
    species: str
    level: int
    native_types: tuple[str, ...]
    form: str | None = None
    visible_tera: str | None = None


# Neither these sets nor the comparison specify sides or replacement slots.
OPENING = frozenset({
    Opponent("BANETTE", 41, ("GHOST",)),
    Opponent("MIMIKYU", 41, ("GHOST", "FAIRY")),
})
RESERVES = frozenset({
    Opponent("HOUNDSTONE", 41, ("GHOST",)),
    Opponent("TOXTRICITY", 42, ("ELECTRIC", "POISON"), "LOW_KEY", "GHOST"),
})


def compares_entry(initial, results, beats, opening, reserves, *, battle, battle_format):
    """Recompose one scoped A09b attempt without a game, reward, or healing handler."""
    if (type(initial) is not warm.State or initial.phase is not warm.Phase.ACTIVE
            or initial.wins != 0 or type(results) is not tuple):
        return False
    state = initial
    for receipt in results:
        after = warm.accept(state, warm.Context.WARMUP_REPORT, receipt).state
        if after == state:
            return False
        state = after
    return (
        warm.leader_request_ready(state, warm.Context.GYM_RECEPTION)
        and battle == "first_montenevera_gym_battle" and battle_format == "double"
        and type(beats) is tuple and all(type(v) is Beat for v in beats) and beats == SCENE
        and type(opening) is frozenset and type(reserves) is frozenset
        and all(type(v) is Opponent and type(v.level) is int for v in opening | reserves)
        and opening == OPENING and reserves == RESERVES
    )
