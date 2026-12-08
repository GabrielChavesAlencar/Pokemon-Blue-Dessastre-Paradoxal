"""Scope a witnessed fifth-base handoff, without unlocking or closing a campaign."""
from enum import Enum


class Decision(Enum):
    UNVERIFIED = "unverified"
    FIVE_BASES_ONLY = "five_bases_only"
    CALL = "call"
    PHONE_REWARDS = "phone_rewards"
    SUPPLIES = "supplies"
    NIGHT_INVITATION = "night_invitation"


SQUADS = frozenset(("SEGIN", "SCHEDAR", "NAVI", "RUCHBAH", "CAPH"))
ORDERS = {
    ("SEGIN", "SCHEDAR", "NAVI", "RUCHBAH", "CAPH"),
    ("SCHEDAR", "NAVI", "RUCHBAH", "CAPH", "SEGIN"),
}
CALL = ("outside_fifth_base", "cassiopeia_calls_and_confirms_five_bosses")
PHONE = (*CALL, "cassiopeia_phone_lp_and_recipe_update")
SUPPLIES = (*PHONE, "clive_delivers_bonus_materials")
INVITE = (*SUPPLIES, "cassiopeia_reveals_self_as_big_boss",
          "cassiopeia_invites_player_and_clive_to_academy_schoolyard_after_dark")
REWARD = ("CASSIOPEIA", 20000, "NEW_CRAFTABLE_TM_RECIPES_REPORTED")
SUPPLY = ("CLIVE", "TM_CRAFTING_MATERIALS")
APPOINTMENT = ("ACADEMY_SCHOOLYARD", "AFTER_DARK", ("PLAYER", "CLIVE"))


def compare(*, edition, boss_wins, fifth_base, trace, reward=None,
            supplies=None, appointment=None):
    if (edition != "VIOLET" or type(boss_wins) is not tuple or len(boss_wins) != 5
            or not all(x in SQUADS for x in boss_wins) or len(set(boss_wins)) != 5
            or boss_wins not in ORDERS or boss_wins[-1] != fifth_base):
        return Decision.UNVERIFIED
    if reward is None and supplies is None and appointment is None:
        if trace == ():
            return Decision.FIVE_BASES_ONLY
        if trace == CALL:
            return Decision.CALL
    if reward != REWARD or type(reward[1]) is not int:
        return Decision.UNVERIFIED
    if trace == PHONE and supplies is None and appointment is None:
        return Decision.PHONE_REWARDS
    if supplies != SUPPLY:
        return Decision.UNVERIFIED
    if trace == SUPPLIES and appointment is None:
        return Decision.SUPPLIES
    if trace == INVITE and appointment == APPOINTMENT:
        return Decision.NIGHT_INVITATION
    return Decision.UNVERIFIED
