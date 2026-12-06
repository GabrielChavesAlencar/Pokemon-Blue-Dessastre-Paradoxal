"""Verify Brycen BW1 and six Icirrus trainers with actual ice movement in Windows QA."""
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
from un06_chargestone_gallery_layout import CAVES
from un06_brycen_ice_layout import SWITCH,probe as storage_source
from un06_twist_icirrus_layout import probe as city_source
from un03_kanto_corridor_draft import OUTSIDE_SHA,source_cases as outdoors
from un01_ib02_original_art import ROLES,portrait,walking
from un06_twist_icirrus_layout import probe as twist_source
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
    require(aud["terrain_tag"]==12 and not aud["switch_installed"],"native ice source or mount changed")
    storage=loads(packed["ice_closed"])
    src_table=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Data/Tilesets.rxdata"],
                                      stderr=subprocess.PIPE,timeout=30)
    require(sha256(src_table).hexdigest()==TILESET_TABLE_SHA,"wrong Kanto cave collision table")
    palette=loads(src_table)[6]
    index, tiles, scripts = (data/n for n in ("MapInfos.rxdata","Tilesets.rxdata","Scripts.rxdata"))
    originals={p:p.read_bytes() for p in (index,tiles,scripts)}
    stock_maps={p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}
    infos=loads(originals[index])
    require(len(infos)==len(stock_maps)==207 and
            not ({4018,4024,4025,4040,4047,4066,4067,4048,4076,4078}|set(range(4000,4007)))&infos.keys(), "unexpected map index")
    palettes=loads(originals[tiles])
    staged={}
    png=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Graphics/Tilesets/Caves.png"],
                                stderr=subprocess.PIPE,timeout=35)
    require(sha256(png).hexdigest()==CAVES,"unexpected PNG bytes")
    name="BlueUnovaIcirrusIceQA"
    palette=deepcopy(palette)
    palette.attrs.update({"@name":name.encode(),"@tileset_name":name.encode(),"@autotile_names":[b""]*7,
                          "@panorama_name":b"","@fog_name":b"","@battleback_name":b""})
    storage.attrs["@tileset_id"]=len(palettes)
    palettes.append(palette)
    staged[game/"Graphics"/"Tilesets"/(name+".png")]=png
    require(not storage.attrs["@events"],"unexpected Cold Storage event")
    x,y=SWITCH
    storage.attrs["@events"][1]=ruby("RPG::Event",id=1,name=b"UN06 QA ice switch",x=x,y=y,
        pages=[event_page(script="BlueUnovaIcirrusIce.press",touch=True)])
    def to_ruby(v):
        if isinstance(v,str):
            return v.encode()
        if isinstance(v,list):
            return [to_ruby(i) for i in v]
        if isinstance(v,dict):
            return {to_ruby(k):to_ruby(i) for k,i in v.items()}
        return v
    staged[data/"blue-unova-brycen-gym-registry.dat"]=serialize(to_ruby(json.loads(
        (ROOT/"site/public/data/regions.json").read_bytes())))
    staged[data/"blue-unova-brycen-gym-regions.rb"]=(ROOT/"scripts/battle_polish/Regions.rb").read_bytes()
    rooms={}
    check=twist_source(archive,detached=rooms)
    require(not check["routes_installed"] and not check["season_change_installed"],"Twist or Icirrus already connected")
    city,normal=(loads(rooms[name]) for name in ("icirrus","twist_normal"))
    normal.attrs["@tileset_id"]=storage.attrs["@tileset_id"]
    _,ext=outdoors(archive)
    out_png=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Graphics/Tilesets/Outside.png"],
                                     stderr=subprocess.PIPE,timeout=35)
    require(sha256(out_png).hexdigest()==OUTSIDE_SHA,"unexpected outdoor bytes")
    name="BlueUnovaIcirrusOutsideQA"
    ext=deepcopy(ext)
    ext.attrs.update({"@name":name.encode(),"@tileset_name":name.encode(),"@autotile_names":[b""]*7,
        "@panorama_name":b"","@fog_name":b"","@battleback_name":b""})
    city.attrs["@tileset_id"]=len(palettes)
    palettes.append(ext)
    staged[game/"Graphics"/"Tilesets"/(name+".png")]=out_png
    def patch_approach(world,x,y,inside_x,inside_y):
        table=world.attrs["@data"]
        cells=bytearray(table.data)
        _,w,h,depth,count=unpack_from("<5I",cells)
        require(depth==3 and count==w*h*3,"wrong seasonal table")
        base=unpack_from("<H",cells,20+2*(inside_y*w+inside_x))[0]
        for layer,tile in enumerate((base,0,0)):
            pack_into("<H",cells,20+2*(layer*w*h+y*w+x),tile)
        table.data=bytes(cells)
    patch_approach(normal,45,8,44,8)
    def door(world,eid,point,mid,to,dir,guard=None):
        page=event_page(warp=(mid,*to),touch=True)
        command_move=command(201,0,mid,*to,dir,0)
        if guard:
            command_move.attrs["@indent"]=1
            page.attrs["@list"]=[command(111,12,guard),command_move,command(412),command(0)]
        else:
            page.attrs["@list"]=[command_move,command(0)]
        world.attrs["@events"][eid]=ruby("RPG::Event",id=eid,name=b"UN06 QA mountain crossing",x=point[0],y=point[1],pages=[page])
    door(normal,2,(45,8),4024,(20,32),8)
    door(city,1,(20,33),4069,(44,8),4)
    city.attrs["@events"][2]=ruby("RPG::Event",id=2,name=b"UN06 QA arrival marker",x=20,y=32,
        pages=[event_page(script="BlueUnovaTwistGate.arrival",touch=True)])
    def put(world,eid,x,y,page):
        world.attrs["@events"][eid]=ruby("RPG::Event",id=eid,name=b"UN06 QA Brycen gym",x=x,y=y,pages=[page])
    go=event_page(warp=(4025,8,34),touch=True)
    move=command(201,0,4025,8,34,8,0)
    move.attrs["@indent"]=1
    go.attrs["@list"]=[command(111,12,b"BlueUnovaBrycenGym.open?"),move,command(412),command(0)]
    put(city,3,22,5,go)
    put(storage,2,8,35,event_page(warp=(4024,22,6),touch=True))
    ROLES.update({"BrycenQA":("614f67","acb5c5","d6dcef","c8947e","46536a","cap"),
                  "IcirrusBelt":("585057","dad5cc","5e5557","b99479","4d4e61","cap"),
                  "IcirrusGirl":("595466","d7dbe1","a77c89","c4937e","484d64","cap")})
    try:
        for role,suffix in (("BrycenQA","BRYCEN"),("IcirrusBelt","ICIRRUS_BELT"),("IcirrusGirl","ICIRRUS_GIRL")):
            staged[game/"Graphics"/"Characters"/("BlueUnova"+role+".png")]=walking(role)
            staged[game/"Graphics"/"Trainers"/("UNOVA_QA_KANTO_"+suffix+".png")]=portrait(role)
        actors=(("grant",9,31,"IcirrusBelt"),("miriam",7,18,"IcirrusGirl"),("kendrew",26,19,"IcirrusBelt"),
                ("mikiko",24,13,"IcirrusGirl"),("chandra",28,7,"IcirrusGirl"),("thomas",22,6,"IcirrusBelt"))
        for eid,(who,x,y,role) in enumerate(actors,3):
            put(storage,eid,x,y,event_page(script="BlueUnovaBrycenGym.trainer(:"+who+")",sprite="BlueUnova"+role))
        put(storage,9,25,5,event_page(script="BlueUnovaBrycenGym.leader",sprite="BlueUnovaBrycenQA"))
    finally:
        for role in ("BrycenQA","IcirrusBelt","IcirrusGirl"):
            del ROLES[role]
    infos[4024]=ruby("RPG::MapInfo",name=b"Unova QA: Icirrus",parent_id=0,
                     order=len(infos)+1,expanded=False,scroll_x=0,scroll_y=0)
    staged[data/"Map4024.rxdata"]=serialize(city,EVENT_CLASSES)
    infos[4025]=ruby("RPG::MapInfo",name=b"Unova QA: Icirrus ice",parent_id=0,
                    order=len(infos)+1,expanded=False,scroll_x=0,scroll_y=0)
    staged[data/"Map4025.rxdata"]=serialize(storage,EVENT_CLASSES)
    infos[4069]=ruby("RPG::MapInfo",name=b"Unova QA: Twist Mountain",parent_id=0,
                     order=len(infos)+1,expanded=False,scroll_x=0,scroll_y=0)
    staged[data/"Map4069.rxdata"]=serialize(normal,EVENT_CLASSES)
    require(len(infos)==210 and {4024,4025,4069}<=infos.keys() and not ({4017,4019,4021,4038,4039,4040,4050,4053}|set(range(4000,4007)))&infos.keys(),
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
        modules=("un03_kanto_fennel_cut","un06_route7_cheren_brycen_bw1_contract","un06_brycen_gym_event")
        runtime=b"\n".join(Path(__file__).with_name(p+".rb").read_bytes() for p in modules)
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
                                  stdout=f,stderr=subprocess.STDOUT,timeout=620,check=False).returncode
            note=profile/"proof.txt"
            if rc or not note.is_file():
                detail=profile/"error.txt"
                raise RuntimeError((detail if detail.is_file() else profile/"log.txt").read_text(errors="replace")[-5000:])
            proof_lines=note.read_text().splitlines()
            scratch=len(list((profile/"saves").iterdir()))
            require(len(proof_lines)==2 and proof_lines[0]==nonce and {p.name for p in (profile/"saves").iterdir()}<={"Game.rxdata"},
                    "missing native proof or unexpected scratch save")
            require(proof_lines[1]=="6:2:1|8|4|1:1:1|"+str(scratch),"wrong Brycen Freeze receipt")
    finally:
        for p,original in originals.items():
            p.write_bytes(original)
        for p in changed:
            p.unlink()
    require({p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}==stock_maps,
            "stock maps changed")
    require(all(p.read_bytes()==raw for p,raw in originals.items()) and all(not p.exists() for p in staged),
            "scratch cleanup changed original tables or left files")
    print("UNOVA_UN06_TWIST_ICIRRUS_BRYCEN_COMPOSED_NATIVE_SCRATCH_OK",json.dumps({
        "engine_tested":True,"twist_fixture":"normal","battle_decisions":[1,1,1,1,1,1,2,1],"curves_or_ramps_installed":False,
        "native_ice_distances":[11,17,5,6,6,5,17,11],"city_gym_transfers":2,"freeze_badge":1,
        "regional_emerald_delta":1,"reusable_frost_breath_tm":1,"previous_surf_prepared":True,"arrival_prepared":False,"same_regional_state":True,"twist_city_transfers":2,
        "temporary_maps":[4024,4025,4069],"stock_maps_unchanged":207,"campaign_active":False,
        "castle_active":False,"archives_or_images_uploaded":0,"scratch_saves":scratch,"published":False},sort_keys=True))


if __name__=="__main__":
    run()
