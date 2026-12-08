"""Read-only Klawf evidence. No contest, ride or gameplay changes."""
from enum import Enum


class Decision(Enum):
    UNVERIFIED = "unverified"
    SOLO_RETREAT = "solo_retreat"
    SECOND_BATTLE_ONLY = "second_battle_only"
    SECOND_WIN_ONLY = "second_win_only"
    CAMP_ONLY = "camp_only"
    DASH_WITNESSED = "dash_witnessed"


RIDERS = {"SCARLET": "KORAIDON", "VIOLET": "MIRAIDON"}
SOLO = ("stony_cliff_klawf_solo_battle", "klawf_retreats")
SECOND = (*SOLO, "klawf_found_again_and_eats_herb",
          "arven_joins_with_shellder", "empowered_klawf_second_battle")
WIN = (*SECOND, "empowered_klawf_defeated")
CAMP = (*WIN, "cave_sweet_herba_mystica", "arven_camp_badge_and_sandwich")
DASH = (*CAMP, "sandwich_shared_with_ride_partner", "dash_notification")
PARTIAL = {SOLO: Decision.SOLO_RETREAT, SECOND: Decision.SECOND_BATTLE_ONLY,
           WIN: Decision.SECOND_WIN_ONLY, CAMP: Decision.CAMP_ONLY}


def compare(*, edition, earlier_titans, trace, fed_rider=None):
    # A source boundary, not a gameplay rule preventing other Titan orders.
    if edition not in RIDERS or type(earlier_titans) is not int or earlier_titans != 0:
        return Decision.UNVERIFIED
    if not isinstance(trace, tuple):
        return Decision.UNVERIFIED
    if trace == DASH and fed_rider == RIDERS[edition]:
        return Decision.DASH_WITNESSED
    if fed_rider is None:
        return PARTIAL.get(trace, Decision.UNVERIFIED)
    return Decision.UNVERIFIED
