"""Compose the first UN04 arc from the Route 3 rival to Hawes in a disposable Windows engine."""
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
    data_patch(route,(39,14),tokens[PATH],tokens[TREE],width=40,height=30)
    colors=museum_source(archive)["tiles"]
    mtokens={key:colors[role[0]]["tile"] for key,role in MUSEUM_ROLES.items()}
    mtokens[0]=0
    plan=layouts()["museum"]
    museum=loads(build_rxdata({**plan,"tileset_id":MUSEUM_SLOT,"layers":[
        *[[mtokens[n] for n in layer] for layer in plan["layers"][:2]],[0]*(M_W*M_H)]},b""))
    data_patch(museum,NORTH,colors["floor"]["tile"],colors["wall"]["tile"],width=M_W,height=M_H)
    museum_palette=loads(table)[MUSEUM_SLOT]
    index, tiles, scripts = (data/n for n in ("MapInfos.rxdata","Tilesets.rxdata","Scripts.rxdata"))
    originals={p:p.read_bytes() for p in (index,tiles,scripts)}
    stock_maps={p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}
    infos=loads(originals[index])
    require(len(infos)==len(stock_maps)==207 and
            not ({4018,4040,4047,4066,4067,4048,4076,4078,4035,4037}|set(range(4000,4007)))&infos.keys(), "unexpected map index")
    palettes=loads(originals[tiles])
    staged={}
    slots={}
    for k,frlg,filename,pin in (("out",outdoor_tiles,"Outside.png",OUTSIDE_SHA),
                                  ("cave",cave_tiles,"Caves.png",CAVES_SHA),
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
    subjects={"route":(4048,route,"out"),"cave":(4076,cave,"cave"),"city":(4035,city,"out"),
              "museum":(4037,museum,"museum")}
    pairs=(("route",1,ROUTE_N_RESERVED,"cave",LANDING,8,None),
           ("cave",1,ENTRANCE,"route",ROUTE_N_IN,2,None),
           ("route",4,ROUTE_W_RESERVED,"city",E_IN,4,b"BlueUnovaRoute3NacreneGate.open?"),
           ("city",1,E,"route",ROUTE_W_IN,6,None),
           ("city",3,(20,8),"museum",M_ARRIVAL,8,b"BlueUnovaNacreneHawes.museum_open?"),
           ("museum",1,SOUTH,"city",(20,9),2,None))
    for src,event,threshold,dst,landing,face,guard in pairs:
        m=subjects[src][1]
        require(event not in m.attrs["@events"],"unexpected composed event id")
        page=event_page(warp=(subjects[dst][0],*landing),touch=True)
        transfer,term=page.attrs["@list"]
        transfer.attrs["@parameters"][4]=face
        if guard:
            transfer.attrs["@indent"]=1
            page.attrs["@list"]=[command(111,12,guard),transfer,command(412),term]
        m.attrs["@events"][event]=ruby("RPG::Event",id=event,name=b"UN04 QA composed door",
            x=threshold[0],y=threshold[1],pages=[page])
    ROLES["ArcAPlasma"]=("394652","e2d8c6","6b7f91","b79878","273341","cap")
    actors=(("route",2,24,14,"Cheren","BlueUnovaRoute3Cheren.play"),
            ("route",3,16,13,"Bianca","BlueUnovaWellspringReturn.play"),
            ("cave",2,22,8,"ArcAPlasma","BlueUnovaUN04ArcA.plasma"),
            ("city",2,19,8,"N","BlueUnovaNacreneN.play"),
            ("museum",2,9,14,"Father","BlueUnovaNacreneHawes.play"))
    try:
        for area,eid,x,y,role,script in actors:
            name="BlueUnovaArcA"+role
            pg=event_page(script=script,sprite=name)
            staged[game/"Graphics"/"Characters"/(name+".png")]=walking(role)
            subjects[area][1].attrs["@events"][eid]=ruby("RPG::Event",id=eid,name=b"UN04 QA composed actor",
                                                        x=x,y=y,pages=[pg])
    finally:
        del ROLES["ArcAPlasma"]
    trainer_roles={"UNOVA_QA_KANTO_CHEREN_ROUTE3":"Cheren","UNOVA_QA_KANTO_WELLSPRING_CHEREN":"Cheren",
                   "UNOVA_QA_KANTO_WELLSPRING_CHEREN_back":"Cheren","UNOVA_QA_KANTO_NACRENE_N":"N"}
    for label,role in trainer_roles.items():
        staged[game/"Graphics"/"Trainers"/(label+".png")]=portrait(role)
    icon=Canvas(160,160,2)
    for x,y,w,h,color in ((25,23,30,44,"273341"),(30,18,20,18,"394652"),(34,31,12,12,"b79878"),
                          (26,48,28,25,"e2d8c6"),(37,54,6,6,"6b7f91")):
        icon.rect(x,y,w,h,color)
    staged[game/"Graphics"/"Trainers"/"UNOVA_QA_KANTO_WELLSPRING_PLASMA.png"]=icon.png()
    for name,(mid,m,slot) in subjects.items():
        m.attrs["@tileset_id"]=slots[slot]
        infos[mid]=ruby("RPG::MapInfo",name=("Unova QA: "+name).encode(),parent_id=0,
                        order=len(infos)+1,expanded=False,scroll_x=0,scroll_y=0)
        staged[data/f"Map{mid:03d}.rxdata"]=serialize(m,EVENT_CLASSES)
    require(len(infos)==211 and not ({4036,4040,4044,4066}|set(range(4000,4007)))&infos.keys(),
            "wrong isolated map index")
    def to_ruby(v):
        if isinstance(v,str):
            return v.encode()
        if isinstance(v,list):
            return [to_ruby(i) for i in v]
        if isinstance(v,dict):
            return {to_ruby(k):to_ruby(i) for k,i in v.items()}
        return v
    staged[data/"blue-unova-arc-a-registry.dat"]=serialize(to_ruby(json.loads(
        (ROOT/"site/public/data/regions.json").read_bytes())))
    staged[data/"blue-unova-arc-a-regions.rb"]=(ROOT/"scripts/battle_polish/Regions.rb").read_bytes()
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
        modules=("un03_kanto_fennel_cut","un03_kanto_dreamyard_cut_event","un03_fennel_followup","un04_route3_wellspring_contract","un04_route3_cheren_event",
                 "un04_wellspring_plasma_solo_event","un04_wellspring_plasma_partner_event",
                 "un04_wellspring_return_event","un04_route3_nacrene_gate_event","un04_nacrene_bw1_contract",
                 "un04_nacrene_n_event","un04_nacrene_hawes_event","un04_composed_arc_a_event")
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
                                  stdout=f,stderr=subprocess.STDOUT,timeout=420,check=False).returncode
            note=profile/"proof.txt"
            if rc or not note.is_file():
                detail=profile/"error.txt"
                raise RuntimeError((detail if detail.is_file() else profile/"log.txt").read_text(errors="replace")[-5000:])
            proof_lines=note.read_text().splitlines()
            require(len(proof_lines)==3 and proof_lines[0]==nonce and proof_lines[2] in ("0","1") and
                    len(list((profile/"saves").iterdir()))==int(proof_lines[2]),
                    "missing native proof or unexpected scratch save")
            require(proof_lines[1]=="4:6:3:6","wrong composed Arc A receipt")
    finally:
        for p,original in originals.items():
            p.write_bytes(original)
        for p in changed:
            p.unlink()
    require({p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}==stock_maps,
            "stock maps changed")
    require(all(p.read_bytes()==raw for p,raw in originals.items()) and all(not p.exists() for p in staged),
            "scratch cleanup changed original tables or left files")
    print("UNOVA_UN04_COMPOSED_ARC_A_NATIVE_SCRATCH_OK",json.dumps({
        "engine_tested":True,"real_wins":4,"crossings":6,"heal_ball_delta":3,"composed_new_marks":6,
        "only_pre_un04_trio_rescue_gear_and_starter_prepared":True,"temporary_maps":[4048,4076,4035,4037],
        "stock_maps_unchanged":207,"campaign_active":False,"castle_active":False,"archives_or_images_uploaded":0,
        "scratch_saves":int(proof_lines[2]),"published":False},sort_keys=True))


if __name__=="__main__":
    run()
