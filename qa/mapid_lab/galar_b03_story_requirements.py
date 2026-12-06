"""QA-only evidence requirements for the sealed Galar B03 story. Not a runtime hook."""
from dataclasses import dataclass
import json

from galar_b03_sealed_topology import PLAN

PROBE = "galar-b03-synthetic-contract-only"
MARKER = "MAPID_GALAR_B03_STORY_REQUIREMENTS_SOURCE_OK"


@dataclass(frozen=True)
class Stage:
    name: str
    # Actor labels are prose source keys, never RPG Maker or trainer type IDs.
    witness: tuple
    place: str
    map_context: int | None
    kind: str
    outcome: str


STAGES = (
    Stage("opening_ceremony",("gym_challenge_ceremony",),"motostoke_stadium_unresolved",None,"scene","complete"),
    Stage("hop_west_victory",("Hop",),"motostoke_west_gate",7002,"battle","win"),
    Stage("bede_mine_victory",("Bede",),"first_mine_north_approach",7026,"battle","win"),
    Stage("r04_arrival",(),"first_mine_to_route_04",7014,"transition","arrived"),
    Stage("milo_wooloo_scene",("Milo","Wooloo"),"route_04_turffield_approach",7014,"scene","complete"),
    Stage("turffield_arrival",(),"route_04_to_turffield",7003,"transition","arrived"),
    Stage("hop_turffield_welcome",("Hop",),"turffield_arrival",7003,"scene","complete"),
    Stage("yamper_west_lead",("Yamper",),"turffield_west_hill",7003,"scene","complete"),
    Stage("sonia_geoglyph_story",("Sonia",),"turffield_west_viewpoint",7003,"scene","complete"),
)
NAMES = tuple(s.name for s in STAGES)
MAPS = (7013,7026,7014,7003)
GATE_PREFIX = {
    "Motostoke_to_R03_prior_story":2,
    "Mine_exit_north_prior_story":3,
    "R04_return_to_Mine_prior_story":4,
    "R04_to_Turffield_prior_story":5,
    "Turffield_stadium_prior_story":9,
}
CLOSED_SCOPE = (
    "Motostoke_west", "Mine_main_south", "Mine_north", "Mine_auxiliary_cliff",
    "Turffield_south", "Turffield_stadium", "Turffield_center", "Turffield_east_R05",
)


@dataclass(frozen=True)
class Observation:
    phase: str
    witness: tuple
    place: str
    map_context: int | None
    kind: str
    outcome: str
    probe: str = PROBE
    region: str = "galar"
    mode: str = "owned_new_story"
    case: str = "disposable-fixture-A"


def template(stage,case="disposable-fixture-A"):
    return Observation(stage.name,stage.witness,stage.place,stage.map_context,
                       stage.kind,stage.outcome,case=case)


def assess(observations, *, case="disposable-fixture-A"):
    """Assess synthetic observations only; do not load or write any world or save file."""
    if (PLAN.get("diagnostic_only") is not True or PLAN.get("production_edges") != 0 or
            tuple(m["id"] for m in PLAN["maps"]) != MAPS or
            not isinstance(case,str) or not case.startswith("disposable-fixture-")):
        raise ValueError("requires the sealed topology and a disposable model case")
    accepted=[]
    reactions=[]
    for ob in observations:
        if (type(ob) is not Observation or
                (ob.probe,ob.region,ob.mode,ob.case)!=(PROBE,"galar","owned_new_story",case)):
            reactions.append("outside_owned_disposable_case")
            continue
        if ob.phase not in NAMES:
            reactions.append("unrecognized_observation")
            continue
        expected=STAGES[NAMES.index(ob.phase)]
        if (ob.witness,ob.place,ob.map_context,ob.kind)!=(
                expected.witness,expected.place,expected.map_context,expected.kind):
            reactions.append("wrong_source_identity_or_place")
            continue
        if ob.outcome!=expected.outcome:
            reactions.append("outcome_not_a_completion")
            continue
        if ob.phase in accepted:
            reactions.append("replay_no_new_receipt")
            continue
        if ob.phase!=NAMES[len(accepted)]:
            reactions.append("out_of_order")
            continue
        accepted.append(ob.phase)
        reactions.append("would_accept_in_fixture")
    return {
        "marker":MARKER,"fixture_observed":accepted,"classification":reactions,
        "modeled_missing_prerequisites":{k:list(NAMES[len(accepted):n]) for k,n in GATE_PREFIX.items()},
        "production_openings":{k:False for k in CLOSED_SCOPE},
        "source_only":True,"actor_assets_bound":0,"events_built":0,"game_files_touched":0,
        "grants":0,"native":False,"integrated":False,
    }


if __name__=="__main__":
    print(json.dumps(assess(template(stage) for stage in STAGES),indent=2))
