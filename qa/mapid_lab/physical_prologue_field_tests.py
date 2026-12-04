"""Sequential hosted, separately witnessed field tests of the starter events."""
import os
from pathlib import Path
import sys
import time
import traceback

from physical_prologue_native_stage import compile_candidate, BRANCH, REPO
from scripts.mapid_windows import deployment as d
import hoenn_physical_native as hoenn
import johto_physical_start_native as johto
import mapid_sinnoh_physical_native as sinnoh


def hoenn_from_installed(root, tmp, mesa, rev, map_sha256, *, portable=False):
    state_path = d.plain(root / "state.json")
    pointer = state_path.read_bytes()
    state = d.read_state(root)["current"]
    d.need(state["revision"] == rev, "unexpected installed QA revision")
    folder = root / "versions" / rev
    game = folder / "runtime"
    d.verify(folder, rev, state["manifest_sha256"])
    proof = d.all_parents(tmp / "blue-mapid-hoenn-physical-native-start")
    saves = d.all_parents(Path(os.environ["APPDATA"]) / hoenn.SAVE_DIR)
    held = d.plain(saves.with_name("Windows Isolado - Hoenn physical QA result"))
    script = d.plain(game / "Data/Scripts.rxdata")
    raw = script.read_bytes()
    hook = d.plain(game / "Data" / hoenn.SIDECAR)
    log = d.plain(game / "Data/blue-radical-ai.log")
    d.need(not any(os.path.lexists(p) for p in (proof, saves, held, hook, log)),
           "stale hosted Hoenn QA save or observer")
    proof.mkdir()
    added = []
    wrote_script = False
    try:
        for name in ("opengl32.dll", "libglapi.dll", "libgallium_wgl.dll"):
            src, dest = d.plain(mesa / "x64" / name), d.plain(game / name)
            d.need(not dest.exists(), "would overwrite installed renderer")
            if src.is_file():
                with dest.open("xb") as stream:
                    added.append(dest)
                    stream.write(src.read_bytes())
        d.need(any(p.name == "opengl32.dll" for p in added), "verified Mesa missing")
        with hook.open("xb") as stream:
            added.append(hook)
            source = Path(hoenn.__file__).with_suffix(".rb").read_bytes() if portable else hoenn.sidecar()
            stream.write(source)
        staged = hoenn.inject(raw,installed=portable)
        wrote_script = True
        script.write_bytes(staged)
        return hoenn.one_region(game, proof, saves, map_sha256, installed=portable)
    finally:
        try:
            if wrote_script:
                script.write_bytes(raw)
            for item in added:
                deadline = time.monotonic() + 5
                while True:
                    try:
                        item.unlink()
                        break
                    except PermissionError:
                        if time.monotonic() >= deadline:
                            raise
                        time.sleep(.10)
            if log.is_file():
                log.unlink()
            d.need(state_path.read_bytes() == pointer, "installed pointer changed")
            d.verify(folder, rev, state["manifest_sha256"])
        finally:
            if saves.exists():
                d.all_parents(saves).rename(held)


def test_fields(tmp, seven, mesa, rev, *, mode=()):
    d.need(os.name == "nt" and os.getenv("GITHUB_ACTIONS") == "true" and
           os.getenv("RUNNER_ENVIRONMENT") == "github-hosted" and
           os.getenv("GITHUB_REPOSITORY") == REPO and os.getenv("GITHUB_REF") == BRANCH and
           tmp == Path(os.environ["RUNNER_TEMP"]).resolve(strict=True) and
           mesa.is_relative_to(tmp) and rev == os.getenv("GITHUB_SHA") and
           os.getenv("BLUE_MAPID_PHYSICAL_NATIVE_AUTHORIZED") == "1",
           "field tests require Gabriel's hosted disposable QA scope")
    # Source fetching uses the read-only workflow token; no game process inherits it.
    map_sha256 = compile_candidate(tmp, seven, mesa, rev)
    os.environ.pop("GH_TOKEN", None)
    root = d.all_parents(tmp / "BlueMapIDLabDeployment")
    # The unchanged Sinnoh field path passed at 03413113 in 47418023243.
    selected = {
        (): ("JOHTO", "HOENN", "SINNOH"),
        ("--pending-johto-hoenn",): ("JOHTO", "HOENN"),
        ("--pending-hoenn",): ("HOENN",),
    }[mode]
    steps = {
        "JOHTO": lambda: johto.run(root, tmp, mesa, rev),
        "HOENN": lambda: hoenn_from_installed(root, tmp, mesa, rev, map_sha256),
        "SINNOH": lambda: sinnoh.run(root, tmp, mesa, rev),
    }
    errors = []
    for region in selected:
        print("MAPID_PHYSICAL_FIELD_TEST_START", region, flush=True)
        try:
            steps[region]()
        except Exception:
            errors.append(region)
            traceback.print_exc()
        else:
            print("MAPID_PHYSICAL_FIELD_TEST_PASS", region, flush=True)
        state = d.read_state(root)["current"]
        d.need(state["revision"] == rev, "candidate changed between independent probes")
        d.verify(root / "versions" / rev, rev, state["manifest_sha256"])
        d.need(not (Path(os.environ["APPDATA"]) / hoenn.SAVE_DIR).exists(),
               "a hosted profile remains active; refusing the next field test")
    d.need(not errors, "native field proof failed: " + ",".join(errors))
    print("MAPID_PHYSICAL_STARTERS_FIELD_PROOF_OK", f"regions={len(selected)}",
          "tested=" + ",".join(selected), "user_saves=0 published=0", flush=True)


if __name__ == "__main__":
    tmp, seven, mesa = (Path(item).resolve(strict=True) for item in sys.argv[1:4])
    mode = tuple(sys.argv[5:])
    d.need(mode in ((), ('--pending-johto-hoenn',), ('--pending-hoenn',)), 'unexpected probe subset')
    test_fields(tmp, seven, mesa, sys.argv[4], mode=mode)
