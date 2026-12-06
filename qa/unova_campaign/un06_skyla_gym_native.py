"""Prove the invited BW1 Skyla gym and the local Jet reward in Windows QA."""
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
from un04_castelia_kanto_layout import E,draw as draw_city
from un06_mistralton_route7_layout import probe as exterior_source
from un06_skyla_kanto_landings_layout import W,H,EXIT,PLATFORMS,LAUNCHES,probe as lift_source
from un03_kanto_gym_source import GYM_SHA,source_cases as gym_source
from struct import pack_into,unpack_from
from author_sinnoh_playable_j10 import build_rxdata
from generate_sinnoh_original_j10a import FENCE,FLOWERS,GRASS,LAMP,PATH,ROCK,TREE,WATER
from un01_ib02_original_art import Canvas,ROLES,portrait,walking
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
    report=exterior_source(archive,detached=sample)
    require(not report["engine_tested"],"city source already mounted")
    city=loads(sample["mistralton"])
    lift_source(archive)
    gym_evidence,gym_palette=gym_source(archive)
    art={k:v["tile"] for k,v in gym_evidence["tiles"].items()}
    coords=[(x,y) for y in range(H) for x in range(W)]
    def floor(p):
        x,y=p
        return p==EXIT or any(a<=x<=c and b<=y<=d for (a,b,c,d),_,_ in PLATFORMS.values())
    grid=[[art["water_plate"] if p in set(LAUNCHES.values()) else art["floor"] for p in coords],
          [0 if floor(p) else art["wall"] for p in coords],[0]*(W*H)]
    gym=loads(build_rxdata({"width":W,"height":H,"tileset_id":14,"layers":grid},b""))
    evidence,outdoor_tiles=corridor(archive)
    choices=evidence["tiles"]
    index, tiles, scripts = (data/n for n in ("MapInfos.rxdata","Tilesets.rxdata","Scripts.rxdata"))
    originals={p:p.read_bytes() for p in (index,tiles,scripts)}
    stock_maps={p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}
    infos=loads(originals[index])
    require(len(infos)==len(stock_maps)==207 and
            not ({4018,4040,4047,4066,4067,4048,4076,4078,4035,4044,4065,4010,4012,4014,4032,4033,4052,4069}|set(range(4000,4007)))&infos.keys(), "unexpected map index")
    palettes=loads(originals[tiles])
    staged={}
    slots={}
    for k,frlg,filename,pin in (("out",outdoor_tiles,"Outside.png",OUTSIDE_SHA),
                                ("gym",gym_palette,"Gyms interior.png",GYM_SHA)):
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
    subjects={"city":(4032,city,"out"),"gym":(4033,gym,"gym")}
    def transfer_page(mid,tx,ty,facing,touch,condition=None,sprite=""):
        page=event_page(warp=(mid,tx,ty),touch=touch,sprite=sprite)
        move=command(201,0,mid,tx,ty,facing,0)
        term=command(0)
        if condition:
            move.attrs["@indent"]=1
            page.attrs["@list"]=[command(111,12,condition.encode("ascii")),move,command(412),term]
        else:
            page.attrs["@list"]=[move,term]
        return page
    def put(world,eid,x,y,page):
        world.attrs["@events"][eid]=ruby("RPG::Event",id=eid,name=b"UN06 QA Mistralton gym",x=x,y=y,pages=[page])
    put(city,1,34,8,transfer_page(4033,7,36,8,True,"BlueUnovaSkylaGym.open?"))
    put(gym,1,7,37,transfer_page(4032,34,9,2,True))
    lever="BlueUnovaMistraltonLaunchQA"
    prop=Canvas(256,256,2)
    for iy in range(4):
        for ix in range(4):
            u,v=ix*32,iy*32
            for dx,dy,w,h,c in ((7,15,18,14,"29384b"),(10,11,12,16,"7b89a0"),(11,13,10,6,"b5ccd6"),
                                (12,21,8,6,"bb9761"),(9,28,14,3,"3f4d58")):
                prop.rect(u+dx,v+dy,w,h,c)
    staged[game/"Graphics"/"Characters"/(lever+".png")]=prop.png()
    coords=(("cliff",9,31,17,28,18,28,7,34),("brady",22,24,30,22,31,22,17,28),
            ("ted",36,19,28,14,27,14,30,22),("chase",23,12,14,8,13,8,28,14))
    for i,(label,x,y,tx,ty,bx,by,rx,ry) in enumerate(coords):
        put(gym,2+i,x,y-1,transfer_page(4033,tx,ty,8,False,
            "BlueUnovaSkylaGym.launch?(:"+label+")",sprite=lever))
        put(gym,6+i,bx,by-1,transfer_page(4033,rx,ry,2,False,sprite=lever))
    ROLES.update({"SkylaQA":("733c3c","a9c4c9","eee0be","c99f7a","36556a","cap"),
                  "SkyWorker":("635343","53687a","d6bc78","ba916e","455063","cap"),
                  "SkyPilot":("454653","e2ddd4","698a9c","b79372","3b5368","cap")})
    try:
        for role,suffix in (("SkylaQA","SKYLA"),("SkyWorker","MISTRALTON_WORKER"),("SkyPilot","MISTRALTON_PILOT")):
            staged[game/"Graphics"/"Characters"/("BlueUnova"+role+".png")]=walking(role)
            staged[game/"Graphics"/"Trainers"/("UNOVA_QA_KANTO_"+suffix+".png")]=portrait(role)
        trainers=(("cliff",8,33,"SkyWorker"),("brady",19,26,"SkyWorker"),("ted",32,20,"SkyPilot"),
                  ("chase",25,12,"SkyPilot"),("arnold",12,5,"SkyWorker"))
        for i,(name,x,y,role) in enumerate(trainers,10):
            put(gym,i,x,y,event_page(script="BlueUnovaSkylaGym.trainer(:"+name+")",sprite="BlueUnova"+role))
        put(gym,15,10,4,event_page(script="BlueUnovaSkylaGym.leader",sprite="BlueUnovaSkylaQA"))
    finally:
        for role in ("SkylaQA","SkyWorker","SkyPilot"):
            del ROLES[role]
    for name,(mid,m,slot) in subjects.items():
        m.attrs["@tileset_id"]=slots[slot]
        infos[mid]=ruby("RPG::MapInfo",name=("Unova QA: "+name).encode(),parent_id=0,
                        order=len(infos)+1,expanded=False,scroll_x=0,scroll_y=0)
        staged[data/f"Map{mid:03d}.rxdata"]=serialize(m,EVENT_CLASSES)
    require(len(infos)==209 and not ({4010,4011,4035,4036,4037,4038,4040,4044,4048,4065,4066}|set(range(4000,4007)))&infos.keys(),
            "wrong isolated map index")
    def to_ruby(v):
        if isinstance(v,str):
            return v.encode()
        if isinstance(v,list):
            return [to_ruby(i) for i in v]
        if isinstance(v,dict):
            return {to_ruby(k):to_ruby(i) for k,i in v.items()}
        return v
    staged[data/"blue-unova-skyla-gym-registry.dat"]=serialize(to_ruby(json.loads(
        (ROOT/"site/public/data/regions.json").read_bytes())))
    staged[data/"blue-unova-skyla-gym-regions.rb"]=(ROOT/"scripts/battle_polish/Regions.rb").read_bytes()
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
        modules=("un03_kanto_fennel_cut","un06_skyla_bw1_contract","un06_skyla_gym_event")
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
                                  stdout=f,stderr=subprocess.STDOUT,timeout=570,check=False).returncode
            note=profile/"proof.txt"
            if rc or not note.is_file():
                detail=profile/"error.txt"
                raise RuntimeError((detail if detail.is_file() else profile/"log.txt").read_text(errors="replace")[-5000:])
            proof_lines=note.read_text().splitlines()
            scratch=len(list((profile/"saves").iterdir()))
            require(len(proof_lines)==2 and proof_lines[0]==nonce and {p.name for p in (profile/"saves").iterdir()}<={"Game.rxdata"},
                    "missing native proof or unexpected scratch save")
            require(proof_lines[1]=="5:2:1|8|2|1:1:1|"+str(scratch),"wrong Mistralton gym receipt")
    finally:
        for p,original in originals.items():
            p.write_bytes(original)
        for p in changed:
            p.unlink()
    require({p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}==stock_maps,
            "stock maps changed")
    require(all(p.read_bytes()==raw for p,raw in originals.items()) and all(not p.exists() for p in staged),
            "scratch cleanup changed original tables or left files")
    print("UNOVA_UN06_MISTRALTON_SKYLA_JET_ACROBATICS_NATIVE_SCRATCH_OK",json.dumps({
        "engine_tested":True,"battle_decisions":[1,1,1,1,1,2,1],"native_platform_transfers":8,
        "city_gym_transfers":2,"jet_badge":1,"regional_emerald_delta":1,"reusable_acrobatics_tm":1,
        "stock_fly_or_other_items_changed":False,"bell_invitation_prepared":True,"campaign_active":False,
        "temporary_maps":[4032,4033],"stock_maps_unchanged":207,"castle_active":False,
        "archives_or_images_uploaded":0,"scratch_saves":scratch,"published":False},sort_keys=True))


if __name__=="__main__":
    run()
