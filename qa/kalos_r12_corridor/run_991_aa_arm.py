"""Hosted-only, non-installing driver using the pinned parent build libraries."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).absolute().parent))
import compare_991_aa as aa
import species_metrics_aa as metrics


def wire(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def digest(path):
    h = sha256()
    with aa.plain(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def write_new(path, contents):
    with path.open("xb") as out:
        out.write(wire(contents))


def inventory_times(runtime):
    times = {}
    for path in runtime.rglob("*"):
        relative = path.relative_to(runtime).as_posix()
        aa.validate_path(relative)
        times[relative] = aa.plain(path).stat().st_mtime_ns
    return times


def match_inputs(runtime, actual, frozen):
    files = aa.inventory_diff(frozen["files"], actual)
    aa.need(not files, "A2 input bytes differ before native compilation: " + json.dumps(files))
    times = inventory_times(runtime)
    aa.need(times.keys() == frozen["mtimes"].keys(), "A2 input path set differs")
    # The original engine can use mtimes to decide what to compile. Restore
    # only timestamps of byte-identical regenerated input, deepest paths first.
    for rel in sorted(times, key=lambda name: (-name.count("/"), name)):
        target = aa.plain(runtime / rel)
        if times[rel] != frozen["mtimes"][rel]:
            os.utime(target, ns=(target.stat().st_atime_ns, frozen["mtimes"][rel]))
    aa.need(inventory_times(runtime) == frozen["mtimes"], "A2 input mtimes differ after restoration")


def refuse_installation(root):
    for base in (Path(os.environ["LOCALAPPDATA"]), Path(os.environ["MAPID_AA_KNOWN_LOCAL"])):
        for name in ("BlueMapIDLabDeployment", "BlueMapIDLabSetupCache", "PokemonBlueDessastreParadoxal"):
            aa.need(not os.path.lexists(base / name), "existing installation or install cache refused: " + name)
    aa.need(not os.path.lexists(root / "BlueMapIDLabDeployment"), "QA deployment unexpectedly exists")


def park_generated(root, area, arm, generated):
    """Release the short paths for A2 without deleting protected Git packs."""
    root = aa.plain(root)
    area = aa.plain(area)
    aa.need(arm in aa.ARMS and area == root / aa.WORK, "unexpected A/A recipe area")
    expected = tuple(area / name for name in (
        "project/game", "project/.blue-work", "project/kalos-provenance", "scratch",
    ))
    aa.need(tuple(generated) == expected, "unexpected arm staging path")
    parked = aa.plain(root / f"parked-{arm}")
    aa.need(not os.path.lexists(parked), "arm evidence already parked")
    named = ("stock", "build", "provenance", "scratch")
    for source in expected:
        aa.need(aa.plain(source).is_dir(), "missing arm staging directory")
    parked.mkdir()
    for source, name in zip(expected, named):
        target = aa.plain(parked / name)
        aa.need(not os.path.lexists(target), "target for arm evidence occupied")
        os.rename(source, target)
    print(f"MAPID_R12_AA_ARM_PARKED arm={arm} trees=4 purge=0", flush=True)


def arm_main(root, arm):
    refuse_installation(root)
    area = aa.plain(root / aa.WORK)
    project = aa.plain(area / "project")
    scratch = aa.plain(area / "scratch")
    seven = aa.plain(area / "x64/7za.exe")
    git = aa.plain(area / "git/cmd/git.exe")
    pinned = aa.deployment(project)
    cache = aa.plain(area.parent / "source-archives")
    tool_receipt = aa.read_json(root / "tool-pins.json")
    context_path = root / "context.json"
    freeze_path = root / "native-input.json"
    original_scratch = project / ".blue-work"
    generated = (project / "game", original_scratch, project / "kalos-provenance", scratch)
    aa.need(not any(os.path.lexists(p) for p in (*generated, area / "run")), "recipe area is not fresh")
    scratch.mkdir()
    sys.path.insert(0, str(project))
    from scripts.mapid_windows import acquire_inputs, stage_checkout, runtime_prepare, physical_prologue_release

    archive = acquire_inputs.acquire_inputs(scratch, seven, git, archive_cache=cache)
    frlg = cache / ("frlg-" + aa.INGREDIENTS["frlg_sha256"] + ".rar")
    ingredients = dict(tool_receipt, johto_sha256=digest(archive), frlg_sha256=digest(frlg),
                       decades_commit=acquire_inputs.DECADES_REV, kalos_commit=acquire_inputs.KALOS_REV)
    aa.need(ingredients == aa.INGREDIENTS, "recipe input pins differ")
    stage_checkout.stage_recipe(scratch, seven, portable=True, johto_archive=archive)
    mesa = aa.plain(root / "mesa")
    renderer = {p.name: digest(p) for p in sorted((mesa / "x64").iterdir())}
    original_native = runtime_prepare.run_native
    original_finish = physical_prologue_release.finish_prepared

    def observe_native(game, tmp, renderer_dir, *, physical_ids=None):
        aa.need(game == area / "run" and tmp == scratch and renderer_dir == mesa and physical_ids,
                "pinned short native path or physical configuration differs")
        profile = scratch / "blue-mapid-setup-build-profile"
        aa.need(not os.path.lexists(profile), "compiler profile is not fresh")
        times = inventory_times(game)
        rows = pinned.inventory(game)
        if arm == "A1":
            frozen = {"files": rows, "mtimes": times, "renderer": renderer}
            write_new(freeze_path, frozen)
            write_new(context_path, {
                "revision": aa.REVISION, "ingredients": ingredients, "profile": "disposable",
                "restore_sha256": digest(freeze_path),
                "run": [os.environ[k] for k in ("GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT", "GITHUB_JOB")],
            })
        else:
            context = aa.current_context(root)
            aa.need(context["restore_sha256"] == digest(freeze_path), "frozen witness changed")
            frozen = aa.read_json(freeze_path)
            aa.need(renderer == frozen["renderer"], "renderer files differ")
            match_inputs(game, rows, frozen)
        aa.capture(root, arm, "pre_native")
        result = original_native(game, tmp, renderer_dir, physical_ids=physical_ids)
        raw = metrics.read_blob(aa.plain(game / metrics.RELATIVE))
        with (root / f"{arm}-species_metrics.dat").open("xb") as output:
            output.write(raw)
        return result

    def observe_finish(*args, **kwargs):
        runtime = original_finish(*args, **kwargs)
        aa.capture(root, arm, "scripts_restored")
        return runtime

    runtime_prepare.run_native = observe_native
    physical_prologue_release.finish_prepared = observe_finish
    try:
        runtime = physical_prologue_release.prepare(scratch, seven, archive, mesa=mesa)
    finally:
        runtime_prepare.run_native = original_native
        physical_prologue_release.finish_prepared = original_finish
    aa.need(runtime == original_scratch / "kanto-mapid-reindexed-182", "unexpected prepared runtime")
    aa.capture(root, arm, "sealed")
    snapshot = aa.read_json(root / f"{arm}-sealed.json")
    manifest = {"schema": pinned.OWNER, "revision": aa.REVISION, "files": snapshot["files"]}
    print(f"MAPID_R12_AA_SEALED arm={arm} manifest_sha256={sha256(pinned.wire(manifest)).hexdigest()}", flush=True)
    refuse_installation(root)
    park_generated(root, area, arm, generated)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arm", choices=aa.ARMS)
    arm_main(aa.hosted_root(), parser.parse_args().arm)


if __name__ == "__main__":
    main()
