"""Mount exactly one authored map in a disposable runner and verify Game.exe."""
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import zlib

from alola_iki_stage import ROOT, build, need, plans
from kanto_reindexed_build import MARKER as KANTO_MARKER, stage_verified
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump

MARKER = "MAPID_ALOLA_AP02_NATIVE_IKI_STAIRS_AND_PORTS_OK"
BRANCH = "refs/heads/qa/mapid-pilot-alola-iki"
PROBE = "alola_iki_native.rb"


def inject(raw):
    stream = Marshal(raw)
    rows = stream.read()
    mains = [row for row in rows if row[1] == b"Main"]
    need(len(mains) == 1 and stream.i == len(raw), "unexpected Game.exe Main archive")
    script = zlib.decompress(mains[0][2]).decode("utf8")
    hook = "    Game.set_up_system"
    need(script.count(hook) == 1 and "AlolaIkiNative" not in script, "unexpected proof hook")
    test = '''    begin
      load "Data/alola_iki_native.rb"
      AlolaIkiNative.run
    rescue Exception => error
      File.binwrite("Data/blue-alola-iki-error.txt", error.full_message)
      exit! 1
    end
    exit
'''
    mains[0][2] = RubyString(zlib.compress(script.replace(hook, test+hook).encode("utf8")))
    return b"\x04\x08" + dump(rows)


def run(game, kanto_receipt, mesa, receipt):
    runner = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    game = game.resolve(strict=True)
    receipt = receipt.resolve()
    need(os.name == "nt" and os.getenv("GITHUB_ACTIONS") == "true" and
         os.getenv("GITHUB_REF") == BRANCH and
         game == (ROOT / ".blue-work/kanto-mapid-reindexed-178").resolve() and
         receipt.parent == runner and not receipt.exists(), "native pilot is runner/branch-only")
    proven = json.loads(kanto_receipt.read_text(encoding="utf8"))
    need(proven["marker"] == KANTO_MARKER and proven["installed_in_sandbox"] == 178,
         "missing verified Kanto predecessor")
    doc, kanto_id = plans()
    overlay = runner / "blue-alola-iki-overlay"
    staged = build(game, overlay, doc, kanto_id)
    print("MAPID_ALOLA_IKI_OVERLAY_STAGED", flush=True)
    data = game / "Data"
    proof, error = data / "blue-alola-iki-pass.txt", data / "blue-alola-iki-error.txt"
    for p in (data / "Map6000.rxdata", data / PROBE, proof, error):
        need(not os.path.lexists(p), "overlay or proof output already present")
    shutil.copy2(overlay / "Data/Map6000.rxdata", data / "Map6000.rxdata")
    shutil.copy2(overlay / "Data/MapInfos.rxdata", data / "MapInfos.rxdata")
    shutil.copy2(Path(__file__).with_suffix(".rb"), data / PROBE)
    scripts = data / "Scripts.rxdata"
    scripts.write_bytes(inject(scripts.read_bytes()))
    for f in ("opengl32.dll", "libglapi.dll", "libgallium_wgl.dll"):
        renderer = mesa / "x64" / f
        if renderer.is_file():
            shutil.copy2(renderer, game / f)
    need((game / "opengl32.dll").is_file(), "missing software renderer")
    profile = runner / "blue-alola-iki-profile"
    profile.mkdir()
    for folder in ("appdata", "local", "home", "saves"):
        (profile / folder).mkdir()
    nonce = secrets.token_hex(12)
    env = {k: v for k, v in os.environ.items() if not any(c in k.upper() for c in ("TOKEN", "SECRET"))}
    env.update(APPDATA=str(profile/"appdata"), LOCALAPPDATA=str(profile/"local"),
               USERPROFILE=str(profile/"home"), BLUE_ALOLA_IKI_PROFILE=str(profile),
               BLUE_ALOLA_IKI_NONCE=nonce, GALLIUM_DRIVER="llvmpipe", ALSOFT_DRIVERS="null")
    for i in (1, 2):
        logfile = profile / f"process-{i}.txt"
        with logfile.open("xb") as log:
            proc = subprocess.Popen([str(game/"Game.exe")], cwd=game, stdin=subprocess.DEVNULL,
                                    stdout=log, stderr=subprocess.STDOUT, env=env)
            try:
                status = proc.wait(timeout=160)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
                status = "timeout"
        if error.exists():
            raise RuntimeError(error.read_text(encoding="utf8", errors="replace")[-9000:])
        tail = logfile.read_text(encoding="utf8", errors="replace")[-7000:]
        need(status == 0, f"Game.exe failed ({status}):\n{tail}")
        if proof.exists():
            need(proof.read_text(encoding="ascii") == f"{nonce},{MARKER},6000,66,4",
                 "wrong Game.exe receipt")
            break
        if i == 2:
            raise RuntimeError("missing native proof after compile:\n"+tail)
    need((data / "PluginScripts.rxdata").is_file() and
         not (data / "blue-compile-request.txt").exists() and
         not any((profile/"saves").iterdir()), "compile/profile not clean after native proof")
    staged.update(marker=MARKER, native_playtest=True, verified_move_count=66,
                  blocked_attempt_count=4, launched_game_processes=i)
    receipt.write_text(json.dumps(staged, indent=2)+"\n", encoding="utf8")
    print(MARKER)


def prepare_kanto(receipt):
    """Reuse the verified builder from this separately guarded pilot branch."""
    work = (ROOT/".blue-work").resolve(strict=True)
    source = (work/"frlg-source/Essentials FRLG").resolve(strict=True)
    out = work/"kanto-mapid-reindexed-178"
    base = (ROOT/"game").resolve(strict=True)
    runner = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    need(os.name == "nt" and os.getenv("GITHUB_ACTIONS") == "true" and
         os.getenv("GITHUB_REF") == BRANCH and work.parent == ROOT and base.parent == ROOT and
         source.is_relative_to(work) and not os.path.lexists(out) and
         receipt.resolve().parent == runner and not os.path.lexists(receipt),
         "Kanto build requires a clean pilot runner")
    stage_verified(base, source, out, receipt)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--prepare-kanto":
        prepare_kanto(Path(sys.argv[2]))
    else:
        run(*(Path(x) for x in sys.argv[1:]))
