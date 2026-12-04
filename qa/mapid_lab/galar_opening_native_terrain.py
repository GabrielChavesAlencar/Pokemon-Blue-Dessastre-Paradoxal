"""Parked hosted-only harness: three sealed terrain maps, no corridor activation."""
from hashlib import file_digest
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import zlib

from galar_postwick_pilot import HERE, ROOT, check, loads, obj, serialize
import galar_b01c_corridor as contract
import galar_route01 as route
import galar_wedgehurst as wedge
import galar_wedgehurst_station as station
from kanto_reindexed_build import MARKER as KANTO_MARKER, stage_verified
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump

REPO = "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
BRANCH = "refs/heads/qa/mapid-galar-campaign-b01c-native-parked"
DONOR = "ff6091b23603b3298ad72a7584b02a51e1d01c0e"
MARKER = "MAPID_GALAR_OPENING_NATIVE_SEALED_TERRAIN_OK"
IDS = {7011:"Route 1",7001:"Wedgehurst",7023:"Wedgehurst Station"}
SCENARIOS = "7011,64,2,7001,124,3,7023,70,4"
INPUTS = ((7011,route,"galar_route01_layout.json"),
          (7001,wedge,"galar_wedgehurst_layout.json"),
          (7023,station,"galar_wedgehurst_station_layout.json"))
MAPFILE = re.compile(r"Map[0-9]+\.rxdata\Z",re.IGNORECASE)


