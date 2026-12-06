"""Test the guarded passage from Route 3 into Nacrene in a disposable Windows engine."""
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
from un03_kanto_palette_inventory import PREFIX, TILESET_TABLE_SHA
from un03_kanto_corridor_draft import OUTSIDE_SHA, source_cases as corridor
from un04_route3_kanto_source import ROUTE_N_RESERVED, data_patch, proof as route3_source
from un04_wellspring_kanto_layout import (CAVES_SHA, SLOT, ENTRANCE, LANDING, ROUTE_N_IN,
                                         prove as wellspring)
from un01_ib02_original_art import walking
from un04_nacrene_kanto_outside import E,E_IN,ROUTE_W_IN,draw as draw_city,probe as prove_city
from un04_route3_kanto_source import ROUTE_W_RESERVED
from author_sinnoh_playable_j10 import build_rxdata
from generate_sinnoh_original_j10a import FENCE,FLOWERS,GRASS,LAMP,PATH,ROCK,TREE,WATER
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
    check=wellspring(archive,detached=sample)
    require(check["historical_route3_north_closed"] and check["events"]==0,
            "source baseline no longer closed")
    route3_source(archive,detached_output=sample)
    route=loads(sample["route3"])
    cave=loads(sample["wellspring"])
    evidence,outdoor_tiles=corridor(archive)
    data_patch(route,ROUTE_N_RESERVED,evidence["tiles"]["path"]["tile"],0,width=40,height=30)
    table=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Data/Tilesets.rxdata"],
                                  stderr=subprocess.PIPE,timeout=30)
    require(sha256(table).hexdigest()==TILESET_TABLE_SHA,"wrong cave palette table")
    cave_tiles=loads(table)[SLOT]
    require(prove_city(archive)["existing_route_unchanged"],"existing Route 3 exit already active")
    choices=evidence["tiles"]
    tokens={0:0,GRASS:choices["grass"]["tile"],PATH:choices["path"]["tile"],WATER:choices["water_barrier"]["tile"],
            TREE:choices["tree_barrier"]["tile"],FENCE:choices["fence_barrier"]["tile"],ROCK:choices["rock_barrier"]["tile"],
            LAMP:choices["trim_passable"]["tile"],FLOWERS:choices["flower_passable"]["tile"]}
    draft=draw_city()
    city=loads(build_rxdata({**draft,"tileset_id":1,"layers":[
        *[[tokens[n] for n in layer] for layer in draft["layers"][:2]],[0]*(draft["width"]*draft["height"])]},b""))
    data_patch(route,ROUTE_W_RESERVED,tokens[PATH],0,width=40,height=30)
    index, tiles, scripts = (data/n for n in ("MapInfos.rxdata","Tilesets.rxdata","Scripts.rxdata"))
    originals={p:p.read_bytes() for p in (index,tiles,scripts)}
    stock_maps={p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}
    infos=loads(originals[index])
    require(len(infos)==len(stock_maps)==207 and
            not ({4018,4040,4047,4066,4067,4048,4076,4078,4035}|set(range(4000,4007)))&infos.keys(), "unexpected map index")
    palettes=loads(originals[tiles])
    staged={}
    slots={}
    for k,frlg,filename,pin in (("out",outdoor_tiles,"Outside.png",OUTSIDE_SHA),
                                  ("cave",cave_tiles,"Caves.png",CAVES_SHA)):
        png=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Graphics/Tilesets/"+filename],
                                    stderr=subprocess.PIPE,timeout=35)
        require(sha256(png).hexdigest()==pin,"unexpected PNG bytes")
        name="BlueUnovaWellspringQA_"+k
        obj=deepcopy(frlg)
        obj.attrs.update({"@name":name.encode(),"@tileset_name":name.encode(),"@autotile_names":[b""]*7,
                          "@panorama_name":b"","@fog_name":b"","@battleback_name":b""})
        slots[k]=len(palettes)
        palettes.append(obj)
        staged[game/"Graphics"/"Tilesets"/(name+".png")]=png
    subjects={"route":(4048,route,"out"),"cave":(4076,cave,"cave"),"nacrene":(4035,city,"out")}
    pairs=(("route",1,ROUTE_N_RESERVED,"cave",LANDING,8),
           ("cave",1,ENTRANCE,"route",ROUTE_N_IN,2),
           ("route",3,ROUTE_W_RESERVED,"nacrene",E_IN,4),
           ("nacrene",1,E,"route",ROUTE_W_IN,6))
    for src,event,threshold,dst,landing,face in pairs:
        m=subjects[src][1]
        require(event not in m.attrs["@events"],"unexpected scratch event")
        page=event_page(warp=(subjects[dst][0],*landing),touch=True)
        transfer,end_command=page.attrs["@list"]
        transfer.attrs["@parameters"][4]=face
        if src=="route" and event==3:
            transfer.attrs["@indent"]=1
            page.attrs["@list"]=[command(111,12,b"BlueUnovaRoute3NacreneGate.open?"),transfer,command(412),end_command]
        m.attrs["@events"][event]=ruby("RPG::Event",id=event,name=b"UN04 QA story passage",
                                      x=threshold[0],y=threshold[1],pages=[page])
    route.attrs["@events"][2]=ruby("RPG::Event",id=2,name=b"UN04 QA Bianca and rescued child",
                                       x=16,y=13,pages=[event_page(script="BlueUnovaWellspringReturn.play",
                                                                  sprite="BlueUnovaQABiancaReturn")])
    staged[game/"Graphics"/"Characters"/"BlueUnovaQABiancaReturn.png"]=walking("Bianca")
    for name,(mid,m,slot) in subjects.items():
        m.attrs["@tileset_id"]=slots[slot]
        infos[mid]=ruby("RPG::MapInfo",name=("Unova QA: "+name).encode(),parent_id=0,
                        order=len(infos)+1,expanded=False,scroll_x=0,scroll_y=0)
        staged[data/f"Map{mid:03d}.rxdata"]=serialize(m,EVENT_CLASSES)
    require(len(infos)==210 and not ({4036,4037,4040,4044,4066}|set(range(4000,4007)))&infos.keys(),
            "wrong isolated map index")
    def to_ruby(v):
        if isinstance(v,str):
            return v.encode()
        if isinstance(v,list):
            return [to_ruby(i) for i in v]
        if isinstance(v,dict):
            return {to_ruby(k):to_ruby(i) for k,i in v.items()}
        return v
    staged[data/"blue-unova-return-registry.dat"]=serialize(to_ruby(json.loads(
        (ROOT/"site/public/data/regions.json").read_bytes())))
    staged[data/"blue-unova-return-regions.rb"]=(ROOT/"scripts/battle_polish/Regions.rb").read_bytes()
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
        modules=("un03_kanto_fennel_cut","un03_kanto_dreamyard_cut_event","un04_wellspring_return_event","un04_route3_nacrene_gate_event")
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
            require(proof_lines[1]=="4:3:3:1","wrong Nacrene gate receipt")
    finally:
        for p,original in originals.items():
            p.write_bytes(original)
        for p in changed:
            p.unlink()
    require({p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}==stock_maps,
            "stock maps changed")
    require(all(p.read_bytes()==raw for p,raw in originals.items()) and all(not p.exists() for p in staged),
            "scratch cleanup changed original tables or left files")
    print("UNOVA_UN04_NACRENE_WEST_GATE_NATIVE_SCRATCH_OK",json.dumps({
        "engine_tested":True,"crossings":4,"blocked_attempts":3,"reward_delta":3,"reward_gate_executed":True,
        "prior_battles_seeded_separately":True,"safe_return_without_flags":True,"pinwheel_open":False,
        "temporary_maps":[4048,4076,4035],"stock_maps_unchanged":207,"campaign_active":False,
        "castle_active":False,"archives_or_images_uploaded":0,"scratch_saves":0,"published":False},sort_keys=True))


if __name__=="__main__":
    run()
