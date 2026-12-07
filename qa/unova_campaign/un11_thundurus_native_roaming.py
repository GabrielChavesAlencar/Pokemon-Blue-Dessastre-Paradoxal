"""Exercise the stock White Thundurus roamer across two already reserved maps."""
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
from un06_mistralton_route7_layout import probe as layout_source
from un02_route2_passability import native_walkable
from un03_kanto_corridor_draft import OUTSIDE_SHA,source_cases as outside_source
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
    aud=layout_source(archive,detached=packed)
    require(set(packed)=={"mistralton","route7"} and not aud["engine_tested"],"unexpected White roaming route source")
    worlds={4032:loads(packed["mistralton"]),4052:loads(packed["route7"])}
    index, tiles, scripts = (data/n for n in ("MapInfos.rxdata","Tilesets.rxdata","Scripts.rxdata"))
    originals={p:p.read_bytes() for p in (index,tiles,scripts)}
    stock_maps={p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}
    infos=loads(originals[index])
    require(len(infos)==len(stock_maps)==207 and
            not ({4017,4024,4025,4033,4034,4040,4041,4042,4045,4053,4055,4068}|set(range(4000,4007)))&infos.keys(), "unexpected map index")
    palettes=loads(originals[tiles])
    staged={}
    _,outside=outside_source(archive)
    outside=deepcopy(outside)
    blob=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Graphics/Tilesets/Outside.png"],
                                 stderr=subprocess.PIPE,timeout=35)
    require(sha256(blob).hexdigest()==OUTSIDE_SHA,"unexpected Kanto outside source")
    title="BlueUnovaLeagueNeutralQA"
    outside.attrs.update({"@name":title.encode(),"@tileset_name":title.encode(),"@autotile_names":[b""]*7,
        "@panorama_name":b"","@fog_name":b"","@battleback_name":b""})
    slot_id=len(palettes)
    palettes.append(outside)
    staged[game/"Graphics"/"Tilesets"/(title+".png")]=blob
    def door(mid,eid,point,target,dest):
        g=worlds[mid]
        page=event_page(warp=(target,*dest),touch=True)
        g.attrs["@events"][eid]=ruby("RPG::Event",id=eid,name=b"UN11 QA roaming travel",
            x=point[0],y=point[1],pages=[page])
    require(all(native_walkable(worlds[4032],[None,outside],pos) for pos in ((42,18),(41,18))) and
            all(native_walkable(worlds[4052],[None,outside],pos) for pos in ((0,24),(1,24))),
            "roaming fixture portal is blocked")
    door(4032,1,(42,18),4052,(1,24))
    door(4052,1,(0,24),4032,(41,18))
    for mid,world in worlds.items():
        world.attrs["@tileset_id"]=slot_id
        require(set(world.attrs["@events"])=={1},"roaming fixture actor or door scope")
        infos[mid]=ruby("RPG::MapInfo",name=(b"Unova QA Route 07" if mid==4052 else b"Unova QA Mistralton City"),parent_id=0,
                        order=len(infos)+1,expanded=False,scroll_x=0,scroll_y=0)
        staged[data/f"Map{mid}.rxdata"]=serialize(world,EVENT_CLASSES)
    require(len(infos)==209 and not ({4012,4014,4025,4033,4034,4040,4041,4053,4055,4068,4069}|set(range(4000,4007)))&infos.keys(),
            "wrong isolated annex map index")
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
        scripts.write_bytes(patch(originals[scripts],parts[0]+b"end\n"+Path(__file__).with_suffix(".rb").read_bytes()))
        with TemporaryDirectory(dir=temp,prefix="blue-unova-stock-roamer-") as td:
            profile=Path(td)
            for folder in ("appdata","localappdata","saves"):
                (profile/folder).mkdir()
            nonce=secrets.token_hex(16)
            env={key:value for key,value in os.environ.items() if not any(z in key.upper() for z in ("TOKEN","SECRET","PASSWORD"))}
            env.update(APPDATA=str(profile/"appdata"),LOCALAPPDATA=str(profile/"localappdata"),
                       USERPROFILE=str(profile),BLUE_MAPID_PROFILE=str(profile),BLUE_MAPID_NONCE=nonce,
                       GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")
            with (profile/"log.txt").open("xb") as log:
                rc=subprocess.run([str(game/"Game.exe")],cwd=game,env=env,stdin=subprocess.DEVNULL,
                                  stdout=log,stderr=subprocess.STDOUT,timeout=320,check=False).returncode
            note=profile/"proof.txt"
            if rc or not note.is_file():
                error=profile/"error.txt"
                raise RuntimeError((error if error.is_file() else profile/"log.txt").read_text(errors="replace")[-7000:])
            lines=note.read_text().splitlines()
            require(len(lines)==2 and lines[0]==nonce,"native wandering receipt nonce mismatch")
            fields=lines[1].split("|")
            require(len(fields)==5 and fields[:1]==["1"] and fields[2:]==["1","1","0"] and
                    int(fields[1]) in (2,4,6,8,10),"native wandering receipt mismatch")
            file=profile/"saves"/"File A.rxdata"
            require(file.is_file() and not file.is_symlink(),"unsafe roamer save output")
            before=sha256(file.read_bytes()).hexdigest()
            with (profile/"cold.log").open("xb") as log:
                rc=subprocess.run([str(game/"Game.exe")],cwd=game,env={**env,"BLUE_UNOVA_ROAM_RELOAD":"1"},
                    stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,timeout=150,check=False).returncode
            cold=profile/"cold.txt"
            if rc or not cold.is_file():
                error=profile/"error.txt"
                raise RuntimeError((error if error.is_file() else profile/"cold.log").read_text(errors="replace")[-7000:])
            require(cold.read_text().splitlines()==[nonce,"1|0"] and sha256(file.read_bytes()).hexdigest()==before,
                    "cold native roam capture was lost or slot changed")
    finally:
        for p,original in originals.items():
            p.write_bytes(original)
        for p in changed:
            p.unlink()
    require({p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}==stock_maps,
            "stock maps changed")
    require(all(p.read_bytes()==raw for p,raw in originals.items()) and all(not p.exists() for p in staged),
            "scratch cleanup changed original tables or left files")
    print("UNOVA_UN11_THUNDURUS_STOCK_ROAM_MOVEMENT_AND_CAPTURE_NATIVE_OK",json.dumps({
        "engine_tested":True,"stock_maps_unchanged":207,"white_species":"THUNDURUS",
        "temporary_maps":[4032,4052],"actual_map_changes":int(fields[1]),"native_roam_hook":True,
        "native_catch_once":True,"cold_profile_hash_unchanged":True,
        "whole_unova_storm_graph_implemented":False,"published":False},sort_keys=True))


if __name__=="__main__":
    run()
