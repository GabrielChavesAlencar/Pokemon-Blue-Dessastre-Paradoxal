"""Read-only A/A diagnostics for the fixed 991-map parent. No acceptance gate."""
import argparse
from hashlib import sha1
import json
import os
from pathlib import Path
import re
import stat
import subprocess
from types import ModuleType

REPOSITORY = "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
REVISION = "373fccf77f6ee08d6aec00f288531dec65a9e0f5"
DEPLOYMENT_BLOB = "4d6009f4ec4b711da3954f7eee099e1b080c4c65"
INGREDIENTS = {
    "decades_commit": "ff6091b23603b3298ad72a7584b02a51e1d01c0e",
    "kalos_commit": "20205a1ef79766b783b72add9989741ad46c3888",
    "johto_sha256": "0ec75515960c8ce8a5b415afb6698ceb3ad141448f0196f8659c3bcf6e436db2",
    "frlg_sha256": "48883c8217bcd9e7fa1b9446bddaa9db5f9715a7ba73ac02785b6660769e2683",
    "python_sha256": "90905e64a840557d8c1bc4f5b74db3d7ee85e3ffb217611cac1c7813acea4159",
    "git_sha256": "e3bf78351fe777fba47ddee5950082f8a98bb0f02604fdc7ba3ee2cb68ffa877",
    "seven_zip_sha256": "396c180f12d2247c24b0b1fcd482c6fc2a2700f61211ffede1061dd971f5e104",
    "seven_zip_bootstrap_sha256": "e80db2dad715a6c5adabe292d31ed54e11f4e9b99ca349827b50573b175891bc",
    "mesa_sha256": "da0f71d9181b672c1918f3c342f11118c687f6059a46b16502845160733cc388",
}
CHECKPOINTS = ("pre_native", "scripts_restored", "sealed")
ARMS = ("A1", "A2")
WORK = Path("BlueMapIDLabSetupCache/recipe-aa")
SCRIPTS = "Data/Scripts.rxdata"
MAX_SNAPSHOT = 32 * 1024 * 1024
IDENTIFIER = re.compile(r"[a-zA-Z0-9_-]{1,80}\Z")
HEX = re.compile(r"[0-9a-f]{64}\Z")
SAVE_FILE = re.compile(r"(?:Game|File |Auto ).*\.(?:rxdata|sav)(?:\.bak)?\Z", re.I)


def need(ok, why):
    if not ok:
        raise ValueError(why)


def plain(path):
    """Refuse symlinks and junctions in the disposable path ancestors."""
    path = path.absolute()
    for part in (path, *path.parents):
        if os.path.lexists(part):
            attrs = part.lstat()
            need(not stat.S_ISLNK(attrs.st_mode) and
                 not getattr(attrs, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0),
                 "redirected QA path")
    return path


def read_json(path):
    path = plain(path)
    info = path.lstat()
    need(stat.S_ISREG(info.st_mode) and info.st_size <= MAX_SNAPSHOT, "invalid QA snapshot file")
    with path.open("rb") as source:
        raw = source.read(MAX_SNAPSHOT + 1)
    need(len(raw) <= MAX_SNAPSHOT, "oversized QA snapshot")
    return json.loads(raw, object_pairs_hook=unique_object)


def unique_object(pairs):
    value = dict(pairs)
    need(len(value) == len(pairs), "duplicate key in QA snapshot")
    return value


def validate_context(value):
    need(type(value) is dict and set(value) == {"revision", "ingredients", "restore_sha256", "run", "profile"},
         "unexpected A/A context")
    need(value["revision"] == REVISION and value["ingredients"] == INGREDIENTS,
         "unexpected recipe or ingredient pins")
    run = value["run"]
    need(type(run) is list and len(run) == 3 and
         all(type(x) is str and IDENTIFIER.fullmatch(x) for x in run), "invalid hosted job witness")
    need(value["profile"] == "disposable" and isinstance(value["restore_sha256"], str) and
         HEX.fullmatch(value["restore_sha256"]), "missing disposable profile or frozen restore witness")


def validate_path(name):
    parts = name.split("/")
    need(all(p and p not in (".", "..") and not p.endswith((".", " ")) and
             not any(ord(c) < 32 or c in '\\<>:"|?*' for c in p) for p in parts),
         "invalid relative QA path")
    lower = [p.casefold() for p in parts]
    in_art = lower[0] == "graphics"
    need(".git" not in lower and "appdata" not in lower and
         (in_art or not {"save", "saves"}.intersection(lower)) and
         not lower[-1].endswith((".sav", ".rxsave", ".sav.bak", ".rxsave.bak")) and
         not SAVE_FILE.fullmatch(parts[-1]), "save or private path refused")


def validate_rows(rows):
    need(type(rows) is dict and rows, "missing checkpoint inventory")
    folded = set()
    for name, row in rows.items():
        validate_path(name)
        need(name.casefold() not in folded, "case-colliding QA paths")
        folded.add(name.casefold())
        need(type(row) is dict and set(row) == {"size", "sha256"} and
             type(row["size"]) is int and row["size"] >= 0 and type(row["sha256"]) is str and
             HEX.fullmatch(row["sha256"]), "invalid runtime inventory row")


