"""Detached evidence only: three battles plus the distinct Climb notice."""
from enum import Enum


class Decision(Enum):
    UNVERIFIED = "unverified"
    CALL_ONLY = "call_only"
    DONDOZO_SOLO_ONLY = "dondozo_solo_only"
    DONDOZO_PARTNER_WIN_ONLY = "dondozo_partner_win_only"
    TITAN_TATSUGIRI_WIN_ONLY = "titan_tatsugiri_win_only"
    CAMP_ONLY = "camp_only"
    CLIMB_NOTICE = "climb_notice"


RIDERS = {"SCARLET": "KORAIDON", "VIOLET": "MIRAIDON"}
CALL = ("specific_tatsugiri_titan_call", "player_addresses_calling_tatsugiri")
SOLO = (*CALL, "dondozo_appears_first_solo_fight", "dondozo_retreats")
PAIR = (*SOLO, "dondozo_found_again_and_eats_herb",
        "arven_joins_empowered_dondozo_fight", "second_dondozo_defeated")
THIRD = (*PAIR, "titan_tatsugiri_next_battle", "titan_tatsugiri_defeated")
CAMP = (*THIRD, "spicy_herba_found", "arven_prepares_sandwich")
CLIMB = (*CAMP, "sandwich_shared_with_ride_partner", "climb_notice")
PARTIAL = ((CALL, Decision.CALL_ONLY), (SOLO, Decision.DONDOZO_SOLO_ONLY),
           (PAIR, Decision.DONDOZO_PARTNER_WIN_ONLY), (THIRD, Decision.TITAN_TATSUGIRI_WIN_ONLY),
           (CAMP, Decision.CAMP_ONLY))


def compare(*, edition, trace, fed_rider=None):
    if edition not in RIDERS:
        return Decision.UNVERIFIED
    if trace == CLIMB and fed_rider == RIDERS[edition]:
        return Decision.CLIMB_NOTICE
    if fed_rider is not None:
        return Decision.UNVERIFIED
    return next((result for expected, result in PARTIAL if trace == expected), Decision.UNVERIFIED)
