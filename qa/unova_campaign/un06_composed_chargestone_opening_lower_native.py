"""Verify the BW1 Chargestone mouth, neutral gallery and safe return in Windows QA."""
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
from un06_chargestone_gallery_layout import CAVES,probe as gallery_source
from un06_chargestone_sublevels_layout import probe as storage_source
from un05_route6_chargestone_contact_layout import probe as route6_source
from un03_kanto_corridor_draft import OUTSIDE_SHA,source_cases as outdoors_source
from struct import pack_into,unpack_from
from un01_ib02_original_art import Canvas,ROLES,walking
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
    require(aud["surface_unchanged_cells"]==1200 and not aud["stairs_installed"],"wrong dry entry fixture")
    storage=loads(packed["chargestone_sublevels"])
    surface={}
    gallery_source(archive,detached=surface)
    original=loads(surface["before"]).attrs["@data"].data
    lower=storage.attrs["@data"]
    cells=bytearray(lower.data)
    _,sw,sh,sd,sc=unpack_from("<5I",original)
    _,lw,lh,ld,lc=unpack_from("<5I",cells)
    require((sw,sh,sd,sc)==(40,30,3,3600) and (lw,lh,ld,lc)==(66,57,3,11286),
        "unexpected surface or lower plane dimensions")
    for layer in range(sd):
        for y in range(sh):
            a=20+2*(layer*sw*sh+y*sw)
            b=20+2*(layer*lw*lh+y*lw)
            cells[b:b+2*sw]=original[a:a+2*sw]
    lower.data=bytes(cells)
    src_table=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Data/Tilesets.rxdata"],
                                      stderr=subprocess.PIPE,timeout=30)
    require(sha256(src_table).hexdigest()==TILESET_TABLE_SHA,"wrong Kanto cave collision table")
    palette=loads(src_table)[6]
    index, tiles, scripts = (data/n for n in ("MapInfos.rxdata","Tilesets.rxdata","Scripts.rxdata"))
    originals={p:p.read_bytes() for p in (index,tiles,scripts)}
    stock_maps={p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}
    infos=loads(originals[index])
    require(len(infos)==len(stock_maps)==207 and
            not ({4014,4018,4040,4047,4051,4066,4067,4048,4076,4078}|set(range(4000,4007)))&infos.keys(), "unexpected map index")
    palettes=loads(originals[tiles])
    staged={}
    png=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Graphics/Tilesets/Caves.png"],
                                stderr=subprocess.PIPE,timeout=35)
    require(sha256(png).hexdigest()==CAVES,"unexpected PNG bytes")
    name="BlueUnovaChargestoneGalleryQA"
    palette=deepcopy(palette)
    palette.attrs.update({"@name":name.encode(),"@tileset_name":name.encode(),"@autotile_names":[b""]*7,
                          "@panorama_name":b"","@fog_name":b"","@battleback_name":b""})
    storage.attrs["@tileset_id"]=len(palettes)
    palettes.append(palette)
    staged[game/"Graphics"/"Tilesets"/(name+".png")]=png
    require(not storage.attrs["@events"],"unexpected Cold Storage event")
    outdoor={}
    require(not route6_source(archive,detached=outdoor)["cave_open"],"Route 6 cave mouth already open")
    city=loads(outdoor["route6"])
    evidence,outside=outdoors_source(archive)
    blob=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Graphics/Tilesets/Outside.png"],
                                 stderr=subprocess.PIPE,timeout=35)
    require(sha256(blob).hexdigest()==OUTSIDE_SHA,"unexpected outside Kanto bytes")
    outside=deepcopy(outside)
    key="BlueUnovaChargestoneApproachQA"
    outside.attrs.update({"@name":key.encode(),"@tileset_name":key.encode(),
        "@autotile_names":[b""]*7,"@panorama_name":b"","@fog_name":b"","@battleback_name":b""})
    city.attrs["@tileset_id"]=len(palettes)
    palettes.append(outside)
    staged[game/"Graphics"/"Tilesets"/(key+".png")]=blob
    table=city.attrs["@data"]
    cells=bytearray(table.data)
    _,w,h,depth,count=unpack_from("<5I",cells)
    require((w,h,depth,count)==(34,30,3,34*30*3),"Route 6 source changed")
    for y in range(4):
        for layer,tile in enumerate((evidence["tiles"]["path"]["tile"],0,0)):
            pack_into("<H",cells,20+2*(layer*w*h+y*w+21),tile)
    table.data=bytes(cells)
    go=event_page(warp=(4014,19,28),touch=True)
    transfer=command(201,0,4014,19,28,8,0)
    transfer.attrs["@indent"]=1
    go.attrs["@list"]=[command(111,12,b"BlueUnovaChargestoneEntry.open?"),transfer,command(412),command(0)]
    back=event_page(warp=(4051,21,1),touch=True)
    back.attrs["@list"]=[command(201,0,4051,21,1,2,0),command(0)]
    for world,x,y,page in ((city,21,0,go),(storage,19,29,back)):
        world.attrs["@events"][1]=ruby("RPG::Event",id=1,name=b"UN06 QA Chargestone boundary",
            x=x,y=y,pages=[page])
    for eid,(x,y),(tx,ty),guard in (
        (9,(21,6),(47,25),b"BlueUnovaChargestoneOpeningStair.open?"),
        (10,(48,26),(21,7),None),
    ):
        page=event_page(warp=(4014,tx,ty),touch=True)
        move=command(201,0,4014,tx,ty,2,0)
        if guard:
            move.attrs["@indent"]=1
            page.attrs["@list"]=[command(111,12,guard),move,command(412),command(0)]
        else:
            page.attrs["@list"]=[move,command(0)]
        storage.attrs["@events"][eid]=ruby("RPG::Event",id=eid,name=b"UN06 QA opening stair",
            x=x,y=y,pages=[page])
    actor="BlueUnovaChargestoneCrystalQA"
    icon=Canvas(256,256,2)
    for iy in range(4):
        for ix in range(4):
            bx,by=ix*32,iy*32
            for dx,dy,w,h,color in ((9,12,14,17,"223242"),(11,8,10,19,"306674"),
                                    (13,5,5,25,"4e9295"),(14,7,3,12,"82b4ae"),
                                    (9,23,13,6,"3f727f"),(12,29,9,2,"283746")):
                icon.rect(bx+dx,by+dy,w,h,color)
    staged[game/"Graphics"/"Characters"/(actor+".png")]=icon.png()
    storage.attrs["@events"][2]=ruby("RPG::Event",id=2,name=b"UN06 QA authored crystal",
        x=19,y=13,pages=[event_page(script="BlueUnovaChargestoneCrystal.push",sprite=actor)])
    storage.attrs["@events"][8]=ruby("RPG::Event",id=8,name=b"UN06 QA opening notice",x=19,y=26,
        pages=[event_page(script="BlueUnovaChargestoneOpening.warn_party",touch=True)])
    ROLES["TriadQA"]=("2b3343","525d73","6f7f92","a98c7a","30343f","cap")
    try:
        for eid,x,y,role,fn in ((3,19,16,"Juniper","BlueUnovaChargestoneOpening.juniper"),
                              (4,18,25,"TriadQA","nil"),(5,20,25,"TriadQA","nil"),
                              (6,19,24,"N","nil"),(7,21,16,"Bianca","nil")):
            sprite="BlueUnovaChargestoneOpening"+role
            staged[game/"Graphics"/"Characters"/(sprite+".png")]=walking(role)
            storage.attrs["@events"][eid]=ruby("RPG::Event",id=eid,name=b"UN06 QA authored opening cast",
                x=x,y=y,pages=[event_page(script=fn,sprite=sprite)])
    finally:
        del ROLES["TriadQA"]
    def to_ruby(v):
        if isinstance(v,str):
            return v.encode()
        if isinstance(v,list):
            return [to_ruby(i) for i in v]
        if isinstance(v,dict):
            return {to_ruby(k):to_ruby(i) for k,i in v.items()}
        return v
    staged[data/"blue-unova-chargestone-registry.dat"]=serialize(to_ruby(json.loads(
        (ROOT/"site/public/data/regions.json").read_bytes())))
    staged[data/"blue-unova-chargestone-regions.rb"]=(ROOT/"scripts/battle_polish/Regions.rb").read_bytes()
    for mid,world in ((4014,storage),(4051,city)):
        infos[mid]=ruby("RPG::MapInfo",name=b"Unova QA Chargestone entry",parent_id=0,
                        order=len(infos)+1,expanded=False,scroll_x=0,scroll_y=0)
        staged[data/f"Map{mid}.rxdata"]=serialize(world,EVENT_CLASSES)
    require(len(infos)==209 and not ({4015,4019,4020,4021,4032,4038,4039,4040,4050,4052,4069}|set(range(4000,4007)))&infos.keys(),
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
        modules=("un03_kanto_fennel_cut","un05_driftveil_clay_event","un05_driftveil_clay_chargestone_reward","un06_chargestone_crystal_event","un06_chargestone_bw1_contract","un06_chargestone_opening_event")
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
                                  stdout=f,stderr=subprocess.STDOUT,timeout=300,check=False).returncode
            note=profile/"proof.txt"
            if rc or not note.is_file():
                detail=profile/"error.txt"
                raise RuntimeError((detail if detail.is_file() else profile/"log.txt").read_text(errors="replace")[-5000:])
            proof_lines=note.read_text().splitlines()
            require(len(proof_lines)==2 and proof_lines[0]==nonce and not any((profile/"saves").iterdir()),
                    "missing native proof or unexpected scratch save")
            require(proof_lines[1]=="2:1:1:5:reentry","wrong composed warning, reward and crystal receipt")
    finally:
        for p,original in originals.items():
            p.write_bytes(original)
        for p in changed:
            p.unlink()
    require({p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}==stock_maps,
            "stock maps changed")
    require(all(p.read_bytes()==raw for p,raw in originals.items()) and all(not p.exists() for p in staged),
            "scratch cleanup changed original tables or left files")
    print("UNOVA_UN06_CHARGESTONE_OPENING_SUBLEVEL_COMPOSED_NATIVE_SCRATCH_OK",json.dumps({
        "engine_tested":True,"native_transfers":5,"lower_stairs":2,"same_state_after_reentry":True,"blocked_controls":3,"actual_reentry_walk":True,"auto_slide":False,
        "crystal_event_installed":True,"persisted_crystals":1,"same_regional_state":True,"stock_lucky_egg_added":1,"warning_lines":2,"early_n_battles":0,"mistralton_open":False,"temporary_maps":[4014,4051],"stock_maps_unchanged":207,
        "campaign_active":False,"castle_active":False,"archives_or_images_uploaded":0,"scratch_saves":0,
        "published":False},sort_keys=True))


if __name__=="__main__":
    run()
