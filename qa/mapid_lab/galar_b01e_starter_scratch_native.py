"""Parked hosted-only Galar isolated Leon contact and physical return; no product installation."""
from hashlib import file_digest, sha1
import ctypes
from ctypes import wintypes
import time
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
from kanto_reindexed_continue import physical_key
from windows_owned_job import OwnedWindowsJob
import galar_b01c_combined as combined
from kanto_reindexed_build import MARKER as KANTO_MARKER, stage_verified
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump

REPO = "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
BRANCH = "refs/heads/qa/mapid-galar-b01e-starter-native-parked"
DONOR = "ff6091b23603b3298ad72a7584b02a51e1d01c0e"
MARKER = "MAPID_GALAR_B01E_STARTER_NATIVE_SCRATCH_OK"
IDS = {7000:"Postwick",7011:"Route 1",7001:"Wedgehurst"}
CASES = {"deny":"0,0,0,0,0","full":"172,4,0,6,0","grant":"172,4,2,1,0"}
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
    check(source.count(hook) == 1 and "BlueMapIDGalarStarterNative" not in source,
          "unexpected native proof hook")
    probe = '''    begin
      load "Data/galar_b01e_starter_scratch_native.rb"
      BlueMapIDGalarStarterNative.run
    rescue Exception => error
      File.binwrite(File.join(ENV.fetch("BLUE_GALAR_LEON_MEETING_PROFILE"),"error.txt"), error.full_message)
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


def run(game, prior, mesa, receipt, predecessor):
    runner = runner_for(receipt)
    check(predecessor.resolve(strict=True).is_relative_to(runner) and not predecessor.is_symlink()
          and 0 < predecessor.stat().st_size < 20000,"invalid previous Leon regression receipt")
    v = json.loads(predecessor.read_bytes())
    check(v.get("commit") == "d51a7b4823ed475cc1bcadeb42e63fd5d7dc42bd" and
          v.get("marker") == "MAPID_GALAR_B01E_LEON_NATIVE_CONTACT_ROUNDTRIP_OK" and
          v.get("order") == [7000,7011,7001,7011,7000] and
          v.get("return_court") == [7000,27,19] and v.get("steps") == 172 and
          v.get("native_contact") is True and v.get("created_saves") == 0 and v.get("gift") is False and
          v.get("connection_graph_restored") is True and v.get("index_restored") is True,
          "previous Leon proof was not supplied for baseline regression")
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
    probe = data/"galar_b01e_starter_scratch_native.rb"
    check(not probe.exists(),"probe already present")
    probe.write_bytes(Path(__file__).with_suffix(".rb").read_bytes())
    helper = data/"galar_b01e_leon_meeting_actor.rb"
    with helper.open("xb") as file:
        file.write((HERE/helper.name).read_bytes())
    gift_helper = data/"galar_b01e_starter_scratch.rb"
    with gift_helper.open("xb") as file:
        file.write((HERE/gift_helper.name).read_bytes())
    source_plan = json.loads((HERE/"galar_b01e_starter_scratch_plan.json").read_bytes())
    species = source_plan["starters"]
    check(set(species) == {"GROOKEY","SCORBUNNY","SOBBLE"} and
          source_plan["runtime_registered"] is False and source_plan["no_save"] is True,
          "unexpected gift candidate scope")
    sprite_files = {}
    for mon,info in species.items():
        paths = {f"Graphics/Pokemon/{kind}/{mon}.png" for kind in ("Front","Back","Icons")}
        paths.add(f"Graphics/Characters/Followers/{mon}.png")
        check(set(info["blobs"]) == paths and info["level"] == 5,"invalid sprite plan")
        for path,expected in info["blobs"].items():
            official = ROOT/"game"/path
            staged_art = game/path
            check(official.is_file() and staged_art.is_file() and not official.is_symlink()
                  and not staged_art.is_symlink() and 0 < official.stat().st_size < 2000000,
                  "pinned starter art is missing")
            raw = official.read_bytes()
            check(sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest() == expected and
                  staged_art.read_bytes() == raw,f"the exact starter art differs: {path}")
            sprite_files[staged_art] = sha(staged_art)
    sprite = game/"Graphics/Characters/NPC_SWSH_Leon.png"
    check(sprite.is_file() and not sprite.is_symlink() and sprite.stat().st_size < 200000,
          "the original Leon art is missing from the compiled sandbox")
    original_sprite = ROOT/"game/Graphics/Characters/NPC_SWSH_Leon.png"
    check(original_sprite.is_file() and not original_sprite.is_symlink()
          and 0 < original_sprite.stat().st_size < 200000, "pinned source sprite is unavailable")
    sprite_blob_id = "28c1a7c27da23f9b7ce4a81905e68ec5b6f83401"
    source_blob = original_sprite.read_bytes()
    check(sha1(f"blob {len(source_blob)}\0".encode()+source_blob).hexdigest() == sprite_blob_id
          and sprite.read_bytes() == source_blob, "scratch sprite is not byte-identical to pinned Decades")
    scripts = data/"Scripts.rxdata"
    scripts.write_bytes(inject(scripts.read_bytes()))
    for f in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
        p = mesa/"x64"/f
        if p.is_file():
            shutil.copy2(p,game/f)
    check((game/"opengl32.dll").is_file(),"verified software renderer not found")
    profile = runner/"blue-mapid-galar-leon-meeting-profile"
    profile.mkdir()
    with (profile/f"leon-pinned-{sprite_blob_id}.png").open("xb") as file:
        file.write(source_blob)
    for f in ("appdata","local","home","saves"):
        (profile/f).mkdir()
    token = secrets.token_hex(12)
    env = {k:v for k,v in os.environ.items() if not any(word in k.upper() for word in ("TOKEN","SECRET"))}
    env.update(APPDATA=str(profile/"appdata"), LOCALAPPDATA=str(profile/"local"),
               USERPROFILE=str(profile/"home"), BLUE_GALAR_LEON_MEETING_PROFILE=str(profile),
               BLUE_GALAR_LEON_MEETING_NONCE=token, GALLIUM_DRIVER="llvmpipe", ALSOFT_DRIVERS="null")

    def execute(mode, target, expected, rounds):
        for i in range(1,rounds+1):
            log = profile/f"{mode}-{i}.txt"
            with log.open("xb") as f:
                proc = subprocess.Popen([str(game/"Game.exe")],cwd=game,
                                        env={**env,"BLUE_GALAR_LEON_MEETING_PHASE":mode},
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
    old_art[sprite] = sha(sprite)
    old_art.update(sprite_files)
    index = data/"MapInfos.rxdata"
    original_index = index.read_bytes()
    initial = loads(original_index)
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
    staged = {mid:(out/f"Map{mid}.rxdata",witness["maps"][mid]["after"]) for mid in IDS}
    check(all(sha(file) == digest for file,digest in staged.values()),
          "detached fixture differs from its receipt")
    line = (out/"PROPOSED_GALAR_OPENING_CONNECTIONS.txt").read_bytes()
    check(line == combined.LINES and json.loads((out/"PROPOSED_STATION_ACTIONS.json").read_bytes()) == actions,
          "unexpected native connection or action inputs")
    with (data/"blue-galar-b01e-starter-connections.txt").open("xb") as file:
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
    processes = {compile_pid}
    for mode,expected in CASES.items():
        isolated = runner/mode/profile.name
        isolated.mkdir(parents=True)
        for name in ("appdata","local","home","saves"):
            (isolated/name).mkdir()
        (isolated/f"leon-pinned-{sprite_blob_id}.png").write_bytes(source_blob)
        case_token = secrets.token_hex(12)
        case_env = {**env,"BLUE_GALAR_LEON_MEETING_PHASE":mode,
                    "BLUE_GALAR_LEON_MEETING_PROFILE":str(isolated),
                    "BLUE_GALAR_LEON_MEETING_NONCE":case_token,
                    "APPDATA":str(isolated/"appdata"),"LOCALAPPDATA":str(isolated/"local"),
                    "USERPROFILE":str(isolated/"home")}
        with (isolated/"native.log").open("xb") as log,OwnedWindowsJob() as owned:
            pid = owned.start(game/"Game.exe",game,case_env,log,())
            check(pid not in processes,"a case reused the compilation/profile process")
            processes.add(pid)
            if mode == "grant":
                win = ctypes.WinDLL("User32",use_last_error=True)
                win.GetForegroundWindow.restype = wintypes.HWND
                win.GetWindowThreadProcessId.argtypes = (wintypes.HWND,ctypes.POINTER(wintypes.DWORD))
                def ready(phase):
                    cue = isolated/f"menu-{phase}.txt"
                    deadline = time.monotonic()+150
                    while owned.poll(90) is None and time.monotonic() < deadline:
                        own = wintypes.DWORD()
                        hwnd = win.GetForegroundWindow()
                        if hwnd and win.GetWindowThreadProcessId(hwnd,ctypes.byref(own)) and own.value == pid:
                            if cue.is_file() and cue.read_text(encoding="ascii") == f"{case_token},grant,{phase}":
                                return
                    error = isolated/"error.txt"
                    raise RuntimeError(f"missing witnessed native {phase} menu: "+
                        (error.read_text(encoding="utf8",errors="replace") if error.is_file() else "no error"))
                ready("choice")
                slot = isolated/"saves"/"not-a-save-must-not-exist.rxdata"
                physical_key(owned,pid,game,slot,vk=0x28,scancode=0x50,extended=True,duration=.16)
                physical_key(owned,pid,game,slot,vk=0x20,scancode=0x39,duration=.16)
                ready("confirm")
                try:
                    physical_key(owned,pid,game,slot,vk=0x20,scancode=0x39,duration=.16)
                except Exception as exc:
                    error = isolated/"error.txt"
                    detail = error.read_text(encoding="utf8",errors="replace")[-7000:] if error.is_file() else ""
                    raise RuntimeError(f"confirmation focus/keyboard witness failed: {exc}\n{detail}") from exc
                with (isolated/"physical-confirm-release.txt").open("xb") as marker:
                    marker.write(f"{case_token},grant,space_released".encode("ascii"))
            deadline = time.monotonic()+170
            while owned.poll(125) is None and time.monotonic() < deadline:
                pass
            error = isolated/"error.txt"
            if error.is_file():
                raise RuntimeError(f"{mode} native case failed: " +
                                   error.read_text(encoding="utf8",errors="replace")[-7000:])
            out_file = isolated/"terrain.txt"
            check(owned.poll(0) == 0 and out_file.is_file() and
                  out_file.read_text(encoding="ascii") == f"{case_token},{MARKER},{mode},{expected}" and
                  not list((isolated/"saves").iterdir()), f"{mode} missing no-save native proof")
            check(len(list(isolated.glob("menu-*.txt"))) == (2 if mode == "grant" else 0),
                  f"{mode} menu scope drift")
            print(f"MAPID_GALAR_STARTER_NATIVE_CASE_OK {mode}={expected}",flush=True)
    check(loads(index.read_bytes()) == ix,"a native index row was altered")
    actual = {p for p in data.iterdir() if MAPFILE.fullmatch(p.name)}
    check(actual == {*old_maps,*(data/f"Map{mid}.rxdata" for mid in IDS)},"map inventory differs")
    prior_hashes = {**old_maps,**old_controls,**old_art,
                    **{data/f"Map{mid}.rxdata":digest for mid,(p,digest) in staged.items()}}
    changes = [p.relative_to(game).as_posix() for p,d in prior_hashes.items() if sha(p) != d]
    check(not changes,"authenticated terrain, metadata, art or graph changed: "+", ".join(changes[:10]))
    # Drop only the three proven scratch mounts, restore Kanto's compiled index exactly.
    for mid in IDS:
        (data/f"Map{mid}.rxdata").unlink()
    index.write_bytes(original_index)
    check(index.read_bytes() == original_index and
          {p for p in data.iterdir() if MAPFILE.fullmatch(p.name)} == set(old_maps),
          "scratch map or index restore failed")
    payload = {"marker":MARKER,"commit":os.environ["GITHUB_SHA"],"maps":[7000,7011,7001],
               "distinct_native_cases":["deny","full","grant"],"same_session_roundtrip":True,
               "physical_native_menu_keys":3,"cancel_or_full_received":0,"full_party_size_after":6,
               "starter":"SCORBUNNY","level":5,"moves":["TACKLE","GROWL"],"grants":1,"second_grants":0,
               "active_warps":0,"created_saves":0,"temporary_events_restored":True,
               "connection_graph_restored":True,"index_restored":True,"production_connections_changed":0,
               "preserved_base_maps":len(old_maps),"preserved_control_tables":len(old_controls),
               "preserved_graphics":len(old_art),"campaign":False,"publication":False}
    with receipt.open("x",encoding="utf-8") as f:
        json.dump(payload,f,indent=2)
        f.write("\n")
    print(MARKER,"cases=3 same_session=1 chosen=SCORBUNNY level=5 grants=1 duplicate=0 full_unchanged=1 saved=0 restored=1",flush=True)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--prepare-kanto":
        prepare_kanto(Path(sys.argv[2]))
    else:
        run(*(Path(x) for x in sys.argv[1:]))
