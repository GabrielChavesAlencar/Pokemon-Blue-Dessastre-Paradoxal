"""Test the museum theft and Burgh's plan in a disposable Windows engine."""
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
from author_sinnoh_playable_j10 import build_rxdata
from generate_sinnoh_original_j10a import FENCE,FLOWERS,GRASS,LAMP,PATH,ROCK,TREE,WATER
from un03_kanto_palette_inventory import PREFIX, TILESET_TABLE_SHA
from un03_kanto_corridor_draft import OUTSIDE_SHA, source_cases as corridor
from un03_striaton_dreamyard_passability import borders
from un04_nacrene_kanto_outside import E,MUSEUM_FRONT,draw as draw_city,probe as prove_city
from un04_nacrene_kanto_museum_gym_layout import (G_ARRIVAL,G_SOUTH,M_GYM_RETURN,M_ARRIVAL,NORTH,
                                                ROLES,SLOT,SOUTH,MUSEUM_PIN,layouts,probe as prove_inside)
from un04_route3_kanto_source import data_patch
from un01_ib02_original_art import walking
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
    city_report=prove_city(archive)
    inside_report=prove_inside(archive)
    require(city_report["events_installed"]==inside_report["events"]==0,"candidate events already mounted")
    evidence,outdoor=corridor(archive)
    table=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Data/Tilesets.rxdata"],
                                  stderr=subprocess.PIPE,timeout=30)
    require(sha256(table).hexdigest()==TILESET_TABLE_SHA,"wrong museum palette table")
    museum_tile=loads(table)[SLOT]
    choices=evidence["tiles"]
    ext={0:0,GRASS:choices["grass"]["tile"],PATH:choices["path"]["tile"],WATER:choices["water_barrier"]["tile"],
         TREE:choices["tree_barrier"]["tile"],FENCE:choices["fence_barrier"]["tile"],ROCK:choices["rock_barrier"]["tile"],
         LAMP:choices["trim_passable"]["tile"],FLOWERS:choices["flower_passable"]["tile"]}
    intr={key:inside_report["tiles"][role[0]]["tile"] for key,role in ROLES.items()}
    intr[0]=0
    def compile_map(scene,tokens,slot):
        w,h=scene["width"],scene["height"]
        return loads(build_rxdata({**scene,"tileset_id":slot,"layers":[
            *[[tokens[n] for n in layer] for layer in scene["layers"][:2]],[0]*(w*h)]},b""))
    draft=draw_city()
    city=compile_map(draft,ext,1)
    # The source proposal has an east opening, but this isolated test is not the Route 3 unlock.
    data_patch(city,E,ext[PATH],ext[TREE],width=draft["width"],height=draft["height"])
    require(not borders(city,[None,outdoor]),"outside exit opened in isolated city")
    interiors={key:compile_map(room,intr,SLOT) for key,room in layouts().items()}
    index, tiles, scripts = (data/n for n in ("MapInfos.rxdata","Tilesets.rxdata","Scripts.rxdata"))
    originals={p:p.read_bytes() for p in (index,tiles,scripts)}
    stock_maps={p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}
    infos=loads(originals[index])
    require(len(infos)==len(stock_maps)==207 and
            not ({4018,4040,4047,4066,4067,4048,4076,4078,4035,4036,4037}|set(range(4000,4007)))&infos.keys(), "unexpected map index")
    palettes=loads(originals[tiles])
    staged={}
    slots={}
    for k,frlg,filename,pin in (("out",outdoor,"Outside.png",OUTSIDE_SHA),
                                  ("museum",museum_tile,"Museum interior.png",MUSEUM_PIN)):
        png=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Graphics/Tilesets/"+filename],
                                    stderr=subprocess.PIPE,timeout=35)
        require(sha256(png).hexdigest()==pin,"unexpected PNG bytes")
        name="BlueUnovaNacreneQA_"+k
        obj=deepcopy(frlg)
        obj.attrs.update({"@name":name.encode(),"@tileset_name":name.encode(),"@autotile_names":[b""]*7,
                          "@panorama_name":b"","@fog_name":b"","@battleback_name":b""})
        slots[k]=len(palettes)
        palettes.append(obj)
        staged[game/"Graphics"/"Tilesets"/(name+".png")]=png
    subjects={"city":(4035,city,"out"),"museum":(4037,interiors["museum"],"museum")}
    pairs=(("city",1,MUSEUM_FRONT,"museum",M_ARRIVAL,8),("museum",1,SOUTH,"city",(20,9),2))
    for src,event,threshold,dst,landing,face in pairs:
        m=subjects[src][1]
        page=event_page(warp=(subjects[dst][0],*landing),touch=True)
        page.attrs["@list"][0].attrs["@parameters"][4]=face
        m.attrs["@events"][event]=ruby("RPG::Event",id=event,name=b"UN04 QA museum passage",
                                       x=threshold[0],y=threshold[1],pages=[page])
    cast=(("city",2,23,8,"Burgh","Cheren","BlueUnovaNacreneTheft.plan"),
          ("museum",3,15,14,"Theft","Father","BlueUnovaNacreneTheft.witness"))
    for area,event,x,y,name,role,script in cast:
        sprite="BlueUnovaNacreneQA"+name
        staged[game/"Graphics"/"Characters"/(sprite+".png")]=walking(role)
        subjects[area][1].attrs["@events"][event]=ruby("RPG::Event",id=event,name=("UN04 QA "+name).encode(),
            x=x,y=y,pages=[event_page(script=script,sprite=sprite)])
    display=event_page(script="nil")
    display.attrs["@graphic"].attrs["@tile_id"]=inside_report["tiles"]["display"]["tile"]
    subjects["museum"][1].attrs["@events"][4]=ruby("RPG::Event",id=4,name=b"UN04 QA dragon skull display marker",
        x=17,y=14,pages=[display])
    for name,(mid,m,slot) in subjects.items():
        m.attrs["@tileset_id"]=slots[slot]
        infos[mid]=ruby("RPG::MapInfo",name=("Unova QA: "+name).encode(),parent_id=0,
                        order=len(infos)+1,expanded=False,scroll_x=0,scroll_y=0)
        staged[data/f"Map{mid:03d}.rxdata"]=serialize(m,EVENT_CLASSES)
    require(len(infos)==209 and not ({4036,4040,4044,4048,4066,4076}|set(range(4000,4007)))&infos.keys(),
            "wrong isolated map index")
    def to_ruby(v):
        if isinstance(v,str):
            return v.encode()
        if isinstance(v,list):
            return [to_ruby(i) for i in v]
        if isinstance(v,dict):
            return {to_ruby(k):to_ruby(i) for k,i in v.items()}
        return v
    staged[data/"blue-unova-theft-registry.dat"]=serialize(to_ruby(json.loads(
        (ROOT/"site/public/data/regions.json").read_bytes())))
    staged[data/"blue-unova-theft-regions.rb"]=(ROOT/"scripts/battle_polish/Regions.rb").read_bytes()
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
        modules=("un03_kanto_fennel_cut","un03_kanto_dreamyard_cut_event","un04_nacrene_theft_event")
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
                                  stdout=f,stderr=subprocess.STDOUT,timeout=150,check=False).returncode
            note=profile/"proof.txt"
            if rc or not note.is_file():
                detail=profile/"error.txt"
                raise RuntimeError((detail if detail.is_file() else profile/"log.txt").read_text(errors="replace")[-5000:])
            proof_lines=note.read_text().splitlines()
            require(len(proof_lines)==2 and proof_lines[0]==nonce and not any((profile/"saves").iterdir()),
                    "missing native proof or unexpected scratch save")
            require(proof_lines[1]=="3:3:4:1","wrong Nacrene theft receipt")
    finally:
        for p,original in originals.items():
            p.write_bytes(original)
        for p in changed:
            p.unlink()
    require({p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}==stock_maps,
            "stock maps changed")
    require(all(p.read_bytes()==raw for p,raw in originals.items()) and all(not p.exists() for p in staged),
            "scratch cleanup changed original tables or left files")
    print("UNOVA_UN04_NACRENE_DRAGON_SKULL_THEFT_NATIVE_SCRATCH_OK",json.dumps({
        "engine_tested":True,"crossings":4,"blocked_attempts":3,"dialogue_lines":3,"exhibit_hidden_after_reentry":True,"lenora_outcome_prepared":True,"burgh_plan":True,"temporary_maps":[4035,4037],
        "stock_maps_unchanged":207,"route3_open":False,"pinwheel_open":False,"puzzle_or_battles_installed":False,
        "campaign_active":False,"castle_active":False,"archives_or_images_uploaded":0,"scratch_saves":0,
        "published":False},sort_keys=True))


if __name__=="__main__":
    run()
