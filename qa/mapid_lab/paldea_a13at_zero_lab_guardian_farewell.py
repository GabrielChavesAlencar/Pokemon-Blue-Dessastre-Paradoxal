"""A13at: compare transcribed observations only; never interact with the game."""
from dataclasses import dataclass
from enum import Enum


SCENE = "base_story_zero_lab_paradise_protection"


class Evidence(Enum):
    NONE = "no_observation"
    GUARDIAN_WON = "guardian_victory_observed"
    AI_RESUMED = "postbattle_professor_observed"
    FAREWELL = "farewell_observed"
    DEPARTURE = "time_machine_departure_observed"
    OUT_OF_SCOPE = "not_supported_by_this_comparison"


@dataclass(frozen=True)
class Observed:
    beat: str
    actor: str
    detail: str


def expected(edition):
    if edition == "scarlet":
        species, professor, destination = "koraidon", "ai_sada", "ancient_past"
    elif edition == "violet":
        species, professor, destination = "miraidon", "ai_turo", "future"
    else:
        return ()
    return (
        Observed("rival_defeated", "protocol_guardian", species),
        Observed("postbattle_dialogue_resumed", professor, "own_voice"),
        Observed("goodbye", professor, "arven_and_group"),
        Observed("time_machine_departure_shown", professor, destination),
    )


def compare(scene, edition, observations):
    """Match a canonical prefix; unobserved trailing beats are not inferred."""
    if scene != SCENE or not isinstance(observations, tuple):
        return Evidence.OUT_OF_SCOPE
    wanted = expected(edition)
    size = len(observations)
    if not wanted or size > len(wanted) or observations != wanted[:size]:
        return Evidence.OUT_OF_SCOPE
    return (
        Evidence.NONE, Evidence.GUARDIAN_WON, Evidence.AI_RESUMED,
        Evidence.FAREWELL, Evidence.DEPARTURE,
    )[size]
