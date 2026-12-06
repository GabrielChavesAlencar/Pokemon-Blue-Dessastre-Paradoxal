"""Exercise Dreamyard Cut action, passages and persistence in the hosted scratch checkout."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
from tempfile import TemporaryDirectory

from source_inventory import ROOT, REGISTRY, loads, opening, require, source_json
from stage import serialize
from build_johto_events import EVENT_CLASSES, command, event_page, ruby
from author_sinnoh_playable_j10 import build_rxdata
from generate_sinnoh_original_j10a import BRIDGE,DOOR,FENCE,FLOWERS,GRASS,LAMP,PATH,PLANT,ROCK,TREE,WALL,WATER,walkable
from un02_route2_draft import CITY_LANDING,CITY_THRESHOLD,NORTH_CLOSED_EDGE,NORTH_STOP,SOUTH,SOUTH_LANDING,proposed_city_only,route_drawing
from un02_route2_passability import native_walkable,tile_path
from un03_striaton_dreamyard_preview import CITY_S,CITY_S_IN,route2_seam
from un01_rival_source import REVISION
from un01_ib02_original_art import Canvas, portrait
from un03_kanto_access_source import IDS
from un03_kanto_dreamyard_cut_source import source as cut_source
from un03_kanto_palette_inventory import PREFIX
from un03_kanto_gym_source import GYM_SHA, source_cases as gym_source
from un03_striaton_gym_floorplan import ENTRY, LEADER_TALK, ROOMS
from un03_kanto_corridor_draft import OUTSIDE_SHA, source_cases as corridor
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
    detached={}
    registry=source_json((ROOT/REGISTRY).read_bytes())["maps"]
    for key,mid in (*IDS.values(),("unova:bw:ns_castle",4040),("unova:bw:accumula_town",4005)):
        require(registry[key]["id"]==mid and registry[key]["owner"]=="unova" and
                registry[key]["state"]=="reserved","reserve scope changed")
    receipt=cut_source(archive,detached_output=detached)
    gym_cases={}
    _,gym_tiles=gym_source(archive,detached_output=gym_cases)
    outdoor_evidence,outdoor_tiles=corridor(archive)
    route=route_drawing()
    require(not walkable(route,*NORTH_CLOSED_EDGE),"baseline Route 2 opens north")
    paths=outdoor_evidence["tiles"]
    palette={
        0:0, GRASS:paths["grass"]["tile"], PATH:paths["path"]["tile"],
        WATER:paths["water_barrier"]["tile"], BRIDGE:paths["path"]["tile"],
        TREE:paths["tree_barrier"]["tile"], FENCE:paths["fence_barrier"]["tile"],
        ROCK:paths["rock_barrier"]["tile"], LAMP:paths["trim_passable"]["tile"],
        FLOWERS:paths["flower_passable"]["tile"], WALL:paths["wall_barrier"]["tile"],
        DOOR:paths["path"]["tile"], PLANT:paths["plant_barrier"]["tile"],
    }
    # Use only the legacy route's layout, translated to Kanto tiles for
    # this trial. Keep the historical Route 2 overlay unchanged.
    palette_spec=[None,outdoor_tiles]
    def marshal_route(draft):
        front=[draft["layers"][0],draft["layers"][1]]
        require(all(v in palette for layer in front for v in layer),"unmapped Kanto route cell")
        return loads(build_rxdata({**draft,"tileset_id":1,
            "layers":[*[list(map(palette.__getitem__,layer)) for layer in front],
                      [0]*(draft["width"]*draft["height"])]},b""))
    denied=marshal_route(route)
    require(all(native_walkable(denied,palette_spec,(x,y))==walkable(route,x,y)
                for y in range(route["height"]) for x in range(route["width"])),
            "Kanto palette changed historical Route 2 collision")
    proposed=marshal_route(route2_seam(route))
    require(not native_walkable(denied,palette_spec,NORTH_CLOSED_EDGE) and
            native_walkable(proposed,palette_spec,NORTH_CLOSED_EDGE) and
            tile_path(proposed,palette_spec,SOUTH_LANDING,NORTH_STOP)==37,
            "scratch Route 2 north approach invalid")
    accumula=marshal_route(proposed_city_only())
    require(not walkable(opening.accumula(),*CITY_THRESHOLD) and
            native_walkable(accumula,palette_spec,CITY_THRESHOLD) and
            tile_path(accumula,palette_spec,(20,15),CITY_LANDING) is not None,
            "invalid isolated Accumula north")

    index, tiles, scripts = (data/n for n in ("MapInfos.rxdata","Tilesets.rxdata","Scripts.rxdata"))
    originals={p:p.read_bytes() for p in (index,tiles,scripts)}
    stock_maps={p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}
    infos=loads(originals[index])
    require(len(infos)==len(stock_maps)==207 and
            not ({4018,4040,4047,4066,4067,4078}|set(range(4000,4007)))&infos.keys(), "unexpected map index")
    palettes=loads(originals[tiles])
    staged={}
    slots={}
    for k,frlg,filename,pin in (("out",outdoor_tiles,"Outside.png",OUTSIDE_SHA),("gym",gym_tiles,"Gyms interior.png",GYM_SHA)):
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
    subjects={"city":loads(detached["city"]),"yard":loads(detached["closed"]),"gym":loads(gym_cases["0"][0]),"route":proposed,"accumula":accumula}
    gym=subjects["gym"]
    city=subjects["city"]
    yard=subjects["yard"]
    commands=[
        (city,(35,10),event_page(warp=(4018,1,12),touch=True)),
        (yard,(0,12),event_page(warp=(4066,34,10),touch=True)),
        (city,(8,15),event_page(script="$blue_fennel_answers << BlueUnovaFennelCut.fennel_receive; $blue_gear_answers << BlueUnovaFennelFollowup.collect_c_gear",touch=True)),
        (yard,(17,12),event_page(script="$blue_cut_answers << BlueUnovaDreamyardCut.cut!($player.party[0])")),
    ]
    commands.append((yard,(26,12),event_page(
        script="$blue_rescue_returns << BlueUnovaDreamyardRescue.play")))
    door_in=event_page(warp=(4067,11,28),touch=True)
    door_in.attrs["@list"][0].attrs["@parameters"][4]=8
    commands.extend([(city,(22,7),door_in),
                     (gym,ENTRY,event_page(warp=(4066,22,8),touch=True))])
    for room in ROOMS:
        for xy in room.plates:
            commands.append((gym,xy,event_page(script="$blue_plates << BlueUnovaKantoGymEpisode.plate")))
    commands.append((gym,LEADER_TALK,event_page(script="$blue_gym_answers << BlueUnovaKantoGymEpisode.challenge")))
    def gate(dest,arrival,face,expression=None):
        p=event_page(warp=(dest,*arrival),touch=True)
        transfer,term=p.attrs["@list"]
        transfer.attrs["@parameters"][4]=face
        if expression is not None:
            transfer.attrs["@indent"]=1
            p.attrs["@list"]=[command(111,12,expression),transfer,command(412),term]
        return p
    commands.extend([
        (city,CITY_S,gate(4047,NORTH_STOP,2,b"BlueUnovaStriatonAccess.can_return?")),
        (proposed,NORTH_CLOSED_EDGE,gate(4066,CITY_S_IN,8,b"BlueUnovaStriatonAccess.can_enter?")),
        (proposed,(13,2),event_page(script="BlueUnovaRoute2Bianca.play")),
        (proposed,SOUTH,gate(4005,CITY_LANDING,2)),
        (accumula,CITY_THRESHOLD,gate(4047,SOUTH_LANDING,8,b"BlueUnovaRoute2Passage.unlocked?")),
        (accumula,(20,15),event_page(script="BlueUnovaFirstN.play")),
    ])
    for world, (x,y), page in commands:
        events=world.attrs["@events"]
        event_id=len(events)+1
        events[event_id]=ruby("RPG::Event",id=event_id,name=b"UN03 Fennel scratch marker",x=x,y=y,pages=[page])
    for k,m in subjects.items():
        n=4005 if k=="accumula" else IDS[k][1]
        m.attrs["@tileset_id"]=slots["gym" if k=="gym" else "out"]
        infos[n]=ruby("RPG::MapInfo",name=("Unova QA: "+k).encode(),parent_id=0,order=len(infos)+1,
                      expanded=False,scroll_x=0,scroll_y=0)
        staged[data/f"Map{n:03d}.rxdata"]=serialize(m,EVENT_CLASSES)
    require(len(infos)==212 and receipt["closed_bypass"] is False and 4047 in infos and 4040 not in infos,
            "wrong scratch profile")
    require(loads(detached["closed"]).attrs["@data"].data[20+(34*24+12*34+18)*2:][:2] ==
            (889).to_bytes(2,"little"), "scratch Cut artwork binding changed")
    def to_ruby(value):
        if isinstance(value,str):
            return value.encode()
        if isinstance(value,list):
            return [to_ruby(x) for x in value]
        if isinstance(value,dict):
            return {to_ruby(k):to_ruby(v) for k,v in value.items()}
        return value
    evidence=source_json((ROOT/"qa/unova_campaign/un03_bw1_exact_moves.json").read_bytes())
    require(evidence["version"]=="BW1_WHITE","invalid gym source")
    rows={}
    for row in evidence["rows"]:
        if row["battle"]=="GYM_1":
            rows[row["starter"]]=[row["actor"].capitalize(),"UNOVA_QA_"+row["actor"],
                                row["trainer_items"],[[p["species"],p["level"],p["moves"]] for p in row["party"]]]
    require(set(rows)=={"SNIVY","TEPIG","OSHAWOTT"} and rows["SNIVY"][0]=="Chili","BW1 gym mapping drift")
    staged[data/"blue-unova-striaton-leader-rows.dat"]=serialize(to_ruby(rows))
    staged[data/"blue-unova-fennel-registry.dat"]=serialize(to_ruby(json.loads(
        (ROOT/"site/public/data/regions.json").read_bytes())))
    staged[data/"blue-unova-fennel-regions.rb"]=(ROOT/"scripts/battle_polish/Regions.rb").read_bytes()
    # In-memory original QA silhouette, not copied from any BW2/stock actor.
    icon=Canvas(160,160,2)
    for x,y,w,h,color in ((25,23,30,44,"273341"),(30,18,20,18,"394652"),
                          (34,31,12,12,"b79878"),(26,48,28,25,"e2d8c6"),
                          (37,54,6,6,"6b7f91")):
        icon.rect(x,y,w,h,color)
    for label in ("PATRAT","PURRLOIN"):
        staged[game/"Graphics"/"Trainers"/("UNOVA_QA_PLASMA_"+label+".png")]=icon.png()
    staged[game/"Graphics"/"Trainers"/"UNOVA_QA_CHILI.png"]=icon.png()
    bianca=game/"Graphics"/"Trainers"/"UNOVAIAN_B1W1_BIANCA.png"
    if not bianca.exists():
        staged[bianca]=portrait("Bianca")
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
        scripts.write_bytes(patch(originals[scripts],parts[0]+b"end\n"+Path(__file__).with_name("un03_kanto_fennel_cut.rb").read_bytes()+b"\n"+Path(__file__).with_name("un03_kanto_dreamyard_cut_event.rb").read_bytes()+b"\n"+Path(__file__).with_name("un03_fennel_followup.rb").read_bytes()+b"\n"+Path(__file__).with_name("un03_dreamyard_rescue.rb").read_bytes()+b"\n"+b"\n".join(Path(__file__).with_name(n+".rb").read_bytes() for n in ("un02_bianca_scene","un02_starter_gift","un02_juniper_lab","un02_town_map","un02_route1_group","un02_capture_reward","un02_accumula_center","un02_plasma_speech","un02_n_first_battle","un02_route2_passability","un03_route2_bianca","un03_striaton_access_gate","un03_kanto_gym_episode"))+b"\n"+Path(__file__).with_suffix(".rb").read_bytes()))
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
                                  stdout=f,stderr=subprocess.STDOUT,timeout=390,check=False).returncode
            note=profile/"proof.txt"
            if rc or not note.is_file():
                details=[]
                for n in ("stage.txt","error.txt","log.txt"):
                    f=profile/n
                    if f.is_file():
                        details.append(n+": "+f.read_text(encoding="utf-8",errors="replace")[-4000:])
                raise RuntimeError(f"Game.exe exit {rc}: "+"\n".join(details))
            proof_lines=note.read_text().splitlines()
            require(len(proof_lines)==3 and proof_lines[0]==nonce and proof_lines[2] in {"0","1","2"},
                    "missing native proof or unverified scratch save")
            saves=list((profile/"saves").iterdir())
            scratch_count=int(proof_lines[2])
            require(len(saves)==scratch_count and all(p.is_file() and not p.is_symlink() for p in saves)
                    and proof_lines[1]=="N:1,Bianca:1,Trio:2:1,Patrat:2:1,Purrloin:2:1,HM01:1,C-Gear:1,transfers:10",
                    "incorrect Fennel/scratch autosave receipt")
    finally:
        for p,original in originals.items():
            p.write_bytes(original)
        for p in changed:
            p.unlink()
    require({p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}==stock_maps,
            "stock maps changed")
    print("UNOVA_UN03_ACCUMULA_TO_C_GEAR_FULL_NATIVE_SCRATCH_OK",json.dumps({
        "engine_tested":True,"crossings":10,"real_n_and_bianca_victories":2,"plasma_speech_seeded":True,"trio_native_decisions":[2,1],"trio_seeded":False,"native_gym_plates":[False,True,False,True],"gift_sequence":[False,True,False],"hm_count":1,
        "cut_action":[False,True,False],"actual_cut_event":True,"marshal_reload":True,
        "temporary_cgear_count":1,"real_rescue_battles":4,"rescue_seeded":False,"gear_no_network":True,"yard_entries":2,"yard_reentry_after_state_restore":1,"native_path_after_cut":[25,25],
        "temporary_maps":5,"stock_maps_unchanged":207,
        "existing_route2_north_active":False,"castle_active":False,"visual_approval":False,
        "archives_or_images_uploaded":0,"scratch_saves":scratch_count,"personal_saves":0,"published":False},sort_keys=True))


if __name__=="__main__":
    run()
