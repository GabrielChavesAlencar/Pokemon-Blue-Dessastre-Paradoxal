"""Hosted Windows draft for the inert Bede visual; requires the heavy-test slot."""
from hashlib import file_digest, sha256
import json
import os
import re
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import zlib

import galar_mine01 as mine
from galar_b03_bede_field_placement import MAP_ID, project
from galar_b03_field_aliases import read_plan
from galar_b02c_wild_area_native import snapshot
from galar_postwick_pilot import ROOT, check, loads, obj, serialize
from kanto_reindexed_build import MARKER as KANTO_MARKER, stage_verified
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump, catalog, fields
from scripts.official_rules.restore import GEN9_SHA256
from galar_b03_bede_mine_roster import CANON, TEAM, TYPE, png_info, raw_differences

FRONT_SHA="a47086921dd6cccef8046a3386f625bcd0bf8972ef8f06c5d81d96f71acb3ec0"
NEW_MARKER="MAPID_GALAR_B03_BEDE_DISPOSABLE_NATIVE_DUEL_OK"
COMPILED=("moves.dat","species.dat","types.dat","trainer_types.dat","trainers.dat")

def expectation():
    work=(ROOT/".blue-work/official-rules").resolve(strict=True)
    folder=work/"gen9-reference"/"PBS"
    check(json.loads((work/"references.json").read_bytes())["gen9"]==GEN9_SHA256
          and sha(work/"gen9-v3.3.3.rar")==GEN9_SHA256,"official restoration archive differs")
    records=catalog([folder/"Gen 9 backup"/"Vanilla PBS Files (with updates)"/"moves.txt",
                     folder/"moves_Gen_9_Pack.txt"])
    verified={k:fields(records[k]) for k in CANON}
    check(not raw_differences(verified),"original and canonical restore move semantics differ")
    moves={}
    for k,r in verified.items():
        numeric={"power":("Power",0),"accuracy":("Accuracy",100),"pp":("TotalPP",5),
                 "priority":("Priority",0),"effect":("EffectChance",0)}
        moves[k]={"name":r["Name"],"type":r["Type"],"category":["Physical","Special","Status"].index(r["Category"]),
                  "target":r.get("Target","None"),"function":r.get("FunctionCode","None"),
                  "flags":sorted(x.strip() for x in r.get("Flags","").split(",") if x.strip()),
                  **{n:int(r.get(field,default)) for n,(field,default) in numeric.items()}}
    return {"moves":moves,"party":[[m.species,m.level,0 if m.gender=="male" else 1,list(m.moves)] for m in TEAM]}

REPO="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
BRANCH="refs/heads/qa/mapid-galar-campaign-b03-bede-native-duel-draft"
BASE="ff6091b23603b3298ad72a7584b02a51e1d01c0e"
MARKER="MAPID_GALAR_B03_BEDE_FIELD_NATIVE_OK"
WITNESS="7026,1,trainer_PSYCHIC_M,32,48,1,3,0,0"


WIRE_MAGIC="BLUE-BEDE-1"
MOVE_FIELDS=("name","type","category","power","accuracy","pp","priority","target","function","flags","effect")
NUMERIC={"category","power","accuracy","pp","priority","effect"}

def wire(lines):
    rows=[]
    for row in lines:
        fields=[str(v) for v in row]
        check(all(all(32<=ord(c)<=126 for c in s) for s in fields),"not a safe ASCII wire record")
        rows.append("\t".join(fields))
    return ("\n".join(rows)+"\n").encode("ascii")

def encode_expectations(data):
    lines=[[WIRE_MAGIC]]
    check(set(data["moves"])==set(CANON),"incorrect move ID set")
    for key,move in sorted(data["moves"].items()):
        check(set(move)==set(MOVE_FIELDS),"incorrect move property set")
        lines.append(["MOVE",key,*[",".join(move[key]) if key=="flags" else move[key] for key in MOVE_FIELDS]])
    for species,level,gender,moves in data["party"]:
        lines.append(["MON",species,level,gender,",".join(moves)])
    return wire(lines)

def encode_result(nonce,party):
    return wire([["BLUE-BEDE-RESULT-1",nonce,7,80,80],
                 *[["MON",sid,level,gender,",".join(ms)] for sid,level,gender,ms in party]])

