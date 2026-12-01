"""Read-only shared namespace budget from exact pinned Windows/Android source staging."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path

from qa.unified_campaign import preflight, windows_reference_scan
from qa.unified_campaign.windows_combined_gate import ids

WINDOWS_ARTIFACT_SHA = "14fc875f5b96edf6a56820516aba9e18969c4ead6c58b770c98554d747bf8b89"
WIN_REVISION = "0694b0f3c5a07205a063637377423407842b6ad9"
ANDROID_REVISION = "f16709dc4d4af8638933a2e93aa8e89ecafd8dd2"
ANDROID_TAG = "android-source-world-113-f16709d"
# All unassigned numbers in these ranges remain out of scope. This list is
# intentionally conservative, not a substitute for the current central ledger.
EXCLUDED = set(range(442,1000))|{297,298,299}


def summarize(win, android_ids, android_kanto, android_refs):
    w=ids(win["indexed"],"Windows indexed")
    wa=ids(win["physical"],"Windows physical")
    a=ids(android_ids,"Android source physical/indexed")
    kanto_w=ids(win["kanto_owned_ids"],"Windows Kanto")
    kanto_a=ids(android_kanto,"Android source Kanto")
    if not w or w!=wa or not kanto_w<=w or not kanto_a<=a:
        raise ValueError("A composição não tem censo e recibos consistentes.")
    w_missing=ids(win["missing_reference_targets"],"Windows missing targets")
    a_missing=ids(android_refs["missing_targets"],"Android source missing targets")
    union=w|a
    raw=set(range(1,1000))-union
    remaining=raw-EXCLUDED-w_missing-a_missing
    return {
        "status":"CROSS_CHANNEL_MAP_ID_BUDGET_PARTIAL_NO_ALLOCATIONS",
        "windows_census_commit":WIN_REVISION,
        "android_source_release":ANDROID_TAG,
        "android_source_commit":ANDROID_REVISION,
        "windows_census_maps":len(w), "android_precompile_maps":len(a),
        "both_have_id_count":len(w&a), "union_map_id_count":len(union),
        "windows_only_count":len(w-a), "android_only_count":len(a-w),
        "kanto_receipt_ids_match":kanto_w==kanto_a,
        "raw_slots_absent_on_both":len(raw),
        "separate_coarse_exclusion_count":len(raw & EXCLUDED),
        "missing_typed_references_both_count":len(w_missing | a_missing),
        "upper_bound_after_known_exclusions":len(remaining),
        "mandatory_next_review":["cross-platform runtime and dynamic references",
                                  "active regional claims and save migration ownership",
                                  "authoritative opening bundle writes and rollback"],
        "android_compiled":False,"joi_play_tested":False,
        "reference_review_complete":False,"can_install":False,"allocations":[],"published":False,
    }


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--windows-census",required=True,type=Path)
    parser.add_argument("--android-source-game",required=True,type=Path)
    args=parser.parse_args()
    try:
        if os.name!="nt" or os.environ.get("GITHUB_ACTIONS")!="true" or os.environ.get("RUNNER_ENVIRONMENT")!="github-hosted":
            raise ValueError("Censo apenas no runner hospedado.")
        runner=preflight.checked_path(Path(os.environ["RUNNER_TEMP"]),kind="directory")
        game=preflight.checked_path(args.android_source_game,kind="directory")
        expected=runner/"blue-android-censo-113-Compilar-Fontes"/"game"
        windows=preflight.checked_path(args.windows_census,kind="file",maximum=preflight.MAX_JSON)
        if game!=expected or not windows.is_relative_to(runner):
            raise ValueError("A entrada não corresponde às cópias descartáveis configuradas.")
        if hashlib.sha256(windows.read_bytes()).hexdigest()!=WINDOWS_ARTIFACT_SHA:
            raise ValueError("Censo Windows exato não corresponde ao artefato fixado.")
        win=preflight.strict_json(windows)
        if win["revision"]!=WIN_REVISION or win["status"]!="WINDOWS_INSTALLED_MAP_CENSUS_NOT_ALLOCATION_APPROVAL":
            raise ValueError("Revisão do censo Windows incompatível.")
        infos,paths,index=preflight.checked_inventory(game)
        if set(infos)!=set(paths):
            raise ValueError("Android staging tem índice/disco divergente.")
        claimed,confirmed,_=preflight.kanto_claims(game,infos,paths)
        if claimed!=confirmed or not confirmed:
            raise ValueError("Recibos Kanto Android não comprovaram o inventário regional.")
        result=summarize(win,sorted(infos),sorted(confirmed),windows_reference_scan.collect(game))
        result["android_source_index_sha256"]=index
        with (runner/"blue-cross-channel-budget.json").open("x",encoding="utf-8") as f:
            json.dump(result,f,indent=2)
            f.write("\n")
        print("CROSS_CHANNEL_MAP_ID_BUDGET: "+json.dumps(result,sort_keys=True))
    except (ValueError,TypeError,KeyError,OSError) as err:
        parser.exit(2,"Censo comparativo bloqueado: "+str(err)+"\n")


if __name__=="__main__":
    main()
