"""First Elite hall native routes without battles, Alder or N's Castle."""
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
from un03_kanto_palette_inventory import PREFIX,TILESET_TABLE_SHA
from un08_elite_neutral_landings import probe as storage_source
from un03_kanto_gym_source import GYM_SHA as TOWER_SHA,GYM_SLOT as TOWER_SLOT
from un07_league_plaza_layout import HALL,probe as plaza_source
from un03_kanto_corridor_draft import OUTSIDE_SHA,source_cases as outside_source
from struct import pack_into,unpack_from
from un01_ib02_original_art import portrait,walking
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
    packed={}
    aud=storage_source(archive,detached=packed)
    require(not aud["doors_installed"] and not aud["trainer_active"],"wrong isolated Elite halls source")
    storage=loads(packed["elite_hub_chambers"])
    src_table=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Data/Tilesets.rxdata"],
                                      stderr=subprocess.PIPE,timeout=30)
    require(sha256(src_table).hexdigest()==TILESET_TABLE_SHA,"wrong Kanto cave collision table")
    palette=loads(src_table)[TOWER_SLOT]
    index, tiles, scripts = (data/n for n in ("MapInfos.rxdata","Tilesets.rxdata","Scripts.rxdata"))
    originals={p:p.read_bytes() for p in (index,tiles,scripts)}
    stock_maps={p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}
    infos=loads(originals[index])
    require(len(infos)==len(stock_maps)==207 and
            not ({4017,4024,4025,4033,4034,4040,4041,4042,4045,4053,4055,4068}|set(range(4000,4007)))&infos.keys(), "unexpected map index")
    palettes=loads(originals[tiles])
    staged={}
    png=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Graphics/Tilesets/Gyms interior.png"],
                                stderr=subprocess.PIPE,timeout=35)
    require(sha256(png).hexdigest()==TOWER_SHA,"unexpected PNG bytes")
    name="BlueUnovaEliteFirstHallQA"
    palette=deepcopy(palette)
    palette.attrs.update({"@name":name.encode(),"@tileset_name":name.encode(),"@autotile_names":[b""]*7,
                          "@panorama_name":b"","@fog_name":b"","@battleback_name":b""})
    storage.attrs["@tileset_id"]=len(palettes)
    palettes.append(palette)
    staged[game/"Graphics"/"Tilesets"/(name+".png")]=png
    require(not storage.attrs["@events"],"unexpected Cold Storage event")
    other_maps={}
    require(not plaza_source(archive,detached=other_maps)["victory_road_connected"],"League already has a portal")
    plaza=loads(other_maps["league_plaza"])
    _,outside=outside_source(archive)
    outside=deepcopy(outside)
    blob=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Graphics/Tilesets/Outside.png"],
                                 stderr=subprocess.PIPE,timeout=35)
    require(sha256(blob).hexdigest()==OUTSIDE_SHA,"unexpected Kanto outside source")
    title="BlueUnovaLeagueNeutralQA"
    outside.attrs.update({"@name":title.encode(),"@tileset_name":title.encode(),"@autotile_names":[b""]*7,
        "@panorama_name":b"","@fog_name":b"","@battleback_name":b""})
    plaza.attrs["@tileset_id"]=len(palettes)
    palettes.append(outside)
    staged[game/"Graphics"/"Tilesets"/(title+".png")]=blob
    def porch(world,point,inside):
        table=world.attrs["@data"]
        buf=bytearray(table.data)
        _,w,h,depth,count=unpack_from("<5I",buf)
        require(depth==3 and count==w*h*3,"wrong League porch table")
        x,y=point
        u,v=inside
        base=unpack_from("<H",buf,20+2*(v*w+u))[0]
        for layer,t in enumerate((base,0,0)):
            pack_into("<H",buf,20+2*(layer*w*h+y*w+x),t)
        table.data=bytes(buf)
    porch(plaza,HALL,(19,6))
    def mount(world,eid,pos,to,arrival,facing,guard=None,script=None):
        page=event_page(warp=(to,*arrival),touch=True)
        move=command(201,0,to,*arrival,facing,0)
        if guard:
            move.attrs["@indent"]=1
            page.attrs["@list"]=[command(111,12,guard),move,command(412),command(0)]
        elif script:
            page.attrs["@list"]=[command(355,script),move,command(0)]
        else:
            page.attrs["@list"]=[move,command(0)]
        world.attrs["@events"][eid]=ruby("RPG::Event",id=eid,name=b"UN08 neutral local Elite door",
            x=pos[0],y=pos[1],pages=[page])
    mount(plaza,1,HALL,4022,(30,52),8,b"BlueUnovaFirstEliteHallQA.enter?")
    mount(storage,1,(30,54),4045,(19,6),2,script=b"BlueUnovaFirstEliteHallQA.leave")
    specs=(((24,39),(7,17),(6,18),(24,40)),((28,39),(26,18),(25,19),(28,40)),
           ((32,39),(48,19),(47,20),(32,40)),((36,39),(48,46),(47,47),(36,40)))
    for i,(door,inside,back,hub) in enumerate(specs):
        mount(storage,2+i,door,4022,inside,8)
        mount(storage,6+i,back,4022,hub,2)
    for eid,x,y,name,donor in (
        (10,12,6,"SHAUNTAL","Bianca"),(11,34,6,"GRIMSLEY","N"),
        (12,56,7,"CAITLIN","Juniper"),(13,56,33,"MARSHAL","Father")
    ):
        key="BlueUnovaElite"+name.title()+"QA"
        staged[game/"Graphics"/"Characters"/(key+".png")]=walking(donor)
        staged[game/"Graphics"/"Trainers"/("UNOVA_QA_KANTO_"+name+".png")]=portrait(donor)
        page=event_page(script="BlueUnovaFirstEliteFightQA.play('"+name+"')",sprite=key)
        storage.attrs["@events"][eid]=ruby("RPG::Event",id=eid,name=b"UN08 first BW1 Elite opponent",
            x=x,y=y,pages=[page])
    emblem=event_page(script="BlueUnovaFirstEliteFightQA.handoff",touch=True)
    storage.attrs["@events"][14]=ruby("RPG::Event",id=14,name=b"UN08 verified four-win checkpoint without a Castle portal",
        x=30,y=38,pages=[emblem])
    def to_ruby(v):
        if isinstance(v,str):
            return v.encode()
        if isinstance(v,list):
            return [to_ruby(i) for i in v]
        if isinstance(v,dict):
            return {to_ruby(k):to_ruby(i) for k,i in v.items()}
        return v
    staged[data/"blue-unova-elite-first-hall-registry.dat"]=serialize(to_ruby(json.loads(
        (ROOT/"site/public/data/regions.json").read_bytes())))
    staged[data/"blue-unova-elite-first-hall-regions.rb"]=(ROOT/"scripts/battle_polish/Regions.rb").read_bytes()
    for mid,world in ((4022,storage),(4045,plaza)):
        infos[mid]=ruby("RPG::MapInfo",name=b"Unova QA Victory Road stairs",parent_id=0,
                        order=len(infos)+1,expanded=False,scroll_x=0,scroll_y=0)
        staged[data/f"Map{mid}.rxdata"]=serialize(world,EVENT_CLASSES)
    require(len(infos)==209 and not ({4012,4014,4025,4033,4034,4040,4041,4053,4055,4068,4069}|set(range(4000,4007)))&infos.keys(),
            "wrong isolated map index")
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
        modules=("un03_kanto_fennel_cut","un08_elite_first_attempt_contract","un08_first_elite_bw1_rosters")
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
                                  stdout=f,stderr=subprocess.STDOUT,timeout=720,check=False).returncode
            note=profile/"proof.txt"
            if rc or not note.is_file():
                detail=profile/"error.txt"
                raise RuntimeError((detail if detail.is_file() else profile/"log.txt").read_text(errors="replace")[-5000:])
            proof_lines=note.read_text().splitlines()
            scratch=len(list((profile/"saves").iterdir()))
            require(len(proof_lines)==2 and proof_lines[0]==nonce and {p.name for p in (profile/"saves").iterdir()}<={"Auto 1.rxdata"},
                    "missing native proof or unexpected scratch save")
            require(proof_lines[1]=="4:4:1|24|"+str(scratch),"wrong first Elite hall receipt")
    finally:
        for p,original in originals.items():
            p.write_bytes(original)
        for p in changed:
            p.unlink()
    require({p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}==stock_maps,
            "stock maps changed")
    require(all(p.read_bytes()==raw for p,raw in originals.items()) and all(not p.exists() for p in staged),
            "scratch cleanup changed original tables or left files")
    print("UNOVA_UN08_FIRST_ELITE_TWO_ORDERS_DEFEAT_RESET_NATIVE_SCRATCH_OK",json.dumps({
        "engine_tested":True,"temporary_maps":[4022,4045],"stock_maps_unchanged":207,
        "elite_wins":8,"defeats":1,"independent_attempts":3,"free_orders_verified":2,"native_transfers":24,
        "repeat_fight_rejected":True,"four_win_handoff_once":True,"same_global_badges_and_prior_story_state":True,"alder_active":False,"castle_active":False,
        "league_championship_granted":False,"campaign_active":False,"archives_or_images_uploaded":0,
        "scratch_saves":scratch,"published":False},sort_keys=True))


if __name__=="__main__":
    run()
