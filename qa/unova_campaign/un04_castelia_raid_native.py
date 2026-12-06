"""Test the Black and White Castelia Plasma gate battle in a disposable Windows engine in a disposable Windows engine."""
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
from un03_kanto_palette_inventory import PREFIX
from un03_kanto_corridor_draft import OUTSIDE_SHA, source_cases as corridor
from un04_route3_kanto_source import data_patch
from un04_nacrene_kanto_outside import E,WEST_RESERVED,draw as draw_city
from un04_skyarrow_kanto_layout import WEST,EAST_IN,EAST_RESERVED,draw as draw_bridge
from un04_castelia_kanto_layout import E,ARRIVAL,draw as draw_city,probe as city_source
from author_sinnoh_playable_j10 import build_rxdata
from generate_sinnoh_original_j10a import FENCE,FLOWERS,GRASS,LAMP,PATH,ROCK,TREE,WATER
from un01_ib02_original_art import Canvas, ROLES, walking
from un01_ib02_original_art import Canvas, ROLES, walking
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
    require(not city_source(archive)["bridge_open"],"Castelia campaign access unexpectedly open")
    evidence,outdoor_tiles=corridor(archive)
    choices=evidence["tiles"]
    tokens={0:0,GRASS:choices["grass"]["tile"],PATH:choices["path"]["tile"],WATER:choices["water_barrier"]["tile"],
            TREE:choices["tree_barrier"]["tile"],FENCE:choices["fence_barrier"]["tile"],ROCK:choices["rock_barrier"]["tile"],
            LAMP:choices["trim_passable"]["tile"],FLOWERS:choices["flower_passable"]["tile"]}
    def compile_room(scene):
        return loads(build_rxdata({**scene,"tileset_id":1,"layers":[
            *[[tokens[n] for n in layer] for layer in scene["layers"][:2]],
            [0]*(scene["width"]*scene["height"])]},b""))
    exterior=draw_city()
    city=compile_room(exterior)
    data_patch(city,E,tokens[PATH],tokens[TREE],width=exterior["width"],height=exterior["height"])
    index, tiles, scripts = (data/n for n in ("MapInfos.rxdata","Tilesets.rxdata","Scripts.rxdata"))
    originals={p:p.read_bytes() for p in (index,tiles,scripts)}
    stock_maps={p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}
    infos=loads(originals[index])
    require(len(infos)==len(stock_maps)==207 and
            not ({4018,4040,4047,4066,4067,4048,4076,4078,4035,4044,4065,4010}|set(range(4000,4007)))&infos.keys(), "unexpected map index")
    palettes=loads(originals[tiles])
    staged={}
    slots={}
    for k,frlg,filename,pin in (("out",outdoor_tiles,"Outside.png",OUTSIDE_SHA),):
        png=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Graphics/Tilesets/"+filename],
                                    stderr=subprocess.PIPE,timeout=35)
        require(sha256(png).hexdigest()==pin,"unexpected PNG bytes")
        name="BlueUnovaPinwheelQA_"+k
        obj=deepcopy(frlg)
        obj.attrs.update({"@name":name.encode(),"@tileset_name":name.encode(),"@autotile_names":[b""]*7,
                          "@panorama_name":b"","@fog_name":b"","@battleback_name":b""})
        slots[k]=len(palettes)
        palettes.append(obj)
        staged[game/"Graphics"/"Tilesets"/(name+".png")]=png
    subjects={"city":(4010,city,"out")}
    sprite="BlueUnovaQACasteliaGrunt"
    ROLES["CasteliaGrunt"]=("394652","e2d8c6","6b7f91","b79878","273341","cap")
    try:
        staged[game/"Graphics"/"Characters"/(sprite+".png")]=walking("CasteliaGrunt")
    finally:
        del ROLES["CasteliaGrunt"]
    page=event_page(script="BlueUnovaCasteliaRaid.play",sprite=sprite)
    city.attrs["@events"][1]=ruby("RPG::Event",id=1,name=b"UN04 QA Castelia Plasma gate",
                                  x=17,y=15,pages=[page])
    icon=Canvas(160,160,2)
    for x,y,w,h,color in ((25,23,30,44,"273341"),(30,18,20,18,"394652"),
                          (34,31,12,12,"b79878"),(26,48,28,25,"e2d8c6"),(37,54,6,6,"6b7f91")):
        icon.rect(x,y,w,h,color)
    staged[game/"Graphics"/"Trainers"/"UNOVA_QA_KANTO_CASTELIA_GRUNT.png"]=icon.png()
    for name,(mid,m,slot) in subjects.items():
        m.attrs["@tileset_id"]=slots[slot]
        infos[mid]=ruby("RPG::MapInfo",name=("Unova QA: "+name).encode(),parent_id=0,
                        order=len(infos)+1,expanded=False,scroll_x=0,scroll_y=0)
        staged[data/f"Map{mid:03d}.rxdata"]=serialize(m,EVENT_CLASSES)
    require(len(infos)==208 and not ({4011,4035,4036,4037,4040,4044,4048,4065,4066}|set(range(4000,4007)))&infos.keys(),
            "wrong isolated map index")
    def to_ruby(v):
        if isinstance(v,str):
            return v.encode()
        if isinstance(v,list):
            return [to_ruby(i) for i in v]
        if isinstance(v,dict):
            return {to_ruby(k):to_ruby(i) for k,i in v.items()}
        return v
    staged[data/"blue-unova-castelia-registry.dat"]=serialize(to_ruby(json.loads(
        (ROOT/"site/public/data/regions.json").read_bytes())))
    staged[data/"blue-unova-castelia-regions.rb"]=(ROOT/"scripts/battle_polish/Regions.rb").read_bytes()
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
        modules=("un03_kanto_fennel_cut","un04_pinwheel_gate_event","un04_castelia_intro_event","un04_castelia_bw1_contract","un04_castelia_raid_event")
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
                                  stdout=f,stderr=subprocess.STDOUT,timeout=330,check=False).returncode
            note=profile/"proof.txt"
            if rc or not note.is_file():
                detail=profile/"error.txt"
                raise RuntimeError((detail if detail.is_file() else profile/"log.txt").read_text(errors="replace")[-5000:])
            proof_lines=note.read_text().splitlines()
            require(len(proof_lines)==2 and proof_lines[0]==nonce and not any((profile/"saves").iterdir()),
                    "missing native proof or unexpected scratch save")
            require(proof_lines[1]=="2:1:2:1","wrong native Castelia approach receipt")
    finally:
        for p,original in originals.items():
            p.write_bytes(original)
        for p in changed:
            p.unlink()
    require({p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}==stock_maps,
            "stock maps changed")
    require(all(p.read_bytes()==raw for p,raw in originals.items()) and all(not p.exists() for p in staged),
            "scratch cleanup changed original tables or left files")
    print("UNOVA_UN04_CASTELIA_PLASMA_RAID_NATIVE_SCRATCH_OK",json.dumps({
        "engine_tested":True,"battle_decisions":[2,1],"sandile_level_17":2,"blocked_controls":2,
        "pier_prerequisite_prepared":True,"no_replay":True,"hideout_munna_or_gym_installed":False,
        "temporary_maps":[4010],"stock_maps_unchanged":207,"campaign_active":False,
        "castle_active":False,"archives_or_images_uploaded":0,"scratch_saves":0,"published":False},sort_keys=True))


if __name__=="__main__":
    run()
