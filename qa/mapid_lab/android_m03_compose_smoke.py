"""Compose an inactive Android smoke candidate in hosted scratch only.

Not the release recipe. No plugins, no game execution, no save, no upload.
"""
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import sys

from android_m03_inert_observer_assembly import assemble, rows_
from compose_android_m03_boot_probe import entries, git, profiles, sha256
from android_m03_fixture_spawn_draft import START
import zlib
from verify_android_pilot_overlay import IDS, verify
from windows_boot import DONOR, need

CACHE = "pluginscripts.rxdata"


def shared_snapshot(root):
    """Fingerprint immutable QA inputs without reading the synthetic slot."""
    mutable = {"M03-Synthetic-Saves/Game.rxdata": 16 * 1024 * 1024,
               "M03-Evidence/ui-preflight.txt": 256, "M03-Evidence/ui-start-new.txt": 256,
               "M03-Evidence/ui-start-continue.txt": 256, "M03-Evidence/ui-saved.txt": 16384, "M03-Evidence/ui-resumed.txt": 16384}
    files = {}
    for path in sorted(root.rglob("*")):
        need(not path.is_symlink(), "linked QA input")
        rel = path.relative_to(root).as_posix()
        report_area = rel.split("/", 1)[0] in {"M03-Synthetic-Saves", "M03-Evidence"}
        if path.is_dir():
            need(not report_area or "/" not in rel, "nested QA directory")
            continue
        need(path.is_file() and path.stat().st_nlink == 1, "nonexclusive QA file")
        if report_area:
            need(rel in mutable and 0 < path.stat().st_size <= mutable[rel], "unexpected mutable entry")
            continue
        if rel == "Data/Scripts.rxdata":
            continue
        with path.open("rb") as stream:
            files[rel] = hashlib.file_digest(stream, "sha256").hexdigest()
    return sha256(json.dumps(files, sort_keys=True, separators=(",", ":")).encode()), files


def snapshot_selftest(work):
    from tempfile import TemporaryDirectory
    with TemporaryDirectory(dir=work, prefix="m03-snapshot-qa-") as name:
        root = Path(name)
        for d in ("Data", "M03-Synthetic-Saves", "M03-Evidence"):
            (root / d).mkdir()
        m = root / "Data/Map10000.rxdata"
        m.write_bytes(b"test map")
        initial, _ = shared_snapshot(root)
        (root / "Data/Scripts.rxdata").write_bytes(b"separate boot")
        (root / "M03-Synthetic-Saves/Game.rxdata").write_bytes(b"synthetic save")
        (root / "M03-Evidence/ui-saved.txt").write_bytes(b"synthetic report")
        for mode in ("new", "continue"):
            (root / f"M03-Evidence/ui-start-{mode}.txt").write_bytes(b"synthetic start report")
        need(shared_snapshot(root)[0] == initial, "test files changed immutable snapshot")
        m.write_bytes(b"drift")
        need(shared_snapshot(root)[0] != initial, "map drift was not detected")
        (root / "M03-Synthetic-Saves/Backup.rxdata").write_bytes(b"unexpected")
        try:
            shared_snapshot(root)
        except ValueError:
            return
        raise ValueError("unexpected save was ignored")


def binding(root, archives, boots):
    need(set(archives) == set(boots) == {"new", "continue"} and
         len(set(boots.values())) == 2, "boot tokens must differ")
    shared, files = shared_snapshot(root)
    hashes = {mode: sha256(value) for mode, value in archives.items()}
    need(len(set(hashes.values())) == 2 and
         sha256((root / "Data/Scripts.rxdata").read_bytes()) == hashes["new"],
         "wrong script binding")
    need(all(name in files for name in ("Game.exe", "mkxp.json", "Data/MapInfos.rxdata",
                                       "Data/Map10000.rxdata", "m03-profile-owner")),
         "missing required shared file")
    return {mode: {"shared": shared, "scripts": hashes[mode], "boot": boots[mode]}
            for mode in archives}


