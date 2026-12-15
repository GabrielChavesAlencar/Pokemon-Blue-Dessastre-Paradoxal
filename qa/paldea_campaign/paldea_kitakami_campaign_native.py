"""Run the same Violet New Game through the additional native Kitakami witness, in QA only."""
import argparse
from collections import deque
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import zlib

from compose_approved_opening_transfers import read_cells
from mount_approved_cabo_poco_path import loads
from scripts.official_rules.prepare_restore import Marshal,RubyString,dump

REV="ff6091b23603b3298ad72a7584b02a51e1d01c0e"
REFS={"refs/heads/qa/mapid-paldea-approved-campaign","refs/heads/qa/mapid-paldea-dlcs-20261215"}
REPO="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
MARK="PALDEA_APPROVED_OPENING_NATIVE_GEOMETRY_OK"
ANCHORS=[
 ("kitakami-road",8064,27,59),
 ("mossui-arrival",8063,1,30),
 ("community-center",8063,46,17),
]
EXTRA=[]
ROOT=Path(__file__).resolve().parents[2]

def owned(ids):
    central=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    paldea={v["id"] for k,v in central.items() if k.startswith("paldea:sv:") and v["owner"]=="paldea"}
    need({8000,8001,8002,8012,8013,8014,8027,8028,8029,8031,8063,8064}<=ids<=paldea,
         "The fixture omitted its story maps or used a non-Paldea MapID")
    for mid in ids:
        need(len([k for k,v in central.items() if v["id"]==mid])==1,"Conflicting Paldea map owner")

DIRECTIONS={2:(0,1),4:(-1,0),6:(1,0),8:(0,-1)}
SCRIPT="paldea_approved_opening_native.rb"

def need(a,msg):
    if not a: raise RuntimeError(msg)

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def read(p):
    return json.loads(p.read_bytes())

def item(path,ids):
    return path in {"raster.rb","paldea-opening-starter.rb","Data/MapInfos.rxdata","Data/Tilesets.rxdata"} or \
        bool(re.fullmatch(r"Data/Map(8\d{3})\.rxdata",path) and int(path[8:12]) in ids) or \
        bool(re.fullmatch(r"Graphics/(?:Tilesets|Characters|Trainers|Pictures)/(?:[A-Za-z0-9_]+/)*[A-Za-z0-9_]+\.png",path))

