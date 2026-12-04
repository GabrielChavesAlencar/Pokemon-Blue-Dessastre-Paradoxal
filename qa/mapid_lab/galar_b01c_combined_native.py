"""Parked hosted-only Galar combined opening proof; no product installation."""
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
import galar_b01c_combined as combined
from kanto_reindexed_build import MARKER as KANTO_MARKER, stage_verified
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump

REPO = "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
BRANCH = "refs/heads/qa/mapid-galar-campaign-b01c-combined-native"
DONOR = "ff6091b23603b3298ad72a7584b02a51e1d01c0e"
MARKER = "MAPID_GALAR_B01C_COMBINED_OPENING_NATIVE_ROUNDTRIP_OK"
IDS = {7000:"Postwick",7011:"Route 1",7001:"Wedgehurst",7023:"Wedgehurst Station"}
SCENARIOS = "7000,7011,7001,7023,7001,7011,7000,290,4,2,7,4,0"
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
    check(source.count(hook) == 1 and "BlueMapIDGalarOpeningCombined" not in source,
          "unexpected native proof hook")
    probe = '''    begin
      load "Data/galar_b01c_combined_native.rb"
      BlueMapIDGalarOpeningCombined.run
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


def run(game, prior, mesa, receipt, predecessor_dir):
    runner = runner_for(receipt)
    sources = (
        (47312063105,"aaa51b2066fdd1d9ab75addb53d9c68bde448886",
         "blue-galar-postwick-route01-native.json","MAPID_GALAR_B01C_POSTWICK_ROUTE1_NATIVE_TWO_WAY_OK",
         "crossing_order",[7000,7011,7000],"scratch_native_connection_restored"),
        (47316945611,"c58efbc6bcb14e1a4fccabe5b038aaa6a154e7e0",
         "blue-galar-route01-wedgehurst-native.json","MAPID_GALAR_B01C_ROUTE1_WEDGEHURST_NATIVE_TWO_WAY_OK",
         "crossing_order",[7011,7001,7011],"scratch_native_connection_restored"),
        (47317599733,"0488309c06abf320ed2d973481615018de1df829",
         "blue-galar-wedgehurst-hall-native.json","MAPID_GALAR_B01C_WEDGEHURST_STATION_NATIVE_ACTION_ROUNDTRIP_OK",
         "action_order",[7001,7023,7001],"temporary_events_restored"),
    )
    check(predecessor_dir.resolve(strict=True).is_relative_to(runner),"predecessors are not in runner scratch")
    for run_id,commit,filename,marker,field,ordered,restored in sources:
        f = predecessor_dir/str(run_id)/filename
        check(f.resolve(strict=True).is_relative_to(runner) and not f.is_symlink()
              and 0 < f.stat().st_size < 20000,"invalid predecessor receipt")
        v = json.loads(f.read_bytes())
        check(v.get("commit") == commit and v.get("marker") == marker and v.get(field) == ordered
              and v.get("native") is True and v.get(restored) is True and
              v.get("production_connections_changed") == 0,
              f"predecessor {run_id} does not verify its isolated transfers and rollback")
    game = game.resolve(strict=True)
    mesa = mesa.resolve(strict=True)
    check(game == (ROOT/".blue-work/kanto-mapid-reindexed-178").resolve()
          and not (game/".git").exists() and mesa.parent == runner
          and prior.resolve().parent == runner,"unexpected native fixture inputs")
    baseline = json.loads(prior.read_bytes())
    check(baseline["marker"] == KANTO_MARKER and baseline["installed_in_sandbox"] == 178 and
          baseline["stock_preserved"] == 207,"missing Kanto structural treekeep receipt")
    plan,one,two,door_data = combined.docs()
    actions = combined.contract(plan,door_data)

    data = game/"Data"
    probe = data/"galar_b01c_combined_native.rb"
    check(not probe.exists(),"probe already present")
    probe.write_bytes(Path(__file__).with_suffix(".rb").read_bytes())
    scripts = data/"Scripts.rxdata"
    scripts.write_bytes(inject(scripts.read_bytes()))
    for f in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
        p = mesa/"x64"/f
        if p.is_file():
            shutil.copy2(p,game/f)
    check((game/"opengl32.dll").is_file(),"verified software renderer not found")
    profile = runner/"blue-mapid-galar-opening-combined-profile"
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
    out = runner/"galar-opening-combined-fixtures"
    witness = combined.stage(game,out)
    check(witness["marker"] == combined.MARKER and witness["candidate_records"] == combined.RECORDS
          and witness["station_events_proposed"] == 2 and witness["station_events_active"] == 0
          and witness["closed_caps"] == 5 and witness["production_links"] == 0
          and witness["windows_native"] is False and witness["saves"] == 0,
          "combined builder scope changed")
    staged = {mid:(out/f"Map{mid}.rxdata",witness["maps"][mid]["after"]) for mid in combined.IDS}
    check(all(sha(file) == digest for file,digest in staged.values()),
          "detached fixture differs from its receipt")
    line = (out/"PROPOSED_GALAR_OPENING_CONNECTIONS.txt").read_bytes()
    check(line == combined.LINES and json.loads((out/"PROPOSED_STATION_ACTIONS.json").read_bytes()) == actions,
          "unexpected native connection or action inputs")
    with (data/"blue-galar-opening-combined-connections.txt").open("xb") as file:
        file.write(line)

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
    payload = {"marker":MARKER,"commit":os.environ["GITHUB_SHA"],"maps":[7000,7011,7001,7023],
               "order":[7000,7011,7001,7023,7001,7011,7000],"steps":290,"blocked":7,"native":True,"active_warps":0,
               "temporary_events_restored":True,"connection_graph_restored":True,"production_connections_changed":0,
               "native_seams":4,"native_actions":2,"service_denials":4,
               "created_saves":0,"preserved_index_rows":385,"preserved_base_maps":len(old_maps),
               "preserved_control_tables":len(old_controls),"preserved_graphics":len(old_art),
               "clean_compile_attempts":attempts,"campaign":False,"publication":False}
    with receipt.open("x",encoding="utf-8") as f:
        json.dump(payload,f,indent=2)
        f.write("\n")
    print(MARKER,"path=7000>7011>7001>7023>7001>7011>7000 steps=290 seams=4 actions=2 blocked=7 service_denials=4 saved=0 restored=1",flush=True)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--prepare-kanto":
        prepare_kanto(Path(sys.argv[2]))
    else:
        run(*(Path(x) for x in sys.argv[1:]))
