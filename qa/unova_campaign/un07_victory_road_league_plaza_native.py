"""Victory Road native stair circuit only, League threshold sealed."""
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
from un07_victory_road_neutral_layout import probe as storage_source,TOWER_SHA,TOWER_SLOT
from un07_league_plaza_layout import VICTORY,probe as plaza_source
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
    require(not aud["stairs_installed"] and not aud["league_open"],"wrong isolated Victory Road terrain")
    storage=loads(packed["victory_road"])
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
    png=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Graphics/Tilesets/Caves.png"],
                                stderr=subprocess.PIPE,timeout=35)
    require(sha256(png).hexdigest()==TOWER_SHA,"unexpected PNG bytes")
    name="BlueUnovaVictoryRoadCaveQA"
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
    porch(storage,(55,0),(55,1))
    porch(plaza,VICTORY,(19,28))
    for eid,(point,other) in enumerate((
        ((16,32),(25,34)),((24,35),(15,32)),((35,24),(46,25)),
        ((45,26),(34,24)),((57,13),(47,7)),((46,8),(56,13)),
    ),1):
        page=event_page(warp=(4074,*other),touch=True)
        move=command(201,0,4074,*other,8 if eid%2 else 2,0)
        if eid%2:
            move.attrs["@indent"]=1
            guard=f"BlueUnovaVictoryRoadNeutral.open?({point[0]},{point[1]})".encode()
            page.attrs["@list"]=[command(111,12,guard),move,command(412),command(0)]
        else:
            page.attrs["@list"]=[move,command(0)]
        storage.attrs["@events"][eid]=ruby("RPG::Event",id=eid,name=b"UN07 QA Victory Road neutral stair",
            x=point[0],y=point[1],pages=[page])
    onward=event_page(warp=(4045,19,28),touch=True)
    move=command(201,0,4045,19,28,8,0)
    move.attrs["@indent"]=1
    onward.attrs["@list"]=[command(111,12,b"BlueUnovaVictoryRoadNeutral.league?"),move,command(412),command(0)]
    storage.attrs["@events"][7]=ruby("RPG::Event",id=7,name=b"UN07 League exterior only",x=55,y=0,pages=[onward])
    return_page=event_page(warp=(4074,55,1),touch=True)
    return_page.attrs["@list"]=[command(201,0,4074,55,1,2,0),command(0)]
    plaza.attrs["@events"][1]=ruby("RPG::Event",id=1,name=b"UN07 safe return from League plaza",
        x=VICTORY[0],y=VICTORY[1],pages=[return_page])
    def to_ruby(v):
        if isinstance(v,str):
            return v.encode()
        if isinstance(v,list):
            return [to_ruby(i) for i in v]
        if isinstance(v,dict):
            return {to_ruby(k):to_ruby(i) for k,i in v.items()}
        return v
    staged[data/"blue-unova-victory-road-registry.dat"]=serialize(to_ruby(json.loads(
        (ROOT/"site/public/data/regions.json").read_bytes())))
    staged[data/"blue-unova-victory-road-regions.rb"]=(ROOT/"scripts/battle_polish/Regions.rb").read_bytes()
    for mid,world in ((4074,storage),(4045,plaza)):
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
            require(proof_lines[1]=="3:3:3|8|"+str(scratch),"wrong Victory Road stair receipt")
    finally:
        for p,original in originals.items():
            p.write_bytes(original)
        for p in changed:
            p.unlink()
    require({p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}==stock_maps,
            "stock maps changed")
    require(all(p.read_bytes()==raw for p,raw in originals.items()) and all(not p.exists() for p in staged),
            "scratch cleanup changed original tables or left files")
    print("UNOVA_UN07_VICTORY_ROAD_LEAGUE_PLAZA_ROUNDTRIP_NATIVE_SCRATCH_OK",json.dumps({
        "engine_tested":True,"temporary_maps":[4045,4074],"stock_maps_unchanged":207,
        "native_transfers":8,"stairs_transfers":6,"blocked_controls":3,"badge_checks_prepared":True,
        "league_exterior_reached":True,"elite_active":False,"alder_active":False,"castle_active":False,
        "return_without_badges":True,"campaign_active":False,"archives_or_images_uploaded":0,
        "scratch_saves":scratch,"published":False},sort_keys=True))


if __name__=="__main__":
    run()
