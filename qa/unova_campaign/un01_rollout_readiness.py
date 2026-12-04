"""Keep verified donor bytes, attribution, engine evidence and release gates separate."""
import json
import re
import subprocess
from pathlib import Path

from source_inventory import CANDIDATE, CATALOG, REGISTRY, ROOT, require, source_json
from un01_rival_source import PINS, SHA256_PINS, REVISION
from un02_bianca_house_draft import TEMP_ART, PLACEHOLDER_PINS

MATRIX="qa/unova_campaign/un01_rollout_readiness.json"
PORTAL="site/public/data/unova-github-progress.json"
STATUS="site/public/data/implementation-status.json"
AGENT="scripts/mapid_windows/JohtoTravel.rb"
GROUPS={"UNOVA_STRIATON_CITY":4066,"UNOVA_STRIATON_GYM":4067,"UNOVA_DREAMYARD":4018}
DIRS={"Characters":"b4d256e4161c52a78bc76a1befa8b89579907c91",
      "Trainers":"7153be1bd572eac800a5eff7fb58224aace222ec"}
GIT_URL="https://github.com/HazyCrazy/Pokemon-Decades.git"
EXPECTED_COUNT={"Characters":1259,"Trainers":809}

def snapshot(read=None):
    read=read or (lambda p:(ROOT/p).read_bytes())
    matrix=source_json(read(MATRIX))
    require((matrix["version"],matrix["donor_revision"],matrix["policy"])==
            ("WHITE_BW1",REVISION,"DIRECT_FROM_PINNED_SOURCE_NO_REBUNDLE"),"source policy drift")
    rows=matrix["assets"]
    by={row["path"]:row for row in rows}
    expected={name for name in PINS if name.endswith(".png")}
    require(len(rows)==len(by)==4 and set(by)==expected,"unexpected or missing BW1 asset")
    for p,row in by.items():
        require(row["git_blob"]==PINS[p][0] and row["sha256"]==SHA256_PINS[p]
                and row["kind"]==("OVERWORLD" if "/Characters/" in p else "BATTLE_PORTRAIT"),
                "BW1 art identity drift")
        require(not row["original_terms_bound_to_file"] and not row["release_allowed"],
                "credits cannot authorize an asset by themselves")
    require(matrix["juniper"]["bw1_candidate"] is None and
            matrix["juniper"]["qa_placeholder"]==TEMP_ART["UNOVA_NPC_JUNIPER"][0] and
            not any("B2W2" in p for p in by),"Juniper QA placeholder or provenance drift")
    require(len(TEMP_ART)==5 and len(PLACEHOLDER_PINS)==6,"provisional artwork set drift")
    historical=matrix["windows_agent_baseline"]
    require(historical=={"profile_index_size":990,"nuvema_map_id":4002,"run":47225980790,
            "job":144680283685,"marker":"MAPID_QA_UNOVA_ROUND_TRIP_CONTINUE_OK","full_campaign_in_profile":False},
            "agent evidence is not a merged campaign")
    travel=read(AGENT).split(b"  def self.unova_points",1)[-1].split(b"\n  def ",1)[0]
    require(b"index.size == 990" in travel and b"Map4002.rxdata" in travel
            and b"4047" not in travel and b"4078" not in travel,"agent profile not preserved")
    portal=source_json(read(PORTAL))
    status=next(r for r in source_json(read(STATUS))["regions"] if r["id"]=="unova")
    require(portal["status"]=="PLANNED_NOT_NATIVE_PLAYABLE" and portal["native_playable_bar"]=={"completed":0,"total":32}
            and status["maps"]["done"]==7 and status["tested"]["done"]==0 and status["tested"]["total"]==32,
            "public bars cannot count the isolated runtime as release")
    candidate={m["symbol"]:m for m in source_json(read(CANDIDATE))["maps"]}
    catalog={m["key"]:m for m in source_json(read(CATALOG))["areas"]}
    registry=source_json(read(REGISTRY))["maps"]
    reserved={}
    for symbol,number in GROUPS.items():
        row=candidate[symbol]
        item=catalog[symbol]
        own=registry[row["key"]]
        require(row["id"]==number and row["source"]=="reference_only" and
                own["owner"]=="unova" and own["id"]==number and own["state"]=="reserved"
                and item["phase"]=="U08" and item["source_map_id"] is None and item["destination_map_id"] is None
                and item["state"]=="planned" and not item["distribution_rights_verified"] and not item["game_exe_tested"],
                "do not mount UN03 from symbolic metadata")
        reserved[symbol]=number
    require(matrix["next_preflight"]=={"striaton_city":4066,"striaton_gym":4067,"dreamyard":4018,
            "can_mount":False,"can_install":False,"can_open_UN03":False},"UN03 cannot open from this preflight")
    return matrix,{"files_pinned":len(rows),"files_with_release_terms":0,"bw1_juniper_verified":False,
                   "qa_placeholders":{k:list(v) for k,v in TEMP_ART.items()},"agent_profile_index":990,
                   "agent_map":4002,"public_verified_campaign_phases":0,"un03_reserved_only":reserved,
                   "windows_executed":False,"can_install":False,"can_open_UN03":False}

def verify_tree(folder):
    def git(*args):
        return subprocess.check_output(["git","-C",str(folder),*args],text=True,timeout=30).strip()
    require(git("rev-parse","FETCH_HEAD")==REVISION,"wrong asset metadata source revision")
    results={}
    for name,tree in DIRS.items():
        require(git("rev-parse",f"FETCH_HEAD:Graphics/{name}")==tree,"unexpected donor asset inventory revision")
        output=subprocess.check_output(["git","-C",str(folder),"ls-tree","-z",tree],timeout=30).decode("utf-8")
        rows={}
        for raw in output.split("\0"):
            if raw:
                h,path=raw.split("\t",1)
                mode,kind,sha=h.split(" ")
                require(path not in rows,"duplicate donor file")
                rows[path]=sha
        require(len(rows)==EXPECTED_COUNT[name],"asset tree coverage changed")
        for path,(blob,_) in PINS.items():
            if f"/{name}/" in path:
                require(rows[Path(path).name]==blob,"exact asset blob mismatch")
        for path,(blob,_,_) in PLACEHOLDER_PINS.items():
            if f"/{name}/" in path:
                require(rows[Path(path).name]==blob,"provisional art blob mismatch")
        results[name]=sorted(k for k in rows if re.search(r"juniper|aurea",k,re.I))
    return results

if __name__=="__main__":
    import os
    import sys
    matrix,report=snapshot()
    base=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    folder=Path(sys.argv[1]).resolve(strict=True)
    require(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified"
            and os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
            and folder==base/"blue-unova-rights-tree","source metadata runner only")
    names=verify_tree(folder)
    require({x for xs in names.values() for x in xs}==set(matrix["juniper"]["excluded"]),
            "Juniper inventory differs; inspect rather than claim missing")
    report.update(donor_tree_names_checked=EXPECTED_COUNT,juniper_labels_excluded=names,
                  fetched_binary_assets_for_this_check=False)
    print("UNOVA_UN01_ART_PROVENANCE_AND_UN03_GATES_SOURCE_ONLY",json.dumps(report,sort_keys=True))
