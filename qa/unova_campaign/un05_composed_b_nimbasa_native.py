"""Test four authentic BW1 coaster trainer battles in a disposable Windows engine."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import secrets
import subprocess
from tempfile import TemporaryDirectory

from source_inventory import ROOT, loads, require
from stage import serialize
from build_johto_events import EVENT_CLASSES, command, event_page, ruby
from un01_rival_source import REVISION
from un03_kanto_palette_inventory import PREFIX,TILESET_TABLE_SHA
from un03_kanto_gym_source import GYM_SHA,GYM_SLOT
from un03_kanto_gym_source import source_cases
from un05_nimbasa_coaster_layout import W,H,EXIT,PLATFORMS,SWITCHES,probe as gym_source
from author_sinnoh_playable_j10 import build_rxdata
from un01_ib02_original_art import Canvas,ROLES,portrait,walking
from un03_kanto_corridor_draft import OUTSIDE_SHA,source_cases as exterior_source
from un05_nimbasa_kanto_layout import probe as nimbasa_source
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
    require(gym_source(archive)["ride_events"]==0,"source already activates rides")
    sample={}
    require(not nimbasa_source(archive,detached=sample)["route_05_open"],"wrong Nimbasa boundary")
    city=loads(sample["nimbasa"])
    _,outdoor=exterior_source(archive)
    report,_=source_cases(archive)
    tile={k:v["tile"] for k,v in report["tiles"].items()}
    cells=[(x,y) for y in range(H) for x in range(W)]
    def allowed(x,y):
        return (x,y)==EXIT or any(a<=x<=c and b<=y<=d for (a,b,c,d),_,_ in PLATFORMS.values())
    rows=[
        [tile["water_plate"] if pt in set(SWITCHES.values()) else tile["floor"] for pt in cells],
        [0 if allowed(*pt) else tile["wall"] for pt in cells],[0]*len(cells)]
    gym=loads(build_rxdata({"width":W,"height":H,"tileset_id":GYM_SLOT,"layers":rows},b""))
    src_table=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Data/Tilesets.rxdata"],
                                      stderr=subprocess.PIPE,timeout=30)
    require(sha256(src_table).hexdigest()==TILESET_TABLE_SHA,"wrong gym collision table")
    gym_tiles=loads(src_table)[GYM_SLOT]
    index, tiles, scripts = (data/n for n in ("MapInfos.rxdata","Tilesets.rxdata","Scripts.rxdata"))
    originals={p:p.read_bytes() for p in (index,tiles,scripts)}
    stock_maps={p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}
    infos=loads(originals[index])
    require(len(infos)==len(stock_maps)==207 and
            not ({4018,4038,4039,4040,4047,4066,4067,4048,4076,4078}|set(range(4000,4007)))&infos.keys(), "unexpected map index")
    palettes=loads(originals[tiles])
    staged={}
    png=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Graphics/Tilesets/Gyms interior.png"],
                                stderr=subprocess.PIPE,timeout=35)
    require(sha256(png).hexdigest()==GYM_SHA,"unexpected PNG bytes")
    name="BlueUnovaNimbasaCoasterQA"
    palette=deepcopy(gym_tiles)
    palette.attrs.update({"@name":name.encode(),"@tileset_name":name.encode(),"@autotile_names":[b""]*7,
                          "@panorama_name":b"","@fog_name":b"","@battleback_name":b""})
    gym.attrs["@tileset_id"]=len(palettes)
    palettes.append(palette)
    staged[game/"Graphics"/"Tilesets"/(name+".png")]=png
    require(not gym.attrs["@events"],"expected clean draft")
    tracks=((1,(10,30),(16,29),b"BlueUnovaNimbasaCoasterTrainers.ride?(:entry)"),
            (2,(15,29),(9,30),None),
            (4,(22,25),(30,24),b"BlueUnovaNimbasaCoasterTrainers.ride?(:a)"),
            (5,(29,24),(21,25),None),
            (7,(36,20),(27,14),b"BlueUnovaNimbasaCoasterTrainers.ride?(:b)"),
            (8,(28,14),(35,20),None),
            (9,(22,11),(14,8),b"BlueUnovaNimbasaCoasterTrainers.ride?(:loop)"),
            (10,(14,9),(23,11),None))
    for eid,pos,land,guard in tracks:
        page=event_page(warp=(4039,*land),touch=True)
        if guard:
            transfer,term=page.attrs["@list"]
            transfer.attrs["@indent"]=1
            page.attrs["@list"]=[command(111,12,guard),transfer,command(412),term]
        gym.attrs["@events"][eid]=ruby("RPG::Event",id=eid,name=b"UN05 QA coaster passage",x=pos[0],y=pos[1],pages=[page])
    for eid,side in ((3,"a"),(6,"b")):
        x,y=SWITCHES[side]
        page=event_page(script=f"BlueUnovaNimbasaCoasterTrainers.press(:{side})",touch=True)
        gym.attrs["@events"][eid]=ruby("RPG::Event",id=eid,name=b"UN05 QA coaster switch",x=x,y=y,pages=[page])
    staged[game/"Graphics"/"Trainers"/"UNOVA_QA_KANTO_NIMBASA_GYM_TRAINER.png"]=portrait("N")
    def put(world,eid,x,y,page):
        world.attrs["@events"][eid]=ruby("RPG::Event",id=eid,name=b"UN05 B Nimbasa",x=x,y=y,pages=[page])
    out_png=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Graphics/Tilesets/Outside.png"],
                                    stderr=subprocess.PIPE,timeout=35)
    require(sha256(out_png).hexdigest()==OUTSIDE_SHA,"unexpected Outside bytes")
    out_name="BlueUnovaComposedBCity"
    outdoor=deepcopy(outdoor)
    outdoor.attrs.update({"@name":out_name.encode(),"@tileset_name":out_name.encode(),"@autotile_names":[b""]*7,
                          "@panorama_name":b"","@fog_name":b"","@battleback_name":b""})
    city.attrs["@tileset_id"]=len(palettes)
    palettes.append(outdoor)
    staged[game/"Graphics"/"Tilesets"/(out_name+".png")]=out_png
    ROLES["BGrunt"]=("394652","e2d8c6","6b7f91","b79878","273341","cap")
    try:
        for eid,x,y,role,code in ((1,21,30,"BGrunt","BlueUnovaNimbasaDaycare.fight"),
                                  (2,23,31,"Father","BlueUnovaNimbasaDaycare.gift"),
                                  (3,34,24,"N","BlueUnovaNimbasaFerrisN.reveal"),
                                  (4,37,24,"N","BlueUnovaNimbasaFerrisN.fight")):
            actor="BlueUnovaComposedB"+role
            staged[game/"Graphics"/"Characters"/(actor+".png")]=walking(role)
            put(city,eid,x,y,event_page(script=code,sprite=actor))
        staged[game/"Graphics"/"Trainers"/"UNOVA_QA_KANTO_NIMBASA_GRUNT.png"]=portrait("BGrunt")
    finally:
        del ROLES["BGrunt"]
    staged[game/"Graphics"/"Trainers"/"UNOVA_QA_KANTO_NIMBASA_N.png"]=portrait("N")
    staged[game/"Graphics"/"Trainers"/"UNOVA_QA_KANTO_NIMBASA_ELESA.png"]=portrait("Bianca")
    actor="BlueUnovaComposedBElesa"
    staged[game/"Graphics"/"Characters"/(actor+".png")]=walking("Bianca")
    put(gym,11,10,4,event_page(script="BlueUnovaNimbasaElesa.play",sprite=actor))
    put(gym,12,7,37,event_page(warp=(4038,35,15),touch=True))
    go=event_page(warp=(4039,7,36),touch=True)
    transfer,term=go.attrs["@list"]
    transfer.attrs["@indent"]=1
    transfer.attrs["@parameters"][4]=8
    go.attrs["@list"]=[command(111,12,b"BlueUnovaNimbasaGymGate.open?"),transfer,command(412),term]
    put(city,5,35,14,go)
    infos[4038]=ruby("RPG::MapInfo",name=b"Unova QA: Nimbasa city",parent_id=0,
                     order=len(infos)+1,expanded=False,scroll_x=0,scroll_y=0)
    staged[data/"Map4038.rxdata"]=serialize(city,EVENT_CLASSES)
    infos[4039]=ruby("RPG::MapInfo",name=b"Unova QA: Nimbasa Gym",parent_id=0,
                    order=len(infos)+1,expanded=False,scroll_x=0,scroll_y=0)
    staged[data/"Map4039.rxdata"]=serialize(gym,EVENT_CLASSES)
    require(len(infos)==209 and not ({4010,4015,4040,4044,4048,4049,4050,4065}|set(range(4000,4007)))&infos.keys(),
            "wrong isolated map index")
    def to_ruby(v):
        if isinstance(v,str):
            return v.encode()
        if isinstance(v,list):
            return [to_ruby(i) for i in v]
        if isinstance(v,dict):
            return {to_ruby(k):to_ruby(i) for k,i in v.items()}
        return v
    staged[data/"blue-unova-un05b-registry.dat"]=serialize(to_ruby(json.loads(
        (ROOT/"site/public/data/regions.json").read_bytes())))
    staged[data/"blue-unova-un05b-regions.rb"]=(ROOT/"scripts/battle_polish/Regions.rb").read_bytes()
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
        modules=("un03_kanto_fennel_cut","un03_kanto_dreamyard_cut_event","un03_fennel_followup",
                 "un05_nimbasa_coaster_event","un05_nimbasa_bw1_contract","un05_nimbasa_coaster_trainers_event",
                 "un05_nimbasa_daycare_event","un05_nimbasa_ferris_n_event","un05_nimbasa_elesa_event")
        runtime=b"\n".join(Path(__file__).with_name(n+".rb").read_bytes() for n in modules)
        scripts.write_bytes(patch(originals[scripts],parts[0]+b"end\n"+runtime+b"\n"+Path(__file__).with_suffix(".rb").read_bytes()))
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
                                  stdout=f,stderr=subprocess.STDOUT,timeout=590,check=False).returncode
            note=profile/"proof.txt"
            if rc or not note.is_file():
                detail=profile/"error.txt"
                raise RuntimeError((detail if detail.is_file() else profile/"log.txt").read_text(errors="replace")[-5000:])
            proof_lines=note.read_text().splitlines()
            saved={p.name for p in (profile/"saves").iterdir()}
            require(len(proof_lines)==2 and proof_lines[0]==nonce and saved<={"Game.rxdata"},
                    "missing native proof or unexpected scratch save")
            scratch_saves=len(saved)
            require(proof_lines[1]=="1:1:1:1:1:1:2:1|8|2|"+str(scratch_saves),"wrong composed Nimbasa receipt")
    finally:
        for p,original in originals.items():
            p.write_bytes(original)
        for p in changed:
            p.unlink()
    require({p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}==stock_maps,
            "stock maps changed")
    require(all(p.read_bytes()==raw for p,raw in originals.items()) and all(not p.exists() for p in staged),
            "scratch cleanup changed original tables or left files")
    print("UNOVA_UN05_COMPOSED_B_NIMBASA_ELESA_NATIVE_SCRATCH_OK",json.dumps({
        "engine_tested":True,"battle_decisions":[1,1,1,1,1,1,2,1],"native_coaster_transfers":8,
        "native_gym_doors":2,"same_regional_state":True,"bicycle":1,"bolt_badge":1,"regional_emerald_delta":1,
        "reusable_volt_switch_tm":1,"wheel_animation_installed":False,"route5_open":False,
        "temporary_maps":[4038,4039],"stock_maps_unchanged":207,"campaign_active":False,"castle_active":False,
        "archives_or_images_uploaded":0,"scratch_saves":scratch_saves,"published":False},sort_keys=True))


if __name__=="__main__":
    run()
