"""Run only the Bianca QA geometry on a fresh Windows Actions donor checkout."""
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from source_inventory import ROOT, git_blob, loads, require
from stage import serialize
from un02_bianca_mount import CONFIG, ENTRY, TILESETS, stage_bianca, unpack_source
from windows_boot import patch
from un02_bianca_first_battle import CT_PBS, TYPE, SPRITE, compile_bianca_first, compile_through_starter
from un01_rival_source import REVISION
from un02_mom_xtransceiver import compile_xtransceiver, audit_item_source
from un02_route2_passability import compile_route2_trial
from un03_route2_bianca_mount import stage_route2_bianca
from un02_route2_shoes_mount import stage_route2_shoes
from un02_cheren_first_battle import (compile_cheren_first, TYPE as CHEREN_TYPE, SPRITE as CHEREN_SPRITE)

HELPER=ROOT/"qa/mapid_lab/unova_lab_native_doors.rb"
SCENE=Path(__file__).with_name("un02_bianca_native.rb")
NATIVE_CONFIG="Data/blue-mapid-un02-native-config.dat"
RESULT="UNOVA_UN03_ROUTE2_BIANCA_NATIVE_LOSS_RETRY_CONTINUE_OK"

def image_pins(game):
    return {p:hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (game/"Data").glob("Map[0-9]*.rxdata")
            if re.fullmatch(r"Map[0-9]+\.rxdata",p.name)}

def rub(v):
    if isinstance(v, str): return v.encode("ascii")
    if isinstance(v,(tuple,list)): return [rub(x) for x in v]
    if isinstance(v,dict): return {rub(k):rub(x) for k,x in v.items()}
    return v

