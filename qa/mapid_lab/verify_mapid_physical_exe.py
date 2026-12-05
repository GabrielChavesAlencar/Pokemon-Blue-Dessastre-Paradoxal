"""Verify the actual pinned .exe, installed Hoenn provider and owned desktop shortcut."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

from physical_prologue_baseline import REPO
from physical_prologue_field_tests import hoenn_from_installed
from verify_mapid_phase3 import run_setup, verify_current
from scripts.mapid_windows import deployment as d
from scripts.mapid_windows.hoenn_physical_release_adapter import RECEIPT_PATH, validate_receipt
from server.ruby_marshal import loads


BASELINE = "373fccf77f6ee08d6aec00f288531dec65a9e0f5"


def install_over_previous(tmp, deploy, exe):
    """Exercise both real installers; the save sentinel is never opened by the game."""
    from mapid_five_start_native import SAVE_DIR
    older = d.plain(tmp / "Blue-MapID-Lab-Previous.exe")
    baseline_log = run_setup(older, "--install")
    d.need("MAPID_SETUP_PHYSICAL_PORTABLE_READY maps=991 connections=110" in baseline_log,
           "baseline did not install the delivered physical recipe")
    previous = verify_current(deploy, BASELINE)
    profile = d.all_parents(Path(os.environ["APPDATA"]) / SAVE_DIR)
    d.need(not os.path.lexists(profile), "expected a disposable profile before update")
    profile.mkdir(parents=True)
    slot = profile / "File A.rxdata"
    sentinel = b"MapID hosted update: disposable save preservation sentinel\n"
    try:
        with slot.open("xb") as stream:
            stream.write(sentinel)
        timestamp = slot.stat().st_mtime_ns
        log = run_setup(exe, "--install")
        d.need(d.plain(slot).read_bytes() == sentinel and slot.stat().st_mtime_ns == timestamp,
               "updating changed the disposable save")
        d.need(d.read_state(deploy)["previous"] == previous,
               "installer lost the previous verified version")
        d.verify(deploy / "versions" / BASELINE, BASELINE, previous["manifest_sha256"])
        print("MAPID_HOSTED_UPDATE_SAVE_PRESERVED_OK", flush=True)
        return log
    finally:
        if slot.is_file() and not slot.is_symlink() and slot.read_bytes() == sentinel:
            slot.unlink()
        if profile.is_dir() and not any(profile.iterdir()):
            profile.rmdir()


def desktop_link():
    command = """$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[Text.Encoding]::UTF8
$link=Join-Path ([Environment]::GetFolderPath('DesktopDirectory')) 'Pokemon Blue - MapID Lab.lnk'
if(!(Test-Path -LiteralPath $link -PathType Leaf)){throw 'MapID desktop shortcut absent'}
$obj=(New-Object -ComObject WScript.Shell).CreateShortcut($link)
@{ path=$link; target=$obj.TargetPath; work=$obj.WorkingDirectory; args=$obj.Arguments; owner=$obj.Description } |
    ConvertTo-Json -Compress
