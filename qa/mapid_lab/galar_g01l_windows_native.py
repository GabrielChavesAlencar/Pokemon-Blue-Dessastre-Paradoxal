"""Actual Windows Game.exe smoke, hosted throwaway profile; never a product launch."""
from hashlib import file_digest,sha256
import importlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import struct
import subprocess
import sys
from types import ModuleType
import zlib

import galar_approved_opening_b01c_art as auth
import galar_postwick_pilot as gon
from galar_postwick_pilot import ROOT,check,loads,obj,serialize,RubyData
from scripts.official_rules.prepare_restore import Marshal,RubyString,dump

BASE_HEAD="ff6091b23603b3298ad72a7584b02a51e1d01c0e"
REPO="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
BRANCH="refs/heads/qa/galar-approved-campaign-20261212"
IDS=(7000,7011)
GRAPH="map_connections.dat"
MARKER="MAPID_GALAR_G01L_WINDOWS_GAME_EXE_POSTWICK_ROUTE1_OK"
WIRED=[[7000,b"N",32,7011,b"S",14]]
FORBIDDEN=re.compile(r"^(?:Game(?:[ _A-Z0-9-]+)?|Save[ _a-z0-9-]*|File[_ A-Z0-9-]+)\.(?:rxdata|rvdata2?|rmmzsave|sav)$",re.I)
ATLAS_NAMES={mid:f"QA_Galar_Peer_{mid}.png" for mid in IDS}

def sha(p):
    with p.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()

def regular(p,contained,limit=None):
    check(not p.is_symlink() and not (getattr(p.lstat(),"st_file_attributes",0)&0x400),"script input is a link or reparse point")
    p=p.resolve(strict=True)
    check(p.is_relative_to(contained) and p.is_file() and
          0 < p.stat().st_size and (limit is None or p.stat().st_size<=limit),"unexpected file in QA input")
    return p

def runner_guard(p):
    run=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    check(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("GITHUB_REPOSITORY")==REPO and
          os.getenv("GITHUB_REF")==BRANCH and p.resolve().parent==run and not p.exists(),"not the dedicated hosted Windows QA")
    return run

def windows_backend(archive):
    """Same authenticated palette role as G01J, extracted by Windows bsdtar.

    G01J Linux extraction imports libarchive.so.13 at module load. This isolated
    adapter has the same API and authentication, retaining the exact G01K recipe.
    Only three locked members are read; no portable artifact is redistributed.
    """
    tar=Path(os.environ["WINDIR"])/"System32"/"tar.exe"
    check(tar.is_file() and sha(archive)==auth.FRLG_SHA,"approved FRLG SHA or Windows tar unavailable")
    def read(rel,maxlen):
        p=subprocess.run([str(tar),"-xOf",str(archive),auth.FRLG_PREFIX+rel],check=True,
                         stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=120)
        check(not p.stderr and 0<len(p.stdout)<=maxlen,"invalid pinned RAR member")
        return p.stdout
    def palette_inputs(path):
        check(path==archive,"different donor archive")
        pallet=loads(read("Data/Map005.rxdata",4_000_000))
        catalog=loads(read("Data/Tilesets.rxdata",8_000_000))
        i=pallet.attrs["@tileset_id"]
        check(pallet.name=="RPG::Map" and type(i) is int and 0<i<len(catalog) and catalog[i].name=="RPG::Tileset",
              "outside role differs")
        role=catalog[i]
        atlas=read("Graphics/Tilesets/Outside.png",gon.PNG_SIZE)
        check(role.attrs["@id"]==i and role.attrs["@tileset_name"]==b"Outside" and
              len(atlas)==gon.PNG_SIZE and sha256(atlas).hexdigest()==gon.PNG_SHA and
              all(sha256(role.attrs[k].data).hexdigest()==v for k,v in gon.TABLE_SHA.items()),"donor art/role hashes differ")
        tabs=[gon.table_values(role.attrs[k])[1] for k in ("@passages","@priorities","@terrain_tags")]
        check([r[391] for r in tabs]==[64,1,10],"Kanto Grass 391 role differs")
        return atlas,role,tabs
    def table(values):
        return RubyData("Table",struct.pack("<5I",1,len(values),1,1,len(values))+
                        struct.pack(f"<{len(values)}H",*values))
    def ident(o):
        return sha256(json.dumps(o,separators=(",",":")).encode()).hexdigest()
    api=ModuleType("galar_route01_v3_stage")
    api.palette_inputs,api.make_table,api.ident=palette_inputs,table,ident
    check(api.__name__ not in sys.modules and "galar_postwick_v3_route1_pair" not in sys.modules,"unexpected prior backend")
    # Keep the API switch process-local, not a source branch or native patch.
    sys.modules[api.__name__]=api
    stage=importlib.import_module("galar_postwick_v3_route1_pair")
    del sys.modules[api.__name__]
    check(stage.prior is api,"stage not bound to the authenticated Windows backend")
    return stage

