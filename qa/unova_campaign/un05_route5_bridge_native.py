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
    report=route5_source(archive,detached=sample)
    require(not report["route5_west_open"],"Route 5 already connected to the bridge")
    route,bridge,city=(loads(sample[k]) for k in ("route5","bridge_raised","driftveil"))
    evidence,outdoor_tiles=corridor(archive)
    choices=evidence["tiles"]
    index, tiles, scripts = (data/n for n in ("MapInfos.rxdata","Tilesets.rxdata","Scripts.rxdata"))
    originals={p:p.read_bytes() for p in (index,tiles,scripts)}
    stock_maps={p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}
    infos=loads(originals[index])
    require(len(infos)==len(stock_maps)==207 and
            not ({4018,4040,4047,4066,4067,4048,4076,4078,4035,4044,4065,4010,4050,4020,4019,4015,4021}|set(range(4000,4007)))&infos.keys(), "unexpected map index")
    palettes=loads(originals[tiles])
    staged={}
    slots={}
    for k,frlg,filename,pin in (("out",outdoor_tiles,"Outside.png",OUTSIDE_SHA),):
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
    subjects={"route":(4050,route,"out"),"bridge":(4020,bridge,"out"),"driftveil":(4019,city,"out")}
    # Keep the native source terrain; open just the four guarded boundary tiles.
    exits=((route,2,0,13,4020,42,7,4,"route_to_bridge"),
           (bridge,1,43,7,4050,1,13,6,None),
           (bridge,2,0,7,4019,40,14,4,"bridge_to_city"),
           (city,1,41,14,4020,1,7,6,None))
    for scene,eid,x,y,dst,tx,ty,facing,key in exits:
        terrain=scene.attrs["@data"]
        # Preserve Table metadata by editing its decoded little-endian cells.
        from struct import pack_into, unpack_from
        raw=bytearray(terrain.data)
        _,w,h,layers,count=unpack_from("<5I",raw)
        require(layers==3 and count==w*h*layers and 0<=x<w and 0<=y<h,"wrong temporary bridge table")
        for layer,tile in enumerate((choices["path"]["tile"],0,0)):
            pack_into("<H",raw,20+2*(layer*w*h+y*w+x),tile)
        terrain.data=bytes(raw)
        page=event_page(warp=(dst,tx,ty),touch=True)
        transfer=command(201,0,dst,tx,ty,facing,0)
        term=command(0)
        if key:
            transfer.attrs["@indent"]=1
            check=f"BlueUnovaRoute5Bridge.departure_allowed?(:{key})".encode("ascii")
            page.attrs["@list"]=[command(111,12,check),transfer,command(412),term]
        else:
            page.attrs["@list"]=[transfer,term]
        scene.attrs["@events"][eid]=ruby("RPG::Event",id=eid,name=b"UN05 QA drawbridge boundary",
            x=x,y=y,pages=[page])
    for scene,eid,x,y,role,desc,code in (
        (route,1,2,12,"Bianca","Gate Elesa","BlueUnovaRoute5Bridge.lower"),
        (city,2,39,13,"Father","Clay arrival","BlueUnovaRoute5Bridge.confirm_city_arrival")):
        sprite="BlueUnovaBridgeQA"+role
        staged[game/"Graphics"/"Characters"/(sprite+".png")]=walking(role)
        scene.attrs["@events"][eid]=ruby("RPG::Event",id=eid,name=desc.encode(),x=x,y=y,
            pages=[event_page(script=code,sprite=sprite)])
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
    staged[data/"blue-unova-r5-bridge-registry.dat"]=serialize(to_ruby(json.loads(
        (ROOT/"site/public/data/regions.json").read_bytes())))
    staged[data/"blue-unova-r5-bridge-regions.rb"]=(ROOT/"scripts/battle_polish/Regions.rb").read_bytes()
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
        modules=("un03_kanto_fennel_cut","un05_route5_bw1_contract","un05_route5_cheren_event","un05_route5_alder_event","un05_route5_bridge_event")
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
            require(len(proof_lines)==2 and proof_lines[0]==nonce and not any((profile/"saves").iterdir()),
                    "missing native proof or unexpected scratch save")
            require(proof_lines[1]=="5:41:2:1","wrong Drawbridge receipt")
    finally:
        for p,original in originals.items():
            p.write_bytes(original)
        for p in changed:
            p.unlink()
    require({p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}==stock_maps,
            "stock maps changed")
    require(all(p.read_bytes()==raw for p,raw in originals.items()) and all(not p.exists() for p in staged),
            "scratch cleanup changed original tables or left files")
    print("UNOVA_UN05_DRIFTVEIL_DRAWBRIDGE_NATIVE_SCRATCH_OK",json.dumps({
        "engine_tested":True,"native_transfers":5,"lowered_traverse_steps":41,"raised_collision_confirmed":True,
        "blocked_controls":3,"alder_scene_prepared":True,"cold_storage_open":False,
        "temporary_maps":[4019,4020,4050],"stock_maps_unchanged":207,"campaign_active":False,
        "castle_active":False,"archives_or_images_uploaded":0,"scratch_saves":0,"published":False},sort_keys=True))


if __name__=="__main__":
    run()
