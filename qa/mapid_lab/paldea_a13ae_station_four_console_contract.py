"""Pure source-observation contract for Research Station 4; no runtime objects."""
from dataclasses import dataclass, replace
from enum import Enum

import paldea_a13o_area_zero_landing as landing

Edition=landing.e.Edition
Voice=landing.Voice


class Place(Enum):
    STATION_ONE="station_1"
    STATION_TWO="station_2"
    STATION_THREE="station_3"
    STATION_FOUR="station_4"
    ZERO_GATE="zero_gate"
    ZERO_LAB_EXTERIOR="zero_lab_exterior"


class Target(Enum):
    CENTRAL_PANEL="central_panel"
    REAR_PANEL="rear_panel"
    RECOVERED_REPORT="recovered_report"
    REST="optional_rest"
    LAB_EXTERIOR_PANEL="lab_exterior_panel"


class Signal(Enum):
    LOCK_DISABLED_SEEN="lock_disabled_seen"
    CONFIRMED_DISABLED_SEEN="affirmative_rear_panel_and_lock_disabled_seen"
    DECLINE="decline"
    FOUR_LOCKS_REPORTED="four_locks_reported"
    REST_OPTION_SEEN="optional_rest_seen"
    LAB_APPROACH_SEEN="separate_exterior_approach_seen"


@dataclass(frozen=True)
class Observation:
    place: Place
    target: Target
    signal: Signal
    voice: Voice | None=None


PRIOR=tuple(Observation(p,Target.CENTRAL_PANEL,Signal.LOCK_DISABLED_SEEN) for p in (
    Place.STATION_ONE,Place.STATION_TWO,Place.STATION_THREE))
FOURTH=Observation(Place.STATION_FOUR,Target.REAR_PANEL,Signal.CONFIRMED_DISABLED_SEEN)
DECLINE=replace(FOURTH,signal=Signal.DECLINE)
REST=Observation(Place.STATION_FOUR,Target.REST,Signal.REST_OPTION_SEEN)
LAB=Observation(Place.ZERO_LAB_EXTERIOR,Target.LAB_EXTERIOR_PANEL,Signal.LAB_APPROACH_SEEN)


def recovered_voice(edition):
    return Observation(Place.STATION_FOUR,Target.RECOVERED_REPORT,Signal.FOUR_LOCKS_REPORTED,
                       landing.BRIEFING_VOICE[edition])


def exact(observed,wanted):
    return (type(observed) is Observation and type(observed.place) is Place and type(observed.target) is Target
            and type(observed.signal) is Signal and type(observed.voice) is type(wanted.voice) and observed==wanted)


@dataclass(frozen=True)
class Comparison:
    """A result about source trace ordering, not unlock authorization or a gameplay flag."""
    matches_source_order: bool=False
    optional_rest_observed: bool=False
    distinct_station_observations: int=0
    recovered_voice_observed: bool=False
    separate_lab_exterior_observed: bool=False


def compare(opening=None,edition=None,departure=(),arrival=(),observations=()):
    if type(edition) is not Edition or type(observations) is not tuple or not landing.source_foot_approach_only(
            opening,edition,departure,arrival):
        return Comparison()
    wanted=(*PRIOR,FOURTH,recovered_voice(edition),LAB)
    index=0
    rest_seen=False
    for obs in observations:
        if 3<=index<=5 and exact(obs,REST):
            rest_seen=True
            continue
        if index==3 and exact(obs,DECLINE):
            continue
        if index>=len(wanted) or not exact(obs,wanted[index]):
            return Comparison()
        index+=1
    return Comparison(index>=5,rest_seen,min(index,4),index>=5,index==6)
