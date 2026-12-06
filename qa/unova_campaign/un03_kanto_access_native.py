"""Test physical city/gym and city/Dreamyard access in a hosted scratch checkout."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
from tempfile import TemporaryDirectory

from source_inventory import ROOT, loads, require
from stage import serialize
from build_johto_events import EVENT_CLASSES, event_page, ruby
from un01_rival_source import REVISION
from un03_kanto_access_source import IDS, proof
from un03_kanto_palette_inventory import PREFIX
from un03_kanto_corridor_draft import OUTSIDE_SHA, source_cases as corridor
from un03_kanto_gym_source import GYM_SHA, source_cases as gym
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
    contract=proof(archive)
    outside, inside={}, {}
    _, outdoor_tiles=corridor(archive,detached_output=outside)
    _, gym_tiles=gym(archive,detached_output=inside)
    index, tiles, scripts = (data/n for n in ("MapInfos.rxdata","Tilesets.rxdata","Scripts.rxdata"))
    originals={p:p.read_bytes() for p in (index,tiles,scripts)}
    stock_maps={p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}
    infos=loads(originals[index])
    require(len(infos)==len(stock_maps)==207 and
            not ({4018,4040,4047,4066,4067,4078}|set(range(4000,4007)))&infos.keys(), "unexpected map index")
    palettes=loads(originals[tiles])
    staged={}
    slots={}
    for k,frlg,filename,pin in (("out", outdoor_tiles,"Outside.png",OUTSIDE_SHA),
                               ("gym",gym_tiles,"Gyms interior.png",GYM_SHA)):
        png=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Graphics/Tilesets/"+filename],
                                    stderr=subprocess.PIPE,timeout=35)
        require(sha256(png).hexdigest()==pin,"unexpected PNG bytes")
        name="BlueUnovaKantoAccess_"+k
        obj=deepcopy(frlg)
        obj.attrs.update({"@name":name.encode(),"@tileset_name":name.encode(),"@autotile_names":[b""]*7,
                          "@panorama_name":b"","@fog_name":b"","@battleback_name":b""})
        slots[k]=len(palettes)
        palettes.append(obj)
        staged[game/"Graphics"/"Tilesets"/(name+".png")]=png
    subjects={"city":loads(outside["striaton"][0]),"yard":loads(outside["dreamyard"][0]),"gym":loads(inside["0"][0])}
    edges=[]
    for src, threshold, dst, arrival, face in contract["detached_commands"]:
        if "route" in (src,dst):
            continue
        m=subjects[src]
        events=m.attrs["@events"]
        event_id=len(events)+1
        dest=IDS[dst][1]
        page=event_page(warp=(dest,*arrival),touch=True)
        page.attrs["@list"][0].attrs["@parameters"][4]=face
        events[event_id]=ruby("RPG::Event",id=event_id,name=b"UN03 scratch door",
                              x=threshold[0],y=threshold[1],pages=[page])
        edges.append({b"source":IDS[src][1],b"event":event_id,b"threshold":list(threshold),
                      b"destination":dest,b"arrival":list(arrival),b"facing":face})
    for key,m in subjects.items():
        map_id=IDS[key][1]
        m.attrs["@tileset_id"]=slots["gym" if key=="gym" else "out"]
        infos[map_id]=ruby("RPG::MapInfo",name=("Unova QA: "+key).encode(),parent_id=0,
                           order=len(infos)+1,expanded=False,scroll_x=0,scroll_y=0)
        staged[data/f"Map{map_id:03d}.rxdata"]=serialize(m,EVENT_CLASSES)
    require(len(edges)==4 and len(infos)==210 and 4047 not in infos and 4040 not in infos, "wrong test circuit")
    staged[data/"blue-unova-un03-access.dat"]=serialize(edges)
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
        scripts.write_bytes(patch(originals[scripts],parts[0]+b"end\n"+Path(__file__).with_suffix(".rb").read_bytes()))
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
                                  stdout=f,stderr=subprocess.STDOUT,timeout=150,check=False).returncode
            note=profile/"proof.txt"
            if rc or not note.is_file():
                raise RuntimeError((profile/"log.txt").read_text(errors="replace")[-5000:])
            proof_lines=note.read_text().splitlines()
            require(len(proof_lines)==2 and proof_lines[0]==nonce and not any((profile/"saves").iterdir()),
                    "missing native proof or unexpected scratch save")
            steps=list(map(int,proof_lines[1].split(",")))
            require(len(steps)==4 and all(0<s<130 for s in steps),"incorrect crossings")
    finally:
        for p,original in originals.items():
            p.write_bytes(original)
        for p in changed:
            p.unlink()
    require({p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}==stock_maps,
            "stock maps changed")
    print("UNOVA_UN03_KANTO_CITY_DOORS_NATIVE_SCRATCH_OK",json.dumps({
        "engine_tested":True,"crossings":4,"steps":steps,"temporary_maps":3,"stock_maps_unchanged":207,
        "route2_north_active":False,"castle_active":False,"visual_approval":False,
        "archives_or_images_uploaded":0,"scratch_saves":0,"published":False},sort_keys=True))


if __name__=="__main__":
    run()
