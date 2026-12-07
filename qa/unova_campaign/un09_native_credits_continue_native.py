"""Native return from Castle 4040 after source proof; no scene, encounter or legendary return."""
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
from un09_castle_neutral_layout import probe as storage_source
from un08_elite_neutral_landings import probe as hub_source
from un03_kanto_gym_source import GYM_SHA as TOWER_SHA,GYM_SLOT as TOWER_SLOT
from un01_ib02_original_art import Canvas,ROLES,portrait,walking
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
    require(aud["castle_reserved_only"] and not aud["door_proof"] and not aud["encounter_proof"],"wrong isolated Elite halls source")
    storage=loads(packed["castle_neutral_4040"])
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
    png=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Graphics/Tilesets/Gyms interior.png"],
                                stderr=subprocess.PIPE,timeout=35)
    require(sha256(png).hexdigest()==TOWER_SHA,"unexpected PNG bytes")
    name="BlueUnovaCastleEmptyQA"
    palette=deepcopy(palette)
    palette.attrs.update({"@name":name.encode(),"@tileset_name":name.encode(),"@autotile_names":[b""]*7,
                          "@panorama_name":b"","@fog_name":b"","@battleback_name":b""})
    storage.attrs["@tileset_id"]=len(palettes)
    palettes.append(palette)
    staged[game/"Graphics"/"Tilesets"/(name+".png")]=png
    require(not storage.attrs["@events"],"unexpected Cold Storage event")
    require(not hub_source(archive,detached=packed)["trainer_active"],"wrong neutral Elite hub source")
    hub=loads(packed["elite_hub_chambers"])
    hub.attrs["@tileset_id"]=storage.attrs["@tileset_id"]
    def mount(world,eid,pos,mid,to,facing,guard=None):
        page=event_page(warp=(mid,*to),touch=True)
        move=command(201,0,mid,*to,facing,0)
        if guard:
            move.attrs["@indent"]=1
            page.attrs["@list"]=[command(111,12,guard),move,command(412),command(0)]
        else:
            page.attrs["@list"]=[move,command(0)]
        world.attrs["@events"][eid]=ruby("RPG::Event",id=eid,name=b"UN09 QA neutral Castle walking door",
            x=pos[0],y=pos[1],pages=[page])
    mount(hub,1,(30,35),4040,(8,53),8,b"BlueUnovaCastleEmptyGate.open?")
    mount(storage,1,(8,54),4022,(30,36),2)
    mount(storage,2,(22,42),4040,(31,39),8)
    mount(storage,3,(30,40),4040,(21,42),2)
    mount(storage,4,(40,27),4040,(47,20),8)
    mount(storage,5,(46,21),4040,(39,27),2)
    key="BlueUnovaCastleNAnchorQA"
    staged[game/"Graphics"/"Characters"/(key+".png")]=walking("N")
    page=event_page(script="BlueUnovaFirstDragonEventQA.talk",sprite=key)
    storage.attrs["@events"][6]=ruby("RPG::Event",id=6,name=b"UN09 QA neutral finale anchor actor",
        x=54,y=9,pages=[page])
    roles={"CastleGhetsisQA":("415044","d4ded1","758b79","c9a892","2b3e34","cap")}
    ROLES.update(roles)
    try:
        for eid,x,y,name,role,fn in (
            (7,58,11,"GHETSIS","CastleGhetsisQA","BlueUnovaFinaleBattlesQA.fight(:ghetsis)"),
            (8,56,7,"N","N","BlueUnovaFinaleBattlesQA.final_words")
        ):
            sprite="BlueUnovaFinale"+name
            staged[game/"Graphics"/"Characters"/(sprite+".png")]=walking(role)
            staged[game/"Graphics"/"Trainers"/("UNOVA_QA_KANTO_CASTLE_"+name+".png")]=portrait(role)
            actor=event_page(script=fn,sprite=sprite)
            storage.attrs["@events"][eid]=ruby("RPG::Event",id=eid,name=b"UN09 QA finale role",
                x=x,y=y,pages=[actor])
    finally:
        for key in roles:
            del ROLES[key]
    backdrop=Canvas(768,576,1)
    backdrop.rect(0,0,768,576,"292721")
    for y in range(0,576,32):
        shade=("2e2b23","322f26","373126")[(y//32)%3]
        backdrop.rect(0,y,768,29,shade)
    for x in (22,724):
        backdrop.rect(x,0,22,576,"3a3428")
        backdrop.rect(x+2,0,3,576,"56503b")
    staged[game/"Graphics"/"Titles"/"BlueUnovaKantoCreditsQA.png"]=backdrop.png()
    def to_ruby(v):
        if isinstance(v,str):
            return v.encode()
        if isinstance(v,list):
            return [to_ruby(i) for i in v]
        if isinstance(v,dict):
            return {to_ruby(k):to_ruby(i) for k,i in v.items()}
        return v
    staged[data/"blue-unova-castle-neutral-registry.dat"]=serialize(to_ruby(json.loads(
        (ROOT/"site/public/data/regions.json").read_bytes())))
    staged[data/"blue-unova-castle-neutral-regions.rb"]=(ROOT/"scripts/battle_polish/Regions.rb").read_bytes()
    for mid,world in ((4040,storage),(4022,hub)):
        infos[mid]=ruby("RPG::MapInfo",name=b"Unova QA Victory Road stairs",parent_id=0,
                        order=len(infos)+1,expanded=False,scroll_x=0,scroll_y=0)
        staged[data/f"Map{mid}.rxdata"]=serialize(world,EVENT_CLASSES)
    require(len(infos)==209 and not ({4012,4014,4025,4033,4034,4045,4041,4053,4055,4068,4069}|set(range(4000,4007)))&infos.keys(),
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
        modules=("un03_kanto_fennel_cut","un09_castle_finale_bw1_rosters")
        runtime=b"\n".join(Path(__file__).with_name(n+".rb").read_bytes() for n in modules)
        scripts.write_bytes(patch(originals[scripts],parts[0]+b"end\n"+runtime+b"\n"+Path(__file__).with_suffix(".rb").read_bytes()))
        results={}
        for dragon in ("ZEKROM",):
            with TemporaryDirectory(dir=temp,prefix="blue-unova-first-dragon-") as td:
                profile=Path(td)
                for dest in ("appdata","localappdata","saves"):
                    (profile/dest).mkdir()
                nonce=secrets.token_hex(16)
                env={key:value for key,value in os.environ.items() if not any(x in key.upper() for x in ("TOKEN","SECRET","PASSWORD"))}
                env.update(APPDATA=str(profile/"appdata"),LOCALAPPDATA=str(profile/"localappdata"),
                           USERPROFILE=str(profile),BLUE_MAPID_PROFILE=str(profile),BLUE_MAPID_NONCE=nonce,
                           BLUE_UNOVA_FIRST_DRAGON=dragon,GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")
                with (profile/"log.txt").open("xb") as log:
                    try:
                        rc=subprocess.run([str(game/"Game.exe")],cwd=game,env=env,stdin=subprocess.DEVNULL,
                                          stdout=log,stderr=subprocess.STDOUT,timeout=680,check=False).returncode
                    except subprocess.TimeoutExpired as err:
                        last=profile/"stage.txt"
                        progress=last.read_text() if last.is_file() else "before valid setup"
                        raise RuntimeError(dragon+" native finale timed out at "+progress) from err
                receipt=profile/"proof.txt"
                if rc or not receipt.is_file():
                    report=profile/"error.txt"
                    diagnostic = [p.read_text(errors="replace")[-3600:] for p in (profile/"stage.txt", profile/"stage.txt.battle") if p.is_file()]
                    raise RuntimeError(dragon+": "+"\n".join([*diagnostic,(report if report.is_file() else profile/"log.txt").read_text(errors="replace")[-5000:]]))
                lines=receipt.read_text().splitlines()
                body="party" if dragon=="RESHIRAM" else "box"
                saves={path.name for path in (profile/"saves").iterdir()}
                require(len(lines)==2 and lines[0]==nonce and "File A.rxdata" in saves and saves<={"Auto 1.rxdata","File A.rxdata"}, "missing secure native QA receipt")
                require(lines[1]==f"{dragon}|{body}|3:1:4|N2:1:G2:1|2:1:1|{len(saves)}", "wrong first-choice or storage receipt")
                saved=profile/"saves"/"File A.rxdata"
                require(not saved.is_symlink() and saved.is_file() and saved.stat().st_size>100,
                        "Continue fixture must use only the verified disposable slot")
                before=sha256(saved.read_bytes()).hexdigest()
                with (profile/"continue.log").open("xb") as log:
                    ret=subprocess.run([str(game/"Game.exe")],cwd=game,
                        env={**env,"BLUE_UNOVA_FINALE_CONTINUE":"1"},stdin=subprocess.DEVNULL,
                        stdout=log,stderr=subprocess.STDOUT,timeout=230,check=False).returncode
                report=profile/"continue.txt"
                if ret or not report.is_file():
                    detail=profile/"error.txt"
                    raise RuntimeError("Continue "+(detail if detail.is_file() else profile/"continue.log").read_text(errors="replace")[-6000:])
                require(report.read_text().splitlines()==[nonce,"File A|ZEKROM|box|4022|30|36|1:0"] and
                    sha256(saved.read_bytes()).hexdigest()==before,"Continue did not preserve the recorded native slot")
                results[dragon]={"storage":body,"native_credits":True,"accelerated_scrolling_in_qa":True,
                    "continue_menu":True,"slot_hash_unchanged":True,"capture_and_finale_preserved":True}
    finally:
        for p,original in originals.items():
            p.write_bytes(original)
        for p in changed:
            p.unlink()
    require({p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}==stock_maps,
            "stock maps changed")
    require(all(p.read_bytes()==raw for p,raw in originals.items()) and all(not p.exists() for p in staged),
            "scratch cleanup changed original tables or left files")
    print("UNOVA_UN09_NATIVE_CREDITS_AND_CONTINUE_FINALE_SCRATCH_OK",json.dumps({
        "engine_tested":True,"temporary_maps":[4022,4040],"stock_maps_unchanged":207,"case_results":results,
        "displayed_native_credits_once":True,"full_speed_visual_review_claimed":False,"saved_native_continuation":True,
        "second_dragon_active":False,"alder_battle_active":False,"campaign_active":False,
        "castle_integrated":False,"archives_or_images_uploaded":0,"published":False},sort_keys=True))


if __name__=="__main__":
    run()
