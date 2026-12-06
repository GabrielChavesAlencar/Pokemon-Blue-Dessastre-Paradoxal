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

from alola_iki_stage import ROOT, need
from alola_route03_native_admission import admit, itinerary
from alola_trainers_school import serialize
from server.ruby_marshal import loads, RubyObject
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump

MARKER = "MAPID_ALOLA_ROUTE03_CHAIN_ACTION_NATIVE_OK"
BRANCH = "refs/heads/qa/mapid-alola-route03-chain-native"
PROBE = "alola_route03_chain_windows.rb"


def inject(raw):
    stream = Marshal(raw)
    rows = stream.read()
    mains = [row for row in rows if row[1] == b"Main"]
    need(len(mains) == 1 and stream.i == len(raw), "unexpected Game.exe Main archive")
    script = zlib.decompress(mains[0][2]).decode("utf8")
    hook = "    Game.set_up_system"
    need(script.count(hook) == 1 and "AlolaRoute03MeadowNative" not in script, "unexpected proof hook")
    test = '''    begin
      load "Data/alola_route03_chain_windows.rb"
      AlolaRoute03MeadowNative.run
    rescue Exception => error
      File.binwrite("Data/blue-alola-route03-error.txt", error.full_message)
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
         game == (ROOT / "pinned-kanto/.blue-work/kanto-mapid-reindexed-178").resolve() and
         receipt.parent == runner and not os.path.lexists(receipt) and
         kanto_receipt.resolve().parent == runner and mesa.resolve() == runner/"blue-alola-route03-mesa", "native pilot is runner/branch-only")
    proven = json.loads(kanto_receipt.read_text(encoding="utf8"))
    need(proven["marker"] == "MAPID_KANTO_KR04A_REINDEXED_178_BUILDER_INTEGRITY_OK" and proven["installed_in_sandbox"] == 178,
         "missing verified Kanto predecessor")
    data = game / "Data"
    uncompiled_files = snapshots(data)
    index_file = data / "MapInfos.rxdata"
    palette_file = data / "Tilesets.rxdata"
    uncompiled_index = loads(index_file.read_bytes())
    need(len(uncompiled_files) == len(uncompiled_index) == 385 and 276 in uncompiled_index
         and 278 in uncompiled_index and "map276.rxdata" in uncompiled_files and
         not (set(uncompiled_index)&{6000,6001,6012,6036,6037,6038}),"Kanto baseline has prior Alola entries")
    baseline,proof,error = (data/f"blue-alola-route03-{role}.txt" for role in ("baseline","pass","error"))
    observation="alola_seam_iki_diagnose.rb"
    itinerary_file=data/"blue-alola-route03-itinerary.txt"
    for p in (itinerary_file,data/"Map6012.rxdata",data/"Map6036.rxdata",data/"Map6037.rxdata",data/PROBE,data/observation,baseline,proof,error):
        need(not os.path.lexists(p), "overlay or proof output already present")
    shutil.copy2(Path(__file__).with_suffix(".rb"), data/PROBE)
    shutil.copy2(ROOT/"pinned-kanto/qa/mapid_lab"/observation,data/observation)
    scripts = data/"Scripts.rxdata"
    scripts.write_bytes(inject(scripts.read_bytes()))
    for f in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
        renderer = mesa/"x64"/f
        if renderer.is_file():
            shutil.copy2(renderer,game/f)
    need((game/"opengl32.dll").is_file(),"missing software renderer")
    profile = runner/"blue-alola-route03-profile"
    profile.mkdir()
    for folder in ("appdata","local","home","saves"):
        (profile/folder).mkdir()
    nonce = secrets.token_hex(12)
    common = {k:v for k,v in os.environ.items() if not any(c in k.upper() for c in ("TOKEN","SECRET"))}
    common.update(APPDATA=str(profile/"appdata"),LOCALAPPDATA=str(profile/"local"),
                  USERPROFILE=str(profile/"home"),BLUE_ALOLA_ROUTE03_PROFILE=str(profile),
                  BLUE_ALOLA_ROUTE03_NONCE=nonce,GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")

    def boot(phase, claim, expected, attempts):
        env=dict(common,BLUE_ALOLA_ROUTE03_PHASE=phase)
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

    base_marker="MAPID_ALOLA_ROUTE03_BASELINE_OK"
    baseline_runs=boot("baseline",baseline,f"{nonce},{base_marker},278",2)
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
    payload, staged=admit(game)
    need(set(payload)=={6012,6036,6037} and staged["checked_actions"]==4 and
         staged["lower_cave_open"] is False and staged["maps_written"]==0,
         "wrong contract bundle")
    original_index=dict(old)
    directions=json.loads(itinerary())
    route=''.join(f'{key}={direction}\n' for key,direction in sorted(directions.items())).encode('ascii')
    with itinerary_file.open("xb") as handoff:
        handoff.write(route)
    for name, mid in (("Route 3 north",6012),("Melemele Meadow",6036),("Seaward Cave",6037)):
        target=data/f"Map{mid}.rxdata"
        with target.open("xb") as f:
            f.write(payload[mid])
        old[mid]=RubyObject("RPG::MapInfo",{"@name":f"[Alola QA] {name}".encode("ascii"),
            "@parent_id":0,"@order":max(x.attrs["@order"] for x in old.values())+1,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
    candidate_index=serialize(old)
    need(loads(candidate_index)==old,"map index serialization drift")
    index_file.write_bytes(candidate_index)
    print("MAPID_ALOLA_ROUTE03_EXACT_INPUTS_STAGED",flush=True)
    route_runs=boot("route",proof,f"{nonce},{MARKER},4,4,1,3,0",1)
    expect_files={**stock,**{f"map{mid}.rxdata":hashlib.sha256(blob).hexdigest()
        for mid,blob in payload.items()}}
    need(compiler_ready() and itinerary_file.read_bytes()==route and snapshots(data)==expect_files and
         file_sha(palette_file)==palette_sha and index_file.read_bytes()==candidate_index and
         all(old[mid]==v for mid,v in original_index.items()),
         "new game modified maps, tiles, slot or previously indexed entries")
    staged.update(marker=MARKER,native=True,integrated=False,test_action_transfers=4,
                  blocked_boundary_steps=4,facing_away_controls=1,lower_cap_preserved=True,other_caps_preserved=2,meadow_move_steps=len(directions),
                  save_files=0,baseline_game_processes=baseline_runs,route_game_processes=route_runs,
                  prior_map_files_byte_identical=len(stock))
    with receipt.open("x",encoding="utf8") as f:
        f.write(json.dumps(staged,indent=2)+"\n")
    print(MARKER)


if __name__=="__main__":
    if len(sys.argv)!=5:
        raise SystemExit("expected GAME KANTO_RECEIPT MESA NATIVE_RECEIPT")
    run(*(Path(s) for s in sys.argv[1:]))
