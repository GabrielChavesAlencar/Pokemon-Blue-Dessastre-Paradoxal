"""Compose a detached, fail-closed Android boot probe from the pinned donor.

GitHub QA only. No game execution, packaging, or export of stock game files.
The first script intentionally terminates before Main, plugins or saves.
"""
import hashlib
import os
from pathlib import Path, PurePosixPath
import re
import secrets
import shutil
import subprocess
import zlib

from verify_android_pilot_overlay import IDS, verify
from windows_boot import DONOR, SCRIPT_SHA, Marshal, RubyString, dump

ALLOWED = {"Data", "Graphics", "Audio", "Fonts", "PBS", "Plugins"}
ROOT_FILES = {"Game.exe", "Game.ini", "mkxp.json", "preload.rb", "RGSS104E.dll",
              "x64-msvcrt-ruby310.dll", "zlib1.dll", "soundfont.sf2", "credits.txt"}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha256(value):
    return hashlib.sha256(value).hexdigest()


def profiles(config, token):
    for key, val in (("dataPathApp", "BlueMapIDM03-" + token), ("dataPathOrg", "BlueMapID-QA")):
        pattern = re.compile(r'(?m)^([ \t]*)(?://[ \t]*)?"' + key + r'"[ \t]*:[ \t]*"[^"\r\n]*"([ \t]*,?[ \t]*)$')
        config, count = pattern.subn(lambda m: f'{m[1]}"{key}": "{val}"{m[2]}', config)
        need(count == 1, f"could not uniquely configure {key}")
    return config


def inject(stock, token):
    need(sha256(stock) == SCRIPT_SHA, "unexpected official script archive")
    script = f'''# Abort this probe before gameplay or touching a save.
profile = "BlueMapIDM03-{token}"
if System.respond_to?(:data_directory)
  pieces = System.data_directory.to_s.tr("\\\\", "/").split("/")
  if pieces.last == profile
    puts "MAPID_M03_ISOLATION_PROFILE_MATCH"
    exit(0)
  end
end
warn "MAPID_M03_ISOLATION_PROFILE_REFUSED"
exit(42)
'''
    decoder = Marshal(stock)
    rows = decoder.read()
    need(decoder.i == len(stock) and sum(r[1] == b"Main" for r in rows) == 1,
         "unexpected original archive")
    ids = {r[0] for r in rows}
    guard_id = max(ids) + 1
    need(guard_id not in ids and all(r[1] != b"Blue M03 Boot Isolation" for r in rows),
         "probe marker already in stock")
    guard = [guard_id, RubyString(b"Blue M03 Boot Isolation"), RubyString(zlib.compress(script.encode("ascii")))]
    patched = b"\x04\x08" + dump([guard] + rows)
    check = Marshal(patched)
    actual = check.read()
    need(check.i == len(patched) and actual[0][1] == b"Blue M03 Boot Isolation" and actual[1:] == rows,
         "archive repack changed stock scripts")
    return patched, script


def git(donor, *args):
    return subprocess.check_output(["git", "-C", str(donor), *args])


def entries(donor):
    for row in git(donor, "ls-files", "-s", "-z").split(b"\0"):
        if not row:
            continue
        meta, name = row.split(b"\t", 1)
        mode, _, stage = meta.split()
        rel = PurePosixPath(name.decode("utf8"))
        parts = rel.parts
        need(parts and not rel.is_absolute() and all(p not in (".", "..") for p in parts),
             "unsafe donor path")
        if not (len(parts) == 1 and rel.name in ROOT_FILES or
                len(parts) > 1 and parts[0] in ALLOWED):
            continue
        if any(p.casefold() in {"save", "saves", "backup", "backups"} for p in parts[1:]):
            continue
        if parts[0] == "Data":
            if rel.name.casefold().startswith(("save", "game.", "game_", "lastsave", "backup")):
                continue
            if rel.suffix.casefold() not in {".rxdata", ".dat"}:
                continue
        need(mode in (b"100644", b"100755") and stage == b"0", "unexpected nonregular runtime file")
        yield parts


def main(donor, overlay, output, guard_source):
    need(os.getenv("GITHUB_ACTIONS") == "true" and os.getenv("RUNNER_OS") == "Linux" and
         os.getenv("GITHUB_REPOSITORY") == "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
         os.getenv("GITHUB_REF") == "refs/heads/qa/mapid-m03-joiplay-pilot-source", "isolated GitHub only")
    work = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    donor, overlay = donor.resolve(strict=True), overlay.resolve(strict=True)
    need(donor.parent == work and overlay.parent == work / "blue-m03-stage" and output.parent.resolve(strict=True) == work
         and output.name == "blue-m03-runtime-probe" and guard_source == work / "m03-isolation-syntax.rb",
         "unchecked output location")
    need(not output.exists() and not output.is_symlink() and not guard_source.exists()
         and not guard_source.is_symlink(), "output already exists")
    need(git(donor, "rev-parse", "HEAD").decode().strip() == DONOR and
         git(donor, "status", "--porcelain") == b"", "stock must be clean and pinned")
    pin = sha256((donor/"Data/MapInfos.rxdata").read_bytes())
    report = verify(donor, overlay, pin)
    token = secrets.token_hex(12)
    stocks = (donor/"Data/Scripts.rxdata").read_bytes()
    pending, guard = inject(stocks, token)
    output.mkdir(mode=0o700)
    count = 0
    for parts in entries(donor):
        src, dest = donor.joinpath(*parts), output.joinpath(*parts)
        need(src.is_file() and src.resolve(strict=True) == src, "runtime file absent or linked")
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)
        count += 1
    for required in ("Game.exe", "Game.ini", "mkxp.json", "Data/MapInfos.rxdata",
                     "Data/Scripts.rxdata", "Data/Tilesets.rxdata", "Graphics/Characters/Object_Cut.png"):
        need((output/required).is_file(), f"runtime file not composed: {required}")
    (output/"mkxp.json").write_text(profiles((output/"mkxp.json").read_text(encoding="utf8"), token),
                                   encoding="utf8")
    (output/"Data/Scripts.rxdata").write_bytes(pending)
    for path in sorted((overlay/"Data").iterdir()):
        target = output/"Data"/path.name
        need(path.name == "MapInfos.rxdata" or not target.exists(), "pilot map occupies runtime path")
        shutil.copyfile(path, target)
    need(all(sha256((output/"Data"/f"Map{mid:03d}.rxdata").read_bytes()) ==
             report["map_sha256"][str(mid)] for mid in IDS), "wrong map bytes in composed runtime")
    with guard_source.open("x", encoding="ascii") as f:
        f.write(guard)
    need(git(donor, "status", "--porcelain") == b"", "upstream donor was changed")
    print(f"MAPID_M03_BOOT_PROBE_COMPOSED runtime_files={count} maps=7 guard=exit_before_main native=false")


if __name__ == "__main__":
    import sys
    main(*(Path(arg) for arg in sys.argv[1:]))
