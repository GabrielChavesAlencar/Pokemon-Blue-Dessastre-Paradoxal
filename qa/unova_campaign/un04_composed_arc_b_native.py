"""Compose the UN04 arc from Hawes through Lenora and the Pinwheel restitution in a disposable Windows engine."""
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
from un01_ib02_original_art import Canvas, ROLES, portrait, walking
from un04_nacrene_kanto_museum_gym_layout import (M_ARRIVAL,M_H,MUSEUM_PIN,NORTH,ROLES as MUSEUM_ROLES,
                                                SLOT as MUSEUM_SLOT,SOUTH,W as M_W,layouts,probe as museum_source)
from un04_nacrene_kanto_outside import E,E_IN,ROUTE_W_IN,draw as draw_city,probe as prove_city
from un04_route3_kanto_source import ROUTE_W_RESERVED
from author_sinnoh_playable_j10 import build_rxdata
from generate_sinnoh_original_j10a import FENCE,FLOWERS,GRASS,LAMP,PATH,ROCK,TREE,WATER
from un04_nacrene_library_gate_layout import CONTROLS,check as library_source
from un04_pinwheel_kanto_layout import GRUNTS,E as FOREST_E,E_IN as FOREST_IN,probe as forest_source
from un04_nacrene_kanto_outside import WEST_RESERVED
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
    floors={}
    library_source(archive,detached=floors)
    gym=loads(floors["closed"])
    areas={}
    forest_source(archive,detached=areas)
    forest=loads(areas["pinwheel_closed"])
    evidence,outdoor_tiles=corridor(archive)
    table=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Data/Tilesets.rxdata"],
                                  stderr=subprocess.PIPE,timeout=30)
    require(sha256(table).hexdigest()==TILESET_TABLE_SHA,"wrong donor tile table")
    require(prove_city(archive)["existing_route_unchanged"],"existing Route 3 exit already active")
    choices=evidence["tiles"]
    tokens={0:0,GRASS:choices["grass"]["tile"],PATH:choices["path"]["tile"],WATER:choices["water_barrier"]["tile"],
            TREE:choices["tree_barrier"]["tile"],FENCE:choices["fence_barrier"]["tile"],ROCK:choices["rock_barrier"]["tile"],
            LAMP:choices["trim_passable"]["tile"],FLOWERS:choices["flower_passable"]["tile"]}
    draft=draw_city()
    city=loads(build_rxdata({**draft,"tileset_id":1,"layers":[
        *[[tokens[n] for n in layer] for layer in draft["layers"][:2]],[0]*(draft["width"]*draft["height"])]},b""))
    data_patch(city,E,tokens[PATH],tokens[TREE],width=draft["width"],height=draft["height"])
    data_patch(city,WEST_RESERVED,tokens[PATH],0,width=draft["width"],height=draft["height"])
    colors=museum_source(archive)["tiles"]
    mtokens={key:colors[role[0]]["tile"] for key,role in MUSEUM_ROLES.items()}
    mtokens[0]=0
    plan=layouts()["museum"]
    museum=loads(build_rxdata({**plan,"tileset_id":MUSEUM_SLOT,"layers":[
        *[[mtokens[n] for n in layer] for layer in plan["layers"][:2]],[0]*(M_W*M_H)]},b""))
    museum_palette=loads(table)[MUSEUM_SLOT]
    index, tiles, scripts = (data/n for n in ("MapInfos.rxdata","Tilesets.rxdata","Scripts.rxdata"))
    originals={p:p.read_bytes() for p in (index,tiles,scripts)}
    stock_maps={p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}
    infos=loads(originals[index])
    require(len(infos)==len(stock_maps)==207 and
            not ({4018,4040,4047,4066,4067,4048,4076,4078,4035,4037,4036,4044}|set(range(4000,4007)))&infos.keys(), "unexpected map index")
    palettes=loads(originals[tiles])
    staged={}
    slots={}
    for k,frlg,filename,pin in (("out",outdoor_tiles,"Outside.png",OUTSIDE_SHA),
                                  ("museum",museum_palette,"Museum interior.png",MUSEUM_PIN)):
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
    subjects={"gym":(4036,gym,"museum"),"forest":(4044,forest,"out"),"city":(4035,city,"out"),
              "museum":(4037,museum,"museum")}
    pairs=(("museum",1,SOUTH,"city",(20,9),2,None),
           ("museum",2,NORTH,"gym",(15,26),8,b"BlueUnovaNacreneHawes.library_open?"),
           ("gym",9,(15,27),"museum",(15,1),2,None),
           ("city",1,(20,8),"museum",M_ARRIVAL,8,b"BlueUnovaNacreneHawes.museum_open?"),
           ("city",3,WEST_RESERVED,"forest",FOREST_IN,4,None),
           ("forest",1,FOREST_E,"city",(1,17),6,None))
    for area,eid,pos,dest,landing,face,guard in pairs:
        page=event_page(warp=(subjects[dest][0],*landing),touch=True)
        transfer,term=page.attrs["@list"]
        transfer.attrs["@parameters"][4]=face
        if guard:
            transfer.attrs["@indent"]=1
            page.attrs["@list"]=[command(111,12,guard),transfer,command(412),term]
        subjects[area][1].attrs["@events"][eid]=ruby("RPG::Event",id=eid,name=b"UN04 QA Arc B door",
            x=pos[0],y=pos[1],pages=[page])
    roles={"carter_win":"N","satomi_win":"Juniper","lydia_win":"Bianca"}
    for i,(step,(x,y)) in enumerate(CONTROLS.items(),1):
        role=roles.get(step)
        sprite="BlueUnovaArcB"+role if role else ""
        if role:
            staged[game/"Graphics"/"Characters"/(sprite+".png")]=walking(role)
        page=event_page(script=f"BlueUnovaNacreneLibrary.play(:{step})",sprite=sprite)
        if not role:
            page.attrs["@graphic"].attrs["@tile_id"]=floors["shelf_tile"]
        gym.attrs["@events"][i]=ruby("RPG::Event",id=i,name=b"UN04 QA Arc B library",x=x,y=y-1,pages=[page])
    ROLES["ArcBPlasma"]=("394652","e2d8c6","6b7f91","b79878","273341","cap")
    cast=[("gym",10,15,5,"Mom","BlueUnovaNacreneLenora.play"),
          ("museum",3,15,14,"ArcBPlasma","BlueUnovaNacreneTheft.witness"),
          ("city",2,23,8,"Cheren","BlueUnovaNacreneTheft.plan"),
          ("forest",6,10,7,"Ghetsis","BlueUnovaPinwheelSkull.play(1)"),
          ("forest",7,12,7,"Mom","BlueUnovaPinwheelSkull.play(2)")]
    for i,(x,y) in enumerate(GRUNTS):
        handler="BlueUnovaUN04ArcB.last_grunt" if i==3 else f"BlueUnovaPinwheelGrunts.play({i})"
        cast.append(("forest",i+2,x,y-1,"ArcBPlasma",handler))
    try:
        for area,eid,x,y,role,script in cast:
            sprite="BlueUnovaArcB"+role
            staged[game/"Graphics"/"Characters"/(sprite+".png")]=walking(role)
            page=event_page(script=script,sprite=sprite)
            subjects[area][1].attrs["@events"][eid]=ruby("RPG::Event",id=eid,name=b"UN04 QA Arc B actor",x=x,y=y,pages=[page])
    finally:
        del ROLES["ArcBPlasma"]
    display=event_page(script="nil")
    display.attrs["@graphic"].attrs["@tile_id"]=colors["display"]["tile"]
    museum.attrs["@events"][4]=ruby("RPG::Event",id=4,name=b"UN04 QA Skull display",x=17,y=14,pages=[display])
    for label,role in (("LIBRARY_CARTER","N"),("LIBRARY_SATOMI","Bianca"),("LIBRARY_LYDIA","Bianca"),("NACRENE_LENORA","Bianca")):
        staged[game/"Graphics"/"Trainers"/("UNOVA_QA_KANTO_"+label+".png")]=portrait(role)
    icon=Canvas(160,160,2)
    for x,y,w,h,color in ((25,23,30,44,"273341"),(30,18,20,18,"394652"),(34,31,12,12,"b79878"),
                          (26,48,28,25,"e2d8c6"),(37,54,6,6,"6b7f91")):
        icon.rect(x,y,w,h,color)
    staged[game/"Graphics"/"Trainers"/"UNOVA_QA_KANTO_PINWHEEL_GRUNT.png"]=icon.png()
    for name,(mid,m,slot) in subjects.items():
        m.attrs["@tileset_id"]=slots[slot]
        infos[mid]=ruby("RPG::MapInfo",name=("Unova QA: "+name).encode(),parent_id=0,
                        order=len(infos)+1,expanded=False,scroll_x=0,scroll_y=0)
        staged[data/f"Map{mid:03d}.rxdata"]=serialize(m,EVENT_CLASSES)
    require(len(infos)==211 and not ({4040,4048,4065,4066,4076}|set(range(4000,4007)))&infos.keys(),
            "wrong isolated map index")
    def to_ruby(v):
        if isinstance(v,str):
            return v.encode()
        if isinstance(v,list):
            return [to_ruby(i) for i in v]
        if isinstance(v,dict):
            return {to_ruby(k):to_ruby(i) for k,i in v.items()}
        return v
    staged[data/"blue-unova-arc-b-registry.dat"]=serialize(to_ruby(json.loads(
        (ROOT/"site/public/data/regions.json").read_bytes())))
    staged[data/"blue-unova-arc-b-regions.rb"]=(ROOT/"scripts/battle_polish/Regions.rb").read_bytes()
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
        modules=("un03_kanto_fennel_cut","un04_nacrene_bw1_contract","un04_nacrene_hawes_event",
                 "un04_nacrene_library_event","un04_nacrene_lenora_event","un04_nacrene_theft_event",
                 "un04_pinwheel_gate_event","un04_pinwheel_bw1_contract","un04_pinwheel_grunts_event",
                 "un04_pinwheel_skull_event","un04_composed_arc_b_event")
        runtime=b"\n".join(Path(__file__).with_name(n+".rb").read_bytes() for n in modules)
        constants=(f"\nBlueUnovaNacreneLibrary.const_set(:SHELF_TILE,{floors['shelf_tile']})"
                   f"\nBlueUnovaPinwheelGate.const_set(:BLOCK_TILE,{tokens[TREE]})\n").encode("ascii")
        scripts.write_bytes(patch(originals[scripts],parts[0]+b"end\n"+runtime+constants+Path(__file__).with_suffix(".rb").read_bytes()))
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
                                  stdout=f,stderr=subprocess.STDOUT,timeout=640,check=False).returncode
            note=profile/"proof.txt"
            if rc or not note.is_file():
                detail=profile/"error.txt"
                raise RuntimeError((detail if detail.is_file() else profile/"log.txt").read_text(errors="replace")[-5000:])
            proof_lines=note.read_text().splitlines()
            require(len(proof_lines)==3 and proof_lines[0]==nonce and proof_lines[2] in ("0","1") and
                    len(list((profile/"saves").iterdir()))==int(proof_lines[2]),
                    "missing native proof or unexpected scratch save")
            require(proof_lines[1]=="8:6:1:19","wrong composed Arc B receipt")
    finally:
        for p,original in originals.items():
            p.write_bytes(original)
        for p in changed:
            p.unlink()
    require({p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}==stock_maps,
            "stock maps changed")
    require(all(p.read_bytes()==raw for p,raw in originals.items()) and all(not p.exists() for p in staged),
            "scratch cleanup changed original tables or left files")
    print("UNOVA_UN04_COMPOSED_ARC_B_NATIVE_SCRATCH_OK",json.dumps({
        "engine_tested":True,"real_wins":8,"crossings":6,"basic":1,"new_flags":19,"regional_emerald_delta":1,
        "actual_library_theft_forest_and_return":True,"only_prior_n_hawes_and_trio_prepared":True,
        "temporary_maps":[4035,4036,4037,4044],"stock_maps_unchanged":207,"campaign_active":False,
        "castle_active":False,"archives_or_images_uploaded":0,"scratch_saves":int(proof_lines[2]),
        "published":False},sort_keys=True))


if __name__=="__main__":
    run()
