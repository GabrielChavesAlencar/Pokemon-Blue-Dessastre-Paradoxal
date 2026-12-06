"""Verify native Celestial Tower stairs and safe return without bell or story."""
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
from un06_mistralton_route7_layout import TOWER as ROUTE_TOWER,CITY_ROUTE7,ROUTE_WEST,probe as route_source
from un06_celestial_tower_layout import EXIT,TOWER_SLOT,TOWER_NAME,TOWER_SHA,probe as tower_source
from struct import pack_into,unpack_from
from author_sinnoh_playable_j10 import build_rxdata
from generate_sinnoh_original_j10a import FENCE,FLOWERS,GRASS,LAMP,PATH,ROCK,TREE,WATER
from un01_ib02_original_art import Canvas,ROLES,portrait,walking
from io import BytesIO
from math import exp,pi,sin
from struct import pack
import wave
from un01_ib02_original_art import Canvas,ROLES,walking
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
    require(not route_source(archive,detached=sample)["engine_tested"],"outdoor source already activates events")
    require(not tower_source(archive,detached=sample)["stairs_installed"],"stairs already mounted")
    city,route,tower=(loads(sample[n]) for n in ("mistralton","route7","tower"))
    evidence,outdoor_tiles=corridor(archive)
    path_tile=evidence["tiles"]["path"]["tile"]
    table=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Data/Tilesets.rxdata"],
                                  stderr=subprocess.PIPE,timeout=30)
    require(sha256(table).hexdigest()==TILESET_TABLE_SHA,"wrong tower tileset data")
    tower_palette=loads(table)[TOWER_SLOT]
    index, tiles, scripts = (data/n for n in ("MapInfos.rxdata","Tilesets.rxdata","Scripts.rxdata"))
    originals={p:p.read_bytes() for p in (index,tiles,scripts)}
    stock_maps={p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}
    infos=loads(originals[index])
    require(len(infos)==len(stock_maps)==207 and
            not ({4012,4014,4032,4033,4040,4052,4069}|set(range(4000,4007)))&infos.keys(), "unexpected map index")
    palettes=loads(originals[tiles])
    staged={}
    slots={}
    for k,frlg,filename,pin in (("out",outdoor_tiles,"Outside.png",OUTSIDE_SHA),
                                ("tower",tower_palette,TOWER_NAME,TOWER_SHA)):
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
    subjects={"mistralton":(4032,city,"out"),"route7":(4052,route,"out"),"tower":(4012,tower,"tower")}
    x,y=ROUTE_TOWER
    terrain=route.attrs["@data"]
    raw=bytearray(terrain.data)
    _,w,h,layers,count=unpack_from("<5I",raw)
    require((w,h,layers,count)==(40,34,3,40*34*3),"wrong Route 7 porch")
    for layer,tile in enumerate((path_tile,0,0)):
        pack_into("<H",raw,20+2*(layer*w*h+y*w+x),tile)
    terrain.data=bytes(raw)
    def page(mid,to,face,guard=None):
        pg=event_page(warp=(mid,*to),touch=True)
        move=command(201,0,mid,*to,face,0)
        if guard:
            move.attrs["@indent"]=1
            pg.attrs["@list"]=[command(111,12,guard),move,command(412),command(0)]
        else:
            pg.attrs["@list"]=[move,command(0)]
        return pg
    def event(world,eid,where,pg):
        world.attrs["@events"][eid]=ruby("RPG::Event",id=eid,name=b"UN06 QA stairs connection",
            x=where[0],y=where[1],pages=[pg])
    city_cells=city.attrs["@data"]
    city_raw=bytearray(city_cells.data)
    _,cw,ch,cd,cc=unpack_from("<5I",city_raw)
    cx,cy=CITY_ROUTE7
    require((cw,ch,cd,cc)==(44,35,3,44*35*3),"unexpected city eastern boundary")
    for layer,t in enumerate((path_tile,0,0)):
        pack_into("<H",city_raw,20+2*(layer*cw*ch+cy*cw+cx),t)
    city_cells.data=bytes(city_raw)
    event(city,1,CITY_ROUTE7,page(4052,(1,24),6,b"BlueUnovaMistraltonRoute7Entrance.open?"))
    event(route,2,ROUTE_WEST,page(4032,(42,18),4))
    event(route,1,ROUTE_TOWER,page(4012,(6,40),8,b"BlueUnovaCelestialTowerEntry.open?"))
    event(tower,1,EXIT,page(4052,(16,1),2))
    steps=((2,(9,37),(19,39)),(3,(23,34),(34,29)),(4,(39,24),(23,17)),(5,(27,14),(14,9)),
           (6,(10,9),(26,14)),(7,(25,15),(38,24)),(8,(36,26),(22,34)),(9,(20,36),(8,37)))
    for eid,pos,arr in steps:
        event(tower,eid,pos,page(4012,arr,8 if eid<=5 else 2))
    bell_sprite="BlueUnovaCelestialBellQA"
    icon=Canvas(256,256,2)
    for i in range(4):
        for j in range(4):
            u,v=i*32,j*32
            for dx,dy,w,h,color in ((9,10,14,15,"3f3546"),(11,8,10,15,"b79151"),
                                    (13,7,6,13,"e0bb71"),(8,22,16,4,"765f41"),
                                    (14,26,4,3,"514656")):
                icon.rect(u+dx,v+dy,w,h,color)
    staged[game/"Graphics"/"Characters"/(bell_sprite+".png")]=icon.png()
    skyla="BlueUnovaCelestialSkylaQA"
    ROLES["SkylaQA"]=("733c3c","a9c4c9","eee0be","c99f7a","36556a","cap")
    try:
        staged[game/"Graphics"/"Characters"/(skyla+".png")]=walking("SkylaQA")
    finally:
        del ROLES["SkylaQA"]
    event(tower,10,(12,7),event_page(script="BlueUnovaCelestialBell.ask",sprite=skyla))
    event(tower,11,(9,5),event_page(script="BlueUnovaCelestialBell.ring",sprite=bell_sprite))
    # One original synthesized chime, written to and removed from the runner only.
    sound=BytesIO()
    rate=22_050
    with wave.open(sound,"wb") as wav:
        wav.setparams((1,2,rate,0,"NONE","not compressed"))
        samples=(int(14_000*exp(-6*n/rate)*(0.7*sin(2*pi*660*n/rate)+0.3*sin(2*pi*990*n/rate)))
                 for n in range(rate//2))
        wav.writeframes(b"".join(pack("<h",v) for v in samples))
    staged[game/"Audio"/"SE"/"BlueUnovaCelestialBell.wav"]=sound.getvalue()
    for name,(mid,m,slot) in subjects.items():
        m.attrs["@tileset_id"]=slots[slot]
        infos[mid]=ruby("RPG::MapInfo",name=("Unova QA: "+name).encode(),parent_id=0,
                        order=len(infos)+1,expanded=False,scroll_x=0,scroll_y=0)
        staged[data/f"Map{mid:03d}.rxdata"]=serialize(m,EVENT_CLASSES)
    require(len(infos)==210 and not ({4014,4033,4040,4069}|set(range(4000,4007)))&infos.keys(),
            "wrong isolated map index")
    def to_ruby(v):
        if isinstance(v,str):
            return v.encode()
        if isinstance(v,list):
            return [to_ruby(i) for i in v]
        if isinstance(v,dict):
            return {to_ruby(k):to_ruby(i) for k,i in v.items()}
        return v
    staged[data/"blue-unova-celestial-stairs-registry.dat"]=serialize(to_ruby(json.loads(
        (ROOT/"site/public/data/regions.json").read_bytes())))
    staged[data/"blue-unova-celestial-stairs-regions.rb"]=(ROOT/"scripts/battle_polish/Regions.rb").read_bytes()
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
        modules=("un03_kanto_fennel_cut","un06_celestial_bell_event")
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
                                  stdout=f,stderr=subprocess.STDOUT,timeout=430,check=False).returncode
            note=profile/"proof.txt"
            if rc or not note.is_file():
                detail=profile/"error.txt"
                raise RuntimeError((detail if detail.is_file() else profile/"log.txt").read_text(errors="replace")[-5000:])
            proof_lines=note.read_text().splitlines()
            scratch=len(list((profile/"saves").iterdir()))
            require(len(proof_lines)==2 and proof_lines[0]==nonce and {p.name for p in (profile/"saves").iterdir()}<={"Game.rxdata"},
                    "missing native proof or unexpected scratch save")
            require(proof_lines[1]=="8:4:2:1" and scratch==0,"wrong bell/invitation receipt")
    finally:
        for p,original in originals.items():
            p.write_bytes(original)
        for p in changed:
            p.unlink()
    require({p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}==stock_maps,
            "stock maps changed")
    require(all(p.read_bytes()==raw for p,raw in originals.items()) and all(not p.exists() for p in staged),
            "scratch cleanup changed original tables or left files")
    print("UNOVA_UN06_MISTRALTON_CELESTIAL_BELL_COMPOSED_NATIVE_SCRATCH_OK",json.dumps({
        "engine_tested":True,"stairs_transfers":8,"regional_portals":4,"same_regional_state":True,"negative_gates":3,
        "bell_active":True,"skyla_active":True,"jet_awarded":False,"gym_open":False,"previous_arrival_prepared":True,"twist_mountain_open":False,
        "temporary_maps":[4012,4032,4052],"stock_maps_unchanged":207,"campaign_active":False,
        "castle_active":False,"archives_or_images_uploaded":0,"scratch_saves":scratch,"published":False},sort_keys=True))


if __name__=="__main__":
    run()
