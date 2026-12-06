"""Test the first Wellspring BW1 Multi Battle in a disposable Windows engine."""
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
from un03_kanto_palette_inventory import PREFIX, TILESET_TABLE_SHA
from un04_wellspring_kanto_layout import PLASMA_POINT, SLOT, CAVES_SHA, prove as source
from un01_ib02_original_art import Canvas, ROLES, portrait, walking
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
    sample={}
    require(source(archive,detached=sample)["events"]==0,"cave draft isn't empty")
    cave=loads(sample["wellspring"])
    raw_table=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Data/Tilesets.rxdata"],
                                      stderr=subprocess.PIPE,timeout=30)
    require(sha256(raw_table).hexdigest()==TILESET_TABLE_SHA,"unexpected donor tileset table")
    cave_tiles=loads(raw_table)[SLOT]
    index, tiles, scripts = (data/n for n in ("MapInfos.rxdata","Tilesets.rxdata","Scripts.rxdata"))
    originals={p:p.read_bytes() for p in (index,tiles,scripts)}
    stock_maps={p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}
    infos=loads(originals[index])
    require(len(infos)==len(stock_maps)==207 and
            not ({4018,4040,4047,4066,4067,4048,4076,4078}|set(range(4000,4007)))&infos.keys(), "unexpected map index")
    palettes=loads(originals[tiles])
    staged={}
    png=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Graphics/Tilesets/Caves.png"],
                                stderr=subprocess.PIPE,timeout=35)
    require(sha256(png).hexdigest()==CAVES_SHA,"unexpected PNG bytes")
    name="BlueUnovaWellspringPlasmaQA"
    palette=deepcopy(cave_tiles)
    palette.attrs.update({"@name":name.encode(),"@tileset_name":name.encode(),"@autotile_names":[b""]*7,
                          "@panorama_name":b"","@fog_name":b"","@battleback_name":b""})
    cave.attrs["@tileset_id"]=len(palettes)
    palettes.append(palette)
    staged[game/"Graphics"/"Tilesets"/(name+".png")]=png
    require(not cave.attrs["@events"],"expected clean draft")
    cave.attrs["@events"][1]=ruby("RPG::Event",id=1,name=b"UN04 Plasma Wellspring partner scratch",
                                      x=PLASMA_POINT[0],y=PLASMA_POINT[1],
                                      pages=[event_page(script="BlueUnovaWellspringPlasmaPartner.play",sprite="BlueUnovaQAWellspringPlasma")])
    ROLES["WellspringPlasma"]=("394652","e2d8c6","6b7f91","b79878","273341","cap")
    try:
        staged[game/"Graphics"/"Characters"/"BlueUnovaQAWellspringPlasma.png"]=walking("WellspringPlasma")
    finally:
        del ROLES["WellspringPlasma"]
    infos[4076]=ruby("RPG::MapInfo",name=b"Unova QA: Wellspring",parent_id=0,
                    order=len(infos)+1,expanded=False,scroll_x=0,scroll_y=0)
    staged[data/"Map4076.rxdata"]=serialize(cave,EVENT_CLASSES)
    require(len(infos)==208 and not ({4035,4040,4048,4066}|set(range(4000,4007)))&infos.keys(),
            "wrong isolated map index")
    def to_ruby(v):
        if isinstance(v,str):
            return v.encode()
        if isinstance(v,list):
            return [to_ruby(i) for i in v]
        if isinstance(v,dict):
            return {to_ruby(k):to_ruby(i) for k,i in v.items()}
        return v
    staged[data/"blue-unova-wellspring-partner-registry.dat"]=serialize(to_ruby(json.loads(
        (ROOT/"site/public/data/regions.json").read_bytes())))
    staged[data/"blue-unova-wellspring-partner-regions.rb"]=(ROOT/"scripts/battle_polish/Regions.rb").read_bytes()
    trainer=game/"Graphics"/"Trainers"/"UNOVA_QA_KANTO_WELLSPRING_PLASMA.png"
    require(not trainer.exists(),"scratch trainer portrait path is occupied")
    icon=Canvas(160,160,2)
    for x,y,w,h,color in ((25,23,30,44,"273341"),(30,18,20,18,"394652"),
                          (34,31,12,12,"b79878"),(26,48,28,25,"e2d8c6"),(37,54,6,6,"6b7f91")):
        icon.rect(x,y,w,h,color)
    staged[trainer]=icon.png()
    for filename in ("UNOVA_QA_KANTO_WELLSPRING_CHEREN.png","UNOVA_QA_KANTO_WELLSPRING_CHEREN_back.png"):
        staged[game/"Graphics"/"Trainers"/filename]=portrait("Cheren")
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
                 "un04_route3_wellspring_contract","un04_wellspring_plasma_partner_event")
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
                                  stdout=f,stderr=subprocess.STDOUT,timeout=225,check=False).returncode
            note=profile/"proof.txt"
            if rc or not note.is_file():
                detail=profile/"error.txt"
                raise RuntimeError((detail if detail.is_file() else profile/"log.txt").read_text(errors="replace")[-5000:])
            proof_lines=note.read_text().splitlines()
            require(len(proof_lines)==2 and proof_lines[0]==nonce and not any((profile/"saves").iterdir()),
                    "missing native proof or unexpected scratch save")
            require(proof_lines[1]=="2:1:2v2:4:1","wrong Plasma battle receipt")
    finally:
        for p,original in originals.items():
            p.write_bytes(original)
        for p in changed:
            p.unlink()
    require({p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}==stock_maps,
            "stock maps changed")
    require(all(p.read_bytes()==raw for p,raw in originals.items()) and all(not p.exists() for p in staged),
            "scratch cleanup changed original tables or left files")
    print("UNOVA_UN04_WELLSPRING_PLASMA_PARTNER_NATIVE_SCRATCH_OK",json.dumps({
        "engine_tested":True,"opponents":2,"partner":"Cheren","side_sizes":[2,2],"battle_decisions":[2,1],"loss_fixture_only_injured_player_and_partner":True,"partner_variants_constructed":3,
        "negative_gates":4,"reloaded_marshal_and_no_replay":True,"prerequisites_seeded":True,
        "temporary_maps":[4076],"stock_maps_unchanged":207,"nacrene_open":False,
        "child_return_installed":False,"campaign_active":False,"castle_active":False,
        "archives_or_images_uploaded":0,"scratch_saves":0,"published":False},sort_keys=True))


if __name__=="__main__":
    run()
