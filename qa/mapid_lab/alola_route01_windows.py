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
    uncompiled_files = snapshots(data)
    index_file = data / "MapInfos.rxdata"
    palette_file = data / "Tilesets.rxdata"
    uncompiled_index = loads(index_file.read_bytes())
    need(len(uncompiled_files) == len(uncompiled_index) == 385 and 276 in uncompiled_index
         and 278 in uncompiled_index and "map276.rxdata" in uncompiled_files and
         "map6010.rxdata" not in uncompiled_files,"Kanto predecessor is not the expected 385-map set")
    baseline,proof,error = (data/f"blue-alola-route01-{role}.txt" for role in ("baseline","pass","error"))
    for p in (data/"Map6010.rxdata",data/PROBE,baseline,proof,error):
        need(not os.path.lexists(p), "overlay or proof output already present")
    shutil.copy2(Path(__file__).with_suffix(".rb"), data/PROBE)
    scripts = data/"Scripts.rxdata"
    scripts.write_bytes(inject(scripts.read_bytes()))
    for f in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
        renderer = mesa/"x64"/f
        if renderer.is_file():
            shutil.copy2(renderer,game/f)
    need((game/"opengl32.dll").is_file(),"missing software renderer")
    profile = runner/"blue-alola-route01-profile"
    profile.mkdir()
    for folder in ("appdata","local","home","saves"):
        (profile/folder).mkdir()
    nonce = secrets.token_hex(12)
    common = {k:v for k,v in os.environ.items() if not any(c in k.upper() for c in ("TOKEN","SECRET"))}
    common.update(APPDATA=str(profile/"appdata"),LOCALAPPDATA=str(profile/"local"),
                  USERPROFILE=str(profile/"home"),BLUE_ALOLA_ROUTE01_PROFILE=str(profile),
                  BLUE_ALOLA_ROUTE01_NONCE=nonce,GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")

    def boot(phase, claim, expected, attempts):
        env=dict(common,BLUE_ALOLA_ROUTE01_PHASE=phase)
        need(not claim.exists() and not error.exists(),"stale claim or error")
        for i in range(1,attempts+1):
            logfile=profile/f"{phase}-{i}.txt"
            with logfile.open("xb") as log:
                proc=subprocess.Popen([str(game/"Game.exe")],cwd=game,stdin=subprocess.DEVNULL,
                                    stdout=log,stderr=subprocess.STDOUT,env=env)
                try:
                    status=proc.wait(timeout=160)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
                    status="timeout"
            if error.exists():
                raise RuntimeError(error.read_text(encoding="utf8",errors="replace")[-9000:])
            tail=logfile.read_text(encoding="utf8",errors="replace")[-7000:]
            need(status==0,f"Game.exe {phase} failed ({status}):\n{tail}")
            if claim.exists():
                need(claim.read_text(encoding="ascii")==expected,f"wrong {phase} native receipt")
                return i
            if i==attempts:
                raise RuntimeError(f"missing native {phase} proof:\n"+tail)

    base_marker="MAPID_ALOLA_AP03B_NATIVE_KANTO_BASELINE_OK"
    baseline_runs=boot("baseline",baseline,f"{nonce},{base_marker},276,278",2)
    def compiler_ready():
        return ((data/"PluginScripts.rxdata").is_file() and
                not (data/"blue-compile-request.txt").exists() and
                not any((profile/"saves").iterdir()))
    need(compiler_ready(),"compiler/profile not clean after Kanto-only baseline")
    stock=snapshots(data)
    old=loads(index_file.read_bytes())
    palette_sha=file_sha(palette_file)
    need(set(stock)==set(uncompiled_files) and set(old)==set(uncompiled_index),
         "Kanto-only compiler changed baseline map ownership")
    normalized=[p for p,h in stock.items() if h!=uncompiled_files[p]]
    print(f"{base_marker} archived_map_count={len(stock)} baseline_compiler_changes={len(normalized)}",flush=True)
    overlay=runner/"blue-alola-route01-overlay"
    staged=assemble(game,overlay,doc,donor,layers,blocked)
    shutil.copy2(overlay/"Data/Map6010.rxdata",data/"Map6010.rxdata")
    shutil.copy2(overlay/"Data/MapInfos.rxdata",data/"MapInfos.rxdata")
    print("MAPID_ALOLA_AP03B_ROUTE01_OVERLAY_STAGED",flush=True)
    route_runs=boot("route",proof,f"{nonce},{MARKER},6010,126,4",1)
    need(compiler_ready(),"compile/profile not clean after Route 1 native proof")
    after=snapshots(data)
    expected_mapset={**stock,"map6010.rxdata":staged["map_sha256"]}
    changed=sorted(k for k in set(after)|set(expected_mapset) if after.get(k)!=expected_mapset.get(k))
    palette_changed=file_sha(palette_file)!=palette_sha
    need(not changed and not palette_changed,
         f"compiled baseline map changed: {changed[:12]}, shared tileset changed={palette_changed}")
    new=loads(index_file.read_bytes())
    need(set(new)==set(old)|{6010} and all(new[mid]==obj for mid,obj in old.items()),
         "Route 1 did not preserve the compiled source index exactly")
    staged.update(marker=MARKER,native_playtest=True,verified_move_count=126,blocked_attempt_count=4,
                  baseline_game_processes=baseline_runs,route_game_processes=route_runs,
                  baseline_compiler_changes=len(normalized),
                  prior_map_files_byte_identical=len(stock),prior_index_entries_preserved=len(old),
                  tileset_byte_identical=True)
    receipt.write_text(json.dumps(staged, indent=2)+"\n", encoding="utf8")
    print(MARKER)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--prepare-kanto":
        prepare_kanto(Path(sys.argv[2]))
    else:
        run(*(Path(x) for x in sys.argv[1:]))
