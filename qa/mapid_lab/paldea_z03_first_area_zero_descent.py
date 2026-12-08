"""Witnessed stop points for the first Violet descent; not game movement."""
from enum import Enum, auto
import paldea_z02_zero_gate_first_entrance as lobby


class Decision(Enum):
    UNVERIFIED = auto()
    LOWER_GATE = auto()
    GROUP_GLIDE = auto()
    FIRST_GROUND_ARRIVAL = auto()


LOWER = ("turo_addresses_group_in_lobby", "group_takes_elevator_to_lower_room",
         "turo_opens_descent_gate")
GLIDE = (*LOWER, "all_four_board_miraidon", "group_glides_into_area_zero")
ARRIVAL = (*GLIDE, "group_reaches_ground_in_area_zero", "miraidon_returns_to_ball")
GLIDE_PARTY = ("MIRAIDON", lobby.PARTY)


def compare(*, prior, trace, flight=None, destination=None):
    if lobby.compare(**prior) is not lobby.Decision.FIRST_LOBBY:
        return Decision.UNVERIFIED
    if trace == LOWER and flight is None and destination is None:
        return Decision.LOWER_GATE
    if flight != GLIDE_PARTY or type(flight[1]) is not frozenset:
        return Decision.UNVERIFIED
    if trace == GLIDE and destination is None:
        return Decision.GROUP_GLIDE
    if trace == ARRIVAL and destination == "AREA_ZERO_GROUND":
        return Decision.FIRST_GROUND_ARRIVAL
    return Decision.UNVERIFIED
