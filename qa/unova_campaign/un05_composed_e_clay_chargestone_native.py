"""Prove the raised and lowered Driftveil Drawbridge in a temporary Windows engine in a disposable Windows engine."""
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
from un05_driftveil_kanto_layout import probe as route5_source
from un05_route6_chargestone_contact_layout import probe as route6_source
from un05_driftveil_gym_lifts_layout import W,H,EXIT,PLATFORMS,LIFTS,probe as lift_source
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
    report=route5_source(archive,detached=sample)
    require(not report["route5_west_open"],"Route 5 already connected to the bridge")
    city=loads(sample["driftveil"])
    require(not route6_source(archive,detached=sample)["cave_open"],"charged cave already open")
    route6=loads(sample["route6"])
    lift_source(archive)
    gym_evidence,gym_palette=gym_source(archive)
    art={k:v["tile"] for k,v in gym_evidence["tiles"].items()}
    coords=[(x,y) for y in range(H) for x in range(W)]
    def floor(p):
        x,y=p
        return p==EXIT or any(a<=x<=c and b<=y<=d for (a,b,c,d),_,_ in PLATFORMS.values())
    grid=[[art["water_plate"] if p in set(LIFTS.values()) else art["floor"] for p in coords],
          [0 if floor(p) else art["wall"] for p in coords],[0]*(W*H)]
    gym=loads(build_rxdata({"width":W,"height":H,"tileset_id":14,"layers":grid},b""))
    evidence,outdoor_tiles=corridor(archive)
    choices=evidence["tiles"]
    index, tiles, scripts = (data/n for n in ("MapInfos.rxdata","Tilesets.rxdata","Scripts.rxdata"))
    originals={p:p.read_bytes() for p in (index,tiles,scripts)}
    stock_maps={p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}
    infos=loads(originals[index])
    require(len(infos)==len(stock_maps)==207 and
            not ({4018,4040,4047,4066,4067,4048,4076,4078,4035,4044,4065,4010,4014,4050,4051,4020,4019,4015,4021}|set(range(4000,4007)))&infos.keys(), "unexpected map index")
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
    subjects={"city":(4019,city,"out"),"gym":(4021,gym,"gym"),"route6":(4051,route6,"out")}
    terrain=city.attrs["@data"]
    raw=bytearray(terrain.data)
    _,w,h,depth,count=unpack_from("<5I",raw)
    require((w,h,depth,count)==(42,32,3,42*32*3),"unexpected Driftveil frontage")
    for layer,tile in enumerate((choices["path"]["tile"],0,0)):
        pack_into("<H",raw,20+2*(layer*w*h+7*w+30),tile)
    for x in range(3):
        for layer,tile_id in enumerate((choices["path"]["tile"],0,0)):
            pack_into("<H",raw,20+2*(layer*w*h+14*w+x),tile_id)
    terrain.data=bytes(raw)
    def transfer_page(mid,tx,ty,facing,touch,condition=None,sprite=""):
        page=event_page(warp=(mid,tx,ty),touch=touch,sprite=sprite)
        transfer=command(201,0,mid,tx,ty,facing,0)
        term=command(0)
        if condition:
            transfer.attrs["@indent"]=1
            page.attrs["@list"]=[command(111,12,condition.encode("ascii")),transfer,command(412),term]
        else:
            page.attrs["@list"]=[transfer,term]
        return page
    def put(world,eid,x,y,page):
        world.attrs["@events"][eid]=ruby("RPG::Event",id=eid,name=b"UN05 QA Driftveil gym",x=x,y=y,pages=[page])
    put(city,1,30,7,transfer_page(4021,7,36,8,True,"BlueUnovaDriftveilLifts.gym_open?"))
    put(gym,1,7,37,transfer_page(4019,30,8,2,True))
    put(city,2,0,14,transfer_page(4051,32,23,4,True,"BlueUnovaDriftveilClayReward.route_open?"))
    put(route6,1,33,23,transfer_page(4019,1,14,6,True))
    lever="BlueUnovaDriftveilLiftControl"
    icon=Canvas(256,256,2)
    for iy in range(4):
        for ix in range(4):
            bx,by=ix*32,iy*32
            for dx,dy,w,h,color in ((8,14,16,17,"242633"),(9,15,14,15,"67717e"),
                                    (11,17,10,10,"39404d"),(13,19,6,5,"cd9c46"),
                                    (18,19,2,3,"f0d784"),(8,29,16,2,"333441")):
                icon.rect(bx+dx,by+dy,w,h,color)
    staged[game/"Graphics"/"Characters"/(lever+".png")]=icon.png()
    coords=(("entry",9,31,17,28,18,28,7,34),("mine",22,24,30,22,31,22,17,28),
            ("beam",36,19,28,14,27,14,30,22),("lower",23,12,14,8,13,8,28,14))
    for i,(label,x,y,tx,ty,bx,by,rx,ry) in enumerate(coords):
        put(gym,2+i,x,y-1,transfer_page(4021,tx,ty,8,False,"BlueUnovaDriftveilLifts.request(:"+label+")",sprite=lever))
        put(gym,6+i,bx,by-1,transfer_page(4021,rx,ry,2,False,sprite=lever))
    sprite="BlueUnovaQAClayGym"
    put(gym,10,10,4,event_page(script="BlueUnovaDriftveilClay.play",sprite=sprite))
    put(route6,2,21,4,event_page(script="BlueUnovaDriftveilClayReward.play",sprite=sprite))
    ROLES["ClayQA"]=("504436","d8c3a6","99633f","c59161","494131","cap")
    try:
        staged[game/"Graphics"/"Characters"/(sprite+".png")]=walking("ClayQA")
        staged[game/"Graphics"/"Trainers"/"UNOVA_QA_KANTO_DRIFTVEIL_CLAY.png"]=portrait("ClayQA")
    finally:
        del ROLES["ClayQA"]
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
    staged[data/"blue-unova-driftveil-clay-registry.dat"]=serialize(to_ruby(json.loads(
        (ROOT/"site/public/data/regions.json").read_bytes())))
    staged[data/"blue-unova-driftveil-clay-regions.rb"]=(ROOT/"scripts/battle_polish/Regions.rb").read_bytes()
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
        modules=("un03_kanto_fennel_cut","un05_driftveil_bw1_contract","un05_driftveil_plasma_climax_event",
                 "un05_driftveil_clay_event","un05_driftveil_gym_lifts_event","un05_driftveil_clay_chargestone_reward")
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
                                  stdout=f,stderr=subprocess.STDOUT,timeout=560,check=False).returncode
            note=profile/"proof.txt"
            if rc or not note.is_file():
                detail=profile/"error.txt"
                raise RuntimeError((detail if detail.is_file() else profile/"log.txt").read_text(errors="replace")[-5000:])
            proof_lines=note.read_text().splitlines()
            scratch=len(list((profile/"saves").iterdir()))
            require(len(proof_lines)==2 and proof_lines[0]==nonce and {p.name for p in (profile/"saves").iterdir()}<={"Game.rxdata"},
                    "missing native proof or unexpected scratch save")
            require(proof_lines[1]=="2:1|8|4|1:1|"+str(scratch),"wrong composed Quake and delayed Bulldoze receipt")
    finally:
        for p,original in originals.items():
            p.write_bytes(original)
        for p in changed:
            p.unlink()
    require({p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}==stock_maps,
            "stock maps changed")
    require(all(p.read_bytes()==raw for p,raw in originals.items()) and all(not p.exists() for p in staged),
            "scratch cleanup changed original tables or left files")
    print("UNOVA_UN05_COMPOSED_E_CLAY_CHARGESTONE_BULLDOZE_NATIVE_SCRATCH_OK",json.dumps({
        "engine_tested":True,"regional_door_transfers":4,"native_lift_transfers":8,"battle_decisions":[2,1],
        "blocked_controls":3,"release_prepared":True,"quake_badge":1,"regional_emerald_delta":1,"delayed_reusable_bulldoze":1,"charged_cave_open":False,"same_regional_state":True,
        "temporary_maps":[4019,4021,4051],"stock_maps_unchanged":207,"campaign_active":False,
        "castle_active":False,"archives_or_images_uploaded":0,"scratch_saves":scratch,"published":False},sort_keys=True))


if __name__=="__main__":
    run()
