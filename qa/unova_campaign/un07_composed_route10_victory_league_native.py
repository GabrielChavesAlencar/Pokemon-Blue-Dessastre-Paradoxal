"""Native Route 10 Cheren and Bianca after the Opelucid antecedents."""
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
from un07_route10_neutral_layout import probe as storage_source
from un03_kanto_corridor_draft import OUTSIDE_SHA
from un01_ib02_original_art import portrait,walking
from struct import pack,pack_into,unpack_from
from un07_victory_road_neutral_layout import probe as cave_source,TOWER_SHA,TOWER_SLOT
from un07_league_plaza_layout import VICTORY,probe as plaza_source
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
    require(aud["badge_checks_attached"]==0 and not aud["league_open"],"wrong Route 10 source")
    storage=loads(packed["route10"])
    src_table=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Data/Tilesets.rxdata"],
                                      stderr=subprocess.PIPE,timeout=30)
    require(sha256(src_table).hexdigest()==TILESET_TABLE_SHA,"wrong Kanto cave collision table")
    palette=loads(src_table)[1]
    index, tiles, scripts = (data/n for n in ("MapInfos.rxdata","Tilesets.rxdata","Scripts.rxdata"))
    originals={p:p.read_bytes() for p in (index,tiles,scripts)}
    stock_maps={p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}
    infos=loads(originals[index])
    require(len(infos)==len(stock_maps)==207 and
            not ({4017,4024,4025,4033,4034,4040,4041,4042,4045,4053,4055,4068}|set(range(4000,4007)))&infos.keys(), "unexpected map index")
    palettes=loads(originals[tiles])
    staged={}
    png=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Graphics/Tilesets/Outside.png"],
                                stderr=subprocess.PIPE,timeout=35)
    require(sha256(png).hexdigest()==OUTSIDE_SHA,"unexpected PNG bytes")
    name="BlueUnovaRoute10RivalsQA"
    palette=deepcopy(palette)
    palette.attrs.update({"@name":name.encode(),"@tileset_name":name.encode(),"@autotile_names":[b""]*7,
                          "@panorama_name":b"","@fog_name":b"","@battleback_name":b""})
    storage.attrs["@tileset_id"]=len(palettes)
    palettes.append(palette)
    staged[game/"Graphics"/"Tilesets"/(name+".png")]=png
    require(not storage.attrs["@events"],"unexpected Cold Storage event")
    for eid,x,y,role,entry in ((1,29,16,"Cheren","fight"),(2,32,16,"Bianca","gift")):
        name="BlueUnovaRoute10"+role+"QA"
        staged[game/"Graphics"/"Characters"/(name+".png")]=walking(role)
        page=event_page(script="BlueUnovaRoute10RivalsQA."+entry,sprite=name)
        storage.attrs["@events"][eid]=ruby("RPG::Event",id=eid,name=b"UN07 QA Route 10 rival sequence",
            x=x,y=y,pages=[page])
    staged[game/"Graphics"/"Trainers"/"UNOVA_QA_KANTO_ROUTE10_CHEREN.png"]=portrait("Cheren")
    terrain=storage.attrs["@data"]
    _,w,h,depth,count=unpack_from("<5I",terrain.data)
    require((w,h,depth,count)==(48,36,3,5184),"unexpected original Route 10 bounds")
    original=unpack_from(f"<{count}H",terrain.data,20)
    nw,nh=59,49
    n=nw*nh
    ground=original[34*w+24]
    wall=original[w*h]
    require(wall!=0 and ground!=0,"unproven Kanto source wall or floor")
    planes=[[ground]*n,[wall]*n,[0]*n]
    for layer in range(3):
        for y in range(h):
            start=layer*w*h+y*w
            planes[layer][y*nw:y*nw+w]=original[start:start+w]
    rows=tuple(range(41,12,-4))
    for y in range(7,46):
        if y not in rows:
            for x in range(53,56):
                planes[1][y*nw+x]=0
    terrain.data=pack(f"<5I{3*n}H",3,nw,nh,3,3*n,*(t for plane in planes for t in plane))
    storage.attrs["@width"],storage.attrs["@height"]=nw,nh
    for eid,y in enumerate(rows,4):
        page=event_page(script="BlueUnovaRoute10BadgeGates.press("+str(eid-4)+")",touch=True)
        storage.attrs["@events"][eid]=ruby("RPG::Event",id=eid,name=b"UN07 QA ordered badge gate",
            x=54,y=y+1,pages=[page])
    pane=storage.attrs["@data"]
    sheet=bytearray(pane.data)
    for layer,tile in enumerate((ground,0,0)):
        pack_into("<H",sheet,20+2*(layer*nw*nh+40),tile)
    pane.data=bytes(sheet)
    door=event_page(warp=(4055,54,44),touch=True)
    move=command(201,0,4055,54,44,8,0)
    move.attrs["@indent"]=1
    door.attrs["@list"]=[command(111,12,b"BlueUnovaRoute10AnnexAfterRival.open?"),move,command(412),command(0)]
    storage.attrs["@events"][3]=ruby("RPG::Event",id=3,name=b"UN07 badge annex after the rival",
        x=40,y=0,pages=[door])
    back=event_page(warp=(4055,40,1),touch=True)
    back.attrs["@list"]=[command(201,0,4055,40,1,2,0),command(0)]
    storage.attrs["@events"][12]=ruby("RPG::Event",id=12,name=b"UN07 return to Route 10",
        x=54,y=45,pages=[back])
    extras={}
    require(not cave_source(archive,detached=extras)["stairs_installed"],"Victory Road already active")
    require(not plaza_source(archive,detached=extras)["victory_road_connected"],"League already active")
    cave,plaza=(loads(extras[key]) for key in ("victory_road","league_plaza"))
    plaza.attrs["@tileset_id"]=storage.attrs["@tileset_id"]
    atlas=loads(src_table)[TOWER_SLOT]
    atlas=deepcopy(atlas)
    cave_png=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Graphics/Tilesets/Caves.png"],
                                     stderr=subprocess.PIPE,timeout=35)
    require(sha256(cave_png).hexdigest()==TOWER_SHA,"wrong Cave atlas for Victory Road")
    atlas_name="BlueUnovaVictoryRoadFinalQA"
    atlas.attrs.update({"@name":atlas_name.encode(),"@tileset_name":atlas_name.encode(),"@autotile_names":[b""]*7,
        "@panorama_name":b"","@fog_name":b"","@battleback_name":b""})
    cave.attrs["@tileset_id"]=len(palettes)
    palettes.append(atlas)
    staged[game/"Graphics"/"Tilesets"/(atlas_name+".png")]=cave_png
    def porch(world,point,inside):
        grid=world.attrs["@data"]
        raw=bytearray(grid.data)
        _,wid,hei,layers,size=unpack_from("<5I",raw)
        require(layers==3 and size==wid*hei*3,"invalid cave or League geometry")
        x,y=point
        a,b=inside
        floor=unpack_from("<H",raw,20+2*(b*wid+a))[0]
        for z,tile in enumerate((floor,0,0)):
            pack_into("<H",raw,20+2*(z*wid*hei+y*wid+x),tile)
        grid.data=bytes(raw)
    porch(cave,(55,0),(55,1))
    porch(cave,(8,46),(8,45))
    porch(plaza,VICTORY,(19,28))
    into=event_page(warp=(4074,8,44),touch=True)
    mv=command(201,0,4074,8,44,8,0)
    mv.attrs["@indent"]=1
    into.attrs["@list"]=[command(111,12,b"BlueUnovaVictoryRoadNeutral.complete_badge_checks?"),mv,command(412),command(0)]
    storage.attrs["@events"][13]=ruby("RPG::Event",id=13,name=b"UN07 badge annex to Victory Road",
        x=54,y=7,pages=[into])
    out=event_page(warp=(4055,54,8),touch=True)
    out.attrs["@list"]=[command(201,0,4055,54,8,2,0),command(0)]
    cave.attrs["@events"][8]=ruby("RPG::Event",id=8,name=b"UN07 return from Victory Road",
        x=8,y=46,pages=[out])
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
        cave.attrs["@events"][eid]=ruby("RPG::Event",id=eid,name=b"UN07 QA Victory Road neutral stair",
            x=point[0],y=point[1],pages=[page])
    onward=event_page(warp=(4045,19,28),touch=True)
    move=command(201,0,4045,19,28,8,0)
    move.attrs["@indent"]=1
    onward.attrs["@list"]=[command(111,12,b"BlueUnovaVictoryRoadNeutral.league?"),move,command(412),command(0)]
    cave.attrs["@events"][7]=ruby("RPG::Event",id=7,name=b"UN07 League exterior only",x=55,y=0,pages=[onward])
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
    staged[data/"blue-unova-route10-rivals-registry.dat"]=serialize(to_ruby(json.loads(
        (ROOT/"site/public/data/regions.json").read_bytes())))
    staged[data/"blue-unova-route10-rivals-regions.rb"]=(ROOT/"scripts/battle_polish/Regions.rb").read_bytes()
    for mid,world in ((4055,storage),(4074,cave),(4045,plaza)):
        infos[mid]=ruby("RPG::MapInfo",name=b"Unova QA Route 10 checks",parent_id=0,
                        order=len(infos)+1,expanded=False,scroll_x=0,scroll_y=0)
        staged[data/f"Map{mid}.rxdata"]=serialize(world,EVENT_CLASSES)
    require(len(infos)==210 and not ({4012,4014,4025,4033,4034,4040,4041,4053,4042,4068,4069}|set(range(4000,4007)))&infos.keys(),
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
        modules=("un03_kanto_fennel_cut","un07_route10_cheren_bw1_roster")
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
            require(proof_lines[1]=="3:2:1|3|8:12|1|"+str(scratch),"wrong final UN07 composed receipt")
    finally:
        for p,original in originals.items():
            p.write_bytes(original)
        for p in changed:
            p.unlink()
    require({p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}==stock_maps,
            "stock maps changed")
    require(all(p.read_bytes()==raw for p,raw in originals.items()) and all(not p.exists() for p in staged),
            "scratch cleanup changed original tables or left files")
    print("UNOVA_UN07_ROUTE10_BADGES_VICTORY_ROAD_LEAGUE_COMPOSED_NATIVE_SCRATCH_OK",json.dumps({
        "engine_tested":True,"temporary_maps":[4045,4055,4074],"stock_maps_unchanged":207,
        "battle_decisions":[2,1],"local_badge_checks":8,"native_transfers":12,
        "previous_opelucid_prepared":True,"earned_rival_win_and_bianca_gift":True,"badge_checks_prepared":False,
        "league_plaza_reached":True,"elite_active":False,"alder_active":False,
        "campaign_active":False,"castle_active":False,"archives_or_images_uploaded":0,
        "scratch_saves":scratch,"published":False},sort_keys=True))


if __name__=="__main__":
    run()
