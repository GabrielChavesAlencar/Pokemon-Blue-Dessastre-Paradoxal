"""Windows QA: cross the statuary bridges and challenge BW1 Iris."""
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
from un07_opelucid_neutral_layout import probe as storage_source
from un03_kanto_gym_source import GYM_SHA,GYM_SLOT
from un01_ib02_original_art import ROLES,portrait,walking
from un07_opelucid_city_layout import probe as city_source,GYM,NORTH
from un07_route10_neutral_layout import probe as route_source,CITY
from un03_kanto_corridor_draft import OUTSIDE_SHA,source_cases as outside_source
from struct import pack_into,unpack_from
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
    require(not aud["controls_installed"] and aud["candidate_gap_cells"]==9,"wrong isolated gym fixture")
    storage=loads(packed["opelucid_gym"])
    src_table=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Data/Tilesets.rxdata"],
                                      stderr=subprocess.PIPE,timeout=30)
    require(sha256(src_table).hexdigest()==TILESET_TABLE_SHA,"wrong Kanto cave collision table")
    palette=loads(src_table)[GYM_SLOT]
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
    require(sha256(png).hexdigest()==GYM_SHA,"unexpected PNG bytes")
    name="BlueUnovaOpelucidGymQA"
    palette=deepcopy(palette)
    palette.attrs.update({"@name":name.encode(),"@tileset_name":name.encode(),"@autotile_names":[b""]*7,
                          "@panorama_name":b"","@fog_name":b"","@battleback_name":b""})
    storage.attrs["@tileset_id"]=len(palettes)
    palettes.append(palette)
    staged[game/"Graphics"/"Tilesets"/(name+".png")]=png
    require(not storage.attrs["@events"],"unexpected Cold Storage event")
    outdoor={}
    require(city_source(archive,detached=outdoor)["reserved_boundaries_closed"],"wrong Opelucid plaza source")
    require(route_source(archive,detached=outdoor)["badge_checks_attached"]==0,"Route 10 has unrelated gates")
    city,route=(loads(outdoor[name]) for name in ("opelucid_city","route10"))
    _,outside=outside_source(archive)
    blob=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Graphics/Tilesets/Outside.png"],
                                 stderr=subprocess.PIPE,timeout=35)
    require(sha256(blob).hexdigest()==OUTSIDE_SHA,"wrong external Kanto atlas")
    outside=deepcopy(outside)
    key="BlueUnovaOpelucidWhiteOutsideQA"
    outside.attrs.update({"@name":key.encode(),"@tileset_name":key.encode(),"@autotile_names":[b""]*7,
        "@panorama_name":b"","@fog_name":b"","@battleback_name":b""})
    city.attrs["@tileset_id"]=route.attrs["@tileset_id"]=len(palettes)
    palettes.append(outside)
    staged[game/"Graphics"/"Tilesets"/(key+".png")]=blob
    def porch(world,point,source):
        grid=world.attrs["@data"]
        raw=bytearray(grid.data)
        _,w,h,l,n=unpack_from("<5I",raw)
        require(l==3 and n==w*h*3,"wrong porch grid")
        x,y=point
        a,b=source
        tile=unpack_from("<H",raw,20+2*(b*w+a))[0]
        for layer,t in enumerate((tile,0,0)):
            pack_into("<H",raw,20+2*(layer*w*h+y*w+x),t)
        grid.data=bytes(raw)
    porch(city,GYM,(32,10))
    porch(city,NORTH,(23,1))
    porch(storage,(8,35),(8,34))
    porch(route,CITY,(24,34))
    def door(world,eid,pos,mid,dest,facing,guard=None):
        page=event_page(warp=(mid,*dest),touch=True)
        move=command(201,0,mid,*dest,facing,0)
        if guard:
            move.attrs["@indent"]=1
            page.attrs["@list"]=[command(111,12,guard),move,command(412),command(0)]
        else:
            page.attrs["@list"]=[move,command(0)]
        world.attrs["@events"][eid]=ruby("RPG::Event",id=eid,name=b"UN07 room or route threshold",x=pos[0],y=pos[1],pages=[page])
    door(city,1,GYM,4042,(8,33),8,b"BlueUnovaJuniperAfterIris.gym?")
    door(storage,5,(8,35),4041,(32,10),2)
    door(city,2,NORTH,4055,(24,34),8,b"BlueUnovaJuniperAfterIris.route?")
    door(route,1,CITY,4041,(23,1),2)
    staged[game/"Graphics"/"Characters"/"BlueUnovaOpelucidJuniperQA.png"]=walking("Juniper")
    actor=event_page(script="BlueUnovaJuniperAfterIris.gift",sprite="BlueUnovaOpelucidJuniperQA")
    city.attrs["@events"][3]=ruby("RPG::Event",id=3,name=b"UN07 Juniper after Iris",x=28,y=12,pages=[actor])
    for eid,(x,y) in enumerate(((12,29),(22,26),(26,16)),1):
        page=event_page(script="BlueUnovaOpelucidBridge.press("+str(eid-1)+")",touch=True)
        storage.attrs["@events"][eid]=ruby("RPG::Event",id=eid,name=b"UN07 QA statuary bridge switch",
            x=x,y=y,pages=[page])
    ROLES["IrisQA"]=("47304d","c4a9d3","efe0cf","aa7862","6e536e","hair")
    try:
        staged[game/"Graphics"/"Characters"/"BlueUnovaWhiteIrisQA.png"]=walking("IrisQA")
        staged[game/"Graphics"/"Trainers"/"UNOVA_QA_KANTO_IRIS.png"]=portrait("IrisQA")
    finally:
        del ROLES["IrisQA"]
    actor=event_page(script="BlueUnovaWhiteIrisQA.interact",sprite="BlueUnovaWhiteIrisQA")
    storage.attrs["@events"][4]=ruby("RPG::Event",id=4,name=b"UN07 Iris BW1",x=36,y=13,pages=[actor])
    def to_ruby(v):
        if isinstance(v,str):
            return v.encode()
        if isinstance(v,list):
            return [to_ruby(i) for i in v]
        if isinstance(v,dict):
            return {to_ruby(k):to_ruby(i) for k,i in v.items()}
        return v
    staged[data/"blue-unova-opelucid-bridge-registry.dat"]=serialize(to_ruby(json.loads(
        (ROOT/"site/public/data/regions.json").read_bytes())))
    staged[data/"blue-unova-opelucid-bridge-regions.rb"]=(ROOT/"scripts/battle_polish/Regions.rb").read_bytes()
    for mid,world in ((4042,storage),(4041,city),(4055,route)):
        infos[mid]=ruby("RPG::MapInfo",name=b"Unova QA Opelucid bridges",parent_id=0,
                        order=len(infos)+1,expanded=False,scroll_x=0,scroll_y=0)
        staged[data/f"Map{mid}.rxdata"]=serialize(world,EVENT_CLASSES)
    require(len(infos)==210 and not ({4012,4014,4025,4033,4034,4040,4045,4053,4068,4069}|set(range(4000,4007)))&infos.keys(),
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
        modules=("un03_kanto_fennel_cut","un07_iris_bw1_roster")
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
            scratch=len(list((profile/"saves").iterdir()))
            require(len(proof_lines)==2 and proof_lines[0]==nonce and {p.name for p in (profile/"saves").iterdir()}<={"Game.rxdata"},
                    "missing native proof or unexpected scratch save")
            require(proof_lines[1]=="3:9|2:1|1:1:1|1:4|"+str(scratch),"wrong Iris and Juniper receipt")
    finally:
        for p,original in originals.items():
            p.write_bytes(original)
        for p in changed:
            p.unlink()
    require({p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}==stock_maps,
            "stock maps changed")
    require(all(p.read_bytes()==raw for p,raw in originals.items()) and all(not p.exists() for p in staged),
            "scratch cleanup changed original tables or left files")
    print("UNOVA_UN07_WHITE_IRIS_JUNIPER_ROUTE10_COMPOSED_NATIVE_SCRATCH_OK",json.dumps({
        "engine_tested":True,"temporary_maps":[4041,4042,4055],"stock_maps_unchanged":207,
        "battle_decisions":[2,1],"bridges":3,"native_transfers":4,"same_regional_state":True,
        "legend_prepared":False,"stock_master_ball_awarded_once":True,"route10_gate_after_juniper":True,
        "ordinary_trainers_installed":False,"cheren_active":False,"victory_road_open":False,
        "campaign_active":False,"castle_active":False,"archives_or_images_uploaded":0,"scratch_saves":scratch,"published":False},sort_keys=True))


if __name__=="__main__":
    run()
