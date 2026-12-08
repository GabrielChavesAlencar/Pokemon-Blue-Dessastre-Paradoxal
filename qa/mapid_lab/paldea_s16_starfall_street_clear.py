"""Compare firsthand Starfall closure observations without asserting game flags."""
from enum import Enum, auto
import paldea_s15_penny_schoolyard_first_battle as penny


class Decision(Enum):
    UNVERIFIED = auto()
    PENNY_VICTORY = auto()
    ACADEMY_RESOLUTION = auto()
    DRACO_METEOR_GIFT = auto()
    STARFALL_CLEAR = auto()


WIN = ("player_defeats_penny_in_schoolyard",)
RESOLUTION = (*WIN, "flashback_of_attempted_disbanding",
              "clive_reveals_clavell_to_penny", "five_bosses_meet_penny",
              "academy_withdraws_disband_and_expulsion", "academy_proposes_stc_service")
GIFT = (*RESOLUTION, "principals_office_with_penny",
        "penny_phones_after_player_leaves_academy", "reunite_at_first_meeting_stairs",
        "penny_gives_tm169")
CLEAR = (*GIFT, "penny_departs_up_academy_stairs", "starfall_street_clear_card")
REWARD = ("PENNY", "ACADEMY_FRONT_STAIRS", 169, "DRACO_METEOR")


def compare(*, prior, trace, reward=None):
    if penny.compare(**prior) is not penny.Decision.FIRST_ROSTER:
        return Decision.UNVERIFIED
    if trace == WIN and reward is None:
        return Decision.PENNY_VICTORY
    if trace == RESOLUTION and reward is None:
        return Decision.ACADEMY_RESOLUTION
    if trace == GIFT and reward == REWARD:
        return Decision.DRACO_METEOR_GIFT
    if trace == CLEAR and reward == REWARD:
        return Decision.STARFALL_CLEAR
    return Decision.UNVERIFIED
