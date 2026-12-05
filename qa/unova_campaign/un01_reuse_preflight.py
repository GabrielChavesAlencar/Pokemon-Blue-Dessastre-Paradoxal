"""Join exact placeholder identities to registry/runtime scope, without approving release."""
from pathlib import Path
import json
import subprocess

from source_inventory import ROOT, CANDIDATE, REGISTRY, require, source_json
from un01_rollout_readiness import DIRS, REVISION, snapshot as current_readiness
from un01_ib02_kanto_art import PINS as RIVAL_PINS
from un02_bianca_house_draft import PLACEHOLDER_PINS

MATRIX="qa/unova_campaign/un01_reuse_preflight.json"
MAPS={**{i:"authored_opening" for i in range(4000,4007)},
      4018:"reference_only",4040:"reference_only",4047:"reference_only",
      4066:"reference_only",4067:"reference_only"}
PINS={**{p:(sha,size) for p,(sha,size,_) in PLACEHOLDER_PINS.items()}, **RIVAL_PINS}

def audit(read=None):
    read=read or (lambda path:(ROOT/path).read_bytes())
    current_readiness(read)
    matrix=source_json(read(MATRIX))
    require(matrix["donor_revision"]==REVISION and matrix["coverage"]=="QA_REFERENCES_ONLY" and
            matrix["public_redistribution_proven"] is False and matrix["can_install"] is False,
            "reference preflight cannot approve use or installation")
    rows=matrix["assets"]
    rowmap={row["path"]:row for row in rows}
    require(len(rows)==len(rowmap)==len(PINS)==10 and set(rowmap)==set(PINS),"provisional file set drift")
    for path,(blob,size) in PINS.items():
        row=rowmap[path]
        require((row["git_blob"],row["bytes"])==(blob,size) and row["rights_evidence"] is None and
                row["handling"]=="REFERENCE_IN_DONOR_NO_REBUNDLE","incorrect asset identity or rights gate")
    candidate=source_json(read(CANDIDATE))["maps"]
    central=source_json(read(REGISTRY))["maps"]
    for map_id,kind in MAPS.items():
        items=[row for row in candidate if row["id"]==map_id]
        require(len(items)==1 and items[0]["source"]==kind,"candidate geometry scope drift")
        own=central.get(items[0]["key"],{})
        require((own.get("id"),own.get("owner"),own.get("state"))==(map_id,"unova","reserved"),
                "central reservation changed; reconcile before continuing")
    require(all(r["id"]!=4078 for r in candidate) and all(r["id"]!=4078 for r in central.values()),
            "Bianca's QA interior cannot be promoted by this audit")
    require(matrix["scopes"]=={"preserved_qa_pilot":list(range(4000,4007)),
            "private_overlay_only":[4047,4078],"closed_references":[4018,4040,4066,4067]},
            "candidate/live map scope drift")
    return {"exact_reference_assets":len(rows),"asset_rights_verified":0,
            "asset_files_copied":0,"castle_reference_only":True,"qa_interior_reserved":False,
            "pilot_preserved":7,"ids_allocated":0,"engine_tested":False,
            "can_install":False,"published":False}

def verify_tree(folder):
    def git(*args):
        return subprocess.check_output(["git","-C",str(folder),*args],text=True,timeout=30).strip()
    require(git("rev-parse","FETCH_HEAD")==REVISION,"wrong metadata donor revision")
    for directory,tree in DIRS.items():
        require(git("rev-parse",f"FETCH_HEAD:Graphics/{directory}")==tree,"donor tree changed")
        entries={}
        for line in git("ls-tree",tree).splitlines():
            qualified,name=line.split("\t",1)
            mode,kind,blob=qualified.split()
            entries[name]=(mode,kind,blob)
        for path,(blob,_) in PINS.items():
            if f"/{directory}/" in path:
                require(entries.get(Path(path).name)==("100644","blob",blob),
                        "reference missing or wrong type: "+path)

if __name__=="__main__":
    import os
    import sys
    folder=Path(sys.argv[1]).resolve(strict=True)
    temp=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    require(os.getenv("GITHUB_ACTIONS")=="true" and
            os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
            os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified" and
            folder==temp/"blue-unova-rights-tree","source check only for the isolated GitHub Actions tree")
    summary=audit()
    verify_tree(folder)
    print("UNOVA_UN01_PROVISIONAL_REFERENCES_AND_MAP_SCOPE_ONLY",json.dumps(summary,sort_keys=True))
