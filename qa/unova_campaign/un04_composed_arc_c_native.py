"""Compose the actual Castelia route from Skyarrow to Burgh and back in a disposable Windows engine."""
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
from un04_nacrene_kanto_outside import E,WEST_RESERVED,draw as draw_city
from un04_skyarrow_kanto_layout import WEST,EAST_IN,EAST_RESERVED,draw as draw_bridge
from un04_castelia_kanto_layout import E,ARRIVAL,draw as draw_city,probe as city_source
from author_sinnoh_playable_j10 import build_rxdata
from generate_sinnoh_original_j10a import FENCE,FLOWERS,GRASS,LAMP,PATH,ROCK,TREE,WATER
from un01_ib02_original_art import Canvas, ROLES, walking
from un01_ib02_original_art import Canvas, ROLES, portrait, walking
from un03_kanto_gym_source import GYM_SHA,GYM_SLOT
from un03_kanto_palette_inventory import TILESET_TABLE_SHA
from un04_castelia_kanto_gym_layout import PLATES,probe as gym_source
from un04_castelia_hideout_layout import INSIDE,INSIDE_EXIT,proof as hide_source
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
    require(not city_source(archive)["bridge_open"],"Castelia campaign access unexpectedly open")
    evidence,outdoor_tiles=corridor(archive)
    choices=evidence["tiles"]
    tokens={0:0,GRASS:choices["grass"]["tile"],PATH:choices["path"]["tile"],WATER:choices["water_barrier"]["tile"],
            TREE:choices["tree_barrier"]["tile"],FENCE:choices["fence_barrier"]["tile"],ROCK:choices["rock_barrier"]["tile"],
            LAMP:choices["trim_passable"]["tile"],FLOWERS:choices["flower_passable"]["tile"]}
    def compile_room(scene):
        return loads(build_rxdata({**scene,"tileset_id":1,"layers":[
            *[[tokens[n] for n in layer] for layer in scene["layers"][:2]],
            [0]*(scene["width"]*scene["height"])]},b""))
    plan=draw_bridge()
    bridge=compile_room(plan)
    data_patch(bridge,WEST,tokens[PATH],tokens[TREE],width=plan["width"],height=plan["height"])
    data_patch(bridge,EAST_RESERVED,tokens[PATH],0,width=plan["width"],height=plan["height"])
    maps={}
    hide_source(archive,detached=maps)
    city=loads(maps["city_hideout"])
    g={}
    gym_source(archive,detached=g)
    gym=loads(g["states"][0])
    table=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Data/Tilesets.rxdata"],
                                  stderr=subprocess.PIPE,timeout=30)
    require(sha256(table).hexdigest()==TILESET_TABLE_SHA,"wrong source gym palette table")
    gym_palette=loads(table)[GYM_SLOT]
    index, tiles, scripts = (data/n for n in ("MapInfos.rxdata","Tilesets.rxdata","Scripts.rxdata"))
    originals={p:p.read_bytes() for p in (index,tiles,scripts)}
    stock_maps={p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}
    infos=loads(originals[index])
    require(len(infos)==len(stock_maps)==207 and
            not ({4018,4040,4047,4066,4067,4048,4076,4078,4035,4044,4065,4010,4011}|set(range(4000,4007)))&infos.keys(), "unexpected map index")
    palettes=loads(originals[tiles])
    staged={}
    slots={}
    for k,frlg,filename,pin in (("out",outdoor_tiles,"Outside.png",OUTSIDE_SHA),("gym",gym_palette,"Gyms interior.png",GYM_SHA)):
        png=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Graphics/Tilesets/"+filename],
                                    stderr=subprocess.PIPE,timeout=35)
        require(sha256(png).hexdigest()==pin,"unexpected PNG bytes")
        name="BlueUnovaPinwheelQA_"+k
        obj=deepcopy(frlg)
        obj.attrs.update({"@name":name.encode(),"@tileset_name":name.encode(),"@autotile_names":[b""]*7,
                          "@panorama_name":b"","@fog_name":b"","@battleback_name":b""})
        slots[k]=len(palettes)
        palettes.append(obj)
        staged[game/"Graphics"/"Tilesets"/(name+".png")]=png
    subjects={"bridge":(4065,bridge,"out"),"city":(4010,city,"out"),"gym":(4011,gym,"gym")}
    pairs=(("bridge",1,EAST_RESERVED,"city",ARRIVAL,4,b"BlueUnovaCasteliaGate.open?"),
           ("city",1,E,"bridge",EAST_IN,4,None),
           ("city",2,(10,17),"gym",(15,46),8,b"BlueUnovaUN04ArcC.gym_open?"),
           ("city",6,(17,17),"city",INSIDE,8,b"BlueUnovaUN04ArcC.hideout_open?"),
           ("city",7,INSIDE_EXIT,"city",(18,17),2,None),
           ("gym",15,(15,47),"city",(11,17),2,None))
    for area,eid,pos,destination,landing,face,guard in pairs:
        page=event_page(warp=(subjects[destination][0],*landing),touch=True)
        transfer,term=page.attrs["@list"]
        transfer.attrs["@parameters"][4]=face
        if guard:
            transfer.attrs["@indent"]=1
            page.attrs["@list"]=[command(111,12,guard),transfer,command(412),term]
        subjects[area][1].attrs["@events"][eid]=ruby("RPG::Event",id=eid,name=b"UN04 QA composed City door",
            x=pos[0],y=pos[1],pages=[page])
    ROLES["ArcCGrunt"]=("394652","e2d8c6","6b7f91","b79878","273341","cap")
    actors=(("city",3,10,15,"Cheren","BlueUnovaCasteliaIntro.play(0)"),
            ("city",4,31,31,"Bianca","BlueUnovaUN04ArcC.pier"),
            ("city",5,17,15,"ArcCGrunt","BlueUnovaCasteliaRaid.play"),
            ("city",8,17,44,"Ghetsis","BlueUnovaCasteliaHideout.play(:rescue)"),
            ("gym",13,12,43,"N","BlueUnovaCasteliaHarlequins.challenge(:jack)"),
            ("gym",14,12,36,"N","BlueUnovaCasteliaHarlequins.challenge(:kerry)"),
            ("gym",16,15,3,"Cheren","BlueUnovaCasteliaBurgh.play"))
    try:
        for area,eid,x,y,role,script in actors:
            name="BlueUnovaArcC"+role
            pg=event_page(script=script,sprite=name)
            staged[game/"Graphics"/"Characters"/(name+".png")]=walking(role)
            subjects[area][1].attrs["@events"][eid]=ruby("RPG::Event",id=eid,name=b"UN04 QA composed actor",
                x=x,y=y,pages=[pg])
    finally:
        del ROLES["ArcCGrunt"]
    pg=event_page(script="BlueUnovaCasteliaHideout.play(:ball)",touch=True)
    city.attrs["@events"][9]=ruby("RPG::Event",id=9,name=b"UN04 QA floor Smoke Ball",x=23,y=49,pages=[pg])
    for gate_no,pair in enumerate(PLATES):
        for offset,((x,y),side) in enumerate(zip(pair,("left","right")),1):
            eid=2*gate_no+offset
            pg=event_page(script=f"BlueUnovaCasteliaHarlequins.switch({gate_no},:{side})",touch=True)
            gym.attrs["@events"][eid]=ruby("RPG::Event",id=eid,name=b"UN04 QA paired switch",x=x,y=y,pages=[pg])
    for label,role in (("HARLEQUIN","N"),("BURGH","Cheren")):
        staged[game/"Graphics"/"Trainers"/("UNOVA_QA_KANTO_CASTELIA_"+label+".png")]=portrait(role)
    icon=Canvas(160,160,2)
    for x,y,w,h,color in ((25,23,30,44,"273341"),(30,18,20,18,"394652"),(34,31,12,12,"b79878"),
                          (26,48,28,25,"e2d8c6"),(37,54,6,6,"6b7f91")):
        icon.rect(x,y,w,h,color)
    staged[game/"Graphics"/"Trainers"/"UNOVA_QA_KANTO_CASTELIA_GRUNT.png"]=icon.png()
    for name,(mid,m,slot) in subjects.items():
        m.attrs["@tileset_id"]=slots[slot]
        infos[mid]=ruby("RPG::MapInfo",name=("Unova QA: "+name).encode(),parent_id=0,
                        order=len(infos)+1,expanded=False,scroll_x=0,scroll_y=0)
        staged[data/f"Map{mid:03d}.rxdata"]=serialize(m,EVENT_CLASSES)
    require(len(infos)==210 and not ({4035,4036,4037,4040,4044,4048,4066}|set(range(4000,4007)))&infos.keys(),
            "wrong isolated map index")
    def to_ruby(v):
        if isinstance(v,str):
            return v.encode()
        if isinstance(v,list):
            return [to_ruby(i) for i in v]
        if isinstance(v,dict):
            return {to_ruby(k):to_ruby(i) for k,i in v.items()}
        return v
    staged[data/"blue-unova-arc-c-registry.dat"]=serialize(to_ruby(json.loads(
        (ROOT/"site/public/data/regions.json").read_bytes())))
    staged[data/"blue-unova-arc-c-regions.rb"]=(ROOT/"scripts/battle_polish/Regions.rb").read_bytes()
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
        modules=("un03_kanto_fennel_cut","un04_pinwheel_gate_event","un04_castelia_gate_event","un04_castelia_intro_event",
                 "un04_castelia_bw1_contract","un04_castelia_raid_event","un04_castelia_hideout_event",
                 "un04_castelia_switches_event","un04_castelia_harlequins_event","un04_castelia_burgh_event",
                 "un04_composed_arc_c_event")
        runtime=b"\n".join(Path(__file__).with_name(n+".rb").read_bytes() for n in modules)
        constants=f"\nBlueUnovaCasteliaSwitches.const_set(:GATE_TILE,{g['gate']})\n".encode("ascii")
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
                                  stdout=f,stderr=subprocess.STDOUT,timeout=560,check=False).returncode
            note=profile/"proof.txt"
            if rc or not note.is_file():
                detail=profile/"error.txt"
                raise RuntimeError((detail if detail.is_file() else profile/"log.txt").read_text(errors="replace")[-5000:])
            proof_lines=note.read_text().splitlines()
            require(len(proof_lines)==3 and proof_lines[0]==nonce and proof_lines[2] in ("0","1") and
                    len(list((profile/"saves").iterdir()))==int(proof_lines[2]),
                    "missing native proof or unexpected scratch save")
            require(proof_lines[1]=="6:6:1:24","wrong Castelia composed receipt")
    finally:
        for p,original in originals.items():
            p.write_bytes(original)
        for p in changed:
            p.unlink()
    require({p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}==stock_maps,
            "stock maps changed")
    require(all(p.read_bytes()==raw for p,raw in originals.items()) and all(not p.exists() for p in staged),
            "scratch cleanup changed original tables or left files")
    print("UNOVA_UN04_COMPOSED_ARC_C_NATIVE_SCRATCH_OK",json.dumps({
        "engine_tested":True,"real_wins":6,"crossings":6,"insect":1,"new_flags":24,
        "regional_emerald_delta":1,"actual_rescue_switches_and_items":True,"prior_pinwheel_prepared":True,
        "temporary_maps":[4065,4010,4011],"stock_maps_unchanged":207,"campaign_active":False,
        "castle_active":False,"archives_or_images_uploaded":0,"scratch_saves":int(proof_lines[2]),
        "published":False},sort_keys=True))


if __name__=="__main__":
    run()
