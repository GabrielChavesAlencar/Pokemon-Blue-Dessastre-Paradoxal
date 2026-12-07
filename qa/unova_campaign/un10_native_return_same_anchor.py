"""After the real BW1 rematch and Alder, re-enter the original Castle point for the other dragon."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import secrets
import subprocess
import time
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
from un10_alder_annex_layout import probe as annex_source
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
    annex_source(archive,detached=packed)
    annex=loads(packed["postgame_alder_annex"])
    _,outside=outside_source(archive)
    outside=deepcopy(outside)
    exterior="BlueUnovaAlderAnnexQA"
    blob=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Graphics/Tilesets/Outside.png"],
                                 stderr=subprocess.PIPE,timeout=35)
    require(sha256(blob).hexdigest()==OUTSIDE_SHA,"unexpected League plaza palette")
    outside.attrs.update({"@name":exterior.encode(),"@tileset_name":exterior.encode(),"@autotile_names":[b""]*7,
        "@panorama_name":b"","@fog_name":b"","@battleback_name":b""})
    annex.attrs["@tileset_id"]=len(palettes)
    palettes.append(outside)
    staged[game/"Graphics"/"Tilesets"/(exterior+".png")]=blob
    mount(hub,10,(30,54),4045,(19,9),2,b"BlueUnovaPostgameTrialQA.return_to_plaza")
    mount(annex,10,(19,8),4022,(30,52),8,b"BlueUnovaPostgameTrialQA.open")
    mount(hub,20,(30,38),4045,(53,43),8,b"BlueUnovaPostgameTrialQA.open_annex")
    mount(annex,20,(53,44),4022,(30,37),8,b"BlueUnovaPostgameReturnQA.return_to_hub")
    specs=(((24,39),(7,17),(6,18),(24,40)),((28,39),(26,18),(25,19),(28,40)),
           ((32,39),(48,19),(47,20),(32,40)),((36,39),(48,46),(47,47),(36,40)))
    for i,(door,inside,back,landing) in enumerate(specs):
        mount(hub,2+i,door,4022,inside,8)
        mount(hub,6+i,back,4022,landing,2)
    for i,(name,x,y) in enumerate((("SHAUNTAL",12,6),("GRIMSLEY",34,6),("CAITLIN",56,7),("MARSHAL",56,33),("ALDER",53,31))):
        sprite="BlueUnovaPostgame"+name
        role="N" if i%2 else "Bianca"
        staged[game/"Graphics"/"Characters"/(sprite+".png")]=walking(role)
        staged[game/"Graphics"/"Trainers"/("UNOVA_QA_KANTO_POSTGAME_"+name+".png")]=portrait(role)
        page=event_page(script=f'BlueUnovaPostgameTrialQA.play("{name}")',sprite=sprite)
        dest=hub if i<4 else annex
        dest.attrs["@events"][30+i]=ruby("RPG::Event",id=30+i,name=name.encode(),x=x,y=y,pages=[page])
    mount(storage,1,(8,54),4022,(30,36),2)
    mount(storage,2,(22,42),4040,(31,39),8)
    mount(storage,3,(30,40),4040,(21,42),2)
    mount(storage,4,(40,27),4040,(47,20),8)
    mount(storage,5,(46,21),4040,(39,27),2)
    key="BlueUnovaCastleNAnchorQA"
    staged[game/"Graphics"/"Characters"/(key+".png")]=walking("N")
    page=event_page(script="BlueUnovaPostgameReturnQA.talk",sprite=key)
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
    for mid,world in ((4040,storage),(4022,hub),(4045,annex)):
        infos[mid]=ruby("RPG::MapInfo",name=b"Unova QA Victory Road stairs",parent_id=0,
                        order=len(infos)+1,expanded=False,scroll_x=0,scroll_y=0)
        staged[data/f"Map{mid}.rxdata"]=serialize(world,EVENT_CLASSES)
    require(len(infos)==210 and not ({4012,4014,4025,4033,4034,4041,4053,4055,4068,4069}|set(range(4000,4007)))&infos.keys(),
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
        modules=("un03_kanto_fennel_cut","un09_castle_finale_bw1_rosters","un10_bw1_postgame_league_rosters","un10_postgame_attempt_and_return_contract")
        runtime=b"\n".join(Path(__file__).with_name(n+".rb").read_bytes() for n in modules)
        scripts.write_bytes(patch(originals[scripts],parts[0]+b"end\n"+runtime+b"\n"+Path(__file__).with_suffix(".rb").read_bytes()))
        results={}
        for dragon in ("RESHIRAM","ZEKROM"):
            with TemporaryDirectory(dir=temp,prefix="blue-unova-first-dragon-") as td:
                profile=Path(td)
                for dest in ("appdata","localappdata","saves"):
                    (profile/dest).mkdir()
                nonce=secrets.token_hex(16)
                env={key:value for key,value in os.environ.items() if not any(x in key.upper() for x in ("TOKEN","SECRET","PASSWORD"))}
                env.update(APPDATA=str(profile/"appdata"),LOCALAPPDATA=str(profile/"localappdata"),
                           USERPROFILE=str(profile),BLUE_MAPID_PROFILE=str(profile),BLUE_MAPID_NONCE=nonce,
                           BLUE_UNOVA_FIRST_DRAGON=dragon,GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")
                stage=profile/"stage.txt"
                with (profile/"log.txt").open("xb") as log, subprocess.Popen(
                        [str(game/"Game.exe")],cwd=game,env=env,stdin=subprocess.DEVNULL,
                        stdout=log,stderr=subprocess.STDOUT) as proc:
                    t0=seen_at=time.monotonic()
                    previous=None
                    while proc.poll() is None:
                        time.sleep(2)
                        now=time.monotonic()
                        stamp=stage.stat().st_mtime_ns if stage.is_file() else None
                        if stamp!=previous:
                            previous,seen_at=stamp,now
                        if (now-seen_at>(110 if stamp is not None else 210)) or now-t0>1120:
                            proc.kill()
                            proc.wait(timeout=12)
                            detail=[t.read_text(errors="replace")[-5200:] for t in
                                    (stage,profile/"stage.txt.battle",profile/"stage.txt.graphics",
                                     profile/"error.txt",profile/"log.txt") if t.is_file()]
                            raise RuntimeError(dragon+" stalled in a specific native phase:\n"+"\n".join(detail))
                    rc=proc.returncode
                receipt=profile/"proof.txt"
                if rc or not receipt.is_file():
                    detail=profile/"error.txt"
                    trace=[t.read_text(errors="replace")[-4800:] for t in (profile/"stage.txt",profile/"stage.txt.battle",profile/"stage.txt.graphics") if t.is_file()]
                    raise RuntimeError("\n".join([*trace,(detail if detail.is_file() else profile/"log.txt").read_text(errors="replace")[-5000:]]))
                first="party" if dragon=="RESHIRAM" else "box"
                second="box" if dragon=="RESHIRAM" else "party"
                other="ZEKROM" if dragon=="RESHIRAM" else "RESHIRAM"
                lines=receipt.read_text().splitlines()
                slot=profile/"saves"/"File A.rxdata"
                scratch={x.name for x in (profile/"saves").iterdir()}
                expected=f"{dragon}|{first}|{other}|{second}|2:1:1:1:1:1|3:1:4|22"
                require(len(lines)==2 and lines[0]==nonce,"postgame receipt did not match this disposable session")
                require(lines[1]==expected,"native second capture receipt mismatch: expected "+expected+", got "+repr(lines[1]))
                require(slot.is_file() and not slot.is_symlink(),"no regular disposable File A after the native return")
                # Stock Auto Multi Save may rotate all three autosaves during the longer composition.
                allowed={"File A.rxdata","Auto 1.rxdata","Auto 2.rxdata","Auto 3.rxdata"}
                require(scratch<=allowed,"unexpected disposable slot entries: "+repr(sorted(scratch)))
                require(all(x.is_file() and not x.is_symlink() for x in (profile/"saves").iterdir()),
                        "unexpected non-regular item under the disposable save directory")
                print("UNOVA_UN10_NATIVE_RETURN_BEFORE_RESTART",expected,"scratch slots:",sorted(scratch),flush=True)
                digest=sha256(slot.read_bytes()).hexdigest()
                restart={**env,"BLUE_UNOVA_POSTGAME_RELOAD":"1"}
                with (profile/"reload.log").open("xb") as log:
                    rc=subprocess.run([str(game/"Game.exe")],cwd=game,env=restart,stdin=subprocess.DEVNULL,
                                      stdout=log,stderr=subprocess.STDOUT,timeout=180,check=False).returncode
                durable=profile/"reload.txt"
                if rc or not durable.is_file():
                    detail=profile/"error.txt"
                    raise RuntimeError((detail if detail.is_file() else profile/"reload.log").read_text(errors="replace")[-5000:])
                require(durable.read_text().splitlines()==[nonce,f"{dragon}|{first}|{other}|{second}|1:1:0"] and
                        sha256(slot.read_bytes()).hexdigest()==digest,"cold restart changed receipts or File A")
                print("UNOVA_UN10_NATIVE_RETURN_REOPENED",dragon,other,"same hash",flush=True)
                results[dragon]={"first_storage":first,"second_species":other,"second_storage":second,
                    "trial_decisions":[2,1,1,1,1,1],"second_wild_decisions":[3,1,4],
                    "native_transfers":22,"after_alder":True,"blocked_before_alder":True,
                    "same_anchor":[4040,54,10],"one_each":True,"cold_reload":True,"slot_hash_unchanged":True}
    finally:
        for p,original in originals.items():
            p.write_bytes(original)
        for p in changed:
            p.unlink()
    require({p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}==stock_maps,
            "stock maps changed")
    require(all(p.read_bytes()==raw for p,raw in originals.items()) and all(not p.exists() for p in staged),
            "scratch cleanup changed original tables or left files")
    print("UNOVA_UN10_BOTH_OPPOSITE_DRAGONS_AFTER_REAL_ALDER_AT_SAME_ANCHOR_OK",json.dumps({
        "case_results":results,"engine_tested":True,"temporary_maps":[4022,4040,4045],
        "stock_maps_unchanged":207,"second_dragon_active_in_scratch_only":True,"installed":False,"published":False},sort_keys=True))


if __name__=="__main__":
    run()
