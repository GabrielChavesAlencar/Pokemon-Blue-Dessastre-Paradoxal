"""A13al: observe original forecourt order only; no encounter or native mechanics."""
from dataclasses import dataclass
from enum import Enum

import paldea_a13ak_zero_lab_external_action as external

Edition,Place,Person,Carrier,GROUP=external.Edition,external.Place,external.Person,external.Carrier,external.GROUP
LAB=external.LAB


class Beat(Enum):
    OTHER_ARRIVES="rival_of_same_species_arrives"
    OTHER_ENTERS="rival_moves_inside"
    PLAYER_PARTNER_FEAR_NOTED="player_partner_fear_noted"
    ESCAPING_GROUP="paradox_group_surrounds_party"
    ARVEN_HANDOFF="arven_asks_player_and_partner_to_continue"


class Species(Enum):
    GREAT_TUSK="great_tusk"
    BRUTE_BONNET="brute_bonnet"
    FLUTTER_MANE="flutter_mane"
    IRON_TREADS="iron_treads"
    IRON_HANDS="iron_hands"
    IRON_JUGULIS="iron_jugulis"
    LYCANROC="lycanroc"
    UMBREON="umbreon"
    MABOSSTIFF="mabosstiff"


class Outcome(Enum):
    WIN_OBSERVED="win_observed"
    LOSS_REPORTED="loss_reported"
    NOT_ESTABLISHED="outcome_not_established"


@dataclass(frozen=True)
class Scene:
    place: Place
    beat: Beat
    party: frozenset[Person] | None=None
    rival_species: Carrier | None=None
    player_partner_species: Carrier | None=None
    speaker: Person | None=None


@dataclass(frozen=True)
class Round:
    place: Place
    ally: Person
    ally_lead: Species
    escaping_opponent: Species
    opponent_level: int
    outcome: Outcome


ALLY_ORDER=((Person.NEMONA,Species.LYCANROC),(Person.PENNY,Species.UMBREON),(Person.ARVEN,Species.MABOSSTIFF))
OPPONENTS={
    Edition.SCARLET:(Species.GREAT_TUSK,Species.BRUTE_BONNET,Species.FLUTTER_MANE),
    Edition.VIOLET:(Species.IRON_TREADS,Species.IRON_HANDS,Species.IRON_JUGULIS),
}


def scene_order(edition):
    mon=external.station.landing.e.CARRIER[edition]
    return (
        Scene(LAB,Beat.OTHER_ARRIVES,GROUP,rival_species=mon),
        Scene(LAB,Beat.OTHER_ENTERS,rival_species=mon),
        Scene(LAB,Beat.PLAYER_PARTNER_FEAR_NOTED,player_partner_species=mon,speaker=Person.PENNY),
        Scene(LAB,Beat.ESCAPING_GROUP,GROUP),
    )


def expected_rounds(edition):
    return tuple(Round(LAB,person,lead,foe,64,Outcome.WIN_OBSERVED)
                 for (person,lead),foe in zip(ALLY_ORDER,OPPONENTS[edition]))


def handoff(edition):
    return Scene(LAB,Beat.ARVEN_HANDOFF,player_partner_species=external.station.landing.e.CARRIER[edition],
                 speaker=Person.ARVEN)


def scene_exact(o,w):
    return (
        type(o) is Scene and type(o.place) is Place and type(o.beat) is Beat
        and type(o.party) is type(w.party) and (o.party is None or all(type(p) is Person for p in o.party))
        and type(o.rival_species) is type(w.rival_species)
        and type(o.player_partner_species) is type(w.player_partner_species)
        and type(o.speaker) is type(w.speaker) and o==w
    )


def round_exact(o,w):
    return (
        type(o) is Round and type(o.place) is Place and type(o.ally) is Person
        and type(o.ally_lead) is Species and type(o.escaping_opponent) is Species
        and type(o.opponent_level) is int and type(o.outcome) is Outcome
        and (o.place,o.ally,o.ally_lead,o.escaping_opponent,o.opponent_level)==(
            w.place,w.ally,w.ally_lead,w.escaping_opponent,w.opponent_level)
    )


@dataclass(frozen=True)
class Comparison:
    exact_scene_prefix: int=0
    rounds_won_observed: int=0
    outcome_unconfirmed: bool=False
    arven_handoff_observed: bool=False


def compare(opening=None,edition=None,departure=(),landing=(),stations=(),gate_trace=(),conflict=()):
    if type(edition) is not Edition or type(conflict) is not tuple or not external.compare(
            opening,edition,departure,landing,stations,gate_trace).outside_gate_wait_seen:
        return Comparison()
    scenes=scene_order(edition)
    rounds=expected_rounds(edition)
    seen,wins=0,0
    for idx,obs in enumerate(conflict):
        if seen<len(scenes):
            if not scene_exact(obs,scenes[seen]):
                return Comparison()
            seen+=1
            continue
        if wins<len(rounds):
            if not round_exact(obs,rounds[wins]):
                return Comparison()
            if obs.outcome is not Outcome.WIN_OBSERVED:
                # No prescribed blackout, retry or battle continuation; mere failure to certify a win.
                return Comparison(seen,wins,True,False) if idx==len(conflict)-1 else Comparison()
            wins+=1
            continue
        if idx!=len(conflict)-1 or not scene_exact(obs,handoff(edition)):
            return Comparison()
        return Comparison(seen,wins,False,True)
    return Comparison(seen,wins)
