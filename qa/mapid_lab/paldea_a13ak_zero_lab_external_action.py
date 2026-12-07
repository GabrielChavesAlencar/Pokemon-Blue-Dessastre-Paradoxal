"""A13ak: typed compare-only source trace at the external Zero Lab panel."""
from dataclasses import dataclass
from enum import Enum

import paldea_a13ae_station_four_console_contract as station

Edition=station.Edition
Place=station.Place
Person=station.landing.e.Person
Carrier=station.landing.e.Carrier
Voice=station.Voice
GROUP=station.landing.e.GROUP


class Surface(Enum):
    OUTDOOR_RADIO="lab_exterior_radio"
    OUTDOOR_PANEL="lab_exterior_control_panel"
    PARTY_PROMPT="partner_prompt"
    GATE_FORECOURT="gate_forecourt"


class Signal(Enum):
    WARNING="professor_warns_after_four_locks"
    PANEL_YES="player_affirms_external_panel"
    ARVEN_REQUEST="arven_requests_edition_partner"
    NEMONA_REFUSAL_REPLY="nemona_responds_to_no_on_partner_prompt"
    PARTNER_YES="player_affirms_partner_prompt"
    PARTNER_PRESENT="partner_present_in_forecourt"
    OUTSIDE_WAIT="waiting_at_gate_not_admitted"


@dataclass(frozen=True)
class Fact:
    place: Place
    surface: Surface
    signal: Signal
    party: frozenset[Person]
    speaker: Person | Voice | None=None
    partner: Carrier | None=None


LAB=Place.ZERO_LAB_EXTERIOR
NO_REPLY=Fact(LAB,Surface.PARTY_PROMPT,Signal.NEMONA_REFUSAL_REPLY,GROUP,Person.NEMONA)


def expected(edition):
    partner=station.landing.e.CARRIER[edition]
    return (
        Fact(LAB,Surface.OUTDOOR_RADIO,Signal.WARNING,GROUP,station.landing.BRIEFING_VOICE[edition]),
        Fact(LAB,Surface.OUTDOOR_PANEL,Signal.PANEL_YES,GROUP,Person.PLAYER),
        Fact(LAB,Surface.PARTY_PROMPT,Signal.ARVEN_REQUEST,GROUP,Person.ARVEN,partner),
        Fact(LAB,Surface.PARTY_PROMPT,Signal.PARTNER_YES,GROUP,Person.PLAYER,partner),
        Fact(LAB,Surface.GATE_FORECOURT,Signal.PARTNER_PRESENT,GROUP,partner=partner),
        Fact(LAB,Surface.GATE_FORECOURT,Signal.OUTSIDE_WAIT,GROUP,partner=partner),
    )


def exact(o,x):
    return (
        type(o) is Fact and type(o.place) is Place and type(o.surface) is Surface and type(o.signal) is Signal
        and type(o.party) is frozenset and all(type(member) is Person for member in o.party)
        and type(o.speaker) is type(x.speaker) and type(o.partner) is type(x.partner) and o==x
    )


@dataclass(frozen=True)
class Comparison:
    """Describes the source recording only. Not a permission, battle flag, or game state."""
    matched_prefix_length: int=0
    partner_no_reply_seen: bool=False
    exterior_panel_affirmed_seen: bool=False
    partner_ready_in_scene_seen: bool=False
    outside_gate_wait_seen: bool=False


def compare(opening=None,edition=None,departure=(),landing=(),prior=(),facts=()):
    if type(edition) is not Edition or type(facts) is not tuple:
        return Comparison()
    # Consume the previous comparator; do not restate or trust caller-provided lock numbers.
    history=station.compare(opening,edition,departure,landing,prior)
    if (not history.matches_source_order or not history.recovered_voice_observed
            or not history.separate_lab_exterior_observed or history.distinct_station_observations!=4):
        return Comparison()
    target=expected(edition)
    i=0
    no=False
    for f in facts:
        if i==3 and exact(f,NO_REPLY):
            if no:
                return Comparison()  # multiple refusal loops are not established by the source trace
            no=True
            continue
        if i>=len(target) or not exact(f,target[i]):
            return Comparison()
        i+=1
    return Comparison(i,no,i>=2,i>=5,i==6)