def inventory_diff(a, b):
    return {name: {"a1": a.get(name), "a2": b.get(name)}
            for name in sorted(a.keys() | b.keys()) if a.get(name) != b.get(name)}


def compare(snapshots):
    need(set(snapshots) == {(arm, point) for arm in ARMS for point in CHECKPOINTS},
         "A/A requires both arms at all three checkpoints")
    for (arm, point), item in snapshots.items():
        need(type(item) is dict and set(item) == {"arm", "checkpoint", "context", "files"} and
             item["arm"] == arm and item["checkpoint"] == point, "checkpoint identity differs")
        validate_rows(item["files"])
    context = snapshots[ARMS[0], CHECKPOINTS[0]]["context"]
    validate_context(context)
    need(all(item["context"] == context for item in snapshots.values()), "common context differs")
    differences = {point: inventory_diff(*(snapshots[arm, point]["files"] for arm in ARMS))
                   for point in CHECKPOINTS}
    restored = {}
    for arm in ARMS:
        before = snapshots[arm, "pre_native"]["files"].get(SCRIPTS)
        after = snapshots[arm, "scripts_restored"]["files"].get(SCRIPTS)
        restored[arm] = before is not None and before == after
    return {"diagnostic_only": True, "reproducible": not any(differences.values()) and all(restored.values()),
            "scripts_restored": restored, "first_difference": next((p for p in CHECKPOINTS if differences[p]), None),
            "differences": differences}


def hosted_root():
    need(os.name == "nt" and os.getenv("GITHUB_ACTIONS") == "true" and
         os.getenv("RUNNER_ENVIRONMENT") == "github-hosted" and os.getenv("GITHUB_REPOSITORY") == REPOSITORY,
         "requires the disposable hosted Windows QA job")
    root = plain(Path(os.environ["RUNNER_TEMP"]) / "kalos-r12-aa")
    need(root.is_dir(), "dedicated A/A root missing")
    return root


def current_context(root):
    context = read_json(root / "context.json")
    validate_context(context)
    need(context["run"] == [os.environ[k] for k in ("GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT", "GITHUB_JOB")],
         "context is not for this hosted job")
    return context


def deployment(project):
    actual = subprocess.check_output(["git", "--no-replace-objects", "-C", str(project),
                                      "rev-parse", "--verify", "HEAD"], text=True).strip()
    need(actual == REVISION, "recipe checkout differs")
    path = plain(project / "scripts/mapid_windows/deployment.py")
    raw = path.read_bytes()
    need(sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest() == DEPLOYMENT_BLOB,
         "installer inventory source differs")
    module = ModuleType("pinned_deployment")
    exec(compile(raw, "deployment.py", "exec"), module.__dict__)
    return module


def check_disposable_profile(profile):
    """Check the owned roots without walking or ingesting profile contents."""
    profile = plain(profile)
    need(profile.is_dir(), "disposable compiler profile missing")
    for child in ("roaming", "local", "home"):
        need(plain(profile / child).is_dir(), "disposable compiler profile layout differs")


def capture(root, arm, point):
    """Record one checkpoint in an isolated caller's exact owned scratch path."""
    need(arm in ARMS and point in CHECKPOINTS, "invalid checkpoint identity")
    context = current_context(root)
    work = plain(root / WORK)
    project = plain(work / "project")
    profile = plain(work / "scratch/blue-mapid-setup-build-profile")
    if point == "pre_native":
        need(not os.path.lexists(profile), "compiler profile must start absent")
    else:
        check_disposable_profile(profile)
    runtime = plain(work / "run" if point == "pre_native" else project / ".blue-work/kanto-mapid-reindexed-182")
    # Refuse private paths before calling the pinned installer's inventory reader.
    for child in runtime.rglob("*"):
        plain(child)
        validate_path(child.relative_to(runtime).as_posix())
    rows = deployment(project).inventory(runtime)
    validate_rows(rows)
    need(SCRIPTS in rows and "Data/MapInfos.rxdata" in rows and
         sum(bool(re.fullmatch(r"Data/Map\d+\.rxdata", name)) for name in rows) == 991,
         "not the expected 991-map runtime")
    with (root / f"{arm}-{point}.json").open("x", encoding="utf8") as out:
        json.dump({"arm": arm, "checkpoint": point, "context": context, "files": rows}, out, sort_keys=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    command = sub.add_parser("capture")
    command.add_argument("arm", choices=ARMS)
    command.add_argument("point", choices=CHECKPOINTS)
    sub.add_parser("compare")
    args = parser.parse_args()
    root = hosted_root()
    if args.action == "capture":
        capture(root, args.arm, args.point)
        return 0
    snapshots = {(arm, point): read_json(root / f"{arm}-{point}.json")
                 for arm in ARMS for point in CHECKPOINTS}
    result = compare(snapshots)
    context = current_context(root)
    need(all(item["context"] == context for item in snapshots.values()), "snapshots are not from this hosted job")
    print(json.dumps(result, sort_keys=True))
    from species_metrics_aa import compare_captured, read_blob
    blobs = {arm: read_blob(plain(root / f"{arm}-species_metrics.dat")) for arm in ARMS}
    print("MAPID_R12_AA_SPECIES_METRICS", json.dumps(compare_captured(blobs, snapshots), sort_keys=True))
    return 0 if result["reproducible"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
