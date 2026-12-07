"""Native Route 8, Tubeline and Route 9 doors; neutral late-story antecedent in QA."""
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
from un07_route8_neutral_layout import EAST,WEST,probe as storage_source
from un06_twist_icirrus_layout import probe as icirrus_source
from un04_nacrene_kanto_outside import draw
from author_sinnoh_playable_j10 import build_rxdata
from generate_sinnoh_original_j10a import FENCE,FLOWERS,GRASS,LAMP,PATH,ROCK,TREE,WATER
from un07_tubeline_route9_neutral_layout import probe as crossings
from un03_kanto_corridor_draft import OUTSIDE_SHA,source_cases as outdoors_source
from struct import pack_into,unpack_from
from un07_opelucid_city_layout import WEST as CITY_WEST,probe as city_source
from un01_ib02_original_art import ROLES,walking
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
    require(not aud["portals_installed"] and not aud["tubeline_active"],"wrong neutral Rota 8 fixture")
    storage=loads(packed["route8"])
    index, tiles, scripts = (data/n for n in ("MapInfos.rxdata","Tilesets.rxdata","Scripts.rxdata"))
    originals={p:p.read_bytes() for p in (index,tiles,scripts)}
    stock_maps={p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}
    infos=loads(originals[index])
    require(len(infos)==len(stock_maps)==207 and
            not ({4053,4024,4025,4033,4034,4040,4041,4045,4017,4068,4069}|set(range(4000,4007)))&infos.keys(), "unexpected map index")
    palettes=loads(originals[tiles])
    staged={}
    joined={}
    require(crossings(archive,detached=joined)["neutral_source"],"bridge source already activated")
    require(city_source(archive,detached=joined)["reserved_boundaries_closed"],"wrong Opelucid city source")
    bridge,route9,city=(loads(joined[name]) for name in ("tubeline","route9","opelucid_city"))
    require(not icirrus_source(archive,detached=joined)["routes_installed"],"Icirrus source already active")
    icirrus=loads(joined["icirrus"])
    evidence,outside=outdoors_source(archive)
    tiles_by_role=evidence["tiles"]
    lookup={0:0,GRASS:tiles_by_role["grass"]["tile"],PATH:tiles_by_role["path"]["tile"],
            WATER:tiles_by_role["water_barrier"]["tile"],TREE:tiles_by_role["tree_barrier"]["tile"],
            FENCE:tiles_by_role["fence_barrier"]["tile"],ROCK:tiles_by_role["rock_barrier"]["tile"],
            LAMP:tiles_by_role["trim_passable"]["tile"],FLOWERS:tiles_by_role["flower_passable"]["tile"]}
    drawing=draw()
    require((drawing["width"],drawing["height"])==(42,28),"historic Nacrene draft changed")
    naw=loads(build_rxdata({**drawing,"tileset_id":1,"layers":[
        *[[lookup[t] for t in level] for level in drawing["layers"][:2]],[0]*(42*28)]},b""))
    blob=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Graphics/Tilesets/Outside.png"],
                                 stderr=subprocess.PIPE,timeout=35)
    require(sha256(blob).hexdigest()==OUTSIDE_SHA,"unexpected outside Kanto bytes")
    outside=deepcopy(outside)
    key="BlueUnovaIcirrusEastQA"
    outside.attrs.update({"@name":key.encode(),"@tileset_name":key.encode(),
        "@autotile_names":[b""]*7,"@panorama_name":b"","@fog_name":b"","@battleback_name":b""})
    bridge.attrs["@tileset_id"]=route9.attrs["@tileset_id"]=city.attrs["@tileset_id"]=len(palettes)
    naw.attrs["@tileset_id"]=icirrus.attrs["@tileset_id"]=len(palettes)
    storage.attrs["@tileset_id"]=len(palettes)
    palettes.append(outside)
    staged[game/"Graphics"/"Tilesets"/(key+".png")]=blob
    def open_porches(world,border,inside):
        grid=world.attrs["@data"]
        raw=bytearray(grid.data)
        _,w,h,depth,count=unpack_from("<5I",raw)
        require(depth==3 and w*h*depth==count,"invalid porch table")
        x,y=border
        u,v=inside
        step=unpack_from("<H",raw,20+2*(v*w+u))[0]
        for layer,cell in enumerate((step,0,0)):
            pack_into("<H",raw,20+2*(layer*w*h+y*w+x),cell)
        grid.data=bytes(raw)
    open_porches(storage,EAST,(42,15))
    open_porches(storage,WEST,(1,15))
    open_porches(icirrus,(43,15),(42,15))
    open_porches(bridge,(0,13),(1,13))
    open_porches(bridge,(49,13),(48,13))
    open_porches(route9,(0,13),(1,13))
    open_porches(route9,(39,13),(38,13))
    open_porches(city,CITY_WEST,(1,18))
    def mount(world,event_id,where,mid,point,facing,guard=None):
        page=event_page(warp=(mid,*point),touch=True)
        move=command(201,0,mid,*point,facing,0)
        if guard:
            move.attrs["@indent"]=1
            page.attrs["@list"]=[command(111,12,guard),move,command(412),command(0)]
        else:
            page.attrs["@list"]=[move,command(0)]
        world.attrs["@events"][event_id]=ruby("RPG::Event",id=event_id,name=b"UN07 QA Route 8 walk",
            x=where[0],y=where[1],pages=[page])
    mount(storage,1,EAST,4068,(1,13),6,b"BlueUnovaTubelineGateQA.open?(4053,43,15)")
    mount(storage,2,WEST,4024,(42,15),4)
    mount(icirrus,1,(43,15),4053,(1,15),6,b"BlueUnovaCustodyFlight.route?")
    staged[game/"Graphics"/"Characters"/"BlueUnovaNacreneLenoraCustodyQA.png"]=walking("Mom")
    lenora=event_page(script="BlueUnovaLenoraStoneQA.deliver",sprite="BlueUnovaNacreneLenoraCustodyQA")
    naw.attrs["@events"][1]=ruby("RPG::Event",id=1,name=b"UN07 Lenora custody at museum front",
        x=20,y=7,pages=[lenora])
    mount(bridge,1,(0,13),4053,(42,15),4)
    mount(bridge,2,(49,13),4054,(1,13),6,b"BlueUnovaTubelineGateQA.east?")
    mount(route9,2,(39,13),4041,(1,18),6,b"BlueUnovaTubelineGateQA.plaza?")
    mount(city,1,CITY_WEST,4054,(38,13),4)
    ROLES["TubelineGhetsisQA"]=("415044","d4ded1","758b79","c9a892","2b3e34","cap")
    try:
        staged[game/"Graphics"/"Characters"/"BlueUnovaTubelineGhetsisQA.png"]=walking("TubelineGhetsisQA")
    finally:
        del ROLES["TubelineGhetsisQA"]
    actor=event_page(script="BlueUnovaTubelineGateQA.ghetsis",sprite="BlueUnovaTubelineGhetsisQA")
    bridge.attrs["@events"][3]=ruby("RPG::Event",id=3,name=b"UN07 Ghetsis at Tubeline",x=26,y=12,pages=[actor])
    arrival=event_page(script="BlueUnovaTubelineGateQA.arrival",touch=True)
    city.attrs["@events"][2]=ruby("RPG::Event",id=2,name=b"UN07 Opelucid arrival marker",x=6,y=18,pages=[arrival])
    mount(route9,1,(0,13),4068,(48,13),4)
    def to_ruby(v):
        if isinstance(v,str):
            return v.encode()
        if isinstance(v,list):
            return [to_ruby(i) for i in v]
        if isinstance(v,dict):
            return {to_ruby(k):to_ruby(i) for k,i in v.items()}
        return v
    staged[data/"blue-unova-tubeline-entry-registry.dat"]=serialize(to_ruby(json.loads(
        (ROOT/"site/public/data/regions.json").read_bytes())))
    staged[data/"blue-unova-tubeline-entry-regions.rb"]=(ROOT/"scripts/battle_polish/Regions.rb").read_bytes()
    for mid,world in ((4053,storage),(4068,bridge),(4054,route9),(4041,city),(4024,icirrus),(4035,naw)):
        infos[mid]=ruby("RPG::MapInfo",name=b"Unova QA Route 8 walk",parent_id=0,
                        order=len(infos)+1,expanded=False,scroll_x=0,scroll_y=0)
        staged[data/f"Map{mid}.rxdata"]=serialize(world,EVENT_CLASSES)
    require(len(infos)==213 and not ({4012,4014,4025,4033,4034,4040,4042,4045,4017,4069}|set(range(4000,4007)))&infos.keys(),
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
        modules=("un03_kanto_fennel_cut",)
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
                try:
                    rc=subprocess.run([str(game/"Game.exe")],cwd=game,env=env,stdin=subprocess.DEVNULL,
                                      stdout=f,stderr=subprocess.STDOUT,timeout=420,check=False).returncode
                except subprocess.TimeoutExpired as err:
                    receipt=profile/"progress.txt"
                    stage=receipt.read_text(encoding="utf-8") if receipt.is_file() else "before the qualified stock Fly call"
                    raise RuntimeError("Fly QA timed out at "+stage) from err
            note=profile/"proof.txt"
            if rc or not note.is_file():
                detail=profile/"error.txt"
                raise RuntimeError((detail if detail.is_file() else profile/"log.txt").read_text(errors="replace")[-5000:])
            proof_lines=note.read_text().splitlines()
            scratch=len(list((profile/"saves").iterdir()))
            require(len(proof_lines)==2 and proof_lines[0]==nonce and {p.name for p in (profile/"saves").iterdir()}<={"Auto 1.rxdata"},
                    "missing native proof or unexpected scratch save")
            require(proof_lines[1]=="1:1|8|1:1|"+str(scratch),"wrong Route 8 receipt")
    finally:
        for p,original in originals.items():
            p.write_bytes(original)
        for p in changed:
            p.unlink()
    require({p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}==stock_maps,
            "stock maps changed")
    require(all(p.read_bytes()==raw for p,raw in originals.items()) and all(not p.exists() for p in staged),
            "scratch cleanup changed original tables or left files")
    print("UNOVA_UN07_LENORA_FLY_TUBELINE_OPELUCID_CUSTODY_COMPOSED_NATIVE_SCRATCH_OK",json.dumps({
        "engine_tested":True,"temporary_maps":[4024,4035,4041,4053,4054,4068],"stock_maps_unchanged":207,
        "native_door_transfers":8,"native_flight_transfers":1,"custody_earned":True,"same_regional_state":True,
        "known_icirrus_destination_prepared":True,"town_map_ui_tested":False,"global_fly_enabled":False,
        "opelucid_arrival_earned":True,"ghetsis_statement_once":True,"capture_active":False,
        "campaign_active":False,"castle_active":False,"archives_or_images_uploaded":0,
        "scratch_saves":scratch,"published":False},sort_keys=True))


if __name__=="__main__":
    run()
