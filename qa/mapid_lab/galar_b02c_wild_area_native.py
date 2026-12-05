"""Hosted-only native draft; no Windows workflow is enabled by this source."""
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import zlib

from galar_postwick_pilot import ROOT, check, loads, obj, serialize
import galar_b02c_wild_area_corridor as corridor
from kanto_reindexed_build import MARKER as KANTO_MARKER, stage_verified
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump

REPO = "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
BRANCH = "refs/heads/qa/mapid-galar-campaign-b02c-wild-area-native-draft"
DONOR = "ff6091b23603b3298ad72a7584b02a51e1d01c0e"
MARKER = "MAPID_GALAR_B02C_WILD_AREA_NATIVE_ROUNDTRIP_OK"
IDS = {7038:"Meetup Spot",7039:"Rolling Fields",7042:"East Lake Axewell",7002:"Motostoke"}
SCENARIO = "7038,7039,7042,7002,7042,7039,7038,318,6,2,0"
AUTOSAVE_SOURCE_SHA = "623dcdf5cc1498cf22bdd41a17c3bd51f12ea9eb3215d107794db65321171d44"
MAPFILE = re.compile(r"Map[0-9]+\.rxdata\Z",re.IGNORECASE)


def moves():
    layout={mid:corridor.read(name) for mid,name in corridor.SOURCES.items()}
    dry=set()
    for mid,mod in corridor.MODULES.items():
        _,by=mod.geometry(layout[mid])
        dry.update((mid,*point) for glyph in corridor.LAWN[mid] for point in by[glyph])
    pairs={}
    for mid,s,x,other,oside,ox in corridor.RECORDS:
        a,b=corridor.cap(mid,s,x),corridor.cap(other,oside,ox)
        pairs[a],pairs[b]=b,a
    dry.update(pairs)
    dis={(-1,0):4,(1,0):6,(0,-1):8,(0,1):2}
    rows=[]
    for start,goal in ((corridor.START,corridor.FINISH),(corridor.FINISH,corridor.START)):
        path=corridor.route(start,goal,dry,pairs)
        check(len(path)==160,"draft path no longer matches the approved 159 steps")
        for (mid,x,y),(after,tx,ty) in zip(path,path[1:]):
            if mid == after:
                d=dis[(tx-x,ty-y)]
            else:
                check(pairs[(mid,x,y)]==(after,tx,ty),"unexpected third-party seam")
                d=8 if y==0 else 2
            rows.append(f"{d},{after},{tx},{ty}\n")
    return "".join(rows).encode("ascii")


