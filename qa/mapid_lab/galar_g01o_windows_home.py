"""Hosted Windows: approved Postwick home, stock New Game, closed-door paired Actions."""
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

PREVIOUS="c01412e37f2bd52e48a4e60cca7d9a76233265d8"
MARKER="MAPID_GALAR_G01O_NATIVE_HOME_SYSTEM_START_AND_DOORS_OK"

def mount_home(game,recipe):
    data=game/"Data"
    controls={data/f:(data/f).read_bytes() for f in ("MapInfos.rxdata","Tilesets.rxdata","System.rxdata")}
    idx=loads(controls[data/"MapInfos.rxdata"])
    roles=loads(controls[data/"Tilesets.rxdata"])
    raw,role,atlas,report=recipe
    payload=loads(raw)
    check(7021 not in idx and payload.attrs["@events"]=={} and role.attrs["@id"]==1,"mapped home already in base")
    order=max(v.attrs["@order"] for v in idx.values())+1
    idx[7021]=obj("RPG::MapInfo",name=b"Casa de Postwick",parent_id=0,order=order,expanded=False,scroll_x=0,scroll_y=0)
    slot=len(roles)
    payload.attrs["@tileset_id"]=role.attrs["@id"]=slot
    roles.append(role)
    new={data/"Map7021.rxdata":serialize(payload),game/"Graphics"/"Tilesets"/"QA_Galar_Home_7021.png":atlas}
    for dest,blob in new.items():
        with dest.open("xb") as f:f.write(blob)
    expected={data/"MapInfos.rxdata":serialize(idx),data/"Tilesets.rxdata":serialize(roles),
              data/"System.rxdata":controls[data/"System.rxdata"]}
    for dest,blob in expected.items():dest.write_bytes(blob)
    return controls,new,expected,report

def run(base,art,interior,archive,mesa,last,report):
    runner=prior.runner_guard(report)
    base=base.resolve(strict=True)
    check(base==ROOT/"game" and subprocess.check_output(
        ["git","-C",str(base),"rev-parse","HEAD"],text=True).strip()==prior.BASE_HEAD,"wrong pinned Windows base")
    archive=prior.regular(archive,runner,600_000_000)
    l=json.loads(prior.regular(last,runner,16_000).read_bytes())
    check(l.get("commit")==PREVIOUS and l.get("marker")=="MAPID_GALAR_G01N_NATIVE_COLD_TITLE_CONTINUE_OK" and
          l.get("map")==[7001,14,42] and l.get("returned_map")==[7000,42,16] and
          l.get("native_game_exe") is True and l.get("save_bytes_unchanged_on_load") is True and
          l.get("base_restored") is True and l.get("installer") is False,"exact G01N receipt differs")
    mesa=mesa.resolve(strict=True)
    check(mesa.parent==runner and mesa.name=="blue-galar-l-mesa","unverified renderer input")
    prior.windows_backend(archive)
    triple=importlib.import_module("galar_wedgehurst_v1_opening_trio")
    housing=importlib.import_module("galar_g01o_postwick_home")
    stage=runner/"blue-galar-o-staging"
    triple.stage(art,archive,stage)
    wire=json.loads((stage/"three-wire-receipt.json").read_bytes())
    check(wire["maps"]==list(tri.IDS) and wire["events"]==0,"the three-map corridor changed")
    recipe=housing.stage(interior,archive,stage)
    post=json.loads((stage/"fixture-input.json").read_bytes())["masks"][0]
    check(post[18][9]!=15 and post[17][9]==15 and post[18][9]&8,"Postwick frontage no longer supports a closed threshold")
    game=runner/"blue-galar-o-candidate"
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
    controls,files,tri_expected=tri.mount(game,stage,wire)
    hm_controls,hm_files,hm_expected,home=mount_home(game,recipe)
    try:
        try:
            pid,_,r=prior.exe(game,profile,"home","home.json",token,1)
        except Exception as e:
            points=profile/"home-checkpoints.txt"
            message=points.read_text(encoding="ascii")[-3500:] if points.is_file() else "native probe not entered"
            print("G01O bounded native checkpoints:",message,flush=True)
            raise
        check(pid!=cp and r.get("marker")==MARKER and r.get("title_new_game")==0 and r.get("native_start_api")==1 and r.get("start")==[7021,7,7] and
              r.get("station_stand")==[7001,14,42] and r.get("house_steps",0)>0 and r.get("home_visible_colors",0)>4 and
              r.get("native_frames",0)>0 and r.get("actions")==3 and r.get("grass_cells")==42 and r.get("personal_saves")==0,
              "native title/door/station evidence differs")
        prior.no_saves(game,profile)
        check(all(k.read_bytes()==v for k,v in {**files,**hm_files,**tri_expected,**hm_expected}.items()),
              "native door or System probe modified stage after done")
        check(all(prior.sha(p)==d for p,d in before.items() if p not in controls and p not in hm_controls),
              "protected game data changed")
    finally:
        for p in (*files,*hm_files):p.unlink(missing_ok=True)
        for p,data in {**hm_controls,**controls}.items():p.write_bytes(data)
    check(prior.snapshot(game)==before and prior.snapshot(base)==baseline,"baseline didn't restore")
    scripts.write_bytes(old_scripts);hooks.unlink()
    public={"schema":"galar-g01o-actual-windows-native-home","commit":os.environ["GITHUB_SHA"],"marker":MARKER,
            "predecessor_run":49004685277,"native_game_exe":True,"mounted_maps":[7021,7000,7011,7001],
            "new_game_selected_from_stock_title":False,"native_game_start_new_api":True,"QA_system_start_only":True,
            "unresolved_stock_title_run":49006365008,"home":home,
            "native_action_operations":[[7021,7000,9,18],[7000,7021,14,12],[7021,7000,9,18]],
            "station_meeting":False,"starter":False,"saves_created":0,"installer":False,"base_restored":True,
            "input":"automated direction/Action methods; no stock title input on fallback",
            **{k:r[k] for k in ("start","station_stand","house_steps","steps","grass_cells","native_frames","home_visible_colors")}}
    report.write_text(json.dumps(public,indent=2)+"\n",encoding="utf8")
    print(MARKER,f"maps=4 start=7021,7,7 home_steps={r['house_steps']} total_steps={r['steps']} "
          f"actions=3 station=7001,14,42 frames={r['native_frames']} colors={r['home_visible_colors']} starter=false saves=0 title=false installer=false",flush=True)

if __name__=="__main__":
    if len(sys.argv)!=8:
        raise SystemExit("usage: galar_g01o_windows_home.py BASE EXTERIOR INTERIOR ARCHIVE MESA NATIVE_N_JSON OUT")
    run(*map(Path,sys.argv[1:]))
