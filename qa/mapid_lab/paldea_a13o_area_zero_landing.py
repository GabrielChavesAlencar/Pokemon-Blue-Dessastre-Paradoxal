"""Reference acceptance for the first landing, not a runtime map producer."""
from dataclasses import dataclass
from enum import Enum

import paldea_a13n_zero_gate_expedition as e


class Milestone(Enum):
    GROUP_DOWN = "scene_arrival"
    CARRIER_WITHDRAWS = "partner_returns_to_ball"
    NEMONA_REJOINS = "nemona_returns_to_group"
    RADIO_BRIEFING = "radio_biometrics_and_four_locks"


class Place(Enum):
    LANDING = "area_zero:story_landing"
    SURFACE = "area_zero:first_footpath"
    STATION = "area_zero:station_1"
    POSTGAME = "area_zero:postgame"


class Voice(Enum):
    SADA = "sada"
    TURO = "turo"


@dataclass(frozen=True)
class Fact:
    target: Place
    milestone: Milestone
    people: frozenset[e.Person]
    carrier: e.Carrier | None = None
    voice: Voice | None = None
    requested_locks: int | None = None


ON_GROUND = e.GROUP - {e.Person.NEMONA}
BRIEFING_VOICE = {e.Edition.SCARLET: Voice.SADA, e.Edition.VIOLET: Voice.TURO}


def expected_landing(edition):
    """Expected facts, not producers. Neither the landing frames nor events are emitted."""
    if type(edition) is not e.Edition:
        raise ValueError("unknown edition")
    return (
        Fact(Place.LANDING, Milestone.GROUP_DOWN, e.GROUP, e.CARRIER[edition]),
        Fact(Place.LANDING, Milestone.CARRIER_WITHDRAWS, ON_GROUND, e.CARRIER[edition]),
        Fact(Place.LANDING, Milestone.NEMONA_REJOINS, e.GROUP),
        Fact(Place.LANDING, Milestone.RADIO_BRIEFING, e.GROUP, voice=BRIEFING_VOICE[edition], requested_locks=4),
    )


def _exact_fact(observed, expected):
    return (
        type(observed) is Fact
        and type(observed.people) is frozenset
        and all(type(p) is e.Person for p in observed.people)
        and type(observed.requested_locks) is type(expected.requested_locks)
        and observed == expected
    )


def source_foot_approach_only(opening, edition, departure_facts, landing_facts):
    """Verify ordered source observations in one trace.

    Success supports a footpath handoff only. No control, warp, ride, heal,
    unlocked station or actual party state is returned.
    """
    record = e.audit_opening(opening, edition)
    if record is None or type(departure_facts) is not tuple or len(departure_facts) != len(e.ORDER):
        return False
    for fact in departure_facts:
        next_record = e.apply(record, fact)
        if next_record is record:
            return False
        record = next_record
    if not e.source_first_departure_seen(record) or type(landing_facts) is not tuple:
        return False
    expected = expected_landing(edition)
    return len(landing_facts) == len(expected) and all(
        _exact_fact(a, b) for a, b in zip(landing_facts, expected)
    )
