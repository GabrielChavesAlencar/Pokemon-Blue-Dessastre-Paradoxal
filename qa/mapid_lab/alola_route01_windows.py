"""Mount exactly one authored map in a disposable runner and verify Game.exe."""
import hashlib
import json
import re
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import zlib

from alola_iki_native import KANTO_MARKER, prepare_kanto
from alola_iki_stage import ROOT, need
from alola_opening_topology import routes, verify as verify_topology
from alola_route01_stage import assemble
from server.ruby_marshal import loads
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump

MARKER = "MAPID_ALOLA_AP03B_NATIVE_ROUTE01_DRY_ASCENT_AND_CAPS_OK"
BRANCH = "refs/heads/qa/mapid-pilot-alola-iki"
PROBE = "alola_route01_windows.rb"


def inject(raw):
    stream = Marshal(raw)
    rows = stream.read()
    mains = [row for row in rows if row[1] == b"Main"]
    need(len(mains) == 1 and stream.i == len(raw), "unexpected Game.exe Main archive")
    script = zlib.decompress(mains[0][2]).decode("utf8")
    hook = "    Game.set_up_system"
    need(script.count(hook) == 1 and "AlolaRoute01Windows" not in script, "unexpected proof hook")
    test = '''    begin
      load "Data/alola_route01_windows.rb"
      AlolaRoute01Windows.run
    rescue Exception => error
      File.binwrite("Data/blue-alola-route01-error.txt", error.full_message)
      exit! 1
    end
    exit
'''
    mains[0][2] = RubyString(zlib.compress(script.replace(hook, test+hook).encode("utf8")))
    return b"\x04\x08" + dump(rows)


def file_sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def snapshots(data):
    out={}
    for p in data.iterdir():
        if re.fullmatch(r"Map[0-9]+\.rxdata",p.name,re.IGNORECASE):
            name=p.name.casefold()
            need(not p.is_symlink() and name not in out,"unexpected aliased or duplicate map file")
            out[name]=file_sha(p)
    return out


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
    diagrams, donor = routes()
    topology = json.loads((ROOT/"qa/mapid_lab/alola_opening_topology.json").read_text(encoding="utf8"))
    need(verify_topology(topology, diagrams) == 6, "AP05 predecessor topology is not sealed")
    doc, layers, blocked = diagrams[6010]
    data = game / "Data"
    stock = snapshots(data)
    index_file = data / "MapInfos.rxdata"
    palette_file = data / "Tilesets.rxdata"
    old = loads(index_file.read_bytes())
    palette_sha = file_sha(palette_file)
    need(len(stock) == len(old) == 385 and 276 in old and 278 in old and
         f"map276.rxdata" in stock and "map6010.rxdata" not in stock,
         "Kanto-only native predecessor is not the expected 385-map set")
    overlay = runner / "blue-alola-route01-overlay"
    staged = assemble(game, overlay, doc, donor, layers, blocked)
    print("MAPID_ALOLA_AP03B_ROUTE01_OVERLAY_STAGED", flush=True)
    proof, error = data / "blue-alola-route01-pass.txt", data / "blue-alola-route01-error.txt"
    for p in (data / "Map6010.rxdata", data / PROBE, proof, error):
        need(not os.path.lexists(p), "overlay or proof output already present")
    shutil.copy2(overlay / "Data/Map6010.rxdata", data / "Map6010.rxdata")
    shutil.copy2(overlay / "Data/MapInfos.rxdata", data / "MapInfos.rxdata")
    shutil.copy2(Path(__file__).with_suffix(".rb"), data / PROBE)
    scripts = data / "Scripts.rxdata"
    scripts.write_bytes(inject(scripts.read_bytes()))
    for f in ("opengl32.dll", "libglapi.dll", "libgallium_wgl.dll"):
        renderer = mesa / "x64" / f
        if renderer.is_file():
            shutil.copy2(renderer, game / f)
    need((game / "opengl32.dll").is_file(), "missing software renderer")
    profile = runner / "blue-alola-route01-profile"
    profile.mkdir()
    for folder in ("appdata", "local", "home", "saves"):
        (profile / folder).mkdir()
    nonce = secrets.token_hex(12)
    env = {k: v for k, v in os.environ.items() if not any(c in k.upper() for c in ("TOKEN", "SECRET"))}
    env.update(APPDATA=str(profile/"appdata"), LOCALAPPDATA=str(profile/"local"),
               USERPROFILE=str(profile/"home"), BLUE_ALOLA_ROUTE01_PROFILE=str(profile),
               BLUE_ALOLA_ROUTE01_NONCE=nonce, GALLIUM_DRIVER="llvmpipe", ALSOFT_DRIVERS="null")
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
            need(proof.read_text(encoding="ascii") == f"{nonce},{MARKER},6010,126,4",
                 "wrong Game.exe receipt")
            break
        if i == 2:
            raise RuntimeError("missing native proof after compile:\n"+tail)
    need((data / "PluginScripts.rxdata").is_file() and
         not (data / "blue-compile-request.txt").exists() and
         not any((profile/"saves").iterdir()), "compile/profile not clean after native proof")
    final=snapshots(data)
    need(final=={**stock,"map6010.rxdata":staged["map_sha256"]} and
         file_sha(palette_file)==palette_sha,"a non-Route-1 map or shared tileset changed")
    new=loads(index_file.read_bytes())
    need(set(new)==set(old)|{6010} and all(new[mid]==obj for mid,obj in old.items()),
         "Route 1 did not preserve the source index exactly")
    staged.update(marker=MARKER, native_playtest=True, verified_move_count=126,
                  blocked_attempt_count=4, launched_game_processes=i,
                  prior_map_files_byte_identical=len(stock), prior_index_entries_preserved=len(old),
                  tileset_byte_identical=True)
    receipt.write_text(json.dumps(staged, indent=2)+"\n", encoding="utf8")
    print(MARKER)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--prepare-kanto":
        prepare_kanto(Path(sys.argv[2]))
    else:
        run(*(Path(x) for x in sys.argv[1:]))
