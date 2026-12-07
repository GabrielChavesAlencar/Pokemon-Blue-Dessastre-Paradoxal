"""Windows QA: cross the statuary bridges and challenge BW1 Iris."""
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
from un07_opelucid_neutral_layout import probe as storage_source
from un03_kanto_gym_source import GYM_SHA,GYM_SLOT
from un01_ib02_original_art import ROLES,portrait,walking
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
    packed={}
    aud=storage_source(archive,detached=packed)
    require(not aud["controls_installed"] and aud["candidate_gap_cells"]==9,"wrong isolated gym fixture")
    storage=loads(packed["opelucid_gym"])
    src_table=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Data/Tilesets.rxdata"],
                                      stderr=subprocess.PIPE,timeout=30)
    require(sha256(src_table).hexdigest()==TILESET_TABLE_SHA,"wrong Kanto cave collision table")
    palette=loads(src_table)[GYM_SLOT]
    index, tiles, scripts = (data/n for n in ("MapInfos.rxdata","Tilesets.rxdata","Scripts.rxdata"))
    originals={p:p.read_bytes() for p in (index,tiles,scripts)}
    stock_maps={p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}
    infos=loads(originals[index])
    require(len(infos)==len(stock_maps)==207 and
            not ({4017,4024,4025,4033,4034,4040,4041,4042,4045,4053,4055,4068}|set(range(4000,4007)))&infos.keys(), "unexpected map index")
    palettes=loads(originals[tiles])
    staged={}
    png=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Graphics/Tilesets/Gyms interior.png"],
                                stderr=subprocess.PIPE,timeout=35)
    require(sha256(png).hexdigest()==GYM_SHA,"unexpected PNG bytes")
    name="BlueUnovaOpelucidGymQA"
    palette=deepcopy(palette)
    palette.attrs.update({"@name":name.encode(),"@tileset_name":name.encode(),"@autotile_names":[b""]*7,
                          "@panorama_name":b"","@fog_name":b"","@battleback_name":b""})
    storage.attrs["@tileset_id"]=len(palettes)
    palettes.append(palette)
    staged[game/"Graphics"/"Tilesets"/(name+".png")]=png
    require(not storage.attrs["@events"],"unexpected Cold Storage event")
    for eid,(x,y) in enumerate(((12,29),(22,26),(26,16)),1):
        page=event_page(script="BlueUnovaOpelucidBridge.press("+str(eid-1)+")",touch=True)
        storage.attrs["@events"][eid]=ruby("RPG::Event",id=eid,name=b"UN07 QA statuary bridge switch",
            x=x,y=y,pages=[page])
    ROLES["IrisQA"]=("47304d","c4a9d3","efe0cf","aa7862","6e536e","hair")
    try:
        staged[game/"Graphics"/"Characters"/"BlueUnovaWhiteIrisQA.png"]=walking("IrisQA")
        staged[game/"Graphics"/"Trainers"/"UNOVA_QA_KANTO_IRIS.png"]=portrait("IrisQA")
    finally:
        del ROLES["IrisQA"]
    actor=event_page(script="BlueUnovaWhiteIrisQA.interact",sprite="BlueUnovaWhiteIrisQA")
    storage.attrs["@events"][4]=ruby("RPG::Event",id=4,name=b"UN07 Iris BW1",x=36,y=13,pages=[actor])
    for gender,role in enumerate(("Cheren","Bianca")):
        sprite="BlueUnovaOpelucidRegular"+str(gender)+"QA"
        staged[game/"Graphics"/"Characters"/(sprite+".png")]=walking(role)
        for kind in ("ACE","VETERAN"):
            staged[game/"Graphics"/"Trainers"/("UNOVA_QA_KANTO_OPELUCID_"+kind+"_"+str(gender)+".png")]=portrait(role)
    rows=(("webster",8,29,0),("olwen",10,30,1),("jose",20,28,0),("clara",24,27,1),("hugo",23,16,0),("tom",21,13,0),("dara",34,16,1),("kim",37,16,1))
    for eid,(who,x,y,gender) in enumerate(rows,5):
        page=event_page(script="BlueUnovaOpelucidRegularQA.interact(:"+who+")",
                        sprite="BlueUnovaOpelucidRegular"+str(gender)+"QA")
        storage.attrs["@events"][eid]=ruby("RPG::Event",id=eid,name=b"UN07 BW1 Opelucid ordinary trainer",
            x=x,y=y,pages=[page])
    def to_ruby(v):
        if isinstance(v,str):
            return v.encode()
        if isinstance(v,list):
            return [to_ruby(i) for i in v]
        if isinstance(v,dict):
            return {to_ruby(k):to_ruby(i) for k,i in v.items()}
        return v
    staged[data/"blue-unova-opelucid-bridge-registry.dat"]=serialize(to_ruby(json.loads(
        (ROOT/"site/public/data/regions.json").read_bytes())))
    staged[data/"blue-unova-opelucid-bridge-regions.rb"]=(ROOT/"scripts/battle_polish/Regions.rb").read_bytes()
    for mid,world in ((4042,storage),):
        infos[mid]=ruby("RPG::MapInfo",name=b"Unova QA Opelucid bridges",parent_id=0,
                        order=len(infos)+1,expanded=False,scroll_x=0,scroll_y=0)
        staged[data/f"Map{mid}.rxdata"]=serialize(world,EVENT_CLASSES)
    require(len(infos)==208 and not ({4012,4014,4025,4033,4034,4040,4041,4045,4053,4055,4068,4069}|set(range(4000,4007)))&infos.keys(),
            "wrong isolated map index")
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
        modules=("un03_kanto_fennel_cut","un07_iris_bw1_roster","un07_opelucid_regular_bw1_rosters")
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
                                  stdout=f,stderr=subprocess.STDOUT,timeout=420,check=False).returncode
            note=profile/"proof.txt"
            if rc or not note.is_file():
                detail=profile/"error.txt"
                raise RuntimeError((detail if detail.is_file() else profile/"log.txt").read_text(errors="replace")[-5000:])
            proof_lines=note.read_text().splitlines()
            scratch=len(list((profile/"saves").iterdir()))
            require(len(proof_lines)==2 and proof_lines[0]==nonce and {p.name for p in (profile/"saves").iterdir()}<={"Game.rxdata"},
                    "missing native proof or unexpected scratch save")
            require(proof_lines[1]=="8:3:9|2:1|1:1:1|"+str(scratch),"wrong eight BW1 trainers and Iris receipt")
    finally:
        for p,original in originals.items():
            p.write_bytes(original)
        for p in changed:
            p.unlink()
    require({p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}==stock_maps,
            "stock maps changed")
    require(all(p.read_bytes()==raw for p,raw in originals.items()) and all(not p.exists() for p in staged),
            "scratch cleanup changed original tables or left files")
    print("UNOVA_UN07_OPELUCID_EIGHT_TRAINERS_IRIS_COMPOSED_NATIVE_SCRATCH_OK",json.dumps({
        "engine_tested":True,"temporary_maps":[4042],"stock_maps_unchanged":207,
        "battle_decisions":[1,1,1,1,1,1,1,1,2,1],"ordinary_trainers":8,"earned_switches":3,
        "legend_and_emerald_once":True,"dragon_tail_awarded_once":True,"route10_open":False,
        "juniper_active":False,"campaign_active":False,"castle_active":False,
        "archives_or_images_uploaded":0,"scratch_saves":scratch,"published":False},sort_keys=True))


if __name__=="__main__":
    run()