def write_candidate(root, donor, overlay, proof, nonce, archive):
    root.mkdir(mode=0o700)
    (root / "Plugins").mkdir()
    (root / "M03-Synthetic-Saves").mkdir()
    (root / "M03-Evidence").mkdir()
    (root / "m03-profile-owner").write_text(nonce + "\n", encoding="ascii")
    skipped = 0
    for parts in entries(donor):
        if (parts[0].lower() == "plugins" or any(x.lower() == CACHE for x in parts)
                or parts == ("preload.rb",)):
            skipped += 1
            continue
        src = donor.joinpath(*parts)
        dst = root.joinpath(*parts)
        need(src.is_file() and src.resolve(strict=True) == src, "linked runtime input")
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
    need(skipped > 1, "plugin exclusion did not encounter stock input")
    (root / "Data/Scripts.rxdata").write_bytes(archive)
    config = root / "mkxp.json"
    config.write_text(profiles(config.read_text(encoding="utf-8"), nonce), encoding="utf-8")
    for f in sorted((overlay / "Data").iterdir()):
        dst = root / "Data" / f.name
        need(f.name == "MapInfos.rxdata" or not dst.exists(), "map target occupied")
        shutil.copyfile(f, dst)
    need(all(sha256((root / f"Data/Map{i:03d}.rxdata").read_bytes()) ==
             proof["map_sha256"][str(i)] for i in IDS), "overlay bytes changed")
    need(not any((root / "Plugins").iterdir()) and not any((root / "M03-Synthetic-Saves").iterdir()) and
         not any(p.name.lower() == CACHE or p.is_symlink() for p in root.rglob("*")), "candidate guard failed")
    need(not git(donor, "status", "--porcelain"), "upstream donor was changed")
    return skipped


def main(donor, overlay):
    need(os.getenv("GITHUB_ACTIONS") == "true" and os.getenv("RUNNER_OS") == "Linux" and
         os.getenv("GITHUB_REPOSITORY") == "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
         os.getenv("GITHUB_REF") == "refs/heads/qa/mapid-m03-joiplay-pilot-source", "hosted QA only")
    work = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    snapshot_selftest(work)
    donor = donor.resolve(strict=True)
    overlay = overlay.resolve(strict=True)
    need(donor.parent == work and overlay.parent == work / "blue-m03-stage", "invalid input location")
    need(git(donor, "rev-parse", "HEAD").decode().strip() == DONOR and
         not git(donor, "status", "--porcelain"), "wrong or dirty donor")
    proof = verify(donor, overlay, sha256((donor / "Data/MapInfos.rxdata").read_bytes()))
    nonce = secrets.token_hex(12)
    root = work / f"BlueMapIDM03-{nonce}"
    helper = Path(__file__).with_name("android_m03_explicit_save_root.rb").read_bytes()
    observer = Path(__file__).with_name("android_m03_explicit_observer.rb").read_bytes()
    original = (donor / "Data/Scripts.rxdata").read_bytes()
    boots = {mode: secrets.token_hex(12) for mode in ("new", "continue")}
    archive, new_count = assemble(original, helper, observer, nonce, boots["new"], "new",
                                  fixture_spawn=True)
    # Continue stays inert. No surrogate save is created for the plumbing check.
    continuation, continue_count = assemble(original, helper, observer, nonce, boots["continue"],
                                            "continue", "a4" * 32, fixture_spawn=True)
    for data, count in ((archive, 1), (continuation, 0)):
        title = [zlib.decompress(row[2]) for row in rows_(data) if row[1] == b"UI_Load"]
        need(len(title) == 1 and title[0].count(START) == count and
             title[0].count(b"Game.load(@save_data)") == 1, "boot mode changed title behavior")
    need(new_count == continue_count == 4 and len(rows_(archive)) == len(rows_(original)),
         "exact bundled observers not verified")

    skipped = write_candidate(root, donor, overlay, proof, nonce, archive)
    manifests = binding(root, {"new": archive, "continue": continuation}, boots)
    need(manifests["new"]["shared"] == manifests["continue"]["shared"],
         "boots do not refer to the same shared files")
    print("MAPID_M03_SHARED_SNAPSHOT_OK mutable_allowlist=6 map_drift=detected backup=refused native=false")
    print("MAPID_M03_BOOT_PAIR_BOUND modes=2 spawn=999,10,6 shared_manifest=1 distinct_scripts=2 native=false armed=false")
    print(f"MAPID_M03_PLUGIN_FREE_SMOKE_COMPOSED maps=7 skipped={skipped} save_slots=0 ui_hooks=2 boot_modes=2 main_armed=false native=false")


if __name__ == "__main__":
    main(*(Path(a) for a in sys.argv[1:]))
