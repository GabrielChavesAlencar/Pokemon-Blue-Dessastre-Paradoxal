"""Verify the three distinct BW1 Driftveil story scenes in a disposable Windows engine."""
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
from un05_cold_storage_layout import CAVES,probe as storage_source
from un05_driftveil_kanto_layout import probe as driftveil_source
from un03_kanto_corridor_draft import OUTSIDE_SHA,source_cases as outdoors_source
from un01_ib02_original_art import Canvas,ROLES,walking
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
    require(aud["chosen_already_tagged_ice"] and aud["chosen_stock_terrain"]==12,"stock ice tile not verified")
    storage=loads(packed["cold_storage"])
    src_table=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Data/Tilesets.rxdata"],
                                      stderr=subprocess.PIPE,timeout=30)
    require(sha256(src_table).hexdigest()==TILESET_TABLE_SHA,"wrong Kanto cave collision table")
    palette=loads(src_table)[6]
    index, tiles, scripts = (data/n for n in ("MapInfos.rxdata","Tilesets.rxdata","Scripts.rxdata"))
    originals={p:p.read_bytes() for p in (index,tiles,scripts)}
    stock_maps={p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}
    infos=loads(originals[index])
    require(len(infos)==len(stock_maps)==207 and
            not ({4018,4040,4047,4066,4067,4048,4076,4078}|set(range(4000,4007)))&infos.keys(), "unexpected map index")
    palettes=loads(originals[tiles])
    staged={}
    png=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Graphics/Tilesets/Caves.png"],
                                stderr=subprocess.PIPE,timeout=35)
    require(sha256(png).hexdigest()==CAVES,"unexpected PNG bytes")
    name="BlueUnovaColdStorageQA"
    palette=deepcopy(palette)
    palette.attrs.update({"@name":name.encode(),"@tileset_name":name.encode(),"@autotile_names":[b""]*7,
                          "@panorama_name":b"","@fog_name":b"","@battleback_name":b""})
    storage.attrs["@tileset_id"]=len(palettes)
    palettes.append(palette)
    staged[game/"Graphics"/"Tilesets"/(name+".png")]=png
    require(not storage.attrs["@events"],"unexpected Cold Storage event")
    outdoor={}
    require(not driftveil_source(archive,detached=outdoor)["cold_storage_open"],"Driftveil source is already open")
    city=loads(outdoor["driftveil"])
    evidence,outside=outdoors_source(archive)
    blob=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Graphics/Tilesets/Outside.png"],
                                 stderr=subprocess.PIPE,timeout=35)
    require(sha256(blob).hexdigest()==OUTSIDE_SHA,"unexpected outside Kanto bytes")
    outside=deepcopy(outside)
    key="BlueUnovaDriftveilStorageQA"
    outside.attrs.update({"@name":key.encode(),"@tileset_name":key.encode(),
        "@autotile_names":[b""]*7,"@panorama_name":b"","@fog_name":b"","@battleback_name":b""})
    city.attrs["@tileset_id"]=len(palettes)
    palettes.append(outside)
    staged[game/"Graphics"/"Tilesets"/(key+".png")]=blob
    table=city.attrs["@data"]
    cells=bytearray(table.data)
    _,w,h,depth,count=unpack_from("<5I",cells)
    require((w,h,depth,count)==(42,32,3,42*32*3),"Driftveil source changed")
    for y in range(28,32):
        for layer,tile in enumerate((evidence["tiles"]["path"]["tile"],0,0)):
            pack_into("<H",cells,20+2*(layer*w*h+y*w+15),tile)
    table.data=bytes(cells)
    go=event_page(warp=(4015,17,27),touch=True)
    transfer=command(201,0,4015,17,27,8,0)
    transfer.attrs["@indent"]=1
    go.attrs["@list"]=[command(111,12,b"BlueUnovaDriftveilColdGate.entry_open?"),
        transfer,command(412),command(0)]
    back=event_page(warp=(4019,15,30),touch=True)
    back.attrs["@list"]=[command(201,0,4019,15,30,8,0),command(0)]
    cast=((city,1,15,31,go),(city,2,39,13,event_page(script="BlueUnovaDriftveilColdGate.assign",sprite="BlueUnovaQAClay")),
          (storage,1,17,28,back),(storage,2,17,27,event_page(script="BlueUnovaDriftveilColdGate.confirm",touch=True)))
    for world,eid,x,y,page in cast:
        world.attrs["@events"][eid]=ruby("RPG::Event",id=eid,name=b"UN05 QA driftveil dock",
            x=x,y=y,pages=[page])
    staged[game/"Graphics"/"Characters"/"BlueUnovaQAClay.png"]=walking("Father")
    roles={"GhetsisQA":("415044","d4ded1","758b79","c9a892","2b3e34","cap")}
    try:
        ROLES.update(roles)
        for world,eid,x,y,role,fn in ((storage,3,27,4,"Cheren","report"),
            (storage,4,29,4,"Father","take_custody"),(city,3,29,8,"GhetsisQA","release")):
            sprite="BlueUnovaQAPlasmaEnd"+role
            staged[game/"Graphics"/"Characters"/(sprite+".png")]=walking(role)
            world.attrs["@events"][eid]=ruby("RPG::Event",id=eid,name=b"UN05 QA Plasma ending",
                x=x,y=y,pages=[event_page(script="BlueUnovaDriftveilPlasmaClimax."+fn,sprite=sprite)])
    finally:
        for name in roles:
            ROLES.pop(name,None)
    specs=((5,24,3,"Zinzolin","BlueUnovaColdStorageContainer.open"),
           (6,22,4,"GruntM","BlueUnovaColdStorageContainer.fight(:sandile_guard)"),
           (7,26,4,"GruntF","BlueUnovaColdStorageContainer.fight(:trubbish_guard)"),
           (8,27,6,"GruntF","BlueUnovaColdStorageContainer.fight(:liepard_guard)"),
           (9,30,6,"GruntM","BlueUnovaColdStorageContainer.fight(:scraggy_guard)"))
    aliases={
        "Zinzolin":("43526f","d4d4cf","7d86a3","caa886","293148","cap"),
        "GruntM":("394652","e2d8c6","6b7f91","b79878","273341","cap"),
        "GruntF":("42475b","e2d8c6","71818b","c39e7f","323343","cap"),
    }
    try:
        for k,colors in aliases.items():
            ROLES["ColdQA"+k]=colors
        for eid,x,y,role,code in specs:
            name="BlueUnovaColdQA"+role
            staged[game/"Graphics"/"Characters"/(name+".png")]=walking("ColdQA"+role)
            storage.attrs["@events"][eid]=ruby("RPG::Event",id=eid,name=b"UN05 QA Cold Storage",
                x=x,y=y,pages=[event_page(script=code,sprite=name)])
    finally:
        for k in aliases:
            ROLES.pop("ColdQA"+k,None)
    for suffix,role in (("M","GruntM"),("F","GruntF")):
        cap,shirt,stripe,face,outline,_=aliases[role]
        icon=Canvas(160,160,2)
        for x,y,w,h,color in ((25,23,30,44,outline),(30,18,20,18,cap),(34,31,12,12,face),
                               (26,48,28,25,shirt),(37,54,6,6,stripe)):
            icon.rect(x,y,w,h,color)
        staged[game/"Graphics"/"Trainers"/("UNOVA_QA_COLD_PLASMA_"+suffix+".png")]=icon.png()
    def to_ruby(v):
        if isinstance(v,str):
            return v.encode()
        if isinstance(v,list):
            return [to_ruby(i) for i in v]
        if isinstance(v,dict):
            return {to_ruby(k):to_ruby(i) for k,i in v.items()}
        return v
    staged[data/"blue-unova-driftveil-storage-registry.dat"]=serialize(to_ruby(json.loads(
        (ROOT/"site/public/data/regions.json").read_bytes())))
    staged[data/"blue-unova-driftveil-storage-regions.rb"]=(ROOT/"scripts/battle_polish/Regions.rb").read_bytes()
    for mid,world in ((4015,storage),(4019,city)):
        infos[mid]=ruby("RPG::MapInfo",name=b"Unova QA Driftveil dock",parent_id=0,
                        order=len(infos)+1,expanded=False,scroll_x=0,scroll_y=0)
        staged[data/f"Map{mid}.rxdata"]=serialize(world,EVENT_CLASSES)
    require(len(infos)==209 and not ({4020,4021,4038,4039,4040,4050}|set(range(4000,4007)))&infos.keys(),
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
        modules=("un03_kanto_fennel_cut","un05_driftveil_cold_gate_event","un05_cold_storage_bw1_contract",
                 "un05_cold_storage_container_event","un05_driftveil_plasma_climax_event")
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
                                  stdout=f,stderr=subprocess.STDOUT,timeout=540,check=False).returncode
            note=profile/"proof.txt"
            if rc or not note.is_file():
                detail=profile/"error.txt"
                raise RuntimeError((detail if detail.is_file() else profile/"log.txt").read_text(errors="replace")[-5000:])
            proof_lines=note.read_text().splitlines()
            scratch_saves=len(list((profile/"saves").iterdir()))
            require(len(proof_lines)==2 and proof_lines[0]==nonce and {p.name for p in (profile/"saves").iterdir()}<={"Game.rxdata"},
                    "missing native proof or unexpected scratch save")
            require(proof_lines[1]=="2:1:1:1:1|2|16:15:15:16|"+str(scratch_saves),"wrong composed Cold Storage receipt")
    finally:
        for p,original in originals.items():
            p.write_bytes(original)
        for p in changed:
            p.unlink()
    require({p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}==stock_maps,
            "stock maps changed")
    require(all(p.read_bytes()==raw for p,raw in originals.items()) and all(not p.exists() for p in staged),
            "scratch cleanup changed original tables or left files")
    print("UNOVA_UN05_COMPOSED_D_COLD_STORAGE_GHETSIS_NATIVE_SCRATCH_OK",json.dumps({
        "engine_tested":True,"native_transfers":2,"native_ice_distances":[16,15,15,16],"battles":[2,1,1,1,1],"same_regional_state":True,"partner_report":True,
        "clay_custody":True,"ghetsis_releases_team":True,"gym_gate_installed":False,"temporary_maps":[4015,4019],"stock_maps_unchanged":207,
        "campaign_active":False,"castle_active":False,"archives_or_images_uploaded":0,"scratch_saves":scratch_saves,
        "published":False},sort_keys=True))


if __name__=="__main__":
    run()
