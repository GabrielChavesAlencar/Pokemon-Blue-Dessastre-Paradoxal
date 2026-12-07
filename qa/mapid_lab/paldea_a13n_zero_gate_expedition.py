"""Original game's first Zero Gate departure receipts. This never moves an actor."""
from dataclasses import dataclass, replace
from enum import Enum, IntEnum

import paldea_a13l_zero_gate as gate


class Edition(Enum):
    SCARLET="scarlet"
    VIOLET="violet"


class Carrier(Enum):
    KORAIDON="koraidon"
    MIRAIDON="miraidon"


class Person(Enum):
    PLAYER="player"
    ARVEN="arven"
    NEMONA="nemona"
    PENNY="penny"


class Phase(IntEnum):
    OPENING_WITNESSED=0
    GROUP_WITNESSED=1
    LOWER_EXIT_WITNESSED=2
    READY_WITNESSED=3
    FOUR_ABOARD_WITNESSED=4
    DEPARTURE_WITNESSED=5


class Place(Enum):
    INDOOR_REUNION="zero_gate:indoor_reunion"
    ELEVATOR_TO_EXIT="zero_gate:elevator_to_lower_exit"
    EXIT_PROMPT="zero_gate:readiness_prompt"
    LEDGE_BOARDING="zero_gate:first_group_boarding"
    DEPARTURE_SCENE="zero_gate:first_scripted_descent_scene"
    EXTERIOR="zero_gate:outer_approach"
    FIELD_MOVEMENT="paldea:field_movement"
    POSTGAME="area_zero:postgame_return"


class Signal(Enum):
    PARTY_PRESENT="party_present"
    REACHED_AFTER_ELEVATOR="reached_after_elevator"
    READY_YES="ready_yes"
    READY_NO="ready_no"
    BOARDING_WITNESSED="boarding_witnessed"
    SCENE_DEPARTURE_WITNESSED="scene_departure_witnessed"
    FIELD_GLIDE="field_glide"
    FIELD_RIDE="field_ride"


GROUP=frozenset(Person)
CARRIER={Edition.SCARLET:Carrier.KORAIDON,Edition.VIOLET:Carrier.MIRAIDON}
ORDER=(
    (Place.INDOOR_REUNION,Signal.PARTY_PRESENT),
    (Place.ELEVATOR_TO_EXIT,Signal.REACHED_AFTER_ELEVATOR),
    (Place.EXIT_PROMPT,Signal.READY_YES),
    (Place.LEDGE_BOARDING,Signal.BOARDING_WITNESSED),
    (Place.DEPARTURE_SCENE,Signal.SCENE_DEPARTURE_WITNESSED),
)


@dataclass(frozen=True)
class Witness:
    place: Place
    signal: Signal
    people: frozenset[Person]=frozenset()
    carrier: Carrier | None=None


@dataclass(frozen=True)
class Record:
    opening: gate.Ledger
    edition: Edition
    phase: Phase=Phase.OPENING_WITNESSED

    def __post_init__(self):
        if type(self.opening) is not gate.Ledger or type(self.edition) is not Edition or type(self.phase) is not Phase:
            raise TypeError("invalid expedition source proof")
        if not self.opening.opening_seen:
            raise ValueError("missing three arcs, invitation and opening at Zero Gate")


def audit_opening(opening,edition):
    if type(opening) is not gate.Ledger or type(edition) is not Edition or not opening.opening_seen:
        return None
    return Record(opening,edition)


def apply(r,w):
    """Record observed source facts only; there is no transport/phase/flight engine."""
    if (type(r) is not Record or type(w) is not Witness or type(w.people) is not frozenset
            or r.phase is Phase.DEPARTURE_WITNESSED or (w.place,w.signal)!=ORDER[r.phase]):
        return r
    if any(type(p) is not Person for p in w.people):
        return r
    if r.phase is Phase.OPENING_WITNESSED:
        if w.people!=GROUP or w.carrier is not None:
            return r
    elif r.phase in (Phase.LOWER_EXIT_WITNESSED,Phase.GROUP_WITNESSED):
        if w.people or w.carrier is not None:
            return r
    elif r.phase in (Phase.READY_WITNESSED,Phase.FOUR_ABOARD_WITNESSED):
        if w.people!=GROUP or w.carrier is not CARRIER[r.edition]:
            return r
    return replace(r,phase=Phase(r.phase+1))


def source_first_departure_seen(r):
    """Never a landing, a general traversal ability or a gameplay result."""
    return type(r) is Record and r.phase is Phase.DEPARTURE_WITNESSED