def sha(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()


def runner_for(receipt):
    runner = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    check(os.name == "nt" and os.getenv("GITHUB_ACTIONS") == "true" and
          os.getenv("RUNNER_ENVIRONMENT") == "github-hosted" and
          os.getenv("GITHUB_REPOSITORY") == REPO and os.getenv("GITHUB_REF") == BRANCH and
          os.getenv("BLUE_GALAR_WILD_NATIVE_AUTHORIZED") == "1" and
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
    check(source.count(hook) == 1 and "BlueMapIDGalarWildAreaCorridor" not in source,
          "unexpected native proof hook")
    probe = '''    begin
      load "Data/galar_b02c_wild_area_native.rb"
      BlueMapIDGalarWildAreaCorridor.run
    rescue Exception => error
      File.binwrite(File.join(ENV.fetch("BLUE_GALAR_WILD_PROFILE"),"error.txt"), error.full_message)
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
    data = game/"Data"
    # Exact immutable Decades plugin; there is no native option for this callback.
    # The Ruby observer removes only its in-memory registration, never edits the plugin.
    autosave = game/"Plugins/Auto Multi Save/Auto Multi Save.rb"
    check(autosave.is_file() and not autosave.is_symlink() and
          sha256(autosave.read_bytes().replace(b"\r\n",b"\n")).hexdigest()==AUTOSAVE_SOURCE_SHA,
          "stock Decades autosave source differs from the reviewed revision")
    autosave_disk_sha = sha(autosave)
    probe = data/"galar_b02c_wild_area_native.rb"
    check(not probe.exists(),"probe already present")
    probe.write_bytes(Path(__file__).with_suffix(".rb").read_bytes())
    scripts = data/"Scripts.rxdata"
    scripts.write_bytes(inject(scripts.read_bytes()))
    for f in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
        p = mesa/"x64"/f
        if p.is_file():
            check(not os.path.lexists(game/f), "would replace a renderer already in scratch")
            shutil.copy2(p,game/f)
    check((game/"opengl32.dll").is_file(),"verified software renderer not found")
    profile = runner/"blue-mapid-galar-wild-area-profile"
    profile.mkdir()
    for f in ("appdata","local","home","saves"):
        (profile/f).mkdir()
    token = secrets.token_hex(12)
    env = {k:v for k,v in os.environ.items() if not any(word in k.upper() for word in ("TOKEN","SECRET"))}
    env.update(APPDATA=str(profile/"appdata"), LOCALAPPDATA=str(profile/"local"),
               USERPROFILE=str(profile/"home"), BLUE_GALAR_WILD_PROFILE=str(profile),
               BLUE_GALAR_WILD_NONCE=token, GALLIUM_DRIVER="llvmpipe", ALSOFT_DRIVERS="null")

    def execute(mode, target, expected, rounds):
        for i in range(1,rounds+1):
            log = profile/f"{mode}-{i}.txt"
            with log.open("xb") as f:
                proc = subprocess.Popen([str(game/"Game.exe")],cwd=game,
                                        env={**env,"BLUE_GALAR_WILD_PHASE":mode},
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
                stage = profile/"stage.txt"
                stage_note = stage.read_text(encoding="utf8").strip() if stage.is_file() else "not reached"
                artifacts = sum(1 for _ in (profile/"saves").iterdir())
                raise RuntimeError(f"{mode} native scene failed (stage={stage_note}; isolated save files={artifacts}): " +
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
    print("MAPID_GALAR_WILD_AREA_KANTO_PRECOMPILED",flush=True)
    old_maps,old_controls,old_art = snapshot(game,data)
    index = data/"MapInfos.rxdata"
    initial = loads(index.read_bytes())
    check(len(initial) == 385 and not set(IDS)&set(initial),"existing index conflicts with Galar subset")
    conns = loads((data/"map_connections.dat").read_bytes())
    check(isinstance(conns,list) and all(not set(IDS)&{row[0],row[3]} for row in conns),
          "pre-existing graph unexpectedly connects a Galar test map")
    out=runner/"galar-wild-area-detached-fixtures"
    witness=corridor.stage(game,out)
    check(witness["marker"]==corridor.MARKER and witness["proposed"]==corridor.RECORDS and
          witness["outbound_steps"]==witness["return_steps"]==159 and witness["closed_caps"]==20 and
          witness["production_links"]==0 and witness["active_elevators"]==0 and not witness["native"] and
          not witness["station_open"],"detached fixture no longer matches the approved scope")
    staged={mid:(out/f"Map{mid}.rxdata",witness["after_sha256"][mid]) for mid in IDS}
    check(all(sha(file)==digest for file,digest in staged.values()),"detached fixture digest differs")
    line=(out/"PROPOSED_GALAR_WILD_AREA_CONNECTIONS.txt").read_bytes()
    literal=b"7038,North,15,7039,South,25\n7039,North,39,7042,South,39\n7042,North,34,7002,South,51\n"
    check(line==literal,"new native connection input does not match the three approved rows")
    with (data/"blue-galar-b02c-wild-area-links.txt").open("xb") as f:
        f.write(line)
    with (data/"blue-galar-b02c-wild-area-walk.txt").open("xb") as f:
        f.write(moves())
    ix=dict(initial)
    order=max(row.attrs["@order"] for row in ix.values())
    for i,(mid,name) in enumerate(IDS.items(),1):
        ix[mid]=obj("RPG::MapInfo",name=name.encode("ascii"),parent_id=0,
                    order=order+i,expanded=False,scroll_x=0,scroll_y=0)
    for mid,(file,digest) in staged.items():
        dest=data/f"Map{mid}.rxdata"
        with dest.open("xb") as f:
            f.write(file.read_bytes())
        check(sha(dest)==digest,"mount wrote a different terrain")
    index.write_bytes(serialize(ix))
    walk_pid,_=execute("walk","terrain.txt",f"{token},{MARKER},{SCENARIO}",1)
    check(walk_pid!=compile_pid and not list((profile/"saves").iterdir()),"walk reused compile or saves")
    check(loads(index.read_bytes())==ix,"index changed during native walk")
    actual={p for p in data.iterdir() if MAPFILE.fullmatch(p.name)}
    check(actual=={*old_maps,*(data/f"Map{mid}.rxdata" for mid in IDS)},"map inventory changed")
    protected={**old_maps,**old_controls,**old_art,autosave:autosave_disk_sha,
               **{data/f"Map{mid}.rxdata":digest for mid,(_,digest) in staged.items()}}
    check(all(sha(file)==digest for file,digest in protected.items()),
          "stock map, graph, palette, metadata or candidate terrain changed after walking")
    payload={"marker":MARKER,"commit":os.environ["GITHUB_SHA"],"maps":list(IDS),
             "outbound":[7038,7039,7042,7002],"return":[7002,7042,7039,7038],
             "steps":318,"native_seams":6,"blocked":2,
             "created_saves":0,"connection_graph_restored":True,
             "stock_autosave_isolated_in_probe_process":True,"stock_autosave_file_unchanged":True,
             "preserved_maps":len(old_maps),"preserved_index_rows":385,
             "clean_compile_attempts":attempts,"production_links":0,"publication":False}
    with receipt.open("x",encoding="utf8") as f:
        f.write(json.dumps(payload,indent=2)+"\n")
    print(MARKER,"steps=318 seams=6 blocked=2 saves=0 restored=1",flush=True)


if __name__ == "__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--prepare-kanto":
        prepare_kanto(Path(sys.argv[2]))
    else:
        run(*(Path(x) for x in sys.argv[1:]))