def route(overlay,label,mid,x,y):
    data,(w,h),cells=read_cells((overlay/f"Data/Map{mid}.rxdata").read_bytes())
    events={(e.attrs["@x"],e.attrs["@y"]) for e in data.attrs["@events"].values()}
    floor={(i%w,i//w) for i,v in enumerate(cells[:w*h]) if v==385}
    walk=floor-events
    a=(x,y)
    need(a in walk,"Invalid anchor: "+label)
    work=deque([a])
    steps={a:[]}
    while work:
        u,v=work.popleft()
        prior=steps[(u,v)]
        if len(prior)>=12: continue
        for d,(dx,dy) in DIRECTIONS.items():
            z=(u+dx,v+dy)
            if z in walk and z not in steps:
                steps[z]=prior+[[d,*z,True]]
                work.append(z)
    for (u,v),prefix in sorted(steps.items(),key=lambda row:(-len(row[1]),row[0])):
        if not prefix: continue
        for d,(dx,dy) in DIRECTIONS.items():
            z=(u+dx,v+dy)
            if 0<=z[0]<w and 0<=z[1]<h and z not in floor and z not in events:
                return [label,mid,w,h,x,y,prefix+[[d,u,v,False]]]
    raise RuntimeError("No native positive and negative examples for "+label)

def package(overlay,out,*,intro=False):
    need(not out.exists(),"Expected a fresh package")
    out.mkdir()
    receipt=read(overlay/"treasure-hunt-receipt.json")
    need(receipt["opening_invitations_mounted"] and not receipt["campaign_installed"],"Unexpected upstream stage")
    ids={int(m.group(1)) for p in (overlay/"Data").glob("Map*.rxdata")
         if (m:=re.fullmatch(r"Map(\d+)\.rxdata",p.name))}
    owned(ids)
    files={}
    for p in sorted(overlay.rglob("*")):
        if not p.is_file(): continue
        rel=p.relative_to(overlay).as_posix()
        if rel.endswith(".json") and p.parent==overlay: continue
        need(item(rel,ids),"Unknown overlay member: "+rel)
        q=out/rel
        q.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(p,q)
        files[rel]=digest(q)
    need({p for p in files if re.fullmatch(r"Data/Map\d+\.rxdata",p)}==
         {f"Data/Map{i}.rxdata" for i in ids},"Incorrect Paldea map inventory")
    cases=[route(overlay,*a) for a in [*ANCHORS,*EXTRA]]
    document={"version":1,"source":os.environ["GITHUB_SHA"],"donor":REV,"files":files,
              "scenarios":cases,"approved_art_count":len(ANCHORS),"mapids":sorted(ids)}
    if intro:
        from paldea_approved_intro_plan import plan
        path=out/"intro.tsv"
        path.write_bytes(plan(overlay, provincial_only=True))
        document["intro_sha256"]=digest(path)
        from plan_kitakami_mossui_native import plan as kitakami
        route_file=out/"kitakami.tsv"
        route_file.write_bytes(kitakami(overlay))
        document["kitakami_sha256"]=digest(route_file)
        print("PALDEA_NATIVE_INTRO_WALK_PLAN_OK",len(path.read_bytes().splitlines()))
    (out/"manifest.json").write_text(json.dumps(document,indent=2)+"\n",encoding="ascii")
    print("PALDEA_NATIVE_PACKAGE_OK",len(files),len(cases),len(ids))

def inject(raw,*,intro=False):
    m=Marshal(raw)
    s=m.read()
    mains=[a for a in s if a[1]==b"Main"]
    need(len(mains)==1 and m.i==len(raw),"Donor Main script archive changed")
    old=zlib.decompress(mains[0][2]).decode("utf-8")
    anchor="    Game.set_up_system"
    need(old.count(anchor)==1,"Probe must run once between compile and title")
    block="""    begin
      load "Data/paldea_approved_opening_native.rb"
      PaldeaApprovedOpeningNative.run
    rescue Exception => e
      File.binwrite("Data/paldea-native-error.txt",e.full_message)
      exit! 1
    end
    exit
"""
    if intro:
        block=block.replace("paldea_approved_opening_native.rb","witness_violet_opening_native.rb").replace(
            "PaldeaApprovedOpeningNative.run",'PaldeaApprovedIntroNative.run\n      load "Data/witness_kitakami_first_trip_native.rb"\n      PaldeaKitakamiMossuiNative.run')
    mains[0][2]=RubyString(zlib.compress(old.replace(anchor,block+anchor).encode("utf-8")))
    return b"\x04\x08"+dump(s)

def run(game,fixture,mesa,report,*,intro=False):
    temp=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    game,fixture,mesa=(p.resolve(strict=True) for p in (game,fixture,mesa))
    need(os.name=="nt" and os.environ.get("GITHUB_ACTIONS")=="true" and
         os.environ.get("GITHUB_REF") in REFS and os.environ.get("GITHUB_REPOSITORY")==REPO and
         game==temp/"paldea-native-game" and fixture==temp/"paldea-native-overlay"
         and report.resolve()==temp/"paldea-native-report.json" and not report.exists(),"Runner isolation failed")
    expected=read(fixture/"manifest.json")
    need(expected["source"]==os.environ["GITHUB_SHA"] and expected["donor"]==REV and
         expected["approved_art_count"]==len(ANCHORS) and [r[0] for r in expected["scenarios"]]==[r[0] for r in [*ANCHORS,*EXTRA]],
         "Artifact for an incorrect revision or itinerary")
    need(subprocess.check_output(["git","rev-parse","HEAD"],cwd=game,text=True).strip()==REV,"Donor pin drifted")
    ids=set(expected["mapids"])
    owned(ids)
    files=expected["files"]
    need(all(item(rel,ids) and (fixture/rel).is_file() and (fixture/rel).resolve()==fixture/rel and digest(fixture/rel)==h
             for rel,h in files.items()),"Native overlay changed in transit")
    data=game/"Data"
    oi,ot=(loads((data/f).read_bytes()) for f in ("MapInfos.rxdata","Tilesets.rxdata"))
    ni,nt=(loads((fixture/"Data"/f).read_bytes()) for f in ("MapInfos.rxdata","Tilesets.rxdata"))
    need(not ids&oi.keys() and {k:v for k,v in ni.items() if k not in ids}==oi and
         set(ni)==set(oi)|ids and nt[:len(ot)]==ot and len(nt)>len(ot),"Shared records diverge from pinned donor")
    tiles_used={read_cells((fixture/f"Data/Map{i}.rxdata").read_bytes())[0].attrs["@tileset_id"] for i in ids}
    need(tiles_used==set(range(len(ot),len(nt))),"Some added tilesets are missing owners or would replace stock")
    baseline={p.name:digest(p) for p in data.glob("Map[0-9]*.rxdata")}
    for rel in files:
        q=game/rel
        if rel in {"raster.rb","paldea-opening-starter.rb"}: q=data/("paldea-native-"+rel)
        if q.exists() and rel not in {"Data/MapInfos.rxdata","Data/Tilesets.rxdata"}:
            need(digest(q)==files[rel],"Overlay conflicts with base: "+rel)
            continue
        q.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(fixture/rel,q)
    for f in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
        renderer=mesa/"x64"/f
        if renderer.is_file(): shutil.copy2(renderer,game/f)
    need((game/"opengl32.dll").is_file(),"Verified Mesa renderer not present")
    shp=data/"Scripts.rxdata"
    shp.write_bytes(inject(shp.read_bytes(),intro=intro))
    ruby="witness_violet_opening_native.rb" if intro else SCRIPT
    shutil.copy2(Path(__file__).with_name(ruby),data/ruby)
    if intro:
        extra="witness_kitakami_first_trip_native.rb"
        shutil.copy2(Path(__file__).with_name(extra),data/extra)
    profile=temp/"paldea-native-profile"
    profile.mkdir()
    for f in ("appdata","local","home","saves"): (profile/f).mkdir()
    native=data/("paldea-native-intro-witness.tsv" if intro else "paldea-native-witness.tsv")
    nonce=secrets.token_hex(12)
    request=profile/"cases.tsv"
    lines=[]
    for label,mid,w,h,x,y,steps in expected["scenarios"]:
        itinerary=";".join(",".join(map(str,[i,j,k,int(flag)])) for i,j,k,flag in steps)
        lines.append("\t".join(map(str,[label,mid,w,h,x,y,itinerary])))
    request.write_bytes(("\n".join(lines)+"\n").encode("ascii"))
    if intro:
        path=fixture/"intro.tsv"
        need(path.is_file() and digest(path)==expected.get("intro_sha256"),"Intro itinerary missing or corrupted")
        shutil.copy2(path,profile/"intro.tsv")
        kit=fixture/"kitakami.tsv"
        need(kit.is_file() and digest(kit)==expected.get("kitakami_sha256"),"Kitakami itinerary is missing or corrupted")
        shutil.copy2(kit,profile/"kitakami.tsv")
    env={k:v for k,v in os.environ.items() if not any(s in k.upper() for s in ("TOKEN","SECRET","CREDENTIAL"))}
    env.update(APPDATA=str(profile/"appdata"),LOCALAPPDATA=str(profile/"local"),
               USERPROFILE=str(profile/"home"),PALDEA_NATIVE_PROFILE=str(profile),
               PALDEA_NATIVE_NONCE=nonce,GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")
    with (profile/"game.log").open("xb") as log:
        with subprocess.Popen([str(game/"Game.exe")],cwd=game,stdin=subprocess.DEVNULL,stdout=log,
                              stderr=subprocess.STDOUT,env=env) as proc:
            try: status=proc.wait(timeout=1440 if intro else 240)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
                status="timeout"
    error=data/"paldea-native-error.txt"
    if error.exists():
        stage=profile/"stage.txt"
        raise RuntimeError((stage.read_text(encoding="utf-8",errors="replace")+"\n" if stage.is_file() else "")+
                           error.read_text(encoding="utf-8",errors="replace")[-12000:])
    msg=(profile/"stage.txt").read_text(errors="replace") if (profile/"stage.txt").is_file() else "before probe"
    need(status==0 and native.exists(),f"Game.exe {status}: {msg}\n"+
         (profile/"game.log").read_text(encoding="utf-8",errors="replace")[-8000:])
    lines=native.read_text(encoding="ascii").splitlines()
    if intro:
        need(len(lines)==1,"Intro witness has extra rows")
        bound,marker,walked,triggers,saves,dialogs,star_retries,verdict,moves,attempts,balls,wild_cash_delta,gate_result,gate_moves=lines[0].split("\t")
        plan=(profile/"intro.tsv").read_text(encoding="ascii").splitlines()
        need(bound==nonce and marker=="PALDEA_APPROVED_NATIVE_VIOLET_OPENING_OK" and
             int(walked)==sum(row.startswith("walk\t") for row in plan) and
             (int(triggers),int(saves),int(dialogs)-2*int(star_retries))==(105,3,63) and 0<=int(star_retries)<=6 and 1<=int(attempts)<=3 and 1<=int(balls)<=12 and verdict in {"win","loss"} and gate_result in {"win","loss"} and 0<int(gate_moves)<=40 and 0<int(moves)<=35 and
             {"Auto 1.rxdata","QA.rxdata"}<={p.name for p in (profile/"saves").iterdir()} and
             all(p.is_file() and not p.is_symlink() and (p.name=="QA.rxdata" or
                 re.fullmatch(r"Auto [1-9]\.rxdata",p.name)) for p in (profile/"saves").iterdir()),
             "Intro receipt missing evidence of motion, map events, or save/reload")
        result={"nonce":bound,"marker":marker,"walked":int(walked),"events":int(triggers),
                "save_reloads":int(saves),"dialogue_lines":int(dialogs),"team_star_retries":int(star_retries),"battle_outcome":verdict,"battle_moves":int(moves),"catch_attempts":int(attempts),"balls_thrown":int(balls),"wallet_change_after_farewell":int(wild_cash_delta),"mesagoza_rival_outcome":gate_result,"mesagoza_rival_moves":int(gate_moves)}
    else:
        bound,marker=lines[0].split("\t")
        rows=[]
        for line in lines[1:]:
            name,mid,moves,denied,chunks=line.split("\t")
            rows.append({"name":name,"mapid":int(mid),"moves":int(moves),"denied":int(denied),"chunks":int(chunks)})
        result={"nonce":bound,"marker":marker,"cases":rows}
        need(result["nonce"]==nonce and result["marker"]==MARK and len(result["cases"])==len(expected["scenarios"]),
             "Native receipt missing or mismatched")
        for planned,actual in zip(expected["scenarios"],result["cases"]):
            need(actual["name"]==planned[0] and actual["mapid"]==planned[1] and
                 actual["moves"]==len(planned[-1])-1 and actual["denied"]==1 and actual["chunks"]>0,
                 "Engine itinerary mismatched")
    need((intro or not any((profile/"saves").iterdir())) and
         all((data/f).is_file() and digest(data/f)==d for f,d in baseline.items()) and
         all(digest(game/rel)==d for rel,d in files.items() if rel.startswith("Data/")),
         "Engine changed shared data or created a save")
    if intro:
        supplementary=data/"paldea-native-kitakami-witness.tsv"
        need(supplementary.is_file(),"Missing continued native Mossui witness")
        challenge,kit_marker,k_walk,k_actions,k_loads,k_moves=supplementary.read_text(encoding="ascii").strip().split("\t")
        suffix=(profile/"kitakami.tsv").read_text(encoding="ascii").splitlines()[len(plan):]
        need(challenge==nonce and kit_marker=="PALDEA_APPROVED_NATIVE_KITAKAMI_MOSSUI_OK" and
             int(k_walk)==sum(row.startswith("walk\t") for row in suffix) and
             (int(k_actions),int(k_loads))==(22,7) and 3<=int(k_moves)<16,
             "Missing genuine native continuation in Kitakami")
        result.update(opening_marker=marker,marker=kit_marker,kitakami_walk=int(k_walk),kitakami_events=int(k_actions),
                      kitakami_reopens=int(k_loads),carmine_native_moves=int(k_moves))
    del result["nonce"]
    result.update(source=expected["source"],approved_arts=0 if intro else len(ANCHORS),
                  mapids=sorted(ids),campaign_tested=False,
                  story_playthrough_tested=False,scope="Same Violet New Game through one native controlled Carmine win, rest, Roto-Stick, and Academy return/re-entry, no ending" if intro else "terrain only",
                  save_files_written=len(list((profile/"saves").iterdir())) if intro else 0)
    report.write_text(json.dumps(result,indent=2)+"\n",encoding="ascii")
    print(result["marker"],"Violet to Mossui: one controlled Carmine fight, Roto-Stick and reciprocal Academy travel with save/reopen" if intro else "native motion and raster only")

if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    modes=a.add_subparsers(dest="mode",required=True)
    p=modes.add_parser("package")
    for x in ("overlay","out"): p.add_argument(x,type=Path)
    q=modes.add_parser("run")
    for x in ("game","fixture","mesa","report"): q.add_argument(x,type=Path)
    for sub in (p,q):
        sub.add_argument("--intro",action="store_true",help="exercise the isolated New Game story path")
    v=a.parse_args()
    if v.mode=="package": package(v.overlay,v.out,intro=v.intro)
    else: run(v.game,v.fixture,v.mesa,v.report,intro=v.intro)
