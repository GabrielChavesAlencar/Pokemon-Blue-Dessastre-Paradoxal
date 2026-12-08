"""One original Violet record of abilities; neither a rules engine nor save IO."""
from dataclasses import dataclass
from enum import Enum


class Decision(Enum):
    UNVERIFIED = "unverified"
    DASH_NOTICE = "dash_notice"
    HIGH_JUMP_NOTICE = "high_jump_notice"
    NO_SWIM_OBSERVED = "no_swim_observed"
    SWIM_NOTICE = "swim_notice"
    WATER_TRAVEL_OBSERVED = "water_travel_observed"


@dataclass(frozen=True)
class MealNotice:
    titan: str
    donated_sandwich_to: str
    displayed_ability: str


DASH = MealNotice("KLAWF", "MIRAIDON", "DASH")
HIGH_JUMP = MealNotice("ORTHWORM", "MIRAIDON", "HIGH_JUMP")
NO_SWIM = "rider_cannot_swim_before_bombirdier"
SWIM = MealNotice("BOMBIRDIER", "MIRAIDON", "SWIM")
WATER_TRAVEL = "miraidon_moves_over_water_after_bombirdier"
BEATS = (DASH, HIGH_JUMP, NO_SWIM, SWIM, WATER_TRAVEL)
OBSERVATIONS = (Decision.DASH_NOTICE, Decision.HIGH_JUMP_NOTICE,
                Decision.NO_SWIM_OBSERVED, Decision.SWIM_NOTICE,
                Decision.WATER_TRAVEL_OBSERVED)


def compare(*, edition, beats):
    if edition != "VIOLET" or not isinstance(beats, tuple) or not 1 <= len(beats) <= len(BEATS):
        return Decision.UNVERIFIED
    if beats != BEATS[:len(beats)]:
        return Decision.UNVERIFIED
    return OBSERVATIONS[len(beats) - 1]
