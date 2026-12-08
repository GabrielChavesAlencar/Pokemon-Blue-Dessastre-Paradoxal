"""Source-only Violet closure; no real trophies, route switches, or saves."""
from enum import Enum


class Decision(Enum):
    UNVERIFIED = "unverified"
    TITANS_ONLY = "titans_only"
    CLIMB_ONLY = "climb_only"
    RECOVERY_OBSERVED = "recovery_observed"
    LIGHTHOUSE_LAB_VISIT = "lighthouse_lab_visit"
    AREA_ZERO_REQUEST_ONLY = "area_zero_request_only"
    ARVEN_CHALLENGE_ONLY = "arven_challenge_only"
    ARVEN_VICTORY_ONLY = "arven_victory_only"
    ROUTE_CLEAR_MARKER = "route_clear_marker"


TITANS = frozenset(("STONY_CLIFF", "OPEN_SKY", "LURKING_STEEL",
                    "QUAKING_EARTH", "FALSE_DRAGON"))
CLIMB = ("climb_notice_after_titan_sandwich",)
RECOVERY = (*CLIMB, "arven_shares_sandwich_with_mabosstiff", "mabosstiff_stands_and_walks")
LAB = (*RECOVERY, "turo_calls_about_poco_path_lighthouse_lab",
       "player_meets_arven_outside_lighthouse_lab", "arven_opens_lighthouse_lab")
REQUEST = (*LAB, "turo_requests_area_zero_visit_by_video")
CHALLENGE = (*REQUEST, "arven_proposes_readiness_battle", "arven_challenge_outside_lab")
VICTORY = (*CHALLENGE, "arven_defeated")
CLEAR = (*VICTORY, "arven_requests_more_allies_for_area_zero", "path_of_legends_complete_marker")
STATES = (((), Decision.TITANS_ONLY), (CLIMB, Decision.CLIMB_ONLY),
          (RECOVERY, Decision.RECOVERY_OBSERVED), (LAB, Decision.LIGHTHOUSE_LAB_VISIT),
          (REQUEST, Decision.AREA_ZERO_REQUEST_ONLY), (CHALLENGE, Decision.ARVEN_CHALLENGE_ONLY),
          (VICTORY, Decision.ARVEN_VICTORY_ONLY), (CLEAR, Decision.ROUTE_CLEAR_MARKER))


def compare(*, edition, completed_titans, trace):
    if edition != "VIOLET" or not isinstance(completed_titans, tuple):
        return Decision.UNVERIFIED
    if len(completed_titans) != len(TITANS) or not all(isinstance(t, str) for t in completed_titans):
        return Decision.UNVERIFIED
    if frozenset(completed_titans) != TITANS:
        return Decision.UNVERIFIED
    return next((result for expected, result in STATES if trace == expected),
                Decision.UNVERIFIED)
