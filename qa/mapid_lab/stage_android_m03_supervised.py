"""Stage a diagnostic-first Android QA copy from a clean local source checkout.

Never export the stock tree, start an engine, run ADB, or write a user save.
The staged entry initially does not reach Main. This is not an installer.
"""
import argparse
import json
from pathlib import Path
import re
import stat

from android_m03_boot_preflight import compose_inert_probe, guarded_probe
from android_m03_compose_smoke import shared_snapshot, write_candidate
from compose_android_m03_boot_probe import git, sha256
from verify_android_pilot_overlay import verify
from windows_boot import DONOR, need


def build(work, donor, overlay, nonce, *, host_ruby=True):
    need(re.fullmatch(r"[0-9a-f]{24}", nonce), "invalid isolated folder token")
    for p in (work, donor, overlay):
        need(p.is_absolute() and p.resolve(strict=True) == p
             and not (getattr(p.lstat(), "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT),
             "linked or noncanonical stage path refused")
    need(work.is_dir() and work.name.startswith("m03-workbench-"), "use a dedicated QA workbench")
    need(donor.name == "blue-m03-donor" and donor.parent == work.parent
         and overlay.name == ("blue-mapid-m03-overlay-runtime" if host_ruby
                              else "blue-mapid-m03-overlay-python")
         and overlay.parent == work.parent / "blue-m03-stage", "unrecognized source checkout or overlay isolation")
    need(git(donor, "rev-parse", "HEAD").decode().strip() == DONOR
         and not git(donor, "status", "--porcelain"), "source must be clean and pinned")
    root = work / f"BlueMapIDM03-{nonce}"
    manifest = work / "manifest.json"
    need(not root.exists() and not manifest.exists() and not root.is_symlink() and not manifest.is_symlink()
         and not list(work.iterdir()), "workbench is not empty")
    proof = verify(donor, overlay, sha256((donor / "Data/MapInfos.rxdata").read_bytes()))
    helper = Path(__file__).with_name("android_m03_explicit_save_root.rb").read_bytes()
    stock = (donor / "Data/Scripts.rxdata").read_bytes()
    probe = (guarded_probe(stock, helper, nonce) if host_ruby
             else compose_inert_probe(stock, helper, nonce)[0])
    skipped = write_candidate(root, donor, overlay, proof, nonce, probe)
    shared, files = shared_snapshot(root)
    need(all(k in files for k in ("Game.exe", "Game.ini", "mkxp.json", "Data/Map10000.rxdata",
                                  "m03-profile-owner")), "diagnostic folder incomplete")
    need(not any(k.lower().endswith((".rgssad", ".rga")) for k in files), "alternate archive refused")
    with manifest.open("x", encoding="ascii") as m:
        json.dump({"nonce": nonce, "shared": shared, "diagnostic_scripts_sha256": sha256(probe),
                   "immutable_files": files, "maps": len(proof["map_sha256"])}, m, sort_keys=True)
    return len(files), skipped


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("donor", type=Path)
    p.add_argument("overlay", type=Path)
    p.add_argument("--nonce", required=True)
    p.add_argument("--no-host-ruby", action="store_true", help="assemble only the inert diagnostic")
    a = p.parse_args()
    count, skipped = build(a.work, a.donor, a.overlay, a.nonce, host_ruby=not a.no_host_ruby)
    print(f"MAPID_M03_DIAGNOSTIC_FIRST_STAGE_OK immutable={count} plugins_skipped={skipped} launched=false native=false")


if __name__ == "__main__":
    main()
