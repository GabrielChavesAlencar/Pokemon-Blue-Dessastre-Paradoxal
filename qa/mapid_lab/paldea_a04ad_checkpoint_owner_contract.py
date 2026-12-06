"""Read-only A04ad ownership test vocabulary. No runtime actions or game state API."""
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SPEC="paldea_a04ad_checkpoint_owner_contract.json"
GEOMETRY={"map_id":8001,"map_name":"Los Platos","counter":[27,10],"nurse_event_id":201,
          "approach":[27,11],"facing":8,"exit_step":[27,12],"counter_tile":1430,
          "sprite":"NPC_SV_Nurse","call":"PaldeaLosPlatosCenter.interact","road_origin":[8012,36,27]}
POINT=[8001,27,11,8]


def need(value,message):
    if not value:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def validate_current_reference(spec,catalog,engine,policy,kanto):
    need(spec["schema"]=="paldea-a04ad-checkpoint-owner-v1" and spec["mode"]=="reference_only"
         and all(spec[key] is False for key in ("creates_checkpoint","changes_save","production_policy_changed",
                                              "real_regional_owner_verified","real_local_fallback_certified")),
         "checkpoint contract cannot promote Paldea")
    need(spec["geometry"]==GEOMETRY,"unreviewed Los Platos owner, event or landing")
    center=[r for r in catalog["maps"] if r["id"]==GEOMETRY["map_id"]]
    need(catalog["owner"]=="paldea" and len(center)==1 and
         (center[0]["key"],center[0]["state"])==("paldea:sv:los_platos","reference_only"),
         "Los Platos is not the expected unpromoted reservation")
    region_line=next(line for line in policy.splitlines() if line.strip().startswith("REGIONS = %w["))
    limits=region_line.split("%w[",1)[1].split("]",1)[0].split()
    need("KANTO" in limits and "PALDEA" not in limits
         and engine["regions"]["PALDEA"]["status"]=="planned",
         "active Paldea engine policy must be reviewed separately")
    record=kanto["maps"]["kanto:frlg:viridian_center"]
    need((record["source_id"],record["candidate_id"],record["preview_only"])==(11,282,False)
         and spec["roots"]["kanto_fallback"]=={"source":11,"id":282,"point":[282,7,8,2]}
         and 'KANTO_CENTER_SOURCE = 11' in policy and '[id, 7, 8, 2]' in policy,
         "existing Kanto fallback changed")


def yes(obj, key):
    return obj.get(key) is True


def exact_local_record(obj):
    return (type(obj) is dict and obj.get("owner")=="PALDEA" and obj.get("point")==POINT
            and yes(obj,"compiled_authentic_center") and yes(obj,"engine_provenance"))


def classify_hypothetical(case):
    """Label simulated evidence for tests. Never use this as a destination or save action."""
    current=case.get("engine_current")
    if current=="KANTO":
        return "legacy_kanto_policy_untouched"
    if current!="PALDEA" or not yes(case,"verified_installed_owner"):
        return "unverified_paldea_owner"
    origin=case.get("arrival")
    if origin=="fresh":
        if case.get("initial")!="PALDEA" or not yes(case,"native_initial_start"):
            return "unverified_paldea_arrival"
    elif origin=="travel":
        if case.get("previous_engine_owner") in (None,"PALDEA") or not yes(case,"native_owner_handoff"):
            return "unverified_paldea_arrival"
    else:
        return "unverified_paldea_arrival"
    notice=case.get("nurse")
    if (type(notice) is dict and notice.get("geometry")==GEOMETRY and
            yes(notice,"owner_action") and yes(notice,"accepted") and yes(notice,"interpreted_actor")
            and yes(notice,"compiled_authentic_center") and yes(notice,"native_checkpoint_witness")):
        return "hypothetical_owned_nurse_receipt"
    if exact_local_record(case.get("remembered")):
        return "hypothetical_keep_owned_local_record"
    if exact_local_record(case.get("fallback")) and yes(case,"author_reviewed_regional_fallback"):
        return "hypothetical_owned_safe_fallback"
    return "missing_safe_regional_point"
