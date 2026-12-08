"""Classify the witnessed first-base Segin payout, not live reward behavior."""
from enum import Enum

import paldea_s02_giacomo_first_victory as giacomo


class Decision(Enum):
    UNVERIFIED = "unverified"
    CALL_WITNESSED = "call_witnessed"
    PHONE_REWARD_WITNESSED = "phone_reward_witnessed"
    MATERIALS_WITNESSED = "materials_witnessed"


CALL = ("clive_talks_with_giacomo_after_tm", "later_outside_segin",
        "cassiopeia_phone_call")
PHONE = (*CALL, "cassiopeia_transfers_lp", "new_tm_recipes_announced")
COMPLETE = (*PHONE, "penny_as_supply_unit_gives_tm_materials")
PHONE_REWARD = ("CASSIOPEIA_PHONE", "LP", 5000)
MATERIALS = ("PENNY_SUPPLY_UNIT", "TM_CRAFTING_MATERIALS")


def compare(*, prior, bases_cleared, trace, phone_reward=None, supplies=None):
    # The numeric LP and dialogue belong to this witnessed first-base order,
    # not to Segin in every possible order. Clive is not a reward giver.
    if (type(bases_cleared) is not int or bases_cleared != 1
            or giacomo.compare(**prior) is not giacomo.Decision.BOSS_AWARDS_WITNESSED):
        return Decision.UNVERIFIED
    if trace == CALL and phone_reward is None and supplies is None:
        return Decision.CALL_WITNESSED
    if phone_reward != PHONE_REWARD or type(phone_reward[2]) is not int:
        return Decision.UNVERIFIED
    if trace == PHONE and supplies is None:
        return Decision.PHONE_REWARD_WITNESSED
    if trace == COMPLETE and supplies == MATERIALS:
        return Decision.MATERIALS_WITNESSED
    return Decision.UNVERIFIED
