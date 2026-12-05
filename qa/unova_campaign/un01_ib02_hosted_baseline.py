"""Hosted QA baseline replay and Unova-only read audit. No installation."""
import os
from pathlib import Path
import shutil
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))

def run():
    if not (os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
            os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified" and
            os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
            ROOT==Path(os.environ["GITHUB_WORKSPACE"]).resolve(strict=True)):
        raise RuntimeError("integrated baseline audit is hosted QA only")
    from scripts.mapid_windows.acquire_inputs import acquire_inputs
    from scripts.mapid_windows.stage_checkout import stage_recipe
    from un01_ib02_index_audit import run as attest
    from un01_ib02_index_projection import project
    from un01_ib02_unova_overlay import build
    import json
    temp=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    seven=(Path(os.environ["ProgramFiles"])/"7-Zip"/"7z.exe").resolve(strict=True)
    git=Path(shutil.which("git") or "").resolve(strict=True)
    if not git.is_file() or not seven.is_file():
        raise RuntimeError("hosted build tools missing")
    archive=acquire_inputs(temp,seven,git)
    # GitHub RUNNER_TEMP uses the hosted recipe path, not a portable setup checkout.
    stage_recipe(temp,seven,token=os.getenv("GH_TOKEN"),portable=False,johto_archive=archive)
    stage=temp/"blue-mapid-ib02-stage"
    receipt=attest(stage)
    print("UNOVA_IB02_DISPOSABLE_INDEX_ATTESTED",json.dumps(receipt,sort_keys=True),flush=True)
    result=project((stage/"Data/MapInfos.rxdata").read_bytes(),receipt)
    print("UNOVA_IB02_REAL_BASELINE_INDEX_PROJECTION_QA_ONLY",json.dumps(result,sort_keys=True),flush=True)
    overlay=build(temp,stage,receipt,result)
    print("UNOVA_IB02_PRIVATE_992_OVERLAY_COMPILED_ONLY",json.dumps(overlay,sort_keys=True),flush=True)

if __name__=="__main__":
    run()
