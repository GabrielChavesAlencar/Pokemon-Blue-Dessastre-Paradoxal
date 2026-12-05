"""Compose an inactive Android smoke candidate in hosted scratch only.

Not the release recipe. No plugins, no game execution, no save, no upload.
"""
import os
from pathlib import Path
import secrets
import shutil
import sys
import zlib

from android_m03_pinned_save_bind import SAVE_SECTION, rewrite_section
from compose_android_m03_boot_probe import entries, git, profiles, sha256
from verify_android_pilot_overlay import IDS, verify
from windows_boot import DONOR, SCRIPT_SHA, Marshal, RubyString, dump, need

CACHE = "pluginscripts.rxdata"


def patched_archive(source, helper, nonce):
    need(sha256(source) == SCRIPT_SHA, "unexpected stock scripts archive")
    mar = Marshal(source)
    rows = mar.read()
    matches = [r for r in rows if r[0] == SAVE_SECTION and r[1] == b"SaveData"]
    mains = [r for r in rows if r[1] == b"Main"]
    need(mar.i == len(source) and len(matches) == len(mains) == 1, "unexpected script index")
    save_row, main_row = matches[0], mains[0]
    replacement, _ = rewrite_section(zlib.decompress(save_row[2]), helper, nonce, "new")
    save_row[2] = RubyString(zlib.compress(replacement))
    # No stock Main or subsequent gameplay can run during this composition probe.
    stopped = b'raise "M03 compose-only fixture: gameplay is not armed"\n'
    main_row[2] = RubyString(zlib.compress(stopped))
    archived = b"\x04\x08" + dump(rows)
    return archived, replacement


def main(donor, overlay):
    need(os.getenv("GITHUB_ACTIONS") == "true" and os.getenv("RUNNER_OS") == "Linux" and
         os.getenv("GITHUB_REPOSITORY") == "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
         os.getenv("GITHUB_REF") == "refs/heads/qa/mapid-m03-joiplay-pilot-source", "hosted QA only")
    work = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    donor = donor.resolve(strict=True)
    overlay = overlay.resolve(strict=True)
    need(donor.parent == work and overlay.parent == work / "blue-m03-stage", "invalid input location")
    need(git(donor, "rev-parse", "HEAD").decode().strip() == DONOR and
         not git(donor, "status", "--porcelain"), "wrong or dirty donor")
    proof = verify(donor, overlay, sha256((donor / "Data/MapInfos.rxdata").read_bytes()))
    nonce = secrets.token_hex(12)
    root = work / f"BlueMapIDM03-{nonce}"
    helper = Path(__file__).with_name("android_m03_explicit_save_root.rb").read_bytes()
    archive, ruby = patched_archive((donor / "Data/Scripts.rxdata").read_bytes(), helper, nonce)

    root.mkdir(mode=0o700)
    (root / "Plugins").mkdir()
    (root / "M03-Synthetic-Saves").mkdir()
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
    with (work / "m03-smoke-save-data-syntax.rb").open("xb") as f:
        f.write(ruby)
    print(f"MAPID_M03_PLUGIN_FREE_SMOKE_COMPOSED maps=7 skipped={skipped} save_slots=0 main_armed=false native=false")


if __name__ == "__main__":
    main(*(Path(a) for a in sys.argv[1:]))
