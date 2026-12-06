"""Exercise Dreamyard Cut action, passages and persistence in the hosted scratch checkout."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
from tempfile import TemporaryDirectory

from source_inventory import ROOT, loads, require
from stage import serialize
from build_johto_events import EVENT_CLASSES, event_page, ruby
from un01_rival_source import REVISION
from un01_ib02_original_art import Canvas
from un03_kanto_access_source import IDS
from un03_kanto_dreamyard_cut_source import source as cut_source
from un03_kanto_palette_inventory import PREFIX
from un03_kanto_corridor_draft import OUTSIDE_SHA, source_cases as corridor
from windows_boot import patch

HELPER = ROOT / "qa/mapid_lab/unova_lab_native_doors.rb"


def run():
    require(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
            os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified" and
            os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
            ROOT==Path(os.environ["GITHUB_WORKSPACE"]).resolve(strict=True), "hosted Unova QA only")
    temp=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    game=temp/"blue-unova-kanto-stock"
    require(game.resolve(strict=True)==game and
            subprocess.check_output(["git","-C",str(game),"rev-parse","HEAD"],text=True,timeout=20).strip()==REVISION,
            "wrong disposable engine")
    data=game/"Data"
    archive=temp/"blue-unova-un03-frlg.rar"
    detached={}
    receipt=cut_source(archive,detached_output=detached)
    _,outdoor_tiles=corridor(archive)
    index, tiles, scripts = (data/n for n in ("MapInfos.rxdata","Tilesets.rxdata","Scripts.rxdata"))
    originals={p:p.read_bytes() for p in (index,tiles,scripts)}
    stock_maps={p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}
    infos=loads(originals[index])
    require(len(infos)==len(stock_maps)==207 and
            not ({4018,4040,4047,4066,4067,4078}|set(range(4000,4007)))&infos.keys(), "unexpected map index")
    palettes=loads(originals[tiles])
    staged={}
    slots={}
    for k,frlg,filename,pin in (("out", outdoor_tiles,"Outside.png",OUTSIDE_SHA),):
        png=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Graphics/Tilesets/"+filename],
                                    stderr=subprocess.PIPE,timeout=35)
        require(sha256(png).hexdigest()==pin,"unexpected PNG bytes")
        name="BlueUnovaKantoAccess_"+k
        obj=deepcopy(frlg)
        obj.attrs.update({"@name":name.encode(),"@tileset_name":name.encode(),"@autotile_names":[b""]*7,
                          "@panorama_name":b"","@fog_name":b"","@battleback_name":b""})
        slots[k]=len(palettes)
        palettes.append(obj)
        staged[game/"Graphics"/"Tilesets"/(name+".png")]=png
    subjects={"city":loads(detached["city"]),"yard":loads(detached["closed"])}
    city=subjects["city"]
    yard=subjects["yard"]
    commands=[
        (city,(35,10),event_page(warp=(4018,1,12),touch=True)),
        (yard,(0,12),event_page(warp=(4066,34,10),touch=True)),
        (city,(8,15),event_page(script="$blue_fennel_answers << BlueUnovaFennelCut.fennel_receive; $blue_gear_answers << BlueUnovaFennelFollowup.collect_c_gear",touch=True)),
        (yard,(17,12),event_page(script="$blue_cut_answers << BlueUnovaDreamyardCut.cut!($player.party[0])")),
    ]
    commands.append((yard,(26,12),event_page(
        script="$blue_rescue_returns << BlueUnovaDreamyardRescue.play")))
    for world, (x,y), page in commands:
        events=world.attrs["@events"]
        event_id=len(events)+1
        events[event_id]=ruby("RPG::Event",id=event_id,name=b"UN03 Fennel scratch marker",x=x,y=y,pages=[page])
    for k,m in subjects.items():
        n=IDS[k][1]
        m.attrs["@tileset_id"]=slots["out"]
        infos[n]=ruby("RPG::MapInfo",name=("Unova QA: "+k).encode(),parent_id=0,order=len(infos)+1,
                      expanded=False,scroll_x=0,scroll_y=0)
        staged[data/f"Map{n:03d}.rxdata"]=serialize(m,EVENT_CLASSES)
    require(len(infos)==209 and receipt["closed_bypass"] is False and 4047 not in infos and 4040 not in infos,
            "wrong scratch profile")
    require(loads(detached["closed"]).attrs["@data"].data[20+(34*24+12*34+18)*2:][:2] ==
            (889).to_bytes(2,"little"), "scratch Cut artwork binding changed")
    def to_ruby(value):
        if isinstance(value,str):
            return value.encode()
        if isinstance(value,list):
            return [to_ruby(x) for x in value]
        if isinstance(value,dict):
            return {to_ruby(k):to_ruby(v) for k,v in value.items()}
        return value
    staged[data/"blue-unova-fennel-registry.dat"]=serialize(to_ruby(json.loads(
        (ROOT/"site/public/data/regions.json").read_bytes())))
    staged[data/"blue-unova-fennel-regions.rb"]=(ROOT/"scripts/battle_polish/Regions.rb").read_bytes()
    # In-memory original QA silhouette, not copied from any BW2/stock actor.
    icon=Canvas(160,160,2)
    for x,y,w,h,color in ((25,23,30,44,"273341"),(30,18,20,18,"394652"),
                          (34,31,12,12,"b79878"),(26,48,28,25,"e2d8c6"),
                          (37,54,6,6,"6b7f91")):
        icon.rect(x,y,w,h,color)
    for label in ("PATRAT","PURRLOIN"):
        staged[game/"Graphics"/"Trainers"/("UNOVA_QA_PLASMA_"+label+".png")]=icon.png()
    for name in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
        src=temp/"blue-unova-kanto-mesa"/"x64"/name
        if src.is_file():
            staged[game/name]=src.read_bytes()
    require(game/"opengl32.dll" in staged and all(not os.path.lexists(p) for p in staged), "scratch file collision")
    helper=HELPER.read_bytes().replace(b"\r\n",b"\n")
    parts=helper.split(b"  def self.run\n")
    require(len(parts)==2,"door helper framing changed")
    changed=[]
    try:
        for target,raw in staged.items():
            with target.open("xb") as f:
                changed.append(target)
                f.write(raw)
        index.write_bytes(serialize(infos,EVENT_CLASSES))
        tiles.write_bytes(serialize(palettes))
        scripts.write_bytes(patch(originals[scripts],parts[0]+b"end\n"+Path(__file__).with_name("un03_kanto_fennel_cut.rb").read_bytes()+b"\n"+Path(__file__).with_name("un03_kanto_dreamyard_cut_event.rb").read_bytes()+b"\n"+Path(__file__).with_name("un03_fennel_followup.rb").read_bytes()+b"\n"+Path(__file__).with_name("un03_dreamyard_rescue.rb").read_bytes()+b"\n"+Path(__file__).with_suffix(".rb").read_bytes()))
        with TemporaryDirectory(dir=temp,prefix="blue-unova-access-") as td:
            profile=Path(td)
            for x in ("appdata","localappdata","saves"):
                (profile/x).mkdir()
            nonce=secrets.token_hex(16)
            env={k:v for k,v in os.environ.items() if not any(s in k.upper() for s in ("TOKEN","SECRET","PASSWORD"))}
            env.update(APPDATA=str(profile/"appdata"),LOCALAPPDATA=str(profile/"localappdata"),
                       USERPROFILE=str(profile),BLUE_MAPID_PROFILE=str(profile),BLUE_MAPID_NONCE=nonce,
                       GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")
            with (profile/"log.txt").open("xb") as f:
                rc=subprocess.run([str(game/"Game.exe")],cwd=game,env=env,stdin=subprocess.DEVNULL,
                                  stdout=f,stderr=subprocess.STDOUT,timeout=150,check=False).returncode
            note=profile/"proof.txt"
            if rc or not note.is_file():
                details=[]
                for n in ("stage.txt","error.txt","log.txt"):
                    f=profile/n
                    if f.is_file():
                        details.append(n+": "+f.read_text(encoding="utf-8",errors="replace")[-4000:])
                raise RuntimeError(f"Game.exe exit {rc}: "+"\n".join(details))
            proof_lines=note.read_text().splitlines()
            require(len(proof_lines)==2 and proof_lines[0]==nonce and not any((profile/"saves").iterdir()),
                    "missing native proof or unexpected scratch save")
            require(proof_lines[1]=="Patrat:2:1,Purrloin:2:1,Cut:1,HM01:1,C-Gear:1,transfers:4","incorrect Fennel receipt")
    finally:
        for p,original in originals.items():
            p.write_bytes(original)
        for p in changed:
            p.unlink()
    require({p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}==stock_maps,
            "stock maps changed")
    print("UNOVA_UN03_MUNNA_RESCUE_AND_C_GEAR_NATIVE_SCRATCH_OK",json.dumps({
        "engine_tested":True,"crossings":4,"gift_sequence":[False,True,False],"hm_count":1,
        "cut_action":[False,True,False],"actual_cut_event":True,"marshal_reload":True,
        "temporary_cgear_count":1,"real_rescue_battles":4,"rescue_seeded":False,"gear_no_network":True,"yard_entries":2,"yard_reentry_after_state_restore":1,"native_path_after_cut":[25,25],
        "temporary_maps":2,"stock_maps_unchanged":207,
        "route2_north_active":False,"castle_active":False,"visual_approval":False,
        "archives_or_images_uploaded":0,"scratch_saves":0,"published":False},sort_keys=True))


if __name__=="__main__":
    run()
