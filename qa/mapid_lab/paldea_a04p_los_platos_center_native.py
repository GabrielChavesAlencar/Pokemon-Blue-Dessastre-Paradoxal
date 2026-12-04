"""Hosted Windows native proof of only the Los Platos recovery counter."""
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import zlib

import paldea_cabo_poco as cabo
import paldea_a04p_los_platos_center as center
from paldea_cabo_poco_native import prepare_kanto,KANTO_MARKER
from paldea_a04o_nemona_los_platos import least_steps
from paldea_nemona_roster_native import ARCHIVE_LOCK
from scripts.official_rules.prepare_restore import Marshal,RubyString,dump

ROOT=cabo.ROOT
PROBE="paldea_a04p_los_platos_center_native.rb"
SERVICE="paldea_a04p_los_platos_center.rb"
WALK="paldea_a04_roundtrip_native.rb"
PLAN="blue-paldea-a04p-center-plan.dat"
PROFILE="blue-paldea-a04p-center-profile"
BRANCH="refs/heads/qa/mapid-pilot-paldea-cabo-poco"
MARKER="MAPID_PALDEA_A04P_NATIVE_FREE_HP_STATUS_PP_OK"
NEIGHBORS=(("tm",(25,11),None),("mart",(29,11),None),("north",(21,1),8),
           ("west",(1,15),4),("south",(15,28),2))


def movement_plan(raw,passage):
    rows=[]
    count=1
    for name,point,blocked in NEIGHBORS:
        out=[[d,x,y,True] for d,x,y in least_steps(raw,passage,center.FRONT,point,{center.COUNTER})]
        back=[[d,x,y,True] for d,x,y in least_steps(raw,passage,point,center.FRONT,{center.COUNTER})]
        count+=len(out)+len(back)
        if blocked:
            _,shape,tiles=center.walk.unpack_map(raw)
            cabo.need(not center.walk.can_step(tiles,shape,passage,point,blocked),"an outside cap opened")
            out.append([blocked,*point,False])
        rows.append([name.encode("ascii"),out,back])
    cabo.need(count==159 and [(len(row[1]),len(row[2])) for row in rows]==
              [(2,2),(2,2),(17,16),(31,30),(30,29)],"known service and sealed cap footpaths drifted")
    return rows,count


def inject(raw):
    stream=Marshal(raw)
    rows=stream.read()
    main=[i for i in rows if i[1]==b"Main"]
    cabo.need(len(main)==1 and stream.i==len(raw),"unexpected Game.exe Main archive")
    file=main[0]
    ruby=zlib.decompress(file[2]).decode("utf8")
    hook="    Game.set_up_system"
    cabo.need(ruby.count(hook)==1 and "PaldeaLosPlatosCenterNative" not in ruby,"unexpected QA hook")
    script=r'''    begin
      case ENV.fetch("BLUE_PALDEA_A04P_CENTER_mode")
      when "prepare"
        path=File.realpath(ENV.fetch("BLUE_PALDEA_A04P_CENTER_PROFILE"))
        nonce=ENV.fetch("BLUE_PALDEA_A04P_CENTER_NONCE")
        raise "wrong clean Kanto prerequisite" unless File.basename(path).casecmp?("blue-paldea-a04p-center-profile") &&
          nonce.match?(/\A[0-9a-f]{24}\z/) && !File.exist?("Data/Map8001.rxdata")
        File.binwrite(File.join(path,"prepare.txt"),[nonce,"KANTO_ONLY_PRECOMPILE"].join(","))
      when "nurse"
        load "Data/paldea_a04p_los_platos_center_native.rb"
        PaldeaLosPlatosCenterNative.run
      else
        raise "invalid closed Paldea audit stage"
      end
    rescue Exception => err
      File.binwrite("Data/blue-paldea-a04p-center-error.txt",err.full_message)
      exit! 1
    end
    exit
'''
    file[2]=RubyString(zlib.compress(ruby.replace(hook,script+hook).encode("utf8")))
    return b"\x04\x08"+dump(rows)