"""
    output = subprocess.check_output(["pwsh","-NoProfile","-NonInteractive","-Command",command],
                                     text=True,encoding="utf-8",timeout=30)
    return json.loads(output)


def run(tmp, mesa, rev):
    d.need(os.name=="nt" and os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and
           os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("GITHUB_REPOSITORY")==REPO and
           os.getenv("GITHUB_REF") in ("refs/heads/qa/mapid-physical-installer-parity","refs/heads/qa/mapid-iniciais-hoenn-fixes") and
           tmp==Path(os.environ["RUNNER_TEMP"]).resolve(strict=True) and
           rev==os.getenv("GITHUB_SHA") and mesa.is_relative_to(tmp), "hosted parity runner only")
    deploy = d.all_parents(Path(os.environ["LOCALAPPDATA"])/"BlueMapIDLabDeployment")
    exe = d.plain(tmp/"Blue-MapID-Lab.exe")
    d.need(not deploy.exists(), "clean actual executable case requires an empty hosted Lab")
    log = install_over_previous(tmp, deploy, exe)
    d.need("MAPID_SETUP_PHYSICAL_PORTABLE_READY maps=991 connections=110" in log and
           "MAPID_SETUP_DESKTOP_LINK_OK direct_game=1" in log, "portable world or desktop link missing")
    d.need("MAPID_JOHTO_VERIFIED_FIELD_BGM_STAGED maps=6/75 tracks=5/5 new_bark=1 elm=1 route29=1 cherrygrove=1" in log and
           "MAPID_SINNOH_OPENING_BGM_STAGED maps=10/10 tracks=7/7 daytime=4 nighttime=3" in log,
           "installer did not stage all required regional music; do not deliver")
    state = verify_current(deploy,rev)
    game = deploy/"versions"/rev/"runtime"
    data = game/"Data"
    index = loads((data/"MapInfos.rxdata").read_bytes())
    seams = loads((data/"map_connections.dat").read_bytes())
    d.need(len(index)==991 and len(seams)==110 and 1074 in index, "installed physical tables missing")
    raw = d.plain(game/RECEIPT_PATH).read_bytes()
    receipt = validate_receipt(raw, expected_receipt_sha256=sha256(raw).hexdigest())
    hashes = {m:receipt["map_"+m] for m in ("2000","2001","2004")}
    link = desktop_link()
    d.need(Path(link["target"]).resolve(strict=True)==game/"Game.exe" and
           Path(link["work"]).resolve(strict=True)==game and link["args"]=="" and
           link["owner"]=="Blue MapID Lab - atalho direto para o jogo", "shortcut is not direct")
    link_path=d.plain(Path(link["path"]))
    stamped=(link_path.stat().st_mtime_ns,sha256(link_path.read_bytes()).hexdigest())
    second=run_setup(exe,"--install")
    d.need("MAPID_SETUP_PHYSICAL_PORTABLE_READY" not in second and
           "MAPID_JOHTO_VERIFIED_FIELD_BGM_STAGED" not in second and
           "MAPID_SINNOH_OPENING_BGM_STAGED" not in second and
           "MAPID_SETUP_OFFICIAL_RECIPE_CHECKOUT_OK" not in second and verify_current(deploy,rev)==state and
           (link_path.stat().st_mtime_ns,sha256(link_path.read_bytes()).hexdigest())==stamped,
           "an unchanged install repeated checkout, assembly or shortcut rewrite")
    if os.getenv("BLUE_MAPID_QA_NATIVE_STARTUP_DISCRIMINATOR") == "1":
        # Verify the requested audio immediately after the verified upgrade.
        # Both hosted observers are disposable and no result bypasses release gates.
        from mapid_five_start_native import SAVE_DIR
        from native_startup_discriminator import run as compare_hosted_title
        from regional_opening_audio_native import run as witness_opening_audio
        from traceback import print_exc
        live_profile = d.all_parents(Path(os.environ["APPDATA"]) / SAVE_DIR)
        failures = []
        for label, check in (("opening_audio", witness_opening_audio),
                             ("startup_aba", compare_hosted_title)):
            d.need(not os.path.lexists(live_profile),
                   "refusing another game while an active profile remains")
            try:
                check(tmp, mesa, rev)
            except (ValueError, RuntimeError, OSError) as error:
                failures.append(label)
                print(f"MAPID_INDEPENDENT_HOSTED_PROBE_FAILED {label}: {error}", flush=True)
                print_exc()
            d.need(not os.path.lexists(live_profile) and verify_current(deploy,rev)==state,
                   "hosted probe left an active profile or mutated the installed runtime")
        d.need(not failures, "hosted opening audio or startup proof failed: " + ",".join(failures))
    # Keep QA observer external: use the release's normal boot and binding, then trace it.
    hoenn_from_installed(deploy,tmp,mesa,rev,hashes,portable=True)
    d.need(verify_current(deploy,rev)==state, "play proof mutated the installed runtime")
    print("MAPID_PHYSICAL_EXE_PARITY_OK maps=991 links=110 desktop_direct=1 unchanged_repeat=1 hoenn_real_release_continue=1",
          flush=True)


if __name__ == "__main__":
    native_temp,native_mesa=(Path(p).resolve(strict=True) for p in sys.argv[1:3])
    run(native_temp,native_mesa,sys.argv[3])
