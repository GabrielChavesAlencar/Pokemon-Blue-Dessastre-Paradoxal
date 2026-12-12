"""Hosted Windows: exact Leon appearance, Action events and the three real starter choices."""
import importlib
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys

import galar_g01l_windows_native as prior
import galar_g01m_windows_opening_trio as tri
from galar_postwick_pilot import ROOT,check,loads,obj,serialize
import galar_g01o_windows_home as home_runner

PREVIOUS="7a6e5d04f1dba7b6f1ab21f7b2cb020179511661"
MARKER="MAPID_GALAR_G01P_NATIVE_LEON_AND_STARTER_OK"
LEON_BLOB="28c1a7c27da23f9b7ce4a81905e68ec5b6f83401"
VARIANTS={"GROOKEY":["SCRATCH","GROWL"],"SCORBUNNY":["TACKLE","GROWL"],"SOBBLE":["POUND","GROWL"]}

def run(base,art,interior,archive,mesa,last,report):
    runner=prior.runner_guard(report)
    base=base.resolve(strict=True)
    check(base==ROOT/"game" and subprocess.check_output(
        ["git","-C",str(base),"rev-parse","HEAD"],text=True).strip()==prior.BASE_HEAD,"wrong pinned Windows base")
    archive=prior.regular(archive,runner,600_000_000)
    l=json.loads(prior.regular(last,runner,16_000).read_bytes())
    check(l.get("commit")==PREVIOUS and l.get("marker")=="MAPID_GALAR_G01O_NATIVE_HOME_SYSTEM_START_AND_DOORS_OK" and
          l.get("mounted_maps")==[7021,7000,7011,7001] and l.get("start")==[7021,7,7] and
          l.get("station_stand")==[7001,14,42] and l.get("native_game_start_new_api") is True and
          l.get("new_game_selected_from_stock_title") is False and l.get("saves_created")==0 and
          l.get("base_restored") is True and l.get("installer") is False,"exact G01O receipt differs")
    sprite=prior.regular(base/"Graphics"/"Characters"/"NPC_SWSH_Leon.png",base,500_000)
    check(subprocess.check_output(["git","-C",str(base),"hash-object",str(sprite)],text=True).strip()==LEON_BLOB,
          "native donor Leon sprite provenance differs")
    mesa=mesa.resolve(strict=True)
    check(mesa.parent==runner and mesa.name=="blue-galar-l-mesa","unverified renderer input")
    prior.windows_backend(archive)
    triple=importlib.import_module("galar_wedgehurst_v1_opening_trio")
    housing=importlib.import_module("galar_g01o_postwick_home")
    stage=runner/"blue-galar-p-staging"
    triple.stage(art,archive,stage)
    wire=json.loads((stage/"three-wire-receipt.json").read_bytes())
    check(wire["maps"]==list(tri.IDS) and wire["events"]==0,"the three-map corridor changed")
    recipe=housing.stage(interior,archive,stage)
    post=json.loads((stage/"fixture-input.json").read_bytes())["masks"][0]
    fixture=json.loads((stage/"fixture-input.json").read_bytes())
    station=fixture["masks"][2]
    check(post[18][9]!=15 and post[17][9]==15 and post[18][9]&8 and
          post[16][42]!=15 and post[15][42]!=15 and not post[16][42]&8 and
          station[42][14]!=15 and station[41][14]!=15 and not station[42][14]&8,
          "authored frontage or Leon dry contact cells changed")
    game=runner/"blue-galar-p-candidate"
    profile=runner/"blue-galar-l-profile"
    check(not game.exists() and not profile.exists(),"candidate paths already used")
    baseline=prior.snapshot(base)
    shutil.copytree(base,game,ignore=shutil.ignore_patterns(".git"))
    profile.mkdir()
    for n in ("appdata","local","home","saves"):(profile/n).mkdir()
    prior.no_saves(game,profile)
    hooks=game/"Data"/"galar_g01l_proof.rb"
    scripts=game/"Data"/"Scripts.rxdata"
    old_scripts=scripts.read_bytes()
    check(not hooks.exists(),"unexpected native observer already present")
    core=ROOT/"scripts"/"regions"/"GalarApprovedOpening.rb"
    check(core.is_file() and core.stat().st_size<20_000,"source-only core missing")
    hooks.write_bytes(Path(prior.__file__).with_suffix(".rb").read_bytes()+b"\n"+
                      core.read_bytes()+b"\n"+Path(__file__).with_suffix(".rb").read_bytes())
    scripts.write_bytes(prior.inject(old_scripts))
    for f in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
        library=mesa/"x64"/f
        if library.is_file():shutil.copy2(library,game/f)
    check((game/"opengl32.dll").is_file(),"pinned Mesa failed to stage")
    token=secrets.token_hex(12)
    cp,n,compiled=prior.exe(game,profile,"compile","compiled.json",token,2)
    check(compiled.get("no_peer_maps") is True and (game/"Data"/"PluginScripts.rxdata").is_file(),"missing native compilation")
    before=prior.snapshot(game)
    controls,files,tri_expected=tri.mount(game,stage,wire)
    hm_controls,hm_files,hm_expected,home=home_runner.mount_home(game,recipe)
    results,pids=[],{cp}
    try:
        for i,(species,moves) in enumerate(VARIANTS.items()):
            variant=runner/f"blue-galar-p-variant-{i}"/"blue-galar-l-profile"
            variant.mkdir(parents=True)
            for dirname in ("appdata","local","home","saves"):(variant/dirname).mkdir()
            prior.no_saves(game,variant)
            print(f"G01P native clean variant {species}",flush=True)
            try:
                pid,_,r=prior.exe(game,variant,"starter_"+species.lower(),"starter.json",token,1)
            except Exception:
                points=variant/"home-checkpoints.txt"
                message=points.read_text(encoding="ascii")[-3500:] if points.is_file() else "native probe not entered"
                print("G01P native checkpoints:",message,flush=True)
                raise
            check(pid not in pids and r.get("marker")==MARKER and r.get("species")==species and
                  r.get("moves")==moves and r.get("level")==5 and r.get("party_size")==1 and
                  r.get("native_cursor_down")==3+i and r.get("real_menu_uses")==3 and r.get("created_saves")==0 and
                  r.get("physical_moves",0)>0 and r.get("native_frames",0)>0 and
                  all(r.get(k) is True for k in ("refused_early","refused_duplicate","declined_then_granted",
                      "same_player_individual","actual_party_owner_match","native_pending_title")),
                  "wrong individual or real menu evidence on "+species)
            pids.add(pid)
            prior.no_saves(game,variant)
            check(all(k.read_bytes()==v for k,v in {**files,**hm_files,**tri_expected,**hm_expected}.items()),
                  "native scene mutated earlier stage")
            check(all(prior.sha(q)==d for q,d in before.items() if q not in controls and q not in hm_controls),
                  "protected staged data changed")
            results.append({k:r[k] for k in ("species","level","moves","party_size","real_menu_uses","native_cursor_down",
                                          "physical_moves","native_frames","same_player_individual","actual_party_owner_match")})
            print(f"{MARKER} species={species} steps={r['physical_moves']} frames={r['native_frames']} "
                  "menu_decline=true party=1 duplicate_refused=true save=0",flush=True)
    finally:
        for p in (*files,*hm_files):p.unlink(missing_ok=True)
        for p,data in {**hm_controls,**controls}.items():p.write_bytes(data)
    check(prior.snapshot(game)==before and prior.snapshot(base)==baseline,"baseline didn't restore")
    scripts.write_bytes(old_scripts);hooks.unlink()
    public={"schema":"galar-g01p-actual-windows-native-leon-starters","commit":os.environ["GITHUB_SHA"],
            "marker":MARKER,"predecessor_run":49007322262,"native_game_exe":True,
            "qa_new_game_system_start_only":True,"station_meeting":True,"leon_sprite_git_blob":LEON_BLOB,
            "leon_station":[7001,14,41],"leon_yard":[7000,42,15],"player_same_party_storage":True,
            "pre_starter_dry_both_directions":True,"station_repeat_no_grant":True,"early_yard_refused":True,
            "decline_retry":True,"repeat_no_duplicate":True,"variants":results,
            "hop_battle":False,"weald_mounted":False,"cold_continue":False,"saves_created":0,
            "stock_title":False,"installer":False,"base_restored":True}
    report.write_text(json.dumps(public,indent=2)+"\n",encoding="utf8")
    print(MARKER,"variants=3 authentic_leon=true native_menu=true early_refused=true "
          "duplicate_refused=true hop=false weald=false saves=0 installer=false",flush=True)

if __name__=="__main__":
    if len(sys.argv)!=8:
        raise SystemExit("usage: galar_g01p_windows_starters.py BASE EXTERIOR INTERIOR ARCHIVE MESA NATIVE_N_JSON OUT")
    run(*map(Path,sys.argv[1:]))
