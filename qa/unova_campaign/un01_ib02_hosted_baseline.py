"""Hosted QA baseline replay and Unova-only read audit. No installation."""
import json
import os
from pathlib import Path
import shutil
import sys
import time
from urllib.error import HTTPError, URLError

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))

def acquire_official_johto(cache):
    """Use only the pinned original and report its failing stage without URLs."""
    from qa.unified_campaign import johto_author_source as source
    phase="initial"

    def opener(url, body=None):
        nonlocal phase
        phase=("author_page" if url==source.RESOURCE else
               "provider_api" if url==source.API else "provider_storage")
        return source.open_url(url,body)

    for attempt in range(1,4):
        phase="cache"
        details={"attempt":attempt}
        try:
            archive=source.acquire(cache,fetch=lambda:source.download(opener=opener))
        except HTTPError as error:
            details.update(failure="http",status=error.code,stage=phase)
            retry=error.code in {408,500,502,503,504} and not error.headers.get("Retry-After")
        except (URLError, TimeoutError):
            details.update(failure="network",stage=phase)
            retry=True
        except source.SourceError:
            details.update(failure="source_integrity_or_response",stage=phase)
            retry=False
        else:
            details.update(available=True,stage="verified",sha256=source.SHA256,bytes=source.SIZE)
            print("UNOVA_IB02_WINDOWS_SOURCE_HEALTH",json.dumps(details,sort_keys=True),flush=True)
            return archive
        details["available"]=False
        details["retry"]=retry and attempt<3
        print("UNOVA_IB02_WINDOWS_SOURCE_HEALTH",json.dumps(details,sort_keys=True),flush=True)
        if not details["retry"]:
            break
        time.sleep(5*attempt)
    raise RuntimeError("Pinned Johto input unavailable; see stage/status above. No substitute used.")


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
    temp=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    seven=(Path(os.environ["ProgramFiles"])/"7-Zip"/"7z.exe").resolve(strict=True)
    git=Path(shutil.which("git") or "").resolve(strict=True)
    if not git.is_file() or not seven.is_file():
        raise RuntimeError("hosted build tools missing")
    # Cache is exclusive to this runner and is neither restored nor exported.
    cache=temp/"blue-unova-official-inputs"
    cache.mkdir()
    official=acquire_official_johto(cache)
    archive=acquire_inputs(temp,seven,git,archive_cache=cache)
    if archive!=official:
        raise RuntimeError("Verified Johto input changed between acquisition and staging")
    frlg_sha=json.loads((ROOT/"data/regions/kanto-source.json").read_bytes())["sha256"]
    frlg_archive=cache/f"frlg-{frlg_sha}.rar"
    # GitHub RUNNER_TEMP uses the hosted recipe path, not a portable setup checkout.
    stage_recipe(temp,seven,token=os.getenv("GH_TOKEN"),portable=False,johto_archive=archive)
    stage=temp/"blue-mapid-ib02-stage"
    receipt=attest(stage)
    print("UNOVA_IB02_DISPOSABLE_INDEX_ATTESTED",json.dumps(receipt,sort_keys=True),flush=True)
    result=project((stage/"Data/MapInfos.rxdata").read_bytes(),receipt)
    print("UNOVA_IB02_REAL_BASELINE_INDEX_PROJECTION_QA_ONLY",json.dumps(result,sort_keys=True),flush=True)
    overlay=build(temp,stage,receipt,result,frlg_archive)
    print("UNOVA_IB02_PRIVATE_992_OVERLAY_COMPILED_ONLY",json.dumps(overlay,sort_keys=True),flush=True)
    from un01_ib02_agent_native import run as prove_agent
    prove_agent(temp,temp/"blue-unova-992-overlay",temp/"blue-unova-ib02-mesa",frlg_archive)

if __name__=="__main__":
    run()
