"""Build the pinned integrated and legacy fixtures from a single source acquisition."""
import json
import os
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts/regions")]

from migration_phase2_native import BRANCH, run
from registry import need
from scripts.mapid_windows import acquire_inputs, stage_checkout, runtime_prepare
from scripts.mapid_windows.deployment import all_parents
from scripts.regions import audit_k06_rocket, audit_k06_celadon_services
from scripts.regions import build_k05_product, build_k06_celadon_services, k06_approach_migration
from scripts.regions import k05_contract, pilot


def retire(work, path):
    """Discard only a just-created intermediate in the disposable checkout."""
    target = all_parents(path).resolve(strict=True)
    need(target.parent == work and target.name in ("kanto-mapid-reindexed-178",
                                                    "kanto-k06-baseline", "kanto-k06-integrated"),
         "unexpected staging cleanup path")
    shutil.rmtree(target)


def build(runner, seven, git, mesa):
    need(os.name == "nt" and os.environ.get("GITHUB_ACTIONS") == "true" and
         os.environ.get("GITHUB_REF") == BRANCH and
         ROOT == Path(os.environ["GITHUB_WORKSPACE"]).resolve(strict=True) and
         runner == Path(os.environ["RUNNER_TEMP"]).resolve(strict=True) and mesa.is_relative_to(runner),
         "phase 2 source staging only runs on its hosted QA branch")
    acquire_inputs.acquire_inputs(runner, seven, git)
    stage_checkout.stage_recipe(runner, seven, portable=True)
    integrated = runtime_prepare.prepare(runner, mesa=mesa)
    work = (ROOT / ".blue-work").resolve(strict=True)
    retire(work, work / "kanto-mapid-reindexed-178")
    source = work / "frlg-source/Essentials FRLG"
    active = json.loads((ROOT / "data/regions/kanto-source.json").read_bytes())
    base = ROOT / "game"

    # Reuse the 165-map K04 builder, then its canonical K05 extension. Both
    # read the same staged FRLG source and clean stock installation.
    k04 = work / ".k05-active-phase2" / "k04"
    pilot.build(source, base, k04, manifest=k05_contract.baseline_manifest(active), _k05_base=True)
    k05 = work / "kanto-k06-baseline"
    build_k05_product.compose(source, k04, k05, active)

    source_receipts = ROOT / "k06-source-receipts"
    source_receipts.mkdir()
    evidence = audit_k06_rocket.summarize(source, active)
    with (source_receipts / "kanto-k06-source.json").open("x", encoding="utf-8") as out:
        json.dump(evidence, out)
    k06_approach_migration.stage_ci()
    approach = work / "kanto-k06-integrated"
    legacy = work / "kanto-k06-services-fixture"
    proof = build_k06_celadon_services.stage_services(
        source, approach, legacy, audit_k06_celadon_services.summarize(source, active),
    )
    need(proof["status"] == "K06_CELADON_PRIVATE_FIXTURE" and proof["unchanged_old_ids"] == 178,
         "K06 fixture lost its legacy release identities")
    retire(work, k05)
    retire(work, approach)
    print("MAPID_PHASE2_RUNTIMES_READY integrated=990 k04=372 k06=389 official_acquisition=1", flush=True)
    run(runner, integrated, k04.resolve(strict=True), legacy.resolve(strict=True), mesa)


if __name__ == "__main__":
    build(*(all_parents(Path(arg)).resolve(strict=True) for arg in sys.argv[1:]))