def run(game, archive, mesa):
    require(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
            os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
            os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified", "Windows isolated Actions only")
    runner=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    require({game,archive,mesa}=={runner/"blue-un02-stock",runner/"blue-un02-frlg.rar",runner/"blue-un02-mesa"},
            "test inputs must be dedicated runner paths")
    require(game.is_dir() and mesa.is_dir() and archive.is_file(),"native inputs missing")
    with TemporaryDirectory(dir=runner,prefix="un02-native-") as d:
        temp=Path(d)
        original=image_pins(game)
        require(len(original)==207,"stock map files changed")
        files,report=stage_bianca(game,temp,unpack_source(archive,temp))
        # Check the canonical donor objects separately: checkout EOL rules must not affect the PBS pin.
        # Keep the donor checkout pristine for the UR03 baseline and for the engine.
        pins=temp/"bw1-pins"
        for name in (CT_PBS, f"Graphics/Characters/{SPRITE}.png", f"Graphics/Trainers/{TYPE}.png",
                     f"Graphics/Characters/{CHEREN_SPRITE}.png", f"Graphics/Trainers/{CHEREN_TYPE}.png"):
            target=pins/name
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(subprocess.check_output(["git","-C",str(game),"show",f"{REVISION}:{name}"]))
        catalog=hashlib.sha256((game/"Data/items.dat").read_bytes()).hexdigest()
        audit_item_source(game)
        files=compile_xtransceiver(compile_cheren_first(
            compile_bianca_first(compile_through_starter(files,game),pins),pins),game)
        files,source_report=compile_route2_trial(files,game)
        files=stage_route2_bianca(stage_route2_shoes(files))
        config=json.loads(files.pop(CONFIG))
        files[NATIVE_CONFIG]=serialize(rub({
            "edges":config["prior_doors"]+config["doors"]+config["route2_trial_doors"],
            "spawn":config["nuvema_start"]}))
        for rel,raw in files.items():
            p=game/rel
            p.parent.mkdir(parents=True,exist_ok=True)
            with p.open("wb" if rel in (ENTRY,TILESETS) else "xb") as f:
                f.write(raw)
        require(len(loads((game/ENTRY).read_bytes()))==216, "native Route 2 fixture not mounted")
        for name in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
            target=game/name
            src=mesa/"x64"/name
            require(not target.exists(),"native renderer already present")
            if src.is_file():
                shutil.copyfile(src,target)
        require((game/"opengl32.dll").is_file(),"Mesa renderer missing")
        template=HELPER.read_bytes().replace(b"\r\n",b"\n")
        require(git_blob(template)=="3607f24045fe5fabc9180cfaa61fdd3868c241c6","historic native helper drift")
        parts=template.split(b"  def self.run\n")
        require(len(parts)==2,"historic native helper framing changed")
        main=parts[0]+b"end\n"+SCENE.with_name("un02_bianca_scene.rb").read_bytes()+b"\n"+SCENE.with_name("un02_juniper_lab.rb").read_bytes()+b"\n"+SCENE.with_name("un02_town_map.rb").read_bytes()+b"\n"+SCENE.with_name("un02_route1_group.rb").read_bytes()+b"\n"+SCENE.with_name("un02_capture_reward.rb").read_bytes()+b"\n"+SCENE.with_name("un02_capture_demo.rb").read_bytes()+b"\n"+SCENE.with_name("un02_accumula_center.rb").read_bytes()+b"\n"+SCENE.with_name("un02_plasma_speech.rb").read_bytes()+b"\n"+SCENE.with_name("un02_starter_gift.rb").read_bytes()+b"\n"+SCENE.with_name("un02_n_first_battle.rb").read_bytes()+b"\n"+SCENE.with_name("un02_bianca_first_battle.rb").read_bytes()+b"\n"+SCENE.with_name("un02_cheren_first_battle.rb").read_bytes()+b"\n"+SCENE.with_name("un02_mom_xtransceiver.rb").read_bytes()+b"\n"+SCENE.with_name("un02_route2_passability.rb").read_bytes()+b"\n"+SCENE.with_name("un02_route2_shoes.rb").read_bytes()+b"\n"+SCENE.with_name("un03_route2_bianca.rb").read_bytes()+b"\n"+files["Data/blue-mapid-ur03-story.rb"]+b"\n"+SCENE.read_bytes()
        scripts=game/"Data/Scripts.rxdata"
        scripts.write_bytes(patch(scripts.read_bytes(),main))
        profile=temp/"profile"
        for name in ("appdata","localappdata","saves"):
            (profile/name).mkdir(parents=True,exist_ok=False)
        nonce=secrets.token_hex(12)
        env={k:v for k,v in os.environ.items() if not any(t in k.upper() for t in ("TOKEN","SECRET","PASSWORD"))}
        env.update(APPDATA=str(profile/"appdata"),LOCALAPPDATA=str(profile/"localappdata"),USERPROFILE=str(profile),
                   BLUE_MAPID_PROFILE=str(profile),BLUE_MAPID_NONCE=nonce,GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")
        log=profile/"native.log"
        with log.open("xb") as out:
            try:
                rc=subprocess.run([str(game/"Game.exe")],cwd=game,env=env,stdin=subprocess.DEVNULL,
                                  stdout=out,stderr=subprocess.STDOUT,timeout=420,check=False).returncode
            except subprocess.TimeoutExpired:
                rc="timeout"
        witness=profile/"route2-native.txt"
        if rc!=0 or not witness.is_file():
            status=profile/"stage.txt"
            hint=status.read_text(encoding="utf-8",errors="replace")[:4000] if status.exists() else "no written stage"
            raise RuntimeError(f"Game.exe did not prove the roundtrip ({rc}): {hint}; "+log.read_text(errors="replace")[-1800:])
        lines=witness.read_text().splitlines()
        require(len(lines)==18 and lines[0]==nonce,"fresh full prologue witness missing")
        proof=re.fullmatch(r"FLAGS:13,RIVALS:1:1:1,DEMO:1,BALLS:5,PRE_N:([0-9]+),CORRIDOR:([0-9]+),SCRATCH:([0-9]+),SHOES:(0|1):1,RELOAD:1,REENTRY:2,ROUTE2_BIANCA:2:1",lines[1])
        require(proof is not None,"native flag, capture and route evidence incomplete")
        blocked,corridor,scratch_saves,preexisting=map(int,proof.groups())
        require(blocked>0 and corridor>=20,"Route 2 walk evidence incomplete")
        rows=[tuple(map(int,line.split(","))) for line in lines[2:]]
        expected=[(4000,4001,4,4),(4001,4002,7,9),(4002,4078,7,9),(4078,4002,4,17),
                  (4002,4003,8,13),(4003,4002,23,9),(4002,4004,1,18),(4004,4005,1,12),
                  (4005,4006,9,11),(4006,4005,24,9),(4005,4047,18,32),(4047,4005,15,1),
                  (4005,4047,18,32),(4047,4005,15,1),(4005,4047,18,32),(4047,4005,15,1)]
        require([r[:4] for r in rows]==expected and all(len(r)==5 and r[-1]>0 for r in rows),"wrong complete prologue landings")
        require(all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in original.items()),
                "base map files changed")
        require(all((game/p).read_bytes()==b for p,b in files.items()),"staged files changed during play")
        require(hashlib.sha256((game/"Data/items.dat").read_bytes()).hexdigest()==catalog,"donor item catalog rewritten")
        require(scratch_saves==sum(1 for _ in (profile/"saves").iterdir()),"scratch autosave witness mismatch")
        report.update(tested_in_engine=True,native_transfers=rows,steps_before_blocked_gate=blocked,
                      route_corridor_steps=corridor,actual_palette_route_steps=source_report["route_actual_palette_steps"],
                      route_fixture_maps=216,prior_opening_doors_preserved=12,progress_flags=13,flag_injection=False,
                      trainer_results={"Bianca":1,"Cheren":1,"N":1},capture_demo=True,pokeballs_granted=5,
                      canal_state_unchanged=True,scratch_save_files=scratch_saves,personal_save_access=False,
                      campaign_scene_tested=True,route2_mounted_in_scratch=True,striaton_closed=True,running_shoes=True,preexisting_running=bool(preexisting),
                      route2_bianca_native_decisions=[2,1],route2_bianca_reentry_no_repeat=True,shoes_events=1,shoes_reentries=2,real_scratch_continue=True,
                      public_campaign_playable=False)
        print(RESULT,json.dumps(report,sort_keys=True),flush=True)

if __name__=="__main__":
    run(*(Path(x).resolve(strict=True) for x in sys.argv[1:]))
