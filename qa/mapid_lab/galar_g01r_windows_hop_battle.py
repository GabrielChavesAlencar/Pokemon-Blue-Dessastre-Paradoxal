"""Hosted Windows: actual first Postwick Hop battle driven through the native battle UI."""
import importlib
import json
import os
import re
from pathlib import Path
import secrets
import shutil
import subprocess
import sys

import galar_g01l_windows_native as prior
import galar_g01m_windows_opening_trio as tri
from galar_postwick_pilot import ROOT,check,loads,obj,serialize
import galar_g01o_windows_home as home_runner

PREVIOUS="17c272921c58297ca0eb436dac7e5776fac0a7d4"
MARKER="MAPID_GALAR_G01R_NATIVE_FIRST_HOP_BATTLE_WON"
LEON_BLOB="28c1a7c27da23f9b7ce4a81905e68ec5b6f83401"
VARIANTS=("hop_scorbunny",)

def run(base,art,interior,archive,mesa,last,report):
    runner=prior.runner_guard(report)
    base=base.resolve(strict=True)
    check(base==ROOT/"game" and subprocess.check_output(
        ["git","-C",str(base),"rev-parse","HEAD"],text=True).strip()==prior.BASE_HEAD,"wrong pinned Windows base")
    archive=prior.regular(archive,runner,600_000_000)
    l=json.loads(prior.regular(last,runner,16_000).read_bytes())
    check(l.get("commit")==PREVIOUS and l.get("marker")=="MAPID_GALAR_G01Q_NATIVE_SHARED_TITLE_GALAR_OK" and
          l.get("native_game_exe") is True and l.get("actual_title_and_region_menus") is True and
          l.get("positive_native_start")==[7021,7,7] and l.get("same_save_namespace") is True and
          l.get("saves_created")==0 and l.get("base_restored") is True and l.get("installer") is False,
          "exact G01Q native shared title proof differs")
    sprite=prior.regular(base/"Graphics"/"Characters"/"NPC_SWSH_Leon.png",base,500_000)
    check(subprocess.check_output(["git","-C",str(base),"hash-object",str(sprite)],text=True).strip()==LEON_BLOB,
          "native donor Leon sprite provenance differs")
    mesa=mesa.resolve(strict=True)
    check(mesa.parent==runner and mesa.name=="blue-galar-l-mesa","unverified renderer input")
    prior.windows_backend(archive)
    triple=importlib.import_module("galar_wedgehurst_v1_opening_trio")
    housing=importlib.import_module("galar_g01o_postwick_home")
    stage=runner/"blue-galar-r-staging"
    triple.stage(art,archive,stage)
    wire=json.loads((stage/"three-wire-receipt.json").read_bytes())
    check(wire["maps"]==list(tri.IDS) and wire["events"]==0,"the three-map corridor changed")
    recipe=housing.stage(interior,archive,stage)
    post=json.loads((stage/"fixture-input.json").read_bytes())["masks"][0]
    fixture=json.loads((stage/"fixture-input.json").read_bytes())
    station=fixture["masks"][2]
    check(post[18][9]!=15 and post[17][9]==15 and post[18][9]&8 and
          post[16][42]!=15 and post[15][42]!=15 and not post[16][42]&8 and
          post[16][41]!=15 and not post[16][42]&2 and not post[16][41]&4 and
          station[42][14]!=15 and station[41][14]!=15 and not station[42][14]&8,
          "authored frontage or Leon dry contact cells changed")
    game=runner/"blue-galar-r-candidate"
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
    plugin=game/"Plugins"/"ZZZZ Blue Story and Presentation"
    check(core.is_file() and core.stat().st_size<20_000 and plugin.is_dir(),"installed shared plugin/core absent")
    for name in ("TitleKanto.rb","RegionStart.rb","Campaign.rb","Story.rb"):
        check((plugin/name).read_bytes()==(ROOT/"scripts"/"battle_polish"/name).read_bytes(),
              "prepared shared plugin did not install exact branch source for "+name)
    # No assets written back to GitHub. These PBS files and original,
    # neutral QA sprites exist only in the isolated native candidate.
    asset=importlib.import_module("galar_g01r_hop_standin")
    char,front=asset.render()
    project_pbs=ROOT/"qa"/"mapid_lab"/"galar_g01r_pbs"
    additions={
        plugin/"GalarApprovedOpening.rb":core.read_bytes(),
        plugin/"GalarFirstHopBattle.rb":(ROOT/"scripts"/"regions"/"GalarFirstHopBattle.rb").read_bytes(),
        game/"Graphics"/"Characters"/"trainer_BLUE_GALAR_HOP_QA.png":char,
        game/"Graphics"/"Trainers"/"BLUE_GALAR_HOP_QA.png":front,
        **{game/"PBS"/name:(project_pbs/name).read_bytes()
              for name in ("trainer_types_galar_first_hop.txt","trainers_galar_first_hop.txt")}
    }
    for dest,blob in additions.items():
        with dest.open("xb") as f:f.write(blob)
    hooks.write_bytes(Path(prior.__file__).with_suffix(".rb").read_bytes()+b"\n"+
                      Path(__file__).with_suffix(".rb").read_bytes())
    scripts.write_bytes(prior.inject(old_scripts))
    for f in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
        library=mesa/"x64"/f
        if library.is_file():shutil.copy2(library,game/f)
    check((game/"opengl32.dll").is_file(),"pinned Mesa failed to stage")
    token=secrets.token_hex(12)
    cp,n,compiled=prior.exe(game,profile,"compile","compiled.json",token,2)
    check(compiled.get("no_peer_maps") is True and (game/"Data"/"PluginScripts.rxdata").is_file(),"missing native compilation")
    before=prior.snapshot(game)
    trace=game/"Data"/"blue-radical-ai.log"
    policy=game/"Plugins"/"ZZZZZ Blue Radical AI"/"Policy.rb"
    check(trace not in before and policy.read_bytes()==
          (ROOT/"scripts"/"radical_ai"/"Policy.rb").read_bytes() and
          b"LOG = 'Data/blue-radical-ai.log'" in policy.read_bytes(),
          "unexpected pre-existing battle trace or unverified trace writer")
    controls,files,tri_expected=tri.mount(game,stage,wire)
    hm_controls,hm_files,hm_expected,home=home_runner.mount_home(game,recipe)
    genuine=[]
    try:
        for attempt in range(1,4):
            # Never retry from the same save or battle state. Every attempt
            # uses a new native process, profile and true title New Game.
            variant=runner/f"blue-galar-r-variant-{attempt}"/"blue-galar-l-profile"
            variant.mkdir(parents=True)
            for dirname in ("appdata","local","home","saves"):(variant/dirname).mkdir()
            prior.no_saves(game,variant)
            try:
                pid,_,r=prior.exe(game,variant,VARIANTS[0],"hop.json",secrets.token_hex(12),1)
            except Exception:
                for name in ("title-checkpoints.txt","home-checkpoints.txt"):
                    points=variant/name
                    message=points.read_text(encoding="ascii")[-3500:] if points.is_file() else "native probe not entered"
                    print("G01R native checkpoints",name,message,flush=True)
                raise
            is_win=r.get("engine_decision")==1
            check(pid!=cp and r.get("engine_decision") in (1,2,5) and
                  r.get("marker")== (MARKER if is_win else "MAPID_GALAR_G01R_NATIVE_FIRST_HOP_NO_WIN") and
                  r.get("first_foe")==["WOOLOO",3] and r.get("second_foe")==["GROOKEY",5] and
                  r.get("player_starter")=="SCORBUNNY" and r.get("trainer_battle_won") is is_win and
                  r.get("reward")== (400 if is_win else 0) and
                  r.get("real_move_acceptances",0)>1 and r.get("real_fight_commands",0)>1 and
                  r.get("created_saves")==0 and r.get("weald_completed") is False and
                  all(r.get(k) is True for k in ("proved_q_title","same_individual",
                         "declined","early_refused","duplicate_refused","returned_without_blackout")),
                  "actual battle/party proof differed")
            witness={k:r[k] for k in ("engine_decision","first_foe","second_foe","reward","money_delta",
                         "real_fight_commands","real_move_acceptances","same_individual","duplicate_refused",
                         "created_saves","weald_completed","returned_without_blackout")}
            genuine.append(witness)
            print("G01R verified battle fields before scratch cleanup:",json.dumps(witness),flush=True)
            prior.no_saves(game,variant)
            if is_win:break
        check(genuine[-1]["engine_decision"]==1,
              "three distinct native first Hop trials resolved but none produced a win")
        check(not (game/"Data"/"blue-galar-opening-qa-ready.txt").exists() and all(
             k.read_bytes()==v for k,v in {**files,**hm_files,**tri_expected,**hm_expected}.items()),
              "battle permanently changed staged maps or title proof")
        check(all(prior.sha(q)==d for q,d in before.items() if q not in controls and q not in hm_controls),
              "battle changed protected Data or graphic catalogs")
    finally:
        for p in (*files,*hm_files):p.unlink(missing_ok=True)
        for p,data in {**hm_controls,**controls}.items():p.write_bytes(data)
    def assert_same_snapshot(root, expected, label):
        current=prior.snapshot(root)
        keys=expected.keys()|current.keys()
        differences={kind:sorted(p.relative_to(root).as_posix() for p in keys if predicate(p))
                     for kind,predicate in (
                        ("removed",lambda p:p not in current),
                        ("added",lambda p:p not in expected),
                        ("changed",lambda p:p in expected and p in current and expected[p]!=current[p]))}
        check(current==expected,label+" exact unmount snapshot differs: "+json.dumps(differences))
    assert_same_snapshot(base,baseline,"untouched source checkout")
    if trace.exists() or trace.is_symlink():
        verified=prior.regular(trace,game,2_001_000)
        check(verified==trace and trace not in before,"refusing to remove any pre-existing data")
        rows=verified.read_text(encoding="utf-8").splitlines()
        check(rows and all(len(row.split(" | ",2))==3 and re.fullmatch(
              r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} [+-]\d{4}",row.split(" | ",2)[0]) for row in rows),
              "new AI trace does not match the authenticated text writer")
        verified.unlink()
        print(f"Removed only the freshly generated native AI trace ({len(rows)} records)",flush=True)
    assert_same_snapshot(game,before,"temporary candidate")
    scripts.write_bytes(old_scripts);hooks.unlink()
    for f in additions:f.unlink()
    public={"schema":"galar-g01r-actual-windows-first-hop-battle","commit":os.environ["GITHUB_SHA"],
            "marker":MARKER,"predecessor_run":49009988505,"native_game_exe":True,
            "original_art_authentication":False,"hop_sprite":"original generic temporary QA stand-in",
            "all_pbs_variants_use_native_compiler":True,"tested_native_wins":1,
            "native_trials":genuine,"native_losses_tested":sum(x["engine_decision"]==2 for x in genuine),
            "native_draws_tested":sum(x["engine_decision"]==5 for x in genuine),
            "native_loss_prize_parity_with_SwSh_tested":False,
            "native_loss_no_blackout_rule_configured":True,"native_exp_engine":True,"exp_parity_with_SwSh_tested":False,
            "weald_mounted":False,"stock_title":True,"installer":False,"base_restored":True,
            **{k:v for k,v in r.items() if k not in ("mode","nonce","marker")}}
    report.write_text(json.dumps(public,indent=2)+"\n",encoding="utf8")
    print(MARKER,f"scorbunny_vs_wooloo3_grookey5=true real_move_acceptances={r['real_move_acceptances']} "
          f"steps={r['physical_moves_before_battle']} reward=400 native_win=1 saves=0 weald=false "
          "hop_sprite=original_QA_stand_in installer=false",flush=True)

if __name__=="__main__":
    if len(sys.argv)!=8:
        raise SystemExit("usage: galar_g01r_windows_hop_battle.py BASE EXTERIOR INTERIOR ARCHIVE MESA NATIVE_N_JSON OUT")
    run(*map(Path,sys.argv[1:]))