def sha(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()


def runner_for(receipt):
    runner = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    check(os.name == "nt" and os.getenv("GITHUB_ACTIONS") == "true" and
          os.getenv("GITHUB_REPOSITORY") == REPO and os.getenv("GITHUB_REF") == BRANCH and
          receipt.resolve().parent == runner and not os.path.lexists(receipt),
          "Galar terrain proof is restricted to its dedicated Windows Actions sandbox")
    return runner


def prepare_kanto(receipt):
    runner_for(receipt)
    base = (ROOT/"game").resolve(strict=True)
    work = (ROOT/".blue-work").resolve(strict=True)
    frlg = (work/"frlg-source/Essentials FRLG").resolve(strict=True)
    out = work/"kanto-mapid-reindexed-178"
    check(base.parent == ROOT and work.parent == ROOT and frlg.is_relative_to(work) and
          not os.path.lexists(out) and subprocess.check_output(
              ["git","-C",str(base),"rev-parse","HEAD"],text=True).strip() == DONOR,
          "host is not the official pinned Kanto draft baseline")
    stage_verified(base,frlg,out,receipt)


def inject(raw):
    stream = Marshal(raw)
    rows = stream.read()
    mains = [row for row in rows if row[1] == b"Main"]
    check(len(mains) == 1 and stream.i == len(raw),"unexpected Main archive")
    source = zlib.decompress(mains[0][2]).decode("utf8")
    hook = "    Game.set_up_system"
    check(source.count(hook) == 1 and "BlueMapIDGalarOpeningTerrain" not in source,
          "unexpected native proof hook")
    probe = '''    begin
      load "Data/galar_opening_native_terrain.rb"
      BlueMapIDGalarOpeningTerrain.run
    rescue Exception => error
      File.binwrite(File.join(ENV.fetch("BLUE_GALAR_OPENING_PROFILE"),"error.txt"), error.full_message)
      exit! 1
    end
    exit
'''
    mains[0][2] = RubyString(zlib.compress(source.replace(hook,probe+hook).encode("utf8")))
    return b"\x04\x08" + dump(rows)


def snapshot(game,data):
    # The base compiler is already finished when this is taken.
    maps = {p:sha(p) for p in data.iterdir() if p.is_file() and MAPFILE.fullmatch(p.name)}
    check(len(maps) == 385,"expected 207 stock and 178 Kanto terrain files")
    table = {data/name:None for name in ("Tilesets.rxdata","map_connections.dat","map_metadata.dat","encounters.dat")}
    art = {}
    for mid in (276,278):
        m = loads((data/f"Map{mid}.rxdata").read_bytes())
        p = loads((data/"Tilesets.rxdata").read_bytes())[m.attrs["@tileset_id"]].attrs
        names = [("Tilesets",p["@tileset_name"])]
        names += [("Autotiles",name) for name in p["@autotile_names"] if name]
        for folder,raw in names:
            name = raw.decode("ascii")
            check(re.fullmatch(r"[A-Za-z0-9 _.-]+",name) is not None and name not in (".",".."),
                  "unreviewed palette asset path")
            tile = game/"Graphics"/folder/(name+".png")
            check(tile.is_file() and not tile.is_symlink(),"missing verified palette art")
            art[tile] = sha(tile)
    return maps,{p:sha(p) for p in table},art


def run(game, prior, mesa, receipt):
    runner = runner_for(receipt)
    game = game.resolve(strict=True)
    mesa = mesa.resolve(strict=True)
    check(game == (ROOT/".blue-work/kanto-mapid-reindexed-178").resolve()
          and not (game/".git").exists() and mesa.parent == runner
          and prior.resolve().parent == runner,"unexpected native fixture inputs")
    baseline = json.loads(prior.read_bytes())
    check(baseline["marker"] == KANTO_MARKER and baseline["installed_in_sandbox"] == 178 and
          baseline["stock_preserved"] == 207,"missing Kanto structural treekeep receipt")
    inert = contract.verify(contract.read_doc("galar_b01c_corridor_plan.json"))
    check(inert["active_edge_pairs"] == 0 and not inert["integration"],"unsafe topology plan")

    data = game/"Data"
    probe = data/"galar_opening_native_terrain.rb"
    check(not probe.exists(),"probe already present")
    probe.write_bytes(Path(__file__).with_suffix(".rb").read_bytes())
    scripts = data/"Scripts.rxdata"
    scripts.write_bytes(inject(scripts.read_bytes()))
    for f in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
        p = mesa/"x64"/f
        if p.is_file():
            shutil.copy2(p,game/f)
    check((game/"opengl32.dll").is_file(),"verified software renderer not found")
    profile = runner/"blue-mapid-galar-opening-profile"
    profile.mkdir()
    for f in ("appdata","local","home","saves"):
        (profile/f).mkdir()
    token = secrets.token_hex(12)
    env = {k:v for k,v in os.environ.items() if not any(word in k.upper() for word in ("TOKEN","SECRET"))}
    env.update(APPDATA=str(profile/"appdata"), LOCALAPPDATA=str(profile/"local"),
               USERPROFILE=str(profile/"home"), BLUE_GALAR_OPENING_PROFILE=str(profile),
               BLUE_GALAR_OPENING_NONCE=token, GALLIUM_DRIVER="llvmpipe", ALSOFT_DRIVERS="null")

    def execute(mode, target, expected, rounds):
        for i in range(1,rounds+1):
            log = profile/f"{mode}-{i}.txt"
            with log.open("xb") as f:
                proc = subprocess.Popen([str(game/"Game.exe")],cwd=game,
                                        env={**env,"BLUE_GALAR_OPENING_PHASE":mode},
                                        stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT)
                try:
                    status = proc.wait(timeout=225)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
                    status = "timeout"
            report = profile/"error.txt"
            tail = log.read_text(encoding="utf-8",errors="replace")[-3800:]
            if report.is_file():
                raise RuntimeError(f"{mode} native scene failed: " +
                                   report.read_text(encoding="utf-8",errors="replace")[-6000:] + "\n" + tail)
            check(status == 0,f"{mode} did not exit cleanly ({status}):\n{tail}")
            evidence = profile/target
            if evidence.is_file():
                check(evidence.read_text(encoding="ascii") == expected,"unexpected native receipt")
                return proc.pid,i
            check(i < rounds and not list((profile/"saves").iterdir()),
                  f"no native evidence in {mode}:\n{tail}")

    compile_pid,attempts = execute("compile","baseline.txt",token+",prepared_without_galar",2)
    check((data/"PluginScripts.rxdata").is_file() and not (data/"blue-compile-request.txt").exists()
          and not list((profile/"saves").iterdir()),"native compiler did not finish the clean baseline")
    print("MAPID_GALAR_OPENING_KANTO_PRECOMPILED",flush=True)
    old_maps,old_controls,old_art = snapshot(game,data)
    index = data/"MapInfos.rxdata"
    initial = loads(index.read_bytes())
    check(len(initial) == 385 and not set(IDS)&set(initial),"existing index conflicts with Galar subset")
    conns = loads((data/"map_connections.dat").read_bytes())
    check(isinstance(conns,list) and all(not set(IDS)&{row[0],row[3]} for row in conns),
          "pre-existing graph unexpectedly connects a Galar test map")
    staged = {}
    for mid,module,plan in INPUTS:
        out = runner/f"galar-opening-stage-{mid}"
        info = module.stage(game,out,contract.read_doc(plan))
        generated = out/f"Map{mid}.rxdata"
        check(info["map_id"] == mid and not info["native"] and not info["integrated"] and
              info["events"] == 0 and sha(generated) == info["map_sha256"],
              f"incorrect scratch materialization for {mid}")
        staged[mid] = (generated,info["map_sha256"])

    ix = dict(initial)
    ordinal = max(v.attrs["@order"] for v in initial.values())
    for i,(mid,name) in enumerate(IDS.items(),1):
        ix[mid] = obj("RPG::MapInfo",name=name.encode("ascii"),parent_id=0,
                      order=ordinal+i,expanded=False,scroll_x=0,scroll_y=0)
    # Every staging guard has passed. Mount only into the audited disposable copy.
    for mid,(p,digest) in staged.items():
        dest = data/f"Map{mid}.rxdata"
        with dest.open("xb") as f:
            f.write(p.read_bytes())
        check(sha(dest) == digest,"mount changed fixture bytes")
    index.write_bytes(serialize(ix))
    walks_pid,_ = execute("walk","terrain.txt",f"{token},{MARKER},{SCENARIOS}",1)
    check(walks_pid != compile_pid and not list((profile/"saves").iterdir()),"walk used a save or compile process")
    check(loads(index.read_bytes()) == ix,"a native index row was altered")
    actual = {p for p in data.iterdir() if MAPFILE.fullmatch(p.name)}
    check(actual == {*old_maps,*(data/f"Map{mid}.rxdata" for mid in IDS)},"map inventory differs")
    prior_hashes = {**old_maps,**old_controls,**old_art,
                    **{data/f"Map{mid}.rxdata":digest for mid,(p,digest) in staged.items()}}
    changes = [p.relative_to(game).as_posix() for p,d in prior_hashes.items() if sha(p) != d]
    check(not changes,"authenticated terrain, metadata, art or graph changed: "+", ".join(changes[:10]))
    payload = {"marker":MARKER,"commit":os.environ["GITHUB_SHA"],"maps":[7011,7001,7023],
               "steps":[64,124,70],"blocked":[2,3,4],"native":True,"active_warps":0,
               "created_saves":0,"preserved_index_rows":385,"preserved_base_maps":len(old_maps),
               "preserved_control_tables":len(old_controls),"preserved_graphics":len(old_art),
               "clean_compile_attempts":attempts,"campaign":False,"publication":False}
    with receipt.open("x",encoding="utf-8") as f:
        json.dump(payload,f,indent=2)
        f.write("\n")
    print(MARKER,"maps=3 steps=258 blocked=9 saved=0 active_warps=0",flush=True)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--prepare-kanto":
        prepare_kanto(Path(sys.argv[2]))
    else:
        run(*(Path(x) for x in sys.argv[1:]))
