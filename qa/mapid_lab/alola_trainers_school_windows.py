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

from alola_iki_native import KANTO_MARKER
from kanto_reindexed_build import stage_verified
from alola_iki_stage import ROOT, need
from alola_trainers_school_itinerary import contract, STEPS, BLOCKS
from alola_trainers_school import export
from server.ruby_marshal import loads
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump

MARKER = "MAPID_ALOLA_AL01K_SCHOOL_OUTER_NATIVE_TERRAIN_OK"
BRANCH = "refs/heads/qa/mapid-alola-trainers-school-native"
PROBE = "alola_trainers_school_windows.rb"


def inject(raw):
    stream = Marshal(raw)
    rows = stream.read()
    mains = [row for row in rows if row[1] == b"Main"]
    need(len(mains) == 1 and stream.i == len(raw), "unexpected Game.exe Main archive")
    script = zlib.decompress(mains[0][2]).decode("utf8")
    hook = "    Game.set_up_system"
    need(script.count(hook) == 1 and "AlolaTrainersSchoolNative" not in script, "unexpected proof hook")
    test = '''    begin
      load "Data/alola_trainers_school_windows.rb"
      AlolaTrainersSchoolNative.run
    rescue Exception => error
      File.binwrite("Data/blue-alola-school6030-error.txt", error.full_message)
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
         os.getenv("RUNNER_ENVIRONMENT") == "github-hosted" and
         os.getenv("GITHUB_REPOSITORY") == "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
         os.getenv("GITHUB_REF") == BRANCH and
         game == (ROOT / ".blue-work/kanto-mapid-reindexed-178").resolve() and
         receipt.parent == runner and not receipt.exists(), "native pilot is runner/branch-only")
    proven = json.loads(kanto_receipt.read_text(encoding="utf8"))
    need(proven["marker"] == KANTO_MARKER and proven["installed_in_sandbox"] == 178,
         "missing verified Kanto predecessor")
    doc, donor, layers, blocked, itinerary = contract()
    data = game / "Data"
    uncompiled_files = snapshots(data)
    index_file = data / "MapInfos.rxdata"
    palette_file = data / "Tilesets.rxdata"
    uncompiled_index = loads(index_file.read_bytes())
    need(len(uncompiled_files) == len(uncompiled_index) == 385 and 276 in uncompiled_index
         and 278 in uncompiled_index and "map276.rxdata" in uncompiled_files and
         not (set(uncompiled_index)&{6000,6001,6010,6028,6029,6030,6031}),"Kanto baseline has prior Alola entries")
    baseline,proof,error = (data/f"blue-alola-school6030-{role}.txt" for role in ("baseline","pass","error"))
    observation="alola_seam_iki_diagnose.rb"
    schedule=data/"blue-alola-school6030-itinerary.txt"
    for p in (data/"Map6030.rxdata",data/PROBE,data/observation,schedule,baseline,proof,error):
        need(not os.path.lexists(p), "overlay or proof output already present")
    shutil.copy2(Path(__file__).with_suffix(".rb"), data/PROBE)
    shutil.copy2(Path(__file__).with_name(observation),data/observation)
    scripts = data/"Scripts.rxdata"
    scripts.write_bytes(inject(scripts.read_bytes()))
    for f in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
        renderer = mesa/"x64"/f
        if renderer.is_file():
            shutil.copy2(renderer,game/f)
    need((game/"opengl32.dll").is_file(),"missing software renderer")
    profile = runner/"blue-alola-school6030-profile"
    profile.mkdir()
    for folder in ("appdata","local","home","saves"):
        (profile/folder).mkdir()
    nonce = secrets.token_hex(12)
    common = {k:v for k,v in os.environ.items() if not any(c in k.upper() for c in ("TOKEN","SECRET"))}
    common.update(APPDATA=str(profile/"appdata"),LOCALAPPDATA=str(profile/"local"),
                  USERPROFILE=str(profile/"home"),BLUE_ALOLA_SCHOOL6030_PROFILE=str(profile),
                  BLUE_ALOLA_SCHOOL6030_NONCE=nonce,GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")

    def boot(phase, claim, expected, attempts):
        env=dict(common,BLUE_ALOLA_SCHOOL6030_PHASE=phase)
        need(not claim.exists() and not error.exists(),"stale claim or error")
        for i in range(1,attempts+1):
            logfile=profile/f"{phase}-{i}.txt"
            with logfile.open("xb") as log:
                proc=subprocess.Popen([str(game/"Game.exe")],cwd=game,stdin=subprocess.DEVNULL,
                                    stdout=log,stderr=subprocess.STDOUT,env=env)
                try:
                    status=proc.wait(timeout=210 if phase=="route" else 160)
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

    base_marker="MAPID_ALOLA_AL01K_SCHOOL_SCRATCH_BASELINE_OK"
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
    overlay=runner/"blue-alola-school6030-overlay"
    staged=export(game,overlay,doc,donor,layers,blocked)
    need(staged["ref_id"]==6030 and staged["opened_ports"]==0 and staged["installed"] is False,
         "only the sealed outer school may be built")
    schedule.write_bytes(itinerary)
    shutil.copy2(overlay/"Data/Map6030.rxdata",data/"Map6030.rxdata")
    shutil.copy2(overlay/"Data/MapInfos.rxdata",data/"MapInfos.rxdata")
    print("MAPID_ALOLA_AL01K_SCHOOL_AUTHORED_OVERLAY_STAGED",flush=True)
    route_runs=boot("route",proof,f"{nonce},{MARKER},6030,{STEPS},{BLOCKS}",1)
    need(compiler_ready() and schedule.read_bytes()==itinerary,
         "compile/profile or recipe not clean after Trainers' School exterior native proof")
    after=snapshots(data)
    expected_mapset={**stock,"map6030.rxdata":staged["map_sha256"]}
    changed=sorted(k for k in set(after)|set(expected_mapset) if after.get(k)!=expected_mapset.get(k))
    palette_changed=file_sha(palette_file)!=palette_sha
    need(not changed and not palette_changed,
         f"compiled baseline map changed: {changed[:12]}, shared tileset changed={palette_changed}")
    new=loads(index_file.read_bytes())
    need(set(new)==set(old)|{6030} and all(new[mid]==obj for mid,obj in old.items()),
         "Trainers' School exterior did not preserve the compiled source index exactly")
    staged.update(marker=MARKER,native_playtest=True,verified_move_count=STEPS,blocked_attempt_count=BLOCKS,
                  itinerary_sha256=hashlib.sha256(itinerary).hexdigest(),court_count=2,
                  door_blocked=True,road_closed=True,grass_fence_closed=True,save_files=0,
                  baseline_game_processes=baseline_runs,route_game_processes=route_runs,
                  baseline_compiler_changes=len(normalized),
                  prior_map_files_byte_identical=len(stock),prior_index_entries_preserved=len(old),
                  tileset_byte_identical=True)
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
         os.getenv("RUNNER_ENVIRONMENT") == "github-hosted" and
         os.getenv("GITHUB_REPOSITORY") == "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
         os.getenv("GITHUB_REF") == BRANCH and work.parent == ROOT and base.parent == ROOT and
         source.is_relative_to(work) and not os.path.lexists(out) and
         receipt.resolve().parent == runner and not os.path.lexists(receipt),
         "Kanto build requires a clean pilot runner")
    stage_verified(base, source, out, receipt)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--prepare-kanto":
        prepare_kanto(Path(sys.argv[2]))
    elif len(sys.argv) == 5 and all(a and not a.startswith("-") for a in sys.argv[1:]):
        run(*(Path(x) for x in sys.argv[1:]))
    else:
        raise SystemExit("expected --prepare-kanto RECEIPT, or GAME KANTO_RECEIPT MESA NATIVE_RECEIPT")
