"""Test all four Castelia Harlequins, including two concealed plate fights in a disposable Windows engine."""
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
from build_johto_events import EVENT_CLASSES, event_page, ruby
from un01_rival_source import REVISION
from un03_kanto_palette_inventory import PREFIX,TILESET_TABLE_SHA
from un03_kanto_gym_source import GYM_SHA,GYM_SLOT
from un04_castelia_kanto_gym_layout import PLATES,probe as gym_source
from un01_ib02_original_art import portrait, walking
from un01_ib02_original_art import portrait, walking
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
    maps={}
    proof=gym_source(archive,detached=maps)
    require(len(proof["gates"])==6,"wrong Castelia geometry")
    gym=loads(maps["states"][0])
    src_table=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Data/Tilesets.rxdata"],
                                      stderr=subprocess.PIPE,timeout=30)
    require(sha256(src_table).hexdigest()==TILESET_TABLE_SHA,"wrong gym collision table")
    gym_tiles=loads(src_table)[GYM_SLOT]
    index, tiles, scripts = (data/n for n in ("MapInfos.rxdata","Tilesets.rxdata","Scripts.rxdata"))
    originals={p:p.read_bytes() for p in (index,tiles,scripts)}
    stock_maps={p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}
    infos=loads(originals[index])
    require(len(infos)==len(stock_maps)==207 and
            not ({4018,4040,4047,4066,4067,4048,4076,4078}|set(range(4000,4007)))&infos.keys(), "unexpected map index")
    palettes=loads(originals[tiles])
    staged={}
    png=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Graphics/Tilesets/Gyms interior.png"],
                                stderr=subprocess.PIPE,timeout=35)
    require(sha256(png).hexdigest()==GYM_SHA,"unexpected PNG bytes")
    name="BlueUnovaCasteliaGymQA"
    palette=deepcopy(gym_tiles)
    palette.attrs.update({"@name":name.encode(),"@tileset_name":name.encode(),"@autotile_names":[b""]*7,
                          "@panorama_name":b"","@fog_name":b"","@battleback_name":b""})
    gym.attrs["@tileset_id"]=len(palettes)
    palettes.append(palette)
    staged[game/"Graphics"/"Tilesets"/(name+".png")]=png
    require(not gym.attrs["@events"],"expected clean draft")
    for gate_no,pair in enumerate(PLATES):
        for offset,((x,y),side) in enumerate(zip(pair,("left","right")),1):
            eid=2*gate_no+offset
            page=event_page(script=f"BlueUnovaCasteliaHarlequins.switch({gate_no},:{side})",touch=True)
            gym.attrs["@events"][eid]=ruby("RPG::Event",id=eid,name=b"UN04 QA paired switch",
                                           x=x,y=y,pages=[page])
    for eid,role,x,y in ((13,"jack",12,43),(14,"kerry",12,36)):
        sprite="BlueUnovaQAHarlequin"+role
        staged[game/"Graphics"/"Characters"/(sprite+".png")]=walking("N")
        page=event_page(script=f"BlueUnovaCasteliaHarlequins.challenge(:{role})",sprite=sprite)
        gym.attrs["@events"][eid]=ruby("RPG::Event",id=eid,name=b"UN04 QA visible Castelia challenger",x=x,y=y,pages=[page])
    staged[game/"Graphics"/"Trainers"/"UNOVA_QA_KANTO_CASTELIA_HARLEQUIN.png"]=portrait("N")
    infos[4011]=ruby("RPG::MapInfo",name=b"Unova QA: Castelia Gym",parent_id=0,
                    order=len(infos)+1,expanded=False,scroll_x=0,scroll_y=0)
    staged[data/"Map4011.rxdata"]=serialize(gym,EVENT_CLASSES)
    require(len(infos)==208 and not ({4010,4035,4037,4040,4048,4065,4066,4076}|set(range(4000,4007)))&infos.keys(),
            "wrong isolated map index")
    def to_ruby(v):
        if isinstance(v,str):
            return v.encode()
        if isinstance(v,list):
            return [to_ruby(i) for i in v]
        if isinstance(v,dict):
            return {to_ruby(k):to_ruby(i) for k,i in v.items()}
        return v
    staged[data/"blue-unova-castelia-gym-registry.dat"]=serialize(to_ruby(json.loads(
        (ROOT/"site/public/data/regions.json").read_bytes())))
    staged[data/"blue-unova-castelia-gym-regions.rb"]=(ROOT/"scripts/battle_polish/Regions.rb").read_bytes()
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
                 "un04_castelia_switches_event","un04_castelia_bw1_contract","un04_castelia_harlequins_event")
        runtime=b"\n".join(Path(__file__).with_name(n+".rb").read_bytes() for n in modules)
        constant=f"\nBlueUnovaCasteliaSwitches.const_set(:GATE_TILE,{maps['gate']})\n".encode("ascii")
        scripts.write_bytes(patch(originals[scripts],parts[0]+b"end\n"+runtime+constant+Path(__file__).with_suffix(".rb").read_bytes()))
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
                                  stdout=f,stderr=subprocess.STDOUT,timeout=350,check=False).returncode
            note=profile/"proof.txt"
            if rc or not note.is_file():
                detail=profile/"error.txt"
                raise RuntimeError((detail if detail.is_file() else profile/"log.txt").read_text(errors="replace")[-5000:])
            proof_lines=note.read_text().splitlines()
            require(len(proof_lines)==2 and proof_lines[0]==nonce and not any((profile/"saves").iterdir()),
                    "missing native proof or unexpected scratch save")
            require(proof_lines[1]=="1:1:2:1:1:6","wrong Castelia switches receipt")
    finally:
        for p,original in originals.items():
            p.write_bytes(original)
        for p in changed:
            p.unlink()
    require({p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}==stock_maps,
            "stock maps changed")
    require(all(p.read_bytes()==raw for p,raw in originals.items()) and all(not p.exists() for p in staged),
            "scratch cleanup changed original tables or left files")
    print("UNOVA_UN04_CASTELIA_FOUR_HARLEQUINS_NATIVE_SCRATCH_OK",json.dumps({
        "engine_tested":True,"visible_trainers":2,"concealed_trainers":2,"battle_decisions":[1,1,2,1,1],
        "first_hidden_loss_preserved_gate":True,"gates":6,"rescue_prepared":True,"burgh_installed":False,
        "temporary_maps":[4011],"stock_maps_unchanged":207,"campaign_active":False,"published":False,
        "castle_active":False,"archives_or_images_uploaded":0,"scratch_saves":0},sort_keys=True))


if __name__=="__main__":
    run()
