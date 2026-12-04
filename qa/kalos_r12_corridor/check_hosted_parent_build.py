"""Audit the official build-only install and delete all detached output with the scratch directory."""
import argparse
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from qa.kalos_r12_corridor import mapid_overlay as delta

APPROVED_CALLER = "refs/heads/qa/mapid-regional-travel-kalos"
REPOSITORY = "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
FRLG_SHA = "48883c8217bcd9e7fa1b9446bddaa9db5f9715a7ba73ac02785b6660769e2683"
need = delta.need


def run(deployment, cache, seven, original_verifier):
    need(os.name == "nt" and os.environ.get("GITHUB_ACTIONS") == "true"
         and os.environ.get("RUNNER_ENVIRONMENT") == "github-hosted"
         and os.environ.get("GITHUB_REF") == APPROVED_CALLER
         and os.environ.get("GITHUB_REPOSITORY") == REPOSITORY,
         "Only an approved hosted Windows build caller is supported")
    runner = delta.plain(Path(os.environ["RUNNER_TEMP"]).absolute())
    workspace = delta.plain(Path(os.environ["GITHUB_WORKSPACE"]).absolute())
    local = delta.plain(Path(os.environ["LOCALAPPDATA"]).absolute())
    need(deployment.absolute() == local / "BlueMapIDLabDeployment"
         and cache.absolute() == local / "BlueMapIDLabSetupCache"
         and original_verifier.absolute() == workspace / "pinned-recipe/scripts/mapid_windows/deployment.py",
         "Unexpected hosted build-only input path")
    for path in (deployment, cache, seven, original_verifier):
        delta.plain(path.absolute())
    # Never use deployment.own(): it can modify the tree. Only read and verify.
    spec = spec_from_file_location("verified_mapid_installer_checks", original_verifier)
    original = module_from_spec(spec)
    spec.loader.exec_module(original)
    state = original.read_state(deployment)
    need(state is not None and state["previous"] is None, "Only a clean hosted installation qualifies")
    current = state["current"]
    if current != {"revision": delta.PARENT_REVISION, "manifest_sha256": delta.PARENT_MANIFEST_PIN}:
        print("KALOS_R12_PARENT_PIN_MISMATCH no_export=1", flush=True)
        raise ValueError("Rebuild did not yield the old authenticated runtime pin")
    parent = deployment / "versions" / delta.PARENT_REVISION
    original.verify(parent, delta.PARENT_REVISION, delta.PARENT_MANIFEST_PIN)
    print("KALOS_R12_AUTHENTIC_PARENT_MANIFEST_OK", flush=True)

    archive = delta.plain(cache / "source-archives" / f"frlg-{FRLG_SHA}.rar")
    need(delta.stock.SOURCE["frlg_archive"]["sha256"] == FRLG_SHA, "Donor recipe differs")
    with TemporaryDirectory(prefix="kalos-r12-detached-", dir=runner) as tmp:
        scope = Path(tmp)
        donor = delta.stock.extract(archive, scope / "official-frlg-allowed-members", seven)
        result = scope / "delta"
        delta.export(parent, donor, result)
        doc = json.loads((result / "r12-mapid-event-delta.json").read_bytes())
        expected = {f"Map{num:03d}.rxdata" for num in delta.recipe.IDS.values()}
        need(doc["status"] == "DETACHED_EVENT_DELTA_NOT_INSTALLED"
             and doc["parent_manifest_sha256"] == delta.PARENT_MANIFEST_PIN
             and set(f.name for f in (result / "maps").iterdir()) == expected,
             "Unexpected audit output")
        for name in sorted(expected):
            info = doc["delta"]["Data/" + name]
            need(sha256((result / "maps" / name).read_bytes()).hexdigest() == info["sha256"],
                 "Detached output changed after composing")
        need(len(doc["authored_plan"]["ports"]) == 6
             and len(doc["authored_plan"]["shore_plans"]) == 2, "Expected route witnesses absent")
        original.verify(parent, delta.PARENT_REVISION, delta.PARENT_MANIFEST_PIN)
    print("KALOS_R12_AUTHENTIC_EVENT_DELTA_AUDITED maps=4 ports=6 surf_plan_legs=2 "
          "parent_unchanged=1 gameplay=0 uploads=0", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("deployment", "cache", "seven", "original_verifier"):
        p.add_argument(name, type=lambda s: Path(s).absolute())
    run(**vars(p.parse_args()))
