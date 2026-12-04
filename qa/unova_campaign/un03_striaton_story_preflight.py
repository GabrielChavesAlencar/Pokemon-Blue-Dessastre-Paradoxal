"""Reconcile White BW1 first-gym design contracts without mounting or granting anything."""
from dataclasses import dataclass, replace
import json

from source_inventory import ROOT, require, source_json
from un01_rollout_readiness import snapshot as rollout_snapshot

LEADERS={"SNIVY":"CHILI","TEPIG":"CRESS","OSHAWOTT":"CILAN"}
G01="g01-chapter-transitions"
G02="g02-gym-story-contracts"
G032="g03-leader-scaling-contracts"
G033="g03-rivals-plasma-story-contracts"
G051="g05-regional-items-contract"
G052="g05-badges-specials-contract"
U08="docs/UNOVA_PLANO_IMPORTACAO_REGIAO_32_FASES.md"
CH="UNOVA_CH02_STRIATON"
GYM="UNOVA_G02_GYM_01"
MISSION="UNOVA_MISSION_CH02_FIRST_GYM"

def audit(read=None):
    read=read or (lambda p:(ROOT/p).read_bytes())
    def document(key):
        return source_json(read(f"data/regions/unova-{key}.json"))
    g01,g02,scaling,rivals,items,badges=(document(k) for k in (G01,G02,G032,G033,G051,G052))
    enter,next_=g01["transitions"][1:3]
    require(enter["to"]==next_["from"]==CH and
            enter["required_u07_flags"][-2:]==["UNOVA_U07_N_FIRST_BATTLE","UNOVA_U07_ROUTE2_PASSAGE"] and
            next_["required_mission_key"]==MISSION and next_["required_u07_flags"]==[],
            "G01 first-gym chapter boundary changed")
    gym=g02["gyms"][0]
    scaling=scaling["leaders"][0]
    require(gym["id"]==scaling["gym_contract_id"]==GYM and gym["campaign"]=="WHITE_BW" and
            gym["planned_phase"]=="U08" and gym["mission_key"]==MISSION and gym["badge"]=="TRIO" and
            gym["leader_by_starter"]==scaling["leader_by_starter"]==LEADERS and gym["previous_badges"]==[],
            "first gym leader/identity contract mismatch")
    stages=gym["events"]
    require(len(stages)==5 and stages[2]["outcome_required"]=="WIN" and
            all(e["requires"]==([stages[i-1]["id"]] if i else []) and
                e["simulation_only"] and e["source_map_id"] is None and e["native_event_id"] is None
                for i,e in enumerate(stages)),"first gym order or scope drift")
    require(all(scaling[f] is None for f in ("trainer_pbs_id","trainer_party","trainer_levels","moves","source_map_id"))
            and gym["trainer_party"] is None and not scaling["can_install"],
            "unverified native roster or map in the symbolic plan")
    cherens=[e for e in rivals["encounters"] if e["chapter_key"]==CH and e["actor_key"]=="CHEREN"]
    require(len(cherens)==1 and cherens[0]["reference_area_key"]=="UNOVA_ROUTE_03" and cherens[0]["native_event_id"] is None,
            "planned Cheren at Route 3 must not become a Striaton event")
    cut=next(e for e in items["unova_field_rules"] if e["action"]=="CUT")
    require(cut["requires_local_hm"] and cut["requires_local_event"] and
            not cut["pickup_source_proven"] and not cut["implemented"] and cut["native_event_id"] is None,
            "Cut local policy and source proof differ")
    badge=badges["badges"][0]
    require(badge["badge"]=="TRIO" and not badge["installed"] and badge["native_badge_index"] is None
            and badges["progress_policy"]["reject_duplicate_regional_claims"]
            and badges["progress_policy"]["foreign_badges_never_unlock_local_specials"],
            "Trio is only a unique, local symbolic milestone")
    require(b"Route 2, Striaton e Dreamyard" in read(U08) and b"Running Shoes" in read(U08),
            "project U08 scope changed")
    rollout_snapshot(read)
    return {"leader_by_starter":LEADERS,"badge":"TRIO","local_HM_and_event_required":True,
            "native_rosters_verified":False,"native_Cut_pickup_verified":False,
            "dream_mist_and_c_gear_order":"QA_PROPOSAL_PENDING_EXACT_EVENT_SOURCE",
            "c_gear_is_not_g01_ch03_gate":True,"cherens_planned_reference":"UNOVA_ROUTE_03",
            "running_shoes_event_verified":False,"native_tested":False,"can_install":False,"can_open_UN03":False}

@dataclass(frozen=True)
class Trial:
    starter: str
    earned: frozenset=frozenset()

def apply_fixture(state,action,*,location="UNOVA",route2_after_n=False,leader=None,outcome=None,
                  local_hm=False,compatible_party=False,native_event_unverified=False):
    """Only a conservative contract test. Never call the engine, a real bag or save."""
    if state.starter not in LEADERS or location!="UNOVA":
        return state
    given=state.earned
    stages={
        "arrival": (frozenset(), {"ARRIVED"}, route2_after_n),
        "gym_win": ({"ARRIVED"}, {"WIN_LATCH"}, leader==LEADERS[state.starter] and outcome=="WIN"),
        "trio": ({"WIN_LATCH"}, {"TRIO","ESMERALDA"}, True),
        "cut_field": ({"TRIO"}, {"LOCAL_CUT_OPENED"}, local_hm and compatible_party and native_event_unverified),
        "dreamyard_rescue": ({"LOCAL_CUT_OPENED"}, {"RESCUE","DREAM_MIST"}, outcome=="WIN"),
        "c_gear": ({"RESCUE","DREAM_MIST"}, {"C_GEAR"}, True),
    }
    if action not in stages:
        return state
    before,after,ok=stages[action]
    if not ok or not before<=given or after&given:
        return state
    return replace(state,earned=given|after)

def smoke():
    for starter,leader in LEADERS.items():
        x=Trial(starter)
        x=apply_fixture(x,"arrival",route2_after_n=True)
        x=apply_fixture(x,"gym_win",leader=leader,outcome="WIN")
        x=apply_fixture(x,"trio")
        x=apply_fixture(x,"cut_field",local_hm=True,compatible_party=True,native_event_unverified=True)
        x=apply_fixture(x,"dreamyard_rescue",outcome="WIN")
        x=apply_fixture(x,"c_gear")
        require(x.earned=={"ARRIVED","WIN_LATCH","TRIO","ESMERALDA","LOCAL_CUT_OPENED","RESCUE","DREAM_MIST","C_GEAR"},
                "symbolic sequence cannot complete")

if __name__=="__main__":
    report=audit()
    smoke()
    print("UNOVA_UN03_WHITE_BW1_PROGRESSION_PREFLIGHT_ONLY",json.dumps(report,sort_keys=True))