def inject(raw):
    stream=Marshal(raw)
    rows=stream.read()
    mains=[r for r in rows if r[1]==b"Main"]
    check(len(mains)==1 and stream.i==len(raw),"unexpected base Main archive")
    before=zlib.decompress(mains[0][2]).decode("utf8")
    hook="    Game.set_up_system"
    check(before.count(hook)==1 and "BlueGalarG01LWindows" not in before,"unexpected base Main hook")
    probe='''    begin
      load "Data/galar_g01l_proof.rb"
      BlueGalarG01LWindows.run
    rescue Exception => error
      File.binwrite(File.join(ENV.fetch("BLUE_GALAR_L_PROFILE"),"error.txt"),error.full_message)
      exit! 1
    end
    exit
'''
    mains[0][2]=RubyString(zlib.compress(before.replace(hook,probe+hook).encode("utf8")))
    return b"\x04\x08"+dump(rows)

def exe(game,profile,mode,out,token,attempts):
    safe={k:v for k,v in os.environ.items() if not any(w in k.upper() for w in ("TOKEN","SECRET","GITHUB_ENV","GITHUB_OUTPUT"))}
    safe.update(APPDATA=str(profile/"appdata"),LOCALAPPDATA=str(profile/"local"),USERPROFILE=str(profile/"home"),
                HOME=str(profile/"home"),BLUE_GALAR_L_PROFILE=str(profile),BLUE_GALAR_L_NONCE=token,
                BLUE_GALAR_L_MODE=mode,GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")
    for i in range(1,attempts+1):
        log=profile/f"{mode}-{i}.txt"
        executable=regular(game/"Game.exe",game)
        with log.open("xb") as f:
            proc=subprocess.Popen([str(executable)],cwd=game,env=safe,
                                  stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT)
            try:status=proc.wait(timeout=240)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
                status="timeout"
        tail=log.read_text(encoding="utf8",errors="replace")[-3600:]
        error=profile/"error.txt"
        check(not error.is_file(),(error.read_text(encoding="utf8",errors="replace")[-5600:] if error.is_file() else "")+"\n"+tail)
        check(status==0,f"Game.exe {mode} exit {status}, last log:\n{tail}")
        target=profile/out
        if target.is_file():
            check(0<target.stat().st_size<14000,"wrong proof output size")
            evidence=json.loads(target.read_bytes())
            check(evidence["nonce"]==token and evidence["mode"]==mode,"native receipt nonce/mode differs")
            return proc.pid,i,evidence
        check(i<attempts and not list((profile/"saves").iterdir()),f"missing {mode} Game.exe evidence:\n{tail}")

def snapshot(game):
    data={p:sha(p) for p in (game/"Data").iterdir() if p.is_file()}
    art={p:sha(p) for folder in ("Tilesets","Autotiles") for p in (game/"Graphics"/folder).glob("*.png")}
    return {**data,**art}

def no_saves(game,profile):
    check(not list((profile/"saves").iterdir()),"save profile is not empty")
    hits=[p for root in [game,profile] for p in root.rglob("*") if p.is_file() and FORBIDDEN.fullmatch(p.name)]
    check(not hits,"a save was created in native smoke")

def mount(game,pair,wire):
    data=game/"Data"
    index=data/"MapInfos.rxdata"
    tables=data/"Tilesets.rxdata"
    graph=data/GRAPH
    old_bytes={p:p.read_bytes() for p in (index,tables,graph)}
    infos,roles,conns=[loads(old_bytes[p]) for p in (index,tables,graph)]
    local=loads((pair/"Data"/"Tilesets.rxdata").read_bytes())
    new=loads((pair/"Data"/GRAPH).read_bytes())
    check(isinstance(infos,dict) and not set(IDS)&set(infos) and isinstance(roles,list) and roles[0] is None and
          len(local)==3 and local[0] is None and new==WIRED and
          all(not set(IDS)&{r[0],r[3]} for r in conns),"mount would replace a map, palette or connection")
    exit_page_count=max(v.attrs["@order"] for v in infos.values())
    original_infos=dict(infos)
    original_roles=list(roles)
    additions=[]
    for i,(mid,name) in enumerate(zip(IDS,("Galar QA Postwick","Galar QA Route 1")),1):
        r=local[i]
        check(r.name=="RPG::Tileset" and r.attrs["@id"]==i and
              r.attrs["@tileset_name"].decode()+".png"==ATLAS_NAMES[mid],"wrong isolated candidate role")
        m_src=pair/"Data"/f"Map{mid}.rxdata"
        check(sha(m_src)==wire["map_sha256"][str(mid)],"new map does not match verified G01K map wire")
        m=loads(m_src.read_bytes())
        check(m.name=="RPG::Map" and m.attrs["@tileset_id"]==i and m.attrs["@events"]=={} and
              m.attrs["@encounter_list"]==[],"only an unmounted G01K fixture accepted")
        q=m.attrs["@data"].data
        m.attrs["@tileset_id"]=r.attrs["@id"]=len(roles)
        roles.append(r)
        can=serialize(m)
        check(loads(can).attrs["@data"].data==q,"role allocation changed the authored layer grid")
        infos[mid]=obj("RPG::MapInfo",name=name.encode(),parent_id=0,order=exit_page_count+i,
                       expanded=False,scroll_x=0,scroll_y=0)
        dest=data/f"Map{mid}.rxdata"
        atlas=game/"Graphics"/"Tilesets"/ATLAS_NAMES[mid]
        check(not dest.exists() and not atlas.exists(),"collision with existing target")
        additions.append((dest,can))
        additions.append((atlas,(pair/"Graphics"/"Tilesets"/ATLAS_NAMES[mid]).read_bytes()))
    check(all(infos[m] == v for m,v in original_infos.items()) and roles[:len(original_roles)]==original_roles,
          "base catalog entries changed")
    expected={index:serialize(infos),tables:serialize(roles),graph:serialize(conns+new)}
    for p,raw in additions:
        with p.open("xb") as f:f.write(raw)
    for p,raw in expected.items():p.write_bytes(raw)
    check(loads(index.read_bytes())==infos and loads(tables.read_bytes())==roles and loads(graph.read_bytes())==conns+new,
          "native merged catalog does not match its intended prefix and peer entries")
    return old_bytes,[p for p,_ in additions],expected

def run(base,art,archive,mesa,predecessor,receipt):
    run=runner_guard(receipt)
    base=base.resolve(strict=True)
    check(base==ROOT/"game" and base.is_dir() and
          subprocess.check_output(["git","-C",str(base),"rev-parse","HEAD"],text=True).strip()==BASE_HEAD,
          "base is not the previously authorized Decades revision")
    archive=regular(archive,run,600_000_000)
    pred=regular(predecessor,run,24_000)
    mesa=mesa.resolve(strict=True)
    check(mesa.parent==run and mesa.name=="blue-galar-l-mesa","wrong Mesa extraction")
    old=json.loads(pred.read_bytes())
    check(old.get("schema")=="galar-g01k-postwick-route1-pair-wire" and old.get("maps")==list(IDS) and
          old.get("connections_path")=="Data/map_connections.dat" and old.get("mounted") is False and
          old.get("event_count")==0 and old.get("saves_changed")==0,"unexpected pinned structural receipt")
    pair=run/"blue-galar-l-pair"
    windows_backend(archive).stage(art,archive,pair)
    new=json.loads((pair/"wire-receipt.json").read_bytes())
    control=("map_sha256","role_sha256","connections_sha256","postwick_recipe_assembled_render_sha256",
             "route1_exact_approved_render_sha256","matched_visible_facade_pixels","event_count","caps")
    check(all(new[k]==old[k] for k in control),"Windows prep did not rebuild the exact reviewed G01K payload")
    game=run/"blue-galar-l-candidate"
    profile=run/"blue-galar-l-profile"
    check(not game.exists() and not profile.exists(),"refusing to replace test inputs")
    baseline=snapshot(base)
    shutil.copytree(base,game,ignore=shutil.ignore_patterns(".git"))
    profile.mkdir()
    for key in ("appdata","local","home","saves"):(profile/key).mkdir()
    no_saves(game,profile)
    data=game/"Data"
    scripts=data/"Scripts.rxdata"
    old_scripts=scripts.read_bytes()
    probe=data/"galar_g01l_proof.rb"
    check(not probe.exists(),"native test Ruby hook already exists")
    probe.write_bytes(Path(__file__).with_suffix(".rb").read_bytes())
    scripts.write_bytes(inject(old_scripts))
    for lib in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
        f=mesa/"x64"/lib
        if f.is_file():shutil.copy2(f,game/lib)
    check((game/"opengl32.dll").is_file(),"pinned Mesa runtime missing")
    token=secrets.token_hex(12)
    cp,attempts,compile_data=exe(game,profile,"compile","compiled.json",token,2)
    check(not (data/"blue-compile-request.txt").exists() and (data/"PluginScripts.rxdata").is_file() and
          compile_data["no_peer_maps"] is True,"native clean compile baseline not verified")
    no_saves(game,profile)
    before=snapshot(game)
    scopes,files,expected=mount(game,pair,new)
    try:
        qp,_,native=exe(game,profile,"walk","walking.json",token,1)
        needed=("marker","crossings","steps","blocked_frontier_checks","grass_cells","native_frames","profile_saves")
        check(all(k in native for k in needed) and native["marker"]==MARKER and qp!=cp and
              native["crossings"]==[[7000,7011,14,25],[7011,7000,32,0]] and
              native["steps"]==112 and native["blocked_frontier_checks"]==2 and native["native_frames"]>0 and native["grass_cells"]==42 and
              native["profile_saves"]==0,"actual native evidence does not match the paired route")
        no_saves(game,profile)
        check(all(p.read_bytes()==blob for p,blob in expected.items()),"compiled walk rewrote a validated catalog")
        check(all(sha(p)==digest for p,digest in before.items() if p not in scopes),"walk altered protected base data")
    finally:
        for p in files:p.unlink(missing_ok=True)
        for p,blob in scopes.items():p.write_bytes(blob)
    check(snapshot(game)==before and snapshot(base)==baseline,"base/candidate maps or metadata not restored")
    scripts.write_bytes(old_scripts)
    probe.unlink()
    check(not probe.exists() and scripts.read_bytes()==old_scripts,"test script not cleanly removed")
    data={"schema":"galar-g01l-actual-game-exe-windows","commit":os.environ["GITHUB_SHA"],"marker":MARKER,
          "predecessor_run":49001335541,"mounted_only_in_hosted_scratch":True,"game_exe":True,
          "scope":"exact Postwick reconstruction and approved R01, no Wedgehurst/Weald/story",
          "new_game_start_scope":"disposable base New Game + QA seed at Postwick Hop-yard stand; no Galar title flow",
          "input":"native Game_Player.move_generic with real Graphics and Scene_Map steps; not warp",
          "installer":False,"publication":False,"created_saves":0,"cold_continue_run":False,
          "base_data_restored":True,"base_files_verified":len(baseline),"clean_compile_attempts":attempts,
          **{k:native[k] for k in needed if k!="marker"}}
    receipt.write_text(json.dumps(data,indent=2)+"\n",encoding="utf8")
    print(MARKER,f"steps={native['steps']} seams=2 grass=42 save_writes=0 verified_frames={native['native_frames']} installer=false",flush=True)

if __name__=="__main__":
    if len(sys.argv)!=7:
        raise SystemExit("usage: galar_g01l_windows_native.py BASE ART ARCHIVE MESA PREDECESSOR_RECEIPT OUT")
    run(*map(Path,sys.argv[1:]))
