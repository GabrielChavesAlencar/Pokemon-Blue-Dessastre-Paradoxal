"""Witnessed narration around the invitation; not the original runtime gate."""
from enum import Enum, auto


class Decision(Enum):
    UNVERIFIED = auto()
    RECRUITMENT_ONLY = auto()
    PHONE_INVITATION = auto()
    LIGHTHOUSE_INVITATION = auto()


LEGENDS, VICTORY, STARFALL = "PATH_OF_LEGENDS", "VICTORY_ROAD", "STARFALL_STREET"
PARTIAL = ("arven_loses_at_lighthouse", "arven_asks_to_find_two_more_allies",
           "path_of_legends_clear_card")
STARFALL_PHONE = ("starfall_street_clear_card", "arven_calls_using_rotom_phone",
                  "arven_mentions_two_allies", "arven_invites_player_to_zero_gate")
VICTORY_PHONE = ("victory_road_clear_card", "arven_calls_using_rotom_phone",
                 "arven_invites_player_to_zero_gate")
LIGHTHOUSE = ("arven_loses_at_lighthouse", "arven_recognizes_allies_are_available",
              "arven_invites_player_to_zero_gate", "path_of_legends_clear_card")

# Documented snapshots only. "finished_before" is not an order of the other routes.
_CASES = {
    ("VIOLET", frozenset(), LEGENDS, PARTIAL, None): Decision.RECRUITMENT_ONLY,
    ("VIOLET", frozenset((LEGENDS, VICTORY)), STARFALL, STARFALL_PHONE, "ZERO_GATE"): Decision.PHONE_INVITATION,
    ("VIOLET", frozenset((LEGENDS, STARFALL)), VICTORY, VICTORY_PHONE, "ZERO_GATE"): Decision.PHONE_INVITATION,
    ("VIOLET", frozenset((VICTORY, STARFALL)), LEGENDS, LIGHTHOUSE, "ZERO_GATE"): Decision.LIGHTHOUSE_INVITATION,
    ("SCARLET", frozenset((VICTORY, STARFALL)), LEGENDS, LIGHTHOUSE, "ZERO_GATE"): Decision.LIGHTHOUSE_INVITATION,
}


def compare(*, edition, finished_before, closing, trace, destination=None):
    if type(finished_before) is not frozenset or type(trace) is not tuple:
        return Decision.UNVERIFIED
    return _CASES.get((edition, finished_before, closing, trace, destination), Decision.UNVERIFIED)
