"""Disposable Unova integration baseline; no MapInfos or save writes."""
import json
from source_inventory import ROOT, require
from un01_rollout_readiness import snapshot
OPENING=set(range(4000,4007))
TRIAL={4047,4078}
NEVER={4018,4040,4066,4067}

def trial_delta(index):
    require(isinstance(index,set) and len(index)==990 and OPENING<=index,
            "wrong historical integration shape")
    require(not ((TRIAL|NEVER)&index),"trial ID already present or downstream mounted")
    return index|TRIAL

def audit():
    snapshot()
    text=(ROOT/"scripts/mapid_windows/JohtoTravel.rb").read_text(encoding="utf-8-sig")
    require("index.size == 990" in text and
            'index[4002]&.name == LAB_NUVEMA_NAME' in text and '"Data/Map4002.rxdata"' in text,
            "agent invariant needs review")
    manifest=json.loads((ROOT/"qa/mapid_lab/unova_lab_candidate.json").read_bytes())
    byid={row["id"]:row for row in manifest["maps"]}
    require({n for n,v in byid.items() if v["source"]=="authored_opening"}==OPENING and
            all(byid[n]["source"]=="reference_only" for n in NEVER|{4047}) and 4078 not in byid,
            "reference or existing pilot changed")
    synthetic=set(range(1,984))|OPENING
    proposed=trial_delta(synthetic)
    require(len(proposed)==992 and proposed-synthetic==TRIAL and 4002 in synthetic,
            "unexpected disposable overlay count")
    return {"historical_profile_size":990,"synthetic_trial_size":992,
            "addition_is_incompatible_with_current_exact_agent_guard":len(proposed)!=990,
            "opening_ids_unchanged":sorted(OPENING),"projection_only":True,
            "actual_integrated_index_tested":False,"native_tested":False,"can_install":False}

if __name__=="__main__":
    print("UNOVA_INTEGRATION_AGENT_SHAPE_SOURCE_ONLY",json.dumps(audit(),sort_keys=True))
