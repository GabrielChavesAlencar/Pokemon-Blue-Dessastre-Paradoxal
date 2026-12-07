"""Native entry and return for the neutral Dragonspiral vestibule only."""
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
from un07_dragonspiral_full_layout import PORCH,TOWER_NAME,TOWER_SHA,TOWER_SLOT,probe as storage_source
from un06_twist_icirrus_layout import probe as city_source
from un03_kanto_corridor_draft import OUTSIDE_SHA,source_cases as outdoors_source
from struct import pack_into,unpack_from
from un01_ib02_original_art import ROLES,walking,portrait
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
    require(aud["preserved_lower_cells"]==1428 and len(aud["landing_walks"])==7,"unexpected full Dragonspiral geometry")
    require(aud["porch_blocked"] and not aud["stairs_installed"],"wrong isolated vestibule fixture")
    storage=loads(packed["dragonspiral_full"])
    src_table=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Data/Tilesets.rxdata"],
                                      stderr=subprocess.PIPE,timeout=30)
    require(sha256(src_table).hexdigest()==TILESET_TABLE_SHA,"wrong Kanto cave collision table")
    palette=loads(src_table)[TOWER_SLOT]
    index, tiles, scripts = (data/n for n in ("MapInfos.rxdata","Tilesets.rxdata","Scripts.rxdata"))
    originals={p:p.read_bytes() for p in (index,tiles,scripts)}
    stock_maps={p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}
    infos=loads(originals[index])
    require(len(infos)==len(stock_maps)==207 and
            not ({4017,4024,4025,4033,4034,4040,4041,4045,4053,4068,4069}|set(range(4000,4007)))&infos.keys(), "unexpected map index")
    palettes=loads(originals[tiles])
    staged={}
    png=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Graphics/Tilesets/"+TOWER_NAME],
                                stderr=subprocess.PIPE,timeout=35)
    require(sha256(png).hexdigest()==TOWER_SHA,"unexpected PNG bytes")
    name="BlueUnovaDragonspiralHallQA"
    palette=deepcopy(palette)
    palette.attrs.update({"@name":name.encode(),"@tileset_name":name.encode(),"@autotile_names":[b""]*7,
                          "@panorama_name":b"","@fog_name":b"","@battleback_name":b""})
    storage.attrs["@tileset_id"]=len(palettes)
    palettes.append(palette)
    staged[game/"Graphics"/"Tilesets"/(name+".png")]=png
    require(not storage.attrs["@events"],"unexpected Cold Storage event")
    outdoor={}
    require(not city_source(archive,detached=outdoor)["routes_installed"],"Icirrus source already active")
    city=loads(outdoor["icirrus"])
    evidence,outside=outdoors_source(archive)
    blob=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Graphics/Tilesets/Outside.png"],
                                 stderr=subprocess.PIPE,timeout=35)
    require(sha256(blob).hexdigest()==OUTSIDE_SHA,"unexpected outside Kanto bytes")
    outside=deepcopy(outside)
    key="BlueUnovaIcirrusNorthQA"
    outside.attrs.update({"@name":key.encode(),"@tileset_name":key.encode(),
        "@autotile_names":[b""]*7,"@panorama_name":b"","@fog_name":b"","@battleback_name":b""})
    city.attrs["@tileset_id"]=len(palettes)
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
    open_porches(city,(20,0),(20,1))
    open_porches(storage,PORCH,(8,32))
    def mount(world,event_id,where,mid,point,facing,guard=None):
        page=event_page(warp=(mid,*point),touch=True)
        move=command(201,0,mid,*point,facing,0)
        if guard:
            move.attrs["@indent"]=1
            page.attrs["@list"]=[command(111,12,guard),move,command(412),command(0)]
        else:
            page.attrs["@list"]=[move,command(0)]
        world.attrs["@events"][event_id]=ruby("RPG::Event",id=event_id,name=b"UN07 QA Dragonspiral vestibule",
            x=where[0],y=where[1],pages=[page])
    mount(city,1,(20,0),4017,(8,32),8,b"BlueUnovaDragonspiralVestibule.open?")
    mount(storage,1,PORCH,4024,(20,1),2)
    mount(storage,2,(13,20),4017,(24,16),8,b"BlueUnovaDragonspiralVestibule.stair?")
    mount(storage,3,(23,17),4017,(12,20),2)
    mount(storage,4,(34,7),4017,(46,16),8,b"BlueUnovaDragonspiralVestibule.upper?(0)")
    mount(storage,5,(45,16),4017,(33,7),2)
    mount(storage,6,(55,7),4017,(62,18),8,b"BlueUnovaDragonspiralVestibule.upper?(1)")
    mount(storage,7,(61,18),4017,(54,7),2)
    mount(storage,8,(72,10),4017,(48,37),8,b"BlueUnovaDragonspiralVestibule.upper?(2)")
    mount(storage,9,(47,38),4017,(71,10),2)
    mount(storage,10,(55,27),4017,(64,46),8,b"BlueUnovaDragonspiralVestibule.upper?(3)")
    mount(storage,11,(63,47),4017,(54,27),2)
    mount(storage,12,(73,34),4017,(15,52),8,b"BlueUnovaDragonspiralVestibule.upper?(4)")
    mount(storage,13,(13,53),4017,(72,34),2)
    roles={"UN07PlasmaM":("394652","e2d8c6","6b7f91","b79878","273341","cap"),
           "UN07PlasmaF":("424758","eee4d4","77758e","b58b72","30344a","cap")}
    ROLES.update(roles)
    try:
        for gender,role in enumerate(roles):
            art="BlueUnova"+role
            staged[game/"Graphics"/"Characters"/(art+".png")]=walking(role)
            staged[game/"Graphics"/"Trainers"/("UNOVA_QA_KANTO_UN07_PLASMA_"+str(gender)+".png")]=portrait(role)
        for eid,(who,x,y,gender) in enumerate((("f4_watch",63,17,0),("f4_cat",66,18,1),("f4_scrag",70,18,0),("f4_two_cats",71,15,1),("f4_three",73,13,0),("f6_watch_krok",65,45,0),("f6_krok",69,45,0),("f6_trash_cat",72,44,1),("f6_watch",74,37,0)),14):
            role=tuple(roles)[gender]
            page=event_page(script="BlueUnovaUN07PlasmaBattleQA.fight(:"+who+")",sprite="BlueUnova"+role)
            storage.attrs["@events"][eid]=ruby("RPG::Event",id=eid,name=b"UN07 BW1 Plasma recruit",
                x=x,y=y-1,pages=[page])
    finally:
        for key in roles:
            del ROLES[key]
    def to_ruby(v):
        if isinstance(v,str):
            return v.encode()
        if isinstance(v,list):
            return [to_ruby(i) for i in v]
        if isinstance(v,dict):
            return {to_ruby(k):to_ruby(i) for k,i in v.items()}
        return v
    staged[data/"blue-unova-dragonspiral-entry-registry.dat"]=serialize(to_ruby(json.loads(
        (ROOT/"site/public/data/regions.json").read_bytes())))
    staged[data/"blue-unova-dragonspiral-entry-regions.rb"]=(ROOT/"scripts/battle_polish/Regions.rb").read_bytes()
    for mid,world in ((4017,storage),(4024,city)):
        infos[mid]=ruby("RPG::MapInfo",name=b"Unova QA Dragonspiral vestibule",parent_id=0,
                        order=len(infos)+1,expanded=False,scroll_x=0,scroll_y=0)
        staged[data/f"Map{mid}.rxdata"]=serialize(world,EVENT_CLASSES)
    require(len(infos)==209 and not ({4012,4014,4025,4033,4034,4040,4041,4045,4053,4068,4069}|set(range(4000,4007)))&infos.keys(),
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
        modules=("un03_kanto_fennel_cut","un07_dragonspiral_relic_plasma_bw1_rosters","un07_plasma_isolated_battle_support")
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
            require(len(proof_lines)==2 and proof_lines[0]==nonce and {p.name for p in (profile/"saves").iterdir()}<={"Auto 1.rxdata"},
                    "missing native proof or unexpected scratch save")
            require(proof_lines[1]=="9:1|14|"+str(scratch),"wrong Dragonspiral trainer receipt")
    finally:
        for p,original in originals.items():
            p.write_bytes(original)
        for p in changed:
            p.unlink()
    require({p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}==stock_maps,
            "stock maps changed")
    require(all(p.read_bytes()==raw for p,raw in originals.items()) and all(not p.exists() for p in staged),
            "scratch cleanup changed original tables or left files")
    print("UNOVA_UN07_DRAGONSPIRAL_NINE_PLASMA_BATTLES_NATIVE_SCRATCH_OK",json.dumps({
        "engine_tested":True,"temporary_maps":[4017,4024],"stock_maps_unchanged":207,"available_trainers_won":9,
        "defeat_controls":1,"native_transfers":14,"original_mandatory_positions_claimed":False,
        "tower_story_installed":False,"choose_dragon_active":False,"campaign_active":False,
        "castle_active":False,"archives_or_images_uploaded":0,"scratch_saves":scratch,"published":False},sort_keys=True))


if __name__=="__main__":
    run()
