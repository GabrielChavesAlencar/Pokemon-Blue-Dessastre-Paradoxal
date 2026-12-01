"""Run the stock Windows engine against the lab's actually rekeyed index/PBS."""
from pathlib import Path
import json
import os
import secrets
import shutil
import subprocess
import sys

from windows_boot import DONOR, need, patch

MAPS = (276, 1000, 2000, 3000, 4000, 5000, 9000)


def run(game, generated, mesa, receipt):
    runner = Path(os.environ["RUNNER_TEMP"]).resolve()
    game = game.resolve(strict=True)
    need(os.name == "nt" and os.getenv("GITHUB_ACTIONS") == "true" and
         game.parent == runner and game.name == "blue-mapid-donor", "not isolated Windows QA")
    exact = subprocess.check_output(["git", "-C", str(game), "rev-parse", "HEAD"], text=True).strip()
    need(exact == DONOR, "donor mismatch")
    observed = {p.relative_to(generated).as_posix() for p in generated.rglob("*") if p.is_file()}
    expected = {"connections.txt", "Data/MapInfos.rxdata"} | {f"Data/Map{i:03d}.rxdata" for i in MAPS}
    need(observed == expected, "unexpected authored bundle structure")
    shutil.copytree(generated, game / "BlueProjection")
    for name in ("opengl32.dll", "libglapi.dll", "libgallium_wgl.dll"):
        f = mesa / "x64" / name
        if f.is_file():
            shutil.copy2(f, game / name)
    need((game / "opengl32.dll").is_file(), "verified renderer missing")
    profile = runner / "blue-mapid-w04-profile"
    profile.mkdir()
    for name in ("appdata", "localappdata", "saves"):
        (profile / name).mkdir()
    stock = game / "Data/Scripts.rxdata"
    payload = Path(__file__).with_name("projection_native.rb").read_bytes()
    stock.write_bytes(patch(stock.read_bytes(), payload))
    nonce = secrets.token_hex(12)
    env = {k: v for k, v in os.environ.items() if not any(x in k.upper() for x in ("TOKEN", "SECRET"))}
    env.update(BLUE_MAPID_PROFILE=str(profile), BLUE_MAPID_NONCE=nonce,
               APPDATA=str(profile / "appdata"), LOCALAPPDATA=str(profile / "localappdata"),
               USERPROFILE=str(profile), GALLIUM_DRIVER="llvmpipe", ALSOFT_DRIVERS="null")
    with (profile / "game.log").open("xb") as log:
        try:
            result = subprocess.run([str(game / "Game.exe")], cwd=game, env=env,
                                    stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                                    timeout=110, check=False)
            rc = result.returncode
        except subprocess.TimeoutExpired:
            rc = "timeout"
    check = profile / "projection-receipt.txt"
    if rc != 0 or not check.is_file():
        status = profile / "stage.txt"
        detail = status.read_text(errors="replace") if status.is_file() else ""
        raise RuntimeError(f"projected native boot failed ({rc}): {detail}")
    need(check.read_text() == nonce + ",276,1000,276,2", "invalid native receipt")
    data = {"marker": "MAPID_W04_CONSUMERS_OK", "maps": MAPS, "seam": [276, 1000, 276],
            "note": "projected RXDATA and PBS consumed by the native Windows engine; owned QA fixture only",
            "commit": os.environ["GITHUB_SHA"]}
    receipt.write_text(json.dumps(data, indent=2) + "\n")
    print(data["marker"])


if __name__ == "__main__":
    run(*(Path(x) for x in sys.argv[1:]))