def run(game,prior,mesa,receipt):
    temp=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    game=game.resolve(strict=True)
    receipt=receipt.resolve()
    cabo.need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("GITHUB_REF")==BRANCH
              and game==(ROOT/".blue-work/kanto-mapid-reindexed-178").resolve() and receipt.parent==temp
              and not os.path.lexists(receipt),"only hosted Paldea nurse QA permitted")
    start=cabo.json_read(prior)
    cabo.need(start["marker"]==KANTO_MARKER and start["installed_in_sandbox"]==178 and
              cabo.json_read(ROOT/".blue-work/official-rules/references.json")==ARCHIVE_LOCK,
              "wrong compiled Kanto source roots")
    data=game/"Data"
    error=data/"blue-paldea-a04p-center-error.txt"
    new_files=(PROBE,SERVICE,WALK,PLAN,"Map8001.rxdata",error.name)
    for name in new_files:
        cabo.need(not os.path.lexists(data/name),"pre-existing Paldea files")
    main=data/"Scripts.rxdata"
    main.write_bytes(inject(main.read_bytes()))
    for name in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
        dll=mesa/"x64"/name
        if dll.is_file():
            shutil.copy2(dll,game/name)
    cabo.need((game/"opengl32.dll").is_file(),"renderer unavailable")
    profile=temp/PROFILE
    profile.mkdir()
    for key in ("appdata","local","home","saves"):
        (profile/key).mkdir()
    nonce=secrets.token_hex(12)
    env={k:v for k,v in os.environ.items() if not any(t in k.upper() for t in ("TOKEN","SECRET"))}
    env.update(APPDATA=str(profile/"appdata"),LOCALAPPDATA=str(profile/"local"),USERPROFILE=str(profile/"home"),
        BLUE_PALDEA_A04P_CENTER_PROFILE=str(profile),BLUE_PALDEA_A04P_CENTER_NONCE=nonce,
        GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")

    def execute(mode,witness,wanted,attempts):
      for i in range(1,attempts+1):
        trace=profile/f"{mode}-{i}.txt"
        with trace.open("xb") as log:
            p=subprocess.Popen([str(game/"Game.exe")],cwd=game,stdin=subprocess.DEVNULL,
                    stdout=log,stderr=subprocess.STDOUT,env={**env,"BLUE_PALDEA_A04P_CENTER_mode":mode})
            try:
                rc=p.wait(timeout=240)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()
                rc="timeout"
        if error.exists():
            raise RuntimeError(error.read_text(encoding="utf8",errors="replace")[-9000:])
        tail=trace.read_text(encoding="utf8",errors="replace")[-4000:]
        phase=(profile/"action.txt").read_text() if (profile/"action.txt").exists() else "no dialog"
        cabo.need(rc==0,f"Game.exe {mode} failed ({rc}), dialog {phase}:\n{tail}")
        if witness.is_file():
            cabo.need(witness.read_text(encoding="ascii")==wanted,"unexpected native proof nonce or facts")
            return
        cabo.need(i<attempts,f"no receipt from {mode}, dialog {phase}:\n{tail}")

    def clean():
        cabo.need((data/"PluginScripts.rxdata").is_file() and not (data/"blue-compile-request.txt").exists()
                  and not any((profile/"saves").iterdir()),"compiler left request or a save was written")

    execute("prepare",profile/"prepare.txt",f"{nonce},KANTO_ONLY_PRECOMPILE",2)
    clean()
    print("MAPID_PALDEA_A04P_KANTO_NATIVE_COMPILED",flush=True)
    reader=lambda n:cabo.read(game,n)
    old_index,_,passage,palette=cabo.anchor_pallet(reader,"installed",expected_open_id=center.ID)
    cabo.need(not ({8000,8001,8002,8012,8027,8028,8029,8030}&old_index.keys()),
              "a Paldea route or service already mounted")
    actor=reader(center.ASSET["path"])
    stock=ROOT/"game"
    rev=subprocess.check_output(["git","-C",str(stock),"rev-parse","HEAD"],text=True).strip()
    cabo.need(rev==center.STOCK_REVISION and actor==subprocess.check_output(
              ["git","-C",str(stock),"cat-file","blob",center.ASSET["git_blob"]]),"bad source actor")
    staged,facts=center.compose(reader,"installed",*center.local_inputs(),actor)
    current=cabo.loads(staged["Data/MapInfos.rxdata"])
    cabo.need(set(current)==set(old_index)|{8001} and all(current[i]==v for i,v in old_index.items()),
              "protected existing MapInfos changed")
    plan,count=movement_plan(staged[center.PATH],passage)
    def known_maps():
        return {f"Data/{p.name}" for p in data.iterdir() if re.fullmatch(r"Map[0-9]+\.rxdata",p.name,re.I)}
    old_maps=known_maps()
    cabo.need(len(old_maps)==385 and center.PATH not in old_maps,"wrong compiled stock baseline")
    protected=old_maps|{"Data/Tilesets.rxdata","Data/map_connections.dat",center.ASSET["path"],f"Graphics/Tilesets/{palette}.png"}
    protected|={p.relative_to(game).as_posix() for p in data.glob("*.dat")}
    protected|={p.relative_to(game).as_posix() for p in (game/"PBS").rglob("*.txt")}
    def fingerprints():
        return {n:hashlib.sha256(reader(n)).hexdigest() for n in sorted(protected)}
    before=fingerprints()
    for name,raw in staged.items():
        (game/name).write_bytes(raw)
    for name in (PROBE,SERVICE,WALK):
        shutil.copy2(Path(__file__).with_name(name),data/name)
    (data/PLAN).write_bytes(cabo.serialize(plan))
    print("MAPID_PALDEA_A04P_COUNTER_STAGED",count,flush=True)
    execute("nurse",profile/"center-ok.txt",f"{nonce},{MARKER},{count},3,1,2,2,0",1)
    clean()
    cabo.need(known_maps()==old_maps|{center.PATH} and fingerprints()==before and
              all(reader(n)==v for n,v in staged.items()),"protected assets, maps, table, rules or index changed")
    with receipt.open("x",encoding="utf8") as file:
        json.dump(dict(marker=MARKER,maps_protected=385,physical_steps=count,blocked_road_caps=3,
                       real_declines=1,real_accepts=2,recovered_party_members=2,
                       healed_hp_status_pp=True,fainted_member_revived=True,saves_written=0,
                       altered_wallet_bag_or_respawn=False,installed_external_links=0,
                       other_service_activated=False,local_only=True,source=facts),file,indent=2)
    print(MARKER,count,"3 closed caps; native dialogue, free whole-party recovery",flush=True)


if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--prepare-kanto":
        prepare_kanto(Path(sys.argv[2]))
    else:
        run(*(Path(p) for p in sys.argv[1:]))
