"""Test the gated Route 2 / Striaton passage on an isolated Kanto-only fixture."""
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
from un01_ib02_original_art import portrait
from un03_kanto_access_source import IDS as STAGED_IDS

IDS={**STAGED_IDS,"accumula":("unova:bw:accumula_town",4005)}
from un03_kanto_palette_inventory import PREFIX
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
    refs=source_json((ROOT/REGISTRY).read_bytes())["maps"]
    for key,expected in (IDS["accumula"],IDS["route"],IDS["city"]):
        require(refs[key]["id"]==expected and refs[key]["owner"]=="unova" and refs[key]["state"]=="reserved",
                "wrong reserved identity")
    shape={}
    evidence,outdoor_tiles=corridor(archive,detached_output=shape)
    route=route_drawing()
    require(not walkable(route,*NORTH_CLOSED_EDGE),"baseline Route 2 opens north")
    paths=evidence["tiles"]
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
    index, tiles, scripts = (data/n for n in ("MapInfos.rxdata","Tilesets.rxdata","Scripts.rxdata"))
    originals={p:p.read_bytes() for p in (index,tiles,scripts)}
    stock_maps={p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}
    infos=loads(originals[index])
    require(len(infos)==len(stock_maps)==207 and
            not ({4018,4040,4047,4066,4067,4078}|set(range(4000,4007)))&infos.keys(), "unexpected map index")
    palettes=loads(originals[tiles])
    staged={}
    slots={}
    for k,frlg,filename,pin in (("out", outdoor_tiles,"Outside.png",OUTSIDE_SHA),):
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
    accumula=marshal_route(proposed_city_only())
    require(not walkable(opening.accumula(),*CITY_THRESHOLD) and
            native_walkable(accumula,palette_spec,CITY_THRESHOLD) and
            tile_path(accumula,palette_spec,(20,15),CITY_LANDING) is not None and
            4005 not in infos, "historical Accumula or trial north approach changed")
    subjects={"city":loads(shape["striaton"][0]),"route":proposed,"accumula":accumula}
    edges=(("route",NORTH_CLOSED_EDGE,"city",CITY_S_IN,8,b"BlueUnovaStriatonAccess.can_enter?"),
           ("city",CITY_S,"route",NORTH_STOP,2,b"BlueUnovaStriatonAccess.can_return?"))
    for src,threshold,dst,landing,face,guard in edges:
        page=event_page(warp=(IDS[dst][1],*landing),touch=True)
        transfer,terminator=page.attrs["@list"]
        transfer.attrs["@parameters"][4]=face
        transfer.attrs["@indent"]=1
        page.attrs["@list"]=[command(111,12,guard), transfer, command(412), terminator]
        subjects[src].attrs["@events"][1]=ruby("RPG::Event",id=1,name=b"UN03 scratch Route 2",
                                    x=threshold[0],y=threshold[1],pages=[page])
    route=subjects["route"]
    require(native_walkable(route,palette_spec,(13,2)),"Bianca approach is blocked")
    page=event_page(script="BlueUnovaRoute2Bianca.play")
    route.attrs["@events"][2]=ruby("RPG::Event",id=2,name=b"UN03 scratch Bianca action",
                                  x=13,y=2,pages=[page])
    before=event_page(warp=(4047,*SOUTH_LANDING),touch=True)
    t0,t1=before.attrs["@list"]
    t0.attrs["@parameters"][4]=8
    t0.attrs["@indent"]=1
    before.attrs["@list"]=[command(111,12,b"BlueUnovaRoute2Passage.unlocked?"),t0,command(412),t1]
    accumula.attrs["@events"][1]=ruby("RPG::Event",id=1,name=b"UN03 scratch Accumula north",
                                      x=CITY_THRESHOLD[0],y=CITY_THRESHOLD[1],pages=[before])
    accumula.attrs["@events"][2]=ruby("RPG::Event",id=2,name=b"UN03 scratch N action",
                                      x=20,y=15,pages=[event_page(script="BlueUnovaFirstN.play")])
    south=event_page(warp=(4005,*CITY_LANDING),touch=True)
    route.attrs["@events"][3]=ruby("RPG::Event",id=3,name=b"UN03 scratch Route 2 south",
                                   x=SOUTH[0],y=SOUTH[1],pages=[south])
    for key,m in subjects.items():
        map_id=IDS[key][1]
        m.attrs["@tileset_id"]=slots["out"]
        infos[map_id]=ruby("RPG::MapInfo",name=("Unova QA: "+key).encode(),parent_id=0,
                           order=len(infos)+1,expanded=False,scroll_x=0,scroll_y=0)
        staged[data/f"Map{map_id:03d}.rxdata"]=serialize(m,EVENT_CLASSES)
    require(len(infos)==210 and 4040 not in infos and 4067 not in infos,"wrong Route 2 test index")
    portrait_path=game/"Graphics"/"Trainers"/"UNOVAIAN_B1W1_BIANCA.png"
    if not portrait_path.exists():
        staged[portrait_path]=portrait("Bianca")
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
        modules=("un02_bianca_scene","un02_juniper_lab","un02_town_map","un02_route1_group",
                 "un02_capture_reward","un02_accumula_center","un02_plasma_speech",
                 "un02_n_first_battle","un02_starter_gift","un02_route2_passability","un03_route2_bianca","un03_striaton_access_gate")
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
                details=[]
                for label in ("stage.txt","error.txt","log.txt"):
                    f=profile/label
                    if f.is_file():
                        details.append(label+": "+f.read_text(encoding="utf-8",errors="replace")[-3800:])
                raise RuntimeError(f"Game.exe exit {rc}: "+"\n".join(details))
            proof_lines=note.read_text().splitlines()
            require(len(proof_lines)==2 and proof_lines[0]==nonce and not any((profile/"saves").iterdir()),
                    "missing native proof or unexpected scratch save")
            require(proof_lines[1]=="2:1:2:1:4:2","wrong entrance/escape receipt")
    finally:
        for p,original in originals.items():
            p.write_bytes(original)
        for p in changed:
            p.unlink()
    require({p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}==stock_maps,
            "stock maps changed")
    print("UNOVA_UN03_N_BIANCA_WINS_STRIATON_CIRCUIT_NATIVE_SCRATCH_OK",json.dumps({
        "engine_tested":True,"crossings":4,"blocked_attempts":2,"bianca_native_decisions":[2,1],
        "n_native_decisions":[2,1],"temporary_maps":3,"stock_maps_unchanged":207,
        "prior_n_win_seeded_in_scratch":False,"bianca_win_seeded":False,"plasma_speech_seeded_in_scratch":True,"existing_route2_north_active":False,"castle_active":False,"visual_approval":False,
        "archives_or_images_uploaded":0,"scratch_saves":0,"published":False},sort_keys=True))


if __name__=="__main__":
    run()
