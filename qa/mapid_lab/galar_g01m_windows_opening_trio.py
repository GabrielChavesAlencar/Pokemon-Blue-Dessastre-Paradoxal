"""G01M: real Windows dry walk through the three approved opening maps."""
import importlib
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys

import galar_g01l_windows_native as prior
from galar_postwick_pilot import ROOT,check,loads,obj,serialize

IDS=(7000,7011,7001)
WIRE=[[7000,b"N",32,7011,b"S",14],[7011,b"N",17,7001,b"S",16]]
MARKER="MAPID_GALAR_G01M_WINDOWS_GAME_EXE_OPENING_TRIO_OK"
MAPINFO="MapInfos.rxdata"
ROLES="Tilesets.rxdata"
CONN="map_connections.dat"

def mount(game,scratch,receipt):
    data=game/"Data"
    controls={data/p:(data/p).read_bytes() for p in (MAPINFO,ROLES,CONN)}
    old_i,old_t,old_c=[loads(v) for v in controls.values()]
    baked_t=loads((scratch/"Data"/ROLES).read_bytes())
    baked_c=loads((scratch/"Data"/CONN).read_bytes())
    check(type(old_i) is dict and type(old_t) is list and old_t[0] is None and type(old_c) is list and
          baked_c==WIRE and len(baked_t)==4 and baked_t[0] is None and
          not set(IDS)&set(old_i) and all(not set(IDS)&{r[0],r[3]} for r in old_c),
          "base map IDs or peer graph not exclusive")
    infos,tilesets=dict(old_i),list(old_t)
    order=max(m.attrs["@order"] for m in infos.values())
    additions={}
    for i,(mid,title) in enumerate(zip(IDS,("Postwick","Route 1","Wedgehurst")),1):
        source=scratch/"Data"/f"Map{mid}.rxdata"
        name=f"QA_Galar_Peer_{mid}"
        check(prior.sha(source)==receipt["map_sha256"][str(mid)],"candidate map digest differs")
        m=loads(source.read_bytes())
        r=baked_t[i]
        check(m.name=="RPG::Map" and r.name=="RPG::Tileset" and m.attrs["@tileset_id"]==r.attrs["@id"]==i and
              r.attrs["@tileset_name"]==name.encode() and m.attrs["@events"]=={} and m.attrs["@encounter_list"]==[],
              "QA role or staged scopes changed")
        m.attrs["@tileset_id"]=r.attrs["@id"]=len(tilesets)
        tilesets.append(r)
        raw=serialize(m)
        check(loads(raw).attrs["@data"]==m.attrs["@data"],"remapped palette altered a layer")
        infos[mid]=obj("RPG::MapInfo",name=("Galar QA "+title).encode(),parent_id=0,order=order+i,
                       expanded=False,scroll_x=0,scroll_y=0)
        additions[data/source.name]=raw
        target=game/"Graphics"/"Tilesets"/f"{name}.png"
        additions[target]=(scratch/"Graphics"/"Tilesets"/target.name).read_bytes()
    check(all(not p.exists() for p in additions),"refusing to replace a game/map/graphics file")
    expected={data/MAPINFO:serialize(infos),data/ROLES:serialize(tilesets),data/CONN:serialize(old_c+baked_c)}
    check(all(infos[k]==v for k,v in old_i.items()) and tilesets[:len(old_t)]==old_t,
          "prior map catalog entries aren't preserved")
    for p,blob in additions.items():
        with p.open("xb") as f:f.write(blob)
    for p,blob in expected.items():p.write_bytes(blob)
    check([loads(p.read_bytes()) for p in expected]==[infos,tilesets,old_c+baked_c],"bad mounted map catalog")
    return controls,additions,expected

