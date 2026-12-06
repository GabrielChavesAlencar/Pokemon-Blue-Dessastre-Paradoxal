"""Prove the BW1 Bianca fight and the stock HM02 before Route 6 in Windows QA."""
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
from un03_kanto_corridor_draft import OUTSIDE_SHA, source_cases as corridor
from un04_route3_kanto_source import data_patch
from un04_castelia_kanto_layout import E,draw as draw_city
from un05_driftveil_kanto_layout import probe as city_source
from un05_route6_chargestone_contact_layout import EAST,probe as route_source
from un06_chargestone_gallery_layout import CAVES,probe as cave_source
from struct import pack_into,unpack_from
from author_sinnoh_playable_j10 import build_rxdata
from generate_sinnoh_original_j10a import FENCE,FLOWERS,GRASS,LAMP,PATH,ROCK,TREE,WATER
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
    sample={}
    require(not city_source(archive,detached=sample)["cold_storage_open"],"unexpected Driftveil connections")
    require(not route_source(archive,detached=sample)["cave_open"],"Route 6 cave already open")
    city,route=(loads(sample[k]) for k in ("driftveil","route6"))
    cave_source(archive,detached=sample)
    cave=loads(sample["before"])
    pin=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Data/Tilesets.rxdata"],stderr=subprocess.PIPE,timeout=30)
    require(sha256(pin).hexdigest()==TILESET_TABLE_SHA,"wrong cave palette table")
    cave_palette=loads(pin)[6]
    evidence,outdoor_tiles=corridor(archive)
    choices=evidence["tiles"]
    index, tiles, scripts = (data/n for n in ("MapInfos.rxdata","Tilesets.rxdata","Scripts.rxdata"))
    originals={p:p.read_bytes() for p in (index,tiles,scripts)}
    stock_maps={p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}
    infos=loads(originals[index])
    require(len(infos)==len(stock_maps)==207 and
            not ({4018,4040,4047,4066,4067,4048,4076,4078,4035,4044,4065,4010,4019,4051,4014,4012,4069,4050,4020,4019,4015,4021}|set(range(4000,4007)))&infos.keys(), "unexpected map index")
    palettes=loads(originals[tiles])
    staged={}
    slots={}
    for k,frlg,filename,pin in (("out",outdoor_tiles,"Outside.png",OUTSIDE_SHA),("cave",cave_palette,"Caves.png",CAVES)):
        png=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Graphics/Tilesets/"+filename],
                                    stderr=subprocess.PIPE,timeout=35)
        require(sha256(png).hexdigest()==pin,"unexpected PNG bytes")
        name="BlueUnovaR5NativeQA_"+k
        obj=deepcopy(frlg)
        obj.attrs.update({"@name":name.encode(),"@tileset_name":name.encode(),"@autotile_names":[b""]*7,
                          "@panorama_name":b"","@fog_name":b"","@battleback_name":b""})
        slots[k]=len(palettes)
        palettes.append(obj)
        staged[game/"Graphics"/"Tilesets"/(name+".png")]=png
    subjects={"driftveil":(4019,city,"out"),"route6":(4051,route,"out"),"cave":(4014,cave,"cave")}
    terrain=city.attrs["@data"]
    raw=bytearray(terrain.data)
    _,w,h,depth,count=unpack_from("<5I",raw)
    require((w,h,depth,count)==(42,32,3,42*32*3),"unexpected Driftveil west border")
    for x in range(3):
        for layer,tile in enumerate((choices["path"]["tile"],0,0)):
            pack_into("<H",raw,20+2*(layer*w*h+14*w+x),tile)
    terrain.data=bytes(raw)
    go=event_page(warp=(4051,32,23),touch=True)
    move=command(201,0,4051,32,23,4,0)
    move.attrs["@indent"]=1
    go.attrs["@list"]=[command(111,12,b"BlueUnovaDriftveilBiancaFly.route_open?"),move,command(412),command(0)]
    city.attrs["@events"][1]=ruby("RPG::Event",id=1,name=b"UN06 QA Driftveil western gate",x=0,y=14,pages=[go])
    x,y=EAST
    back=event_page(warp=(4019,1,14),touch=True)
    back.attrs["@list"]=[command(201,0,4019,1,14,6,0),command(0)]
    route.attrs["@events"][1]=ruby("RPG::Event",id=1,name=b"UN06 QA return to Driftveil",x=x,y=y,pages=[back])
    sprite="BlueUnovaDriftveilBiancaQA"
    staged[game/"Graphics"/"Characters"/(sprite+".png")]=walking("Bianca")
    staged[game/"Graphics"/"Trainers"/"UNOVA_QA_KANTO_DRIFTVEIL_BIANCA.png"]=portrait("Bianca")
    city.attrs["@events"][2]=ruby("RPG::Event",id=2,name=b"UN06 QA Bianca BW1",x=4,y=13,
       pages=[event_page(script="BlueUnovaDriftveilBiancaFly.play",sprite=sprite)])
    terrain=route.attrs["@data"]
    raw=bytearray(terrain.data)
    _,w,h,depth,count=unpack_from("<5I",raw)
    require((w,h,depth,count)==(34,30,3,34*30*3),"Route 6 source dimensions changed")
    for y in range(4):
        for layer,value in enumerate((choices["path"]["tile"],0,0)):
            pack_into("<H",raw,20+2*(layer*w*h+y*w+21),value)
    terrain.data=bytes(raw)
    in_cave=event_page(warp=(4014,19,28),touch=True)
    move=command(201,0,4014,19,28,8,0)
    move.attrs["@indent"]=1
    in_cave.attrs["@list"]=[command(111,12,b"BlueUnovaChargestoneEntry.open?"),move,command(412),command(0)]
    route.attrs["@events"][2]=ruby("RPG::Event",id=2,name=b"UN06 QA route-to-cave",x=21,y=0,pages=[in_cave])
    cave.attrs["@events"][1]=ruby("RPG::Event",id=1,name=b"UN06 QA cave return",x=19,y=29,
        pages=[event_page(warp=(4051,21,1),touch=True)])
    clay_sprite="BlueUnovaSeamClayQA"
    staged[game/"Graphics"/"Characters"/(clay_sprite+".png")]=walking("Father")
    route.attrs["@events"][3]=ruby("RPG::Event",id=3,name=b"UN06 QA Route 6 contact",x=21,y=4,
        pages=[event_page(script="BlueUnovaDriftveilClayReward.play",sprite=clay_sprite)])
    for name,(mid,m,slot) in subjects.items():
        m.attrs["@tileset_id"]=slots[slot]
        infos[mid]=ruby("RPG::MapInfo",name=("Unova QA: "+name).encode(),parent_id=0,
                        order=len(infos)+1,expanded=False,scroll_x=0,scroll_y=0)
        staged[data/f"Map{mid:03d}.rxdata"]=serialize(m,EVENT_CLASSES)
    require(len(infos)==210 and not ({4010,4011,4035,4036,4037,4038,4040,4044,4048,4065,4066}|set(range(4000,4007)))&infos.keys(),
            "wrong isolated map index")
    def to_ruby(v):
        if isinstance(v,str):
            return v.encode()
        if isinstance(v,list):
            return [to_ruby(i) for i in v]
        if isinstance(v,dict):
            return {to_ruby(k):to_ruby(i) for k,i in v.items()}
        return v
    staged[data/"blue-unova-driftveil-fly-registry.dat"]=serialize(to_ruby(json.loads(
        (ROOT/"site/public/data/regions.json").read_bytes())))
    staged[data/"blue-unova-driftveil-fly-regions.rb"]=(ROOT/"scripts/battle_polish/Regions.rb").read_bytes()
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
        modules=("un03_kanto_fennel_cut","un05_driftveil_clay_event","un06_driftveil_bianca_fly_bw1_contract","un06_driftveil_bianca_fly_event","un05_driftveil_plasma_climax_event","un05_driftveil_clay_chargestone_reward")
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
                                  stdout=f,stderr=subprocess.STDOUT,timeout=280,check=False).returncode
            note=profile/"proof.txt"
            if rc or not note.is_file():
                detail=profile/"error.txt"
                raise RuntimeError((detail if detail.is_file() else profile/"log.txt").read_text(errors="replace")[-5000:])
            proof_lines=note.read_text().splitlines()
            scratch=len(list((profile/"saves").iterdir()))
            require(len(proof_lines)==2 and proof_lines[0]==nonce and {p.name for p in (profile/"saves").iterdir()}<={"Game.rxdata"},
                    "missing native proof or unexpected scratch save")
            require(proof_lines[1]=="2:1|4|1:1|"+str(scratch),"wrong composed Driftveil and Chargestone receipt")
    finally:
        for p,original in originals.items():
            p.write_bytes(original)
        for p in changed:
            p.unlink()
    require({p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}==stock_maps,
            "stock maps changed")
    require(all(p.read_bytes()==raw for p,raw in originals.items()) and all(not p.exists() for p in staged),
            "scratch cleanup changed original tables or left files")
    print("UNOVA_UN06_DRIFTVEIL_CHARGESTONE_SEAM_NATIVE_SCRATCH_OK",json.dumps({
        "engine_tested":True,"native_transfers":4,"same_regional_state":True,"delayed_bulldoze":1,"blocked_controls":4,"quake_prepared":True,"battle_decisions":[2,1],"three_rosters_constructed":True,
        "stock_hm02_awarded":1,"field_fly_enabled":False,"chargestone_entry_native":True,"late_cave_open":False,"temporary_maps":[4014,4019,4051],"stock_maps_unchanged":207,
        "campaign_active":False,"castle_active":False,"archives_or_images_uploaded":0,"scratch_saves":scratch,"published":False},sort_keys=True))


if __name__=="__main__":
    run()
