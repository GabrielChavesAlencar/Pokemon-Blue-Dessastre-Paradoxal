"""G01N: actual, isolated native Save screen and title Continue with exact G01M maps."""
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
from galar_postwick_pilot import ROOT,check

PREVIOUS="69dd6659b632246651c43cffaed71632a6fb9b38"
SAVE="MAPID_GALAR_G01N_NATIVE_MENU_SAVE_OK"
MARKER="MAPID_GALAR_G01N_NATIVE_COLD_TITLE_CONTINUE_OK"
ANCHOR=[7001,14,42]
YARD=[7000,42,16]

def exact_slot(profile):
    folder=profile/"saves"
    slot=prior.regular(folder/"File A.rxdata",folder,16_000_000)
    check(set(folder.iterdir())=={slot} and slot.stat().st_nlink==1,"unexpected save or shared file in QA profile")
    check(slot.read_bytes()[:2]==b"\x04\x08","expected native Ruby Marshal save")
    return slot

def run(base,art,archive,mesa,last,report):
    runner=prior.runner_guard(report)
    base=base.resolve(strict=True)
    check(base==ROOT/"game" and subprocess.check_output(
        ["git","-C",str(base),"rev-parse","HEAD"],text=True).strip()==prior.BASE_HEAD,"wrong pinned Windows base")
    archive=prior.regular(archive,runner,600_000_000)
    l=json.loads(prior.regular(last,runner,16_000).read_bytes())
    check(l.get("commit")==PREVIOUS and l.get("marker")==tri.MARKER and l.get("native_game_exe") is True and
          l.get("created_saves")==0 and l.get("steps")==128 and l.get("grass_cells")==42 and
          l.get("station_stand")==ANCHOR[1:] and l.get("installer") is False and l.get("base_restored") is True,
          "the exact accepted three-map Windows proof does not match")
    mesa=mesa.resolve(strict=True)
    check(mesa.parent==runner and mesa.name=="blue-galar-l-mesa","unverified renderer input")
    prior.windows_backend(archive)
    triple=importlib.import_module("galar_wedgehurst_v1_opening_trio")
    staging=runner/"blue-galar-n-trio"
    triple.stage(art,archive,staging)
    wire=json.loads((staging/"three-wire-receipt.json").read_bytes())
    check(wire["maps"]==list(tri.IDS) and wire["mounted"] is False and wire["saves_changed"]==0 and
          wire["town_whole_oaks"]==62 and wire["events"]==0 and wire["caps"]["sealed_wedgehurst_east"]==[55,5],
          "wrong opening trio staged revision")
    game=runner/"blue-galar-n-candidate"
    profile=runner/"blue-galar-l-profile"
    check(not game.exists() and not profile.exists() and "BLUE_GALAR_N_EXPECTED_OWNER" not in os.environ,
          "candidate path or owner already used")
    baseline=prior.snapshot(base)
    shutil.copytree(base,game,ignore=shutil.ignore_patterns(".git"))
    profile.mkdir()
    for n in ("appdata","local","home","saves"):(profile/n).mkdir()
    prior.no_saves(game,profile)
    hooks=game/"Data"/"galar_g01l_proof.rb"
    scripts=game/"Data"/"Scripts.rxdata"
    old_scripts=scripts.read_bytes()
    check(not hooks.exists(),"unexpected native observer already present")
    hooks.write_bytes(Path(prior.__file__).with_suffix(".rb").read_bytes()+b"\n"+
                      Path(__file__).with_suffix(".rb").read_bytes())
    scripts.write_bytes(prior.inject(old_scripts))
    for f in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
        library=mesa/"x64"/f
        if library.is_file():shutil.copy2(library,game/f)
    check((game/"opengl32.dll").is_file(),"pinned Mesa failed to stage")
    token=secrets.token_hex(12)
    cp,n,baseline_proof=prior.exe(game,profile,"compile","compiled.json",token,2)
    check(baseline_proof.get("no_peer_maps") is True and (game/"Data"/"PluginScripts.rxdata").is_file() and
          not (game/"Data"/"blue-compile-request.txt").exists(),"no clean native compilation evidence")
    before=prior.snapshot(game)
    controls,files,expected=tri.mount(game,staging,wire)
    try:
        sp,_,saved=prior.exe(game,profile,"save","saved.json",token,1)
        owner=saved.get("owner")
        check(sp!=cp and saved.get("marker")==SAVE and saved.get("map")==ANCHOR and
              saved.get("save_count")==2 and saved.get("menu_input")==1 and saved.get("visible_colors",0)>2 and
              saved.get("steps")==64 and type(owner) is int and 0<=owner<=0xffffffff,"in-game Save screen evidence mismatched")
        slot=exact_slot(profile)
        digest=prior.sha(slot)
        os.environ["BLUE_GALAR_N_EXPECTED_OWNER"]=str(owner)
        try:
            rp,_,loaded=prior.exe(game,profile,"continue","continued.json",token,1)
        finally:
            os.environ.pop("BLUE_GALAR_N_EXPECTED_OWNER",None)
        check(rp not in {cp,sp} and loaded.get("marker")==MARKER and loaded.get("owner")==owner and
              loaded.get("map")==ANCHOR and loaded.get("returned_map")==YARD and loaded.get("save_calls")==0 and
              loaded.get("load_calls")==1 and loaded.get("title_input")==1 and loaded.get("steps")==64 and
              loaded.get("grass_cells")==42 and loaded.get("native_frames",0)>0 and loaded.get("render_colors",0)>2,
              "cold title Continue evidence mismatched")
        check(prior.sha(exact_slot(profile))==digest,"Continue rewrote the isolated save")
        check(all(k.read_bytes()==b for k,b in {**files,**expected}.items()),"Continue rewrote native stage")
        check(all(prior.sha(p)==b for p,b in before.items() if p not in controls),"protected game data changed")
    finally:
        slot=profile/"saves"/"File A.rxdata"
        slot.unlink(missing_ok=True)
        for p in files:p.unlink(missing_ok=True)
        for p,b in controls.items():p.write_bytes(b)
    prior.no_saves(game,profile)
    check(prior.snapshot(game)==before and prior.snapshot(base)==baseline,"baseline didn't restore")
    scripts.write_bytes(old_scripts);hooks.unlink()
    public={"schema":"galar-g01n-actual-windows-cold-title-continue","commit":os.environ["GITHUB_SHA"],
            "predecessor_run":49003361154,"marker":MARKER,"native_game_exe":True,"cold_continue":True,
            "save_menu_opened_directly":True,"real_save_slot_menu_and_title_continue":True,
            "menu_input":"single automated USE in exact native Input.trigger? loop; not OS keyboard",
            "save_process":sp,"cold_process":rp,"slot":"disposable File A","owner_and_coords_preserved":True,
            "native_layers_match":True,"save_bytes_unchanged_on_load":True,"qa_slot_deleted":True,
            "personal_save_access":False,"installer":False,"story_or_starter_tested":False,
            "base_restored":True,"clean_compile_attempts":n,"protected_base_files":len(baseline),
            "save_screen_native_steps":saved["steps"],"native_save_calls":saved["save_count"],
            "first_save_stock_backup_reuses_same_slot":True,
            **{k:loaded[k] for k in ("map","returned_map","steps","grass_cells","native_frames","render_colors","load_calls","title_input","save_calls")}}
    report.write_text(json.dumps(public,indent=2)+"\n",encoding="utf8")
    print(MARKER,f"maps=3 first_process={sp} cold_process={rp} saved=7001,14,42 returned=7000,42,16 "
          f"return_steps=64 native_frames={loaded['native_frames']} colors={loaded['render_colors']} "
          "slot_only=true unchanged_on_continue=true deleted=true installer=false",flush=True)

if __name__=="__main__":
    if len(sys.argv)!=7:
        raise SystemExit("usage: galar_g01n_windows_cold_continue.py BASE ART ARCHIVE MESA NATIVE_M_JSON OUT")
    run(*map(Path,sys.argv[1:]))