def run(base,art,archive,mesa,last,report):
    runner=prior.runner_guard(report)
    base=base.resolve(strict=True)
    check(base==ROOT/"game" and subprocess.check_output(
        ["git","-C",str(base),"rev-parse","HEAD"],text=True).strip()==prior.BASE_HEAD,"wrong pinned Windows base")
    archive=prior.regular(archive,runner,600_000_000)
    last=prior.regular(last,runner,16_000)
    l=json.loads(last.read_bytes())
    check(l.get("commit")=="ed46139b2878be3eaf42d0de62f99e7f206f98b0" and l.get("marker")==prior.MARKER and
          l.get("game_exe") is True and l.get("created_saves")==0 and l.get("steps")==112 and l.get("grass_cells")==42
          and l.get("installer") is False and l.get("base_data_restored") is True,
          "the actual previously accepted paired Windows proof does not match")
    mesa=mesa.resolve(strict=True)
    check(mesa.parent==runner and mesa.name=="blue-galar-l-mesa","unverified renderer input")
    prior.windows_backend(archive)
    triple=importlib.import_module("galar_wedgehurst_v1_opening_trio")
    staging=runner/"blue-galar-m-trio"
    triple.stage(art,archive,staging)
    wire=json.loads((staging/"three-wire-receipt.json").read_bytes())
    check(wire["maps"]==list(IDS) and wire["mounted"] is False and wire["saves_changed"]==0 and
          wire["town_whole_oaks"]==62 and wire["events"]==0 and wire["caps"]["sealed_wedgehurst_east"]==[55,5],
          "wrong Wedgehurst staged revision")
    game=runner/"blue-galar-m-candidate"
    # Reuse only G01L runner's save-dir validation and exact Game.exe launching.
    profile=runner/"blue-galar-l-profile"
    check(not game.exists() and not profile.exists(),"candidate path already used")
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
    controls,files,expected=mount(game,staging,wire)
    try:
        pid,_,r=prior.exe(game,profile,"walk","three-walking.json",token,1)
        check(pid!=cp and r.get("marker")==MARKER and r.get("steps")==128 and
              r.get("crossings")==[[7000,7011,14,25],[7011,7001,16,46],[7001,7011,17,0],[7011,7000,32,0]] and
              r.get("grass_cells")==42 and r.get("native_frames",0)>0 and r.get("station_stand")==[14,42] and
              r.get("blocked_frontiers")==2 and r.get("profile_saves")==0,"native Game.exe trio proof mismatched")
        prior.no_saves(game,profile)
        check(all(k.read_bytes()==b for k,b in {**files,**expected}.items()),"walk rewrote native stage")
        check(all(prior.sha(p)==b for p,b in before.items() if p not in controls),"protected game data changed")
    finally:
        for p in files:p.unlink(missing_ok=True)
        for p,b in controls.items():p.write_bytes(b)
    check(prior.snapshot(game)==before and prior.snapshot(base)==baseline,"baseline didn't restore")
    scripts.write_bytes(old_scripts);hooks.unlink()
    public={"schema":"galar-g01m-actual-windows-dry-opening-trio","commit":os.environ["GITHUB_SHA"],
            "predecessor_run":49002454102,"marker":MARKER,"native_game_exe":True,
            "native_walk_directional_input":True,"fresh_qa_seed":[7000,42,16],"story_or_starter_tested":False,
            "station_events":0,"wedgehurst_r02_gate":"sealed","wedgehurst_visual_runtime_review":False,
            "installer":False,"cold_continue":False,"created_saves":0,"base_restored":True,
            "clean_compile_attempts":n,"protected_base_files":len(baseline),
            **{k:r[k] for k in ("steps","crossings","grass_cells","station_stand","native_frames","blocked_frontiers")}}
    report.write_text(json.dumps(public,indent=2)+"\n",encoding="utf8")
    print(MARKER,f"maps=3 steps={r['steps']} seams=4 station_stand=14,42 grass=42 "
          f"native_frames={r['native_frames']} r02_sealed=true saves=0 installer=false",flush=True)

if __name__=="__main__":
    if len(sys.argv)!=7:
        raise SystemExit("usage: galar_g01m_windows_opening_trio.py BASE ART ARCHIVE MESA NATIVE_L_JSON OUT")
    run(*map(Path,sys.argv[1:]))
