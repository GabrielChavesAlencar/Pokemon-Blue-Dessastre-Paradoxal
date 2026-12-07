"""Pure Artazon gym-test gate. No NPCs, geographic IDs, battle engine or rewards."""
from dataclasses import dataclass, replace
from enum import Enum
import re

REQUIRED_FOLLOWERS=10
# Opaque source-local labels. These are not native events or canon placements.
LABEL=re.compile(r"[a-z][a-z0-9_]{0,31}\Z")


class Phase(Enum):
    UNREGISTERED="unregistered"
    REGISTERED="registered"
    SEARCHING="searching"
    RETURNED_AT_LAWN="returned_at_lawn"
    REPORTED_AT_GYM="reported_at_gym"


class Context(Enum):
    GYM_REQUEST="artazon:initial_gym_desk"
    LAWN_START="artazon:lawn_start"
    ARTAZON_SEARCH="artazon:search_area"
    LAWN_FINISH="artazon:lawn_staff_finish"
    GYM_REPORT="artazon:later_gym_desk"
    OTHER="outside_artazon"


class Outcome(Enum):
    FOLLOWER_CONFIRMED="follower_confirmed"
    SEEN="seen"
    FLED="fled"
    WON_BATTLE_WITHOUT_FOLLOWER_PROOF="won_battle_unverified_join"
    LOST_BATTLE="lost_battle"


def valid_label(label):
    return type(label) is str and LABEL.fullmatch(label) is not None


@dataclass(frozen=True)
class State:
    phase: Phase=Phase.UNREGISTERED
    followers: frozenset[str]=frozenset()

    def __post_init__(self):
        if type(self.phase) is not Phase or type(self.followers) is not frozenset:
            raise TypeError("invalid Artazon proof state")
        count=len(self.followers)
        if (any(not valid_label(x) for x in self.followers) or count>REQUIRED_FOLLOWERS
                or self.phase in (Phase.UNREGISTERED,Phase.REGISTERED) and count
                or self.phase in (Phase.RETURNED_AT_LAWN,Phase.REPORTED_AT_GYM) and count!=REQUIRED_FOLLOWERS):
            raise ValueError("invalid Artazon proof state")


@dataclass(frozen=True)
class FollowerReceipt:
    source_label: str
    outcome: Outcome


def register(state,at):
    if state.phase is Phase.UNREGISTERED and at is Context.GYM_REQUEST:
        return replace(state,phase=Phase.REGISTERED)
    return state


def start_at_lawn(state,at,*,ready):
    if state.phase is Phase.REGISTERED and at is Context.LAWN_START and ready is True:
        return replace(state,phase=Phase.SEARCHING)
    return state


def record_follower(state,at,receipt):
    if (state.phase is Phase.SEARCHING and at is Context.ARTAZON_SEARCH
            and type(receipt) is FollowerReceipt and valid_label(receipt.source_label)
            and receipt.outcome is Outcome.FOLLOWER_CONFIRMED
            and len(state.followers)<REQUIRED_FOLLOWERS
            and receipt.source_label not in state.followers):
        return replace(state,followers=state.followers|{receipt.source_label})
    return state


def return_at_lawn(state,at,*,staff_acknowledged):
    if (state.phase is Phase.SEARCHING and at is Context.LAWN_FINISH
            and len(state.followers)==REQUIRED_FOLLOWERS and staff_acknowledged is True):
        return replace(state,phase=Phase.RETURNED_AT_LAWN)
    return state


def report_at_gym(state,at):
    if state.phase is Phase.RETURNED_AT_LAWN and at is Context.GYM_REPORT:
        return replace(state,phase=Phase.REPORTED_AT_GYM)
    return state


def reception_allows_request(state):
    """A completed report is eligibility only. Does not request or start the battle."""
    return state.phase is Phase.REPORTED_AT_GYM
