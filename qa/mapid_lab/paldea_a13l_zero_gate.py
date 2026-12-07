"""Original Paldea arc closures and Zero Gate arrival, with no live gate or story state."""
from dataclasses import dataclass, replace
from enum import Enum


class Titan(Enum):
    STONY_CLIFF="stony_cliff"
    OPEN_SKY="open_sky"
    LURKING_STEEL="lurking_steel"
    QUAKING_EARTH="quaking_earth"
    FALSE_DRAGON="false_dragon"


class Squad(Enum):
    DARK="dark"
    FIRE="fire"
    POISON="poison"
    FAIRY="fairy"
    FIGHTING="fighting"


class Arc(Enum):
    VICTORY="victory_road"
    LEGENDS="path_of_legends"
    STARFALL="starfall_street"


class Scope(Enum):
    PALDEA_BASE_GAME="paldea_base_game"
    OUT_OF_REGION="region_outside_paldea"
    KITAKAMI="kitakami"
    POSTGAME="postgame"


class Source(Enum):
    LEAGUE="paldea:champion_assessment"
    TITAN="paldea:five_titans"
    SQUAD="paldea:five_star_squads"
    VICTORY_CLOSE="paldea:mesagoza_final_rival_scene"
    LEGENDS_CLOSE="paldea:poco_lighthouse_final_scene"
    STARFALL_CLOSE="paldea:academy_final_story_scene"
    INVITATION="paldea:post_three_arc_phone_call"
    ZERO_GATE="paldea:zero_gate_arrival"


class Signal(Enum):
    LOCAL_LEAGUE_CLEARED="local_league_cleared"
    TITAN_SCENE_COMPLETE="titan_scene_complete"
    SQUAD_SCENE_COMPLETE="squad_scene_complete"
    VICTORY_END_CARD="victory_road_end_card"
    LEGENDS_END_CARD="path_of_legends_end_card"
    STARFALL_END_CARD="starfall_street_end_card"
    INVITATION_WITNESSED="invitation_witnessed"
    THE_WAY_HOME_OPENS_AT_GATE="the_way_home_opening_witnessed"
    BATTLE_WON_UNVERIFIED_CLOSURE="won_battle_without_final_story_proof"


@dataclass(frozen=True)
class Receipt:
    scope: Scope
    source: Source
    signal: Signal
    identity: Titan | Squad | None=None


@dataclass(frozen=True)
class Ledger:
    league: bool=False
    titans: frozenset[Titan]=frozenset()
    squads: frozenset[Squad]=frozenset()
    arcs: frozenset[Arc]=frozenset()
    invitation: bool=False
    opening_seen: bool=False

    def __post_init__(self):
        if (any(type(v) is not bool for v in (self.league,self.invitation,self.opening_seen))
                or any(type(v) is not frozenset for v in (self.titans,self.squads,self.arcs))
                or not self.titans<=frozenset(Titan) or not self.squads<=frozenset(Squad)
                or not self.arcs<=frozenset(Arc)):
            raise TypeError("malformed Paldea source ledger")
        if (Arc.VICTORY in self.arcs and not self.league
                or Arc.LEGENDS in self.arcs and self.titans!=frozenset(Titan)
                or Arc.STARFALL in self.arcs and self.squads!=frozenset(Squad)
                or self.invitation and self.arcs!=frozenset(Arc)
                or self.opening_seen and not self.invitation):
            raise ValueError("Paldea evidence cannot skip an arc prerequisite")


def _record(state,field,identity):
    if identity in getattr(state,field):
        return state
    return replace(state,**{field:getattr(state,field)|{identity}})


def apply(state,receipt):
    """Pure ordering proof only. Returns an immutable receipt transcript, no game action."""
    if type(receipt) is not Receipt or receipt.scope is not Scope.PALDEA_BASE_GAME or state.opening_seen:
        return state
    s,p,x=receipt.source,receipt.signal,receipt.identity
    if (s,p)==(Source.TITAN,Signal.TITAN_SCENE_COMPLETE) and type(x) is Titan:
        return _record(state,"titans",x)
    if (s,p)==(Source.SQUAD,Signal.SQUAD_SCENE_COMPLETE) and type(x) is Squad:
        return _record(state,"squads",x)
    if x is not None:
        return state
    if (s,p)==(Source.LEAGUE,Signal.LOCAL_LEAGUE_CLEARED) and not state.league:
        return replace(state,league=True)
    if (s,p)==(Source.VICTORY_CLOSE,Signal.VICTORY_END_CARD) and state.league:
        return _record(state,"arcs",Arc.VICTORY)
    if (s,p)==(Source.LEGENDS_CLOSE,Signal.LEGENDS_END_CARD) and state.titans==frozenset(Titan):
        return _record(state,"arcs",Arc.LEGENDS)
    if (s,p)==(Source.STARFALL_CLOSE,Signal.STARFALL_END_CARD) and state.squads==frozenset(Squad):
        return _record(state,"arcs",Arc.STARFALL)
    if (s,p)==(Source.INVITATION,Signal.INVITATION_WITNESSED) and state.arcs==frozenset(Arc) and not state.invitation:
        return replace(state,invitation=True)
    if (s,p)==(Source.ZERO_GATE,Signal.THE_WAY_HOME_OPENS_AT_GATE) and state.invitation:
        return replace(state,opening_seen=True)
    return state


def verified_arc_tokens(state):
    """Token names align with the existing independent variant proof; no state is modified."""
    return frozenset(f.value for f in state.arcs)
