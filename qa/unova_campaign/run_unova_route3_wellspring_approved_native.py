"""Run the approved Route 3/Wellspring probe on a disposable GitHub runner."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import secrets
import subprocess

from mount_unova_r01_v5 import need
from run_unova_approved_opening_batch import native

HERE = Path(__file__).parent
MARKER = "UNOVA_APPROVED_R3_WELLSPRING_DRY_ROUNDTRIP_REOPEN_OK"
DATA = {"Data/" + n for n in ("Map4048.rxdata", "Map4076.rxdata", "MapInfos.rxdata", "Tilesets.rxdata")}
FILES = DATA | {
    "Graphics/Tilesets/UnovaRoute3HistoricalQA.png",
    "Graphics/Tilesets/UnovaWellspringApproved4076.png",
    "Graphics/Tilesets/UnovaApprovedRoute34048.png",
    "Graphics/Characters/BlueUnovaRoute3ApprovedQACheren.png",
    "Graphics/Characters/BlueUnovaRoute3ApprovedQABianca.png",
    "Graphics/Trainers/UNOVA_QA_KANTO_CHEREN_ROUTE3.png",
} | {f"Graphics/Pictures/UnovaRoute3QA/{i:03}.png" for i in range(24)}


def prepare(work, payload):
    field = (HERE.parent / "mapid_lab/unova_lab_native_fieldwork.rb").read_text("utf-8")
    helper = field[:field.index("  def self.run(config)")] + "end\n"
    cb = (work / "route3-source.rb").read_text("utf-8")
    hook = "Spriteset_Map.prepend(UnovaApprovedRoute3RasterQA)\n"
    need(cb.count(hook) == 1, "Unexpected renderer hook")
    probe = (HERE / "unova_approved_route3_wellspring_native_probe.rb").read_text("utf-8")
    payload = payload or work / "native-payload"
    payload.mkdir()
    overlay = work / "isolated-overlay"
    actual = {f.relative_to(overlay).as_posix() for f in overlay.rglob("*") if f.is_file()}
    need(actual == FILES | {"Data/Scripts.rxdata"}, "Unexpected overlay inventory: " + repr(actual ^ FILES))
    for rel in sorted(FILES):
        dest = payload / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes((overlay / rel).read_bytes())
    main = payload / "main.rb"
    main.write_bytes((cb.replace(hook, "") + "\n" + helper + "\n" + probe).encode("utf-8"))
    if os.name != "nt":
        subprocess.run(["ruby", "-c", str(main)], check=True)


def run(stock, payload, mesa, receipt):
    runner = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    stock = stock.resolve(strict=True)
    payload = payload.resolve(strict=True)
    need(os.name == "nt" and os.getenv("GITHUB_ACTIONS") == "true" and
         os.getenv("GITHUB_REPOSITORY") == "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
         os.getenv("GITHUB_REF") == "refs/heads/qa/mapid-unova-campaign-unified" and
         stock == runner / "blue-mapid-donor" and payload == runner / "blue-unova-r3-payload" and
         receipt.parent.resolve() == runner and not receipt.exists(), "Not disposable hosted Unova QA")
    need(subprocess.check_output(["git", "-C", str(stock), "rev-parse", "HEAD"],
         text=True).strip() == native.DONOR, "Incorrect pinned donor")
    original = {p: sha256(p.read_bytes()).digest() for p in (stock / "Data").glob("Map*.rxdata")
                if re.fullmatch(r"Map[0-9]+\.rxdata", p.name)}
    need(len(original) == 207, "Incorrect stock map count")
    need({p.relative_to(payload).as_posix() for p in payload.rglob("*") if p.is_file()} ==
         FILES | {"main.rb"}, "Unexpected preflight payload")
    for rel in sorted(FILES):
        out = stock / rel
        need(not out.exists() or rel in {"Data/MapInfos.rxdata", "Data/Tilesets.rxdata"},
             "Refusing to overwrite " + rel)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes((payload / rel).read_bytes())
    scripts = stock / "Data/Scripts.rxdata"
    scripts.write_bytes(native.patch(scripts.read_bytes(), (payload / "main.rb").read_bytes()))
    for name in ("opengl32.dll", "libglapi.dll", "libgallium_wgl.dll"):
        f = mesa / "x64" / name
        if f.is_file():
            (stock / name).write_bytes(f.read_bytes())
    need((stock / "opengl32.dll").is_file(), "Missing verified Mesa")
    profile = runner / "blue-unova-r3-profile"
    profile.mkdir()
    for d in ("appdata", "localappdata", "saves"):
        (profile / d).mkdir()
    nonce = secrets.token_hex(12)
    env = {k: v for k, v in os.environ.items() if not any(t in k.upper() for t in ("TOKEN", "SECRET"))}
    env.update(BLUE_MAPID_PROFILE=str(profile), BLUE_MAPID_NONCE=nonce, USERPROFILE=str(profile),
               APPDATA=str(profile / "appdata"), LOCALAPPDATA=str(profile / "localappdata"),
               GALLIUM_DRIVER="llvmpipe", ALSOFT_DRIVERS="null")
    with (profile / "native.log").open("xb") as log:
        rc = subprocess.run([str(stock / "Game.exe")], cwd=stock, env=env, stdout=log,
                            stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, timeout=300).returncode
    proof = profile / "proof.txt"
    if rc != 0 or not proof.is_file():
        err = profile / "error.txt"
        raise RuntimeError(err.read_text("utf-8", errors="replace") if err.is_file() else
                           (profile / "native.log").read_text("utf-8", errors="replace")[-5000:])
    lines = proof.read_text("utf-8").splitlines()
    need(len(lines) == 6 and lines[:2] == [nonce, MARKER] and
         lines[2].startswith("4048,4076,29,6,") and lines[3].startswith("4076,4048,6,8,") and
         lines[4] == "4076,24,11" and int(lines[5]) >= 6, "Incomplete native witness")
    need(all(sha256(p.read_bytes()).digest() == digest for p, digest in original.items()) and
         all((stock / rel).read_bytes() == (payload / rel).read_bytes() for rel in FILES),
         "Donor or QA map was modified during test")
    receipt.write_text(json.dumps({"marker": MARKER, "native": lines[2:], "maps": [4048, 4076],
         "reopened_disposable_save": True, "campaign_changed": False, "user_saves_used": False},
         indent=2) + "\n", encoding="utf-8")
    print(MARKER)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for option in ("prepare", "stock", "payload", "mesa", "receipt"):
        p.add_argument("--" + option, type=Path)
    args = p.parse_args()
    if args.prepare:
        prepare(args.prepare, args.payload)
    else:
        need(all((args.stock, args.payload, args.mesa, args.receipt)), "Missing Windows proof paths")
        run(args.stock, args.payload, args.mesa, args.receipt)