def sha(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()


def runner_for(out):
    runner=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    check(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true"
          and os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and os.getenv("GITHUB_REPOSITORY")==REPO
          and os.getenv("GITHUB_REF")==BRANCH and os.getenv("BLUE_GALAR_BEDE_NATIVE_AUTHORIZED")=="1"
          and out.resolve().parent==runner and not os.path.lexists(out),
          "dedicated Windows Actions sandbox and isolated output required")
    return runner


def prepare(out):
    runner_for(out)
    game=(ROOT/"game").resolve(strict=True)
    work=(ROOT/".blue-work").resolve(strict=True)
    frlg=(work/"frlg-source/Essentials FRLG").resolve(strict=True)
    target=work/"kanto-mapid-reindexed-178"
    check(game.parent==ROOT and work.parent==ROOT and frlg.is_relative_to(work)
          and not os.path.lexists(target)
          and subprocess.check_output(["git","-C",str(game),"rev-parse","HEAD"],text=True).strip()==BASE,
          "not the pinned untouched Kanto fixture")
    stage_verified(game,frlg,target,out)


def inject(data):
    r=Marshal(data)
    rows=r.read()
    main=[row for row in rows if row[1]==b"Main"]
    check(len(main)==1 and r.i==len(data),"unexpected Scripts archive")
    src=zlib.decompress(main[0][2]).decode("utf8")
    hook="    Game.set_up_system"
    check(src.count(hook)==1 and "BlueGalarBedeFieldProbe" not in src,"unexpected Main probe attachment")
    block='''    begin
      load "Data/galar_b03_bede_native_duel.rb"
      BlueGalarBedeFieldProbe.run
      if ENV.fetch("BLUE_GALAR_BEDE_PHASE") == "actor"
        BlueBedeRuntimeData.run
        BlueBedeDuelProof.run
      end
    rescue Exception => error
      File.binwrite(File.join(ENV.fetch("BLUE_GALAR_BEDE_PROFILE"),"error.txt"),error.full_message)
      exit! 1
    end
    exit
'''
    main[0][2]=RubyString(zlib.compress(src.replace(hook,block+hook).encode("utf8")))
    return b"\x04\x08"+dump(rows)


def verify_mounted_projection(base,raw,terrain,actor,slot):
    """Native cave is merged into slot 33; source-only proofs refer to FRLG slot 6."""
    check(slot==33,f"unexpected Kanto cave palette slot {slot}; expected exact 385-map native fixture")
    before=sha256(base).hexdigest()
    after=sha256(raw).hexdigest()
    check(before=="99830060f3fedd2ef25247c039812153ff556d2379807cb0bfa5d2ab30293309"
          and after=="ea1aa24c0d461eb54c4b1592494b21f2c1e7347c54e3e2ca9acfcf909035d13c",
          f"native first-mine preimage/overlay differs: before={before}; after={after}")
    check(terrain["id"]==actor["map"]==MAP_ID and terrain["sealed"]==3 and terrain["events"]==0
          and terrain["atlas_sha256"]==mine.ATLAS_SHA and terrain["map_sha256"]==actor["before_sha256"]==before
          and actor["map_sha256"]==after and actor["local_event_id"]==1 and actor["event_commands"]==[0]
          and actor["doors_opened"]==actor["story_receipts_written"]==actor["saves_written"]==0
          and actor["restored_preimage"] is True and actor["battle_started"] is False,
          "sealed Bede provenance, exact inert event or restoration receipt changed")


def run(game,baseline_file,mesa,output):
    runner=runner_for(output)
    game=game.resolve(strict=True)
    mesa=mesa.resolve(strict=True)
    check(game==(ROOT/".blue-work/kanto-mapid-reindexed-178").resolve()
          and not (game/".git").exists() and mesa==runner/"blue-galar-bede-mesa"
          and baseline_file.resolve().parent==runner,
          "unexpected scratch inputs")
    witness=json.loads(baseline_file.read_bytes())
    check(witness["marker"]==KANTO_MARKER and witness["installed_in_sandbox"]==178 and
          witness["stock_preserved"]==207,"no clean Kanto preservation receipt")
    data=game/"Data"
    script=data/"Scripts.rxdata"
    original_scripts=script.read_bytes()
    probe=data/"galar_b03_bede_native_duel.rb"
    index=data/"MapInfos.rxdata"
    minepath=data/"Map7026.rxdata"
    check(not os.path.lexists(probe) and not os.path.lexists(minepath),"probe or mine already present")
    profile=runner/"blue-mapid-galar-bede-profile"
    profile.mkdir()
    for p in ("saves","appdata","local","home"):
        (profile/p).mkdir()
    token=secrets.token_hex(12)
    env={k:v for k,v in os.environ.items() if not any(word in k.upper() for word in ("TOKEN","SECRET"))}
    env.update(APPDATA=str(profile/"appdata"),LOCALAPPDATA=str(profile/"local"),USERPROFILE=str(profile/"home"),
               BLUE_GALAR_BEDE_PROFILE=str(profile),BLUE_GALAR_BEDE_NONCE=token,
               GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")

    def exec_game(mode,target,expect,tries=1):
        for i in range(1,tries+1):
            logfile=profile/f"{mode}-{i}.txt"
            with logfile.open("xb") as f:
                job=subprocess.Popen([str(game/"Game.exe")],cwd=game,stdin=subprocess.DEVNULL,
                                     env={**env,"BLUE_GALAR_BEDE_PHASE":mode},stdout=f,stderr=subprocess.STDOUT)
                try:
                    status=job.wait(timeout=360)
                except subprocess.TimeoutExpired:
                    job.kill()
                    job.wait()
                    status="timeout"
            err=profile/"error.txt"
            tail=logfile.read_text(encoding="utf8",errors="replace")[-5000:]
            check(not err.is_file(),
                  f"{mode}: native actor proof failed:\n"+
                  (err.read_text(encoding="utf8",errors="replace")[-6000:] if err.is_file() else ""))
            check(status==0,f"{mode} did not exit cleanly: {status}\n{tail}")
            evidence=profile/target
            if evidence.is_file():
                check(evidence.read_text(encoding="ascii")==expect,"unexpected actor proof")
                return job.pid,i
            check(i<tries and not list((profile/"saves").iterdir()),f"no isolated evidence from {mode}:\n{tail}")
        raise ValueError("no pass in dedicated fixture")

    render_files=[]
    front_src=runner/"blue-bede-credited-front.png"
    front=game/"Graphics/Trainers"/(TYPE+".png")
    front_raw=front_src.read_bytes()
    check(not os.path.lexists(front) and png_info(front_raw)==(80,80,FRONT_SHA),"credited Bede front differs or collides")
    front_mounted=False
    original_index=None
    mounted=False
    try:
        probe.write_bytes(b"\n".join(Path(__file__).with_name(name).read_bytes() for name in
                          ("galar_b03_bede_field_native.rb","galar_b03_bede_runtime_data.rb","galar_b03_bede_duel_witness.rb","galar_b03_bede_native_duel.rb")))
        script.write_bytes(inject(original_scripts))
        for name in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
            p=mesa/"x64"/name
            if p.is_file():
                dest=game/name
                check(not os.path.lexists(dest),"renderer already in scratch")
                shutil.copy2(p,dest)
                render_files.append(dest)
        check((game/"opengl32.dll").is_file(),"verified Mesa renderer missing")
        compile_pid,attempts=exec_game("compile","compiled.txt",token+",kanto_precompiled_without_bede",2)
        check((data/"PluginScripts.rxdata").is_file() and not (data/"blue-compile-request.txt").exists()
              and not list((profile/"saves").iterdir()),"clean Kanto compile was not observed")
        old_maps,controls,art=snapshot(game,data)
        compiled={data/name:sha(data/name) for name in COMPILED}
        expected=expectation()
        (profile/"moves-and-party.tsv").write_bytes(encode_expectations(expected))
        with front.open("xb") as f:
            front_mounted=True
            f.write(front_raw)
        original_index=index.read_bytes()
        ix=loads(original_index)
        check(len(ix)==385 and MAP_ID not in ix,"candidate mine already indexed")
        graph=loads((data/"map_connections.dat").read_bytes())
        check(isinstance(graph,list) and all(MAP_ID not in (row[0],row[3]) for row in graph),
              "mine has a real connection in the baseline")
        portrait=game/"Graphics/Characters/trainer_PSYCHIC_M.png"
        saved_portrait_sha=sha(portrait)
        detached=runner/"galar-bede-sealed-mine-source"
        terrain=mine.stage(game,detached,mine.read("galar_mine01_layout.json"))
        base_bytes=(detached/"Map7026.rxdata").read_bytes()
        raw,proof=project(base_bytes,game,read_plan())
        slot=loads((data/f"Map{mine.KANTO_CAVE}.rxdata").read_bytes()).attrs["@tileset_id"]
        verify_mounted_projection(base_bytes,raw,terrain,proof,slot)
        with minepath.open("xb") as f:
            f.write(raw)
        mounted=True
        amended=dict(ix)
        amended[MAP_ID]=obj("RPG::MapInfo",name=b"Galar Mine - sandbox",parent_id=0,
                            order=max(r.attrs["@order"] for r in ix.values())+1,
                            expanded=False,scroll_x=0,scroll_y=0)
        index.write_bytes(serialize(amended))
        actor_pid,_=exec_game("actor","visual.txt",f"{token},{MARKER},{WITNESS}")
        found=(profile/"runtime-data-result.tsv").read_bytes()
        check(found==encode_result(token,expected["party"]) and sha(front)==FRONT_SHA,
              "unexpected native Bede GameData result")
        duel=(profile/"duel-proof.tsv").read_bytes()
        match=re.fullmatch(rb"(?:[0-9a-f]{24})\t1\t([1-9][0-9]?)\t2\t([1-9][0-9]?)\t2\t2\t0\t0\n",duel)
        check(match and duel.startswith(token.encode()+b"\t") and all(1<=int(x)<=24 for x in match.groups()),
              "native duel, decline/duplicate or save controls were not proved")
        win_moves,loss_moves=map(int,match.groups())
        check(actor_pid!=compile_pid and not list((profile/"saves").iterdir()),"probe reused process or wrote saves")
        check(loads(index.read_bytes())==amended and sha(minepath)==proof["map_sha256"],
              "map or index changed while observing Bede")
    finally:
        if front_mounted:
            front.unlink()
        if mounted:
            minepath.unlink()
        if original_index is not None:
            index.write_bytes(original_index)
        script.write_bytes(original_scripts)
        probe.unlink(missing_ok=True)
        for p in render_files:
            p.unlink()
    protected={**old_maps,**controls,**art,**compiled,portrait:saved_portrait_sha}
    actual_maps={p for p in data.iterdir() if p.is_file() and p.name.lower().startswith("map") and
                 p.suffix.lower()==".rxdata" and p.stem[3:].isdigit()}
    check(actual_maps==old_maps.keys() and all(sha(p)==h for p,h in protected.items())
          and index.read_bytes()==original_index and script.read_bytes()==original_scripts and
          not probe.exists() and not front.exists() and not list((profile/"saves").iterdir()),"baseline or file inventory changed")
    evidence={"marker":NEW_MARKER,"restored_moves":7,"party":expected["party"],"front_credit":"Brumirage",
              "front_sha":FRONT_SHA,"story_receipts":0,"gates_opened":0,"commit":os.environ["GITHUB_SHA"],"map":MAP_ID,"local_event":1,"actor":"Bede",
              "field_graphic":"trainer_PSYCHIC_M","placeholder":True,"frame":[32,48],
              "actor_collision":1,"blocked_caps":3,"started_events":0,"saves":0,
              "preserved_maps":len(old_maps),"restored_candidate":not minepath.exists(),
              "compile_attempts":attempts,"story_unlocked":False,"battle":True,"native_outcomes":[1,2],
              "commands":[win_moves,loss_moves],"declines":2,"duplicate_refusals":2,
              "battle_mode_only":True,"publication":False}
    with output.open("x",encoding="utf8") as f:
        f.write(json.dumps(evidence,indent=2)+"\n")
    print(NEW_MARKER,f"win=1 loss=1 commands={win_moves}/{loss_moves} declines=2 repeats=2 caps=3 receipts=0 saves=0 restored=1",flush=True)


if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--prepare-kanto":
        prepare(Path(sys.argv[2]))
    else:
        run(*(Path(a) for a in sys.argv[1:]))
