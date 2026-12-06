"""Test the native Nacrene library puzzle in a disposable Windows engine."""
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
from build_johto_events import EVENT_CLASSES, event_page, ruby
from un01_rival_source import REVISION
from un03_kanto_palette_inventory import PREFIX,TILESET_TABLE_SHA
from un04_nacrene_kanto_museum_gym_layout import MUSEUM_PIN,SLOT
from un04_nacrene_library_gate_layout import CONTROLS, check as library_source
from un01_ib02_original_art import portrait, walking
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
    maps={}
    proof=library_source(archive,detached=maps)
    require(proof["one_collision_change"]==[(15,11)],"wrong shelf slot")
    gym=loads(maps["closed"])
    src_table=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Data/Tilesets.rxdata"],
                                      stderr=subprocess.PIPE,timeout=30)
    require(sha256(src_table).hexdigest()==TILESET_TABLE_SHA,"wrong museum collision table")
    museum_tiles=loads(src_table)[SLOT]
    index, tiles, scripts = (data/n for n in ("MapInfos.rxdata","Tilesets.rxdata","Scripts.rxdata"))
    originals={p:p.read_bytes() for p in (index,tiles,scripts)}
    stock_maps={p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}
    infos=loads(originals[index])
    require(len(infos)==len(stock_maps)==207 and
            not ({4018,4040,4047,4066,4067,4048,4076,4078}|set(range(4000,4007)))&infos.keys(), "unexpected map index")
    palettes=loads(originals[tiles])
    staged={}
    png=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Graphics/Tilesets/Museum interior.png"],
                                stderr=subprocess.PIPE,timeout=35)
    require(sha256(png).hexdigest()==MUSEUM_PIN,"unexpected PNG bytes")
    name="BlueUnovaLibraryQA"
    palette=deepcopy(museum_tiles)
    palette.attrs.update({"@name":name.encode(),"@tileset_name":name.encode(),"@autotile_names":[b""]*7,
                          "@panorama_name":b"","@fog_name":b"","@battleback_name":b""})
    gym.attrs["@tileset_id"]=len(palettes)
    palettes.append(palette)
    staged[game/"Graphics"/"Tilesets"/(name+".png")]=png
    require(not gym.attrs["@events"],"expected clean draft")
    actors={"carter_win":("Carter","N"),"satomi_win":("Satomi","Juniper"),"lydia_win":("Lydia","Bianca")}
    for i,(step,(x,y)) in enumerate(CONTROLS.items(),1):
        sprite=""
        if step in actors:
            label,role=actors[step]
            sprite="BlueUnovaQALibrary"+label
            staged[game/"Graphics"/"Characters"/(sprite+".png")]=walking(role)
        page=event_page(script=f"BlueUnovaNacreneLibrary.play(:{step})",sprite=sprite)
        # Book cells are solid terrain; use a tile graphic for native action-button checks.
        if not sprite:
            # Match the existing shelf tile, with normal depth and the same passage map.
            page.attrs["@graphic"].attrs["@tile_id"]=maps["shelf_tile"]
        gym.attrs["@events"][i]=ruby("RPG::Event",id=i,name=("UN04 QA "+step).encode(),
                                      x=x,y=y-1,pages=[page])
    infos[4036]=ruby("RPG::MapInfo",name=b"Unova QA: Library",parent_id=0,
                    order=len(infos)+1,expanded=False,scroll_x=0,scroll_y=0)
    staged[data/"Map4036.rxdata"]=serialize(gym,EVENT_CLASSES)
    require(len(infos)==208 and not ({4035,4037,4040,4048,4066,4076}|set(range(4000,4007)))&infos.keys(),
            "wrong isolated map index")
    def to_ruby(v):
        if isinstance(v,str):
            return v.encode()
        if isinstance(v,list):
            return [to_ruby(i) for i in v]
        if isinstance(v,dict):
            return {to_ruby(k):to_ruby(i) for k,i in v.items()}
        return v
    staged[data/"blue-unova-library-registry.dat"]=serialize(to_ruby(json.loads(
        (ROOT/"site/public/data/regions.json").read_bytes())))
    staged[data/"blue-unova-library-regions.rb"]=(ROOT/"scripts/battle_polish/Regions.rb").read_bytes()
    for label,role in (("CARTER","N"),("SATOMI","Bianca"),("LYDIA","Bianca")):
        staged[game/"Graphics"/"Trainers"/("UNOVA_QA_KANTO_LIBRARY_"+label+".png")]=portrait(role)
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
        modules=("un03_kanto_fennel_cut","un03_kanto_dreamyard_cut_event","un03_fennel_followup",
                 "un04_nacrene_bw1_contract","un04_nacrene_library_event")
        runtime=b"\n".join(Path(__file__).with_name(n+".rb").read_bytes() for n in modules)
        constant=f"\nBlueUnovaNacreneLibrary.const_set(:SHELF_TILE,{maps['shelf_tile']})\n".encode("ascii")
        scripts.write_bytes(patch(originals[scripts],parts[0]+b"end\n"+runtime+constant+Path(__file__).with_suffix(".rb").read_bytes()))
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
            require(proof_lines[1]=="4:5:3:1:1","wrong library puzzle receipt")
    finally:
        for p,original in originals.items():
            p.write_bytes(original)
        for p in changed:
            p.unlink()
    require({p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}==stock_maps,
            "stock maps changed")
    require(all(p.read_bytes()==raw for p,raw in originals.items()) and all(not p.exists() for p in staged),
            "scratch cleanup changed original tables or left files")
    print("UNOVA_UN04_NACRENE_LIBRARY_PUZZLE_NATIVE_SCRATCH_OK",json.dumps({
        "engine_tested":True,"battle_decisions":[1,1,2,1],"books_read_once":5,"blocked_controls":3,
        "one_shelf_tile_changed":True,"opened_survives_map_reload":True,"temporary_maps":[4036],
        "n_hawes_prepared":True,"stock_maps_unchanged":207,"lenora_battle_installed":False,
        "campaign_active":False,"castle_active":False,"archives_or_images_uploaded":0,"scratch_saves":0,
        "published":False},sort_keys=True))


if __name__=="__main__":
    run()
