"""Launch the original Decades Windows runtime twice in scratch, never an installer."""
import hashlib
import json
import os
import secrets
import shutil
import subprocess
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump  # noqa: E402

DONOR = "ff6091b23603b3298ad72a7584b02a51e1d01c0e"
SCRIPT_SHA = "45a274306e513d760670d6b01803d9b12d797ce97efb388bbde6f73c18a52bda"
IDS = (999, 1000, 1001, 5000, 9000, 9999, 10000)
SLOT = "Blue MapID Lab Synthetic.rxdata"


def need(ok, message):
    if not ok:
        raise ValueError(message)


def patch(stock, code):
    need(hashlib.sha256(stock).hexdigest() == SCRIPT_SHA, "original Scripts digest differs")
    decoder = Marshal(stock)
    rows = decoder.read()
    main = [r for r in rows if r[1] == b"Main"]
    need(decoder.i == len(stock) and len(main) == 1, "unexpected Main structure")
    main[0][2] = RubyString(zlib.compress(code))
    return b"\x04\x08" + dump(rows)


def run(game, fixture, mesa, receipt):
    runner = Path(os.environ["RUNNER_TEMP"]).resolve()
    game = game.resolve(strict=True)
    need(os.name == "nt" and os.getenv("GITHUB_ACTIONS") == "true"
         and game.parent == runner and game.name == "blue-mapid-donor", "not isolated Windows QA")
    sha = subprocess.check_output(["git", "-C", str(game), "rev-parse", "HEAD"], text=True).strip()
    need(sha == DONOR, "unexpected donor revision")
    profile = runner / "blue-mapid-native-profile"
    profile.mkdir()
    for name in ("appdata", "localappdata", "saves"):
        (profile / name).mkdir()
    fixture_target = game / "BlueMapIDFixture"
    expected = {"MapInfos.rxdata"} | {f"Map{x:03d}.rxdata" for x in IDS}
    need({f.name for f in fixture.iterdir()} == expected, "wrong fixture artifact")
    for f in fixture.iterdir():
        need(f.is_file() and not f.is_symlink() and f.stat().st_size < 100_000, "invalid fixture file")
    shutil.copytree(fixture, fixture_target)
    for name in ("opengl32.dll", "libglapi.dll", "libgallium_wgl.dll"):
        source = mesa / "x64" / name
        if source.is_file():
            shutil.copy2(source, game / name)
    need((game / "opengl32.dll").is_file(), "headless OpenGL not staged")
    stock = game / "Data/Scripts.rxdata"
    patched = patch(stock.read_bytes(), (ROOT / "qa/mapid_lab/windows_check.rb").read_bytes())
    stock.write_bytes(patched)
    token = secrets.token_hex(12)
    env = {k: v for k, v in os.environ.items() if not any(x in k.upper() for x in ("TOKEN", "SECRET"))}
    env.update(BLUE_MAPID_PROFILE=str(profile), BLUE_MAPID_NONCE=token,
               APPDATA=str(profile / "appdata"), LOCALAPPDATA=str(profile / "localappdata"),
               USERPROFILE=str(profile), GALLIUM_DRIVER="llvmpipe", ALSOFT_DRIVERS="null")
    results = []
    for mode in ("save", "reload"):
        path = profile / f"{mode}.txt"
        stage = profile / "stage.txt"
        log = profile / f"{mode}.log"
        with log.open("xb") as f:
            process = subprocess.Popen([str(game / "Game.exe")], cwd=game,
                                       env=dict(env, BLUE_MAPID_MODE=mode),
                                       stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT)
            try:
                rc = process.wait(timeout=110)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
                rc = "timeout"
        if rc != 0 or not path.is_file():
            detail = stage.read_text(errors="replace") if stage.is_file() else ""
            raise RuntimeError(f"{mode} failed ({rc}): {detail}\n{log.read_text(errors='replace')[-2200:]}")
        values = path.read_text(encoding="ascii").strip().split(",")
        need(values[:2] == [token, mode], "wrong native receipt origin")
        results.append((process.pid, [int(x) for x in values[2:]]))
    need(results[0][0] != results[1][0], "expected distinct Windows processes")
    need(results[0][1] == [10000, 5, 6, 57, 1, 0, 2] and results[1][1] == [999, 11, 6, 42, 1, 3, 0],
         "native route/save receipt mismatch")
    save = profile / "saves" / SLOT
    need(save.is_file() and not save.is_symlink(), "save not in isolated slot")
    payload = {"marker": "MAPID_W02_NATIVE_WITH_CONTIGUOUS_BORDER_OK", "donor": DONOR,
               "commit": os.environ["GITHUB_SHA"], "processes_and_native_receipts": results,
               "save_sha256": hashlib.sha256(save.read_bytes()).hexdigest(),
               "scope": "native doors and contiguous 999/1000 borders, separate-process save/reload, encounter and return to 999"}
    receipt.write_text(json.dumps(payload, indent=2) + "\n")
    print(payload["marker"])


if __name__ == "__main__":
    run(*(Path(x) for x in sys.argv[1:]))
