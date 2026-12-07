"""Native Royal Unova Tuesday and Subway normal single fixtures in the White postgame."""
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
from un11_optional_area_layouts import build as optional_zone,two_regions,CAVES
from un04_castelia_kanto_layout import draw as castelia_source
from un05_nimbasa_kanto_layout import probe as nimbasa_source
from author_sinnoh_playable_j10 import build_rxdata
from generate_sinnoh_original_j10a import GRASS,PATH,WATER,TREE,FENCE,ROCK,LAMP,FLOWERS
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
    coast,interior=two_regions(archive)
    atl=coast[0]
    role={0:0,GRASS:atl["grass"],PATH:atl["path"],WATER:atl["water_barrier"],TREE:atl["tree_barrier"],
          FENCE:atl["fence_barrier"],ROCK:atl["rock_barrier"],LAMP:atl["trim_passable"],FLOWERS:atl["flower_passable"]}
    raw=castelia_source()
    city=loads(build_rxdata({**raw,"tileset_id":1,"layers":[
        *[[role[code] for code in layer] for layer in raw["layers"][:2]],[0]*(raw["width"]*raw["height"])]},b""))
    targets={}
    nimbasa_source(archive,detached=targets)
    nimbasa=loads(targets["nimbasa"])
    train=loads(optional_zone("battle_subway",coast,interior)[0])
    deck=loads(optional_zone("royal_unova",coast,interior)[0])
    cave=deepcopy(interior[1])
    station_art="BlueUnovaSubwaySingleQA"
    cave.attrs.update({"@name":station_art.encode(),"@tileset_name":station_art.encode(),
        "@autotile_names":[b""]*7,"@panorama_name":b"","@fog_name":b"","@battleback_name":b""})
    tr_img=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Graphics/Tilesets/Caves.png"],
                                    stderr=subprocess.PIPE,timeout=35)
    require(sha256(tr_img).hexdigest()==CAVES,"wrong Kanto station palette")
    cave_id=len(palettes)
    palettes.append(cave)
    staged[game/"Graphics"/"Tilesets"/(station_art+".png")]=tr_img
    mount(city,1,(31,32),4064,(20,22),8,b"BlueUnovaNativeFacilitiesQA.board")
    mount(deck,1,(20,23),4010,(31,31),2,b"BlueUnovaNativeFacilitiesQA.leave_ship")
    mount(nimbasa,1,(35,25),4009,(18,25),8,b"BlueUnovaNativeFacilitiesQA.station")
    mount(train,1,(18,26),4038,(34,25),4,b"BlueUnovaNativeFacilitiesQA.leave_train")
    for kind,area,anchors in (("SHIP",deck,[(17,6),(20,6),(23,6)]),
                              ("TRAIN",train,[(9,16),(12,16),(15,16),(18,16),(21,16),(24,16),(27,16)])):
        for i,(x,y) in enumerate(anchors):
            sprite="BlueUnovaOptionalFacility"+kind
            staged[game/"Graphics"/"Characters"/(sprite+".png")]=walking("Father" if kind=="SHIP" else "Cheren")
            who=f"UN11_FACILITY_{kind}_{i+1}"
            page=event_page(script=f'BlueUnovaNativeFacilitiesQA.challenge("{who}",[{x},{y}])',sprite=sprite)
            area.attrs["@events"][10+i]=ruby("RPG::Event",id=10+i,name=who.encode(),x=x,y=y-1,pages=[page])
    for mid,world in ((4010,city),(4064,deck),(4038,nimbasa),(4009,train)):
        world.attrs["@tileset_id"]=cave_id if mid==4009 else annex.attrs["@tileset_id"]
        infos[mid]=ruby("RPG::MapInfo",name=b"Unova QA optional facility",parent_id=0,
                        order=len(infos)+1,expanded=False,scroll_x=0,scroll_y=0)
        staged[data/f"Map{mid}.rxdata"]=serialize(world,EVENT_CLASSES)
    for mid,world in ((4040,storage),(4022,hub),(4045,annex)):
        infos[mid]=ruby("RPG::MapInfo",name=b"Unova QA Victory Road stairs",parent_id=0,
                        order=len(infos)+1,expanded=False,scroll_x=0,scroll_y=0)
        staged[data/f"Map{mid}.rxdata"]=serialize(world,EVENT_CLASSES)
    require(len(infos)==214 and not ({4012,4014,4025,4033,4034,4041,4053,4055,4068,4069}|set(range(4000,4007)))&infos.keys(),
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
        modules=("un03_kanto_fennel_cut","un09_castle_finale_bw1_rosters","un10_bw1_postgame_league_rosters","un10_postgame_attempt_and_return_contract","un11_facilities_contract")
        runtime=b"\n".join(Path(__file__).with_name(n+".rb").read_bytes() for n in modules)
        core=Path(__file__).with_name("un10_native_return_same_anchor.rb").read_bytes().replace(b"\r\n",b"\n")
        core=core.replace(b"infos.size==210 && [4022,4040,4045].all?",b"infos.size==214 && [4022,4040,4045].all?",1)
        coach=b'''        t=args.fetch(0)
        if t.name.start_with?("UN11_FACILITY_")
          return BlueUnovaNativeFacilitiesQA.native_battle(t) { super }
        end
        chosen='''
        core=core.replace(b"        t=args.fetch(0)\n        chosen=",coach,1)
        core=core.replace(b"if BlueUnovaPostgameTrialQA::POS.key?($blue_finale_active_trainer&.first) && left.species!=:MAGIKARP",
            b"if (BlueUnovaPostgameTrialQA::POS.key?($blue_finale_active_trainer&.first) || BlueUnovaNativeFacilitiesQA.battling?) && left.species!=:MAGIKARP",1)
        where=core.rfind(b"\nbegin\n  $DEBUG=false")
        require(where>0 and b"BlueUnovaNativeFacilitiesQA.native_battle" in core and
                b"BlueUnovaNativeFacilitiesQA.battling?" in core,"verified native battle controller framing changed")
        scripts.write_bytes(patch(originals[scripts],parts[0]+b"end\n"+runtime+b"\n"+core[:where]+b"\n"+
                                  Path(__file__).with_suffix(".rb").read_bytes()+core[where:]))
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
                        if (now-seen_at>(110 if stamp is not None else 210)) or now-t0>2190:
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
                note=profile/"facilities.txt"
                require(note.is_file() and note.read_text().splitlines()==[nonce,"3|7|4|1000|1|3"],
                        "native service receipt did not match the validated courses")
                slot=profile/"saves"/"File A.rxdata"
                require(slot.is_file() and not slot.is_symlink(),"no regular service File A")
                digest=sha256(slot.read_bytes()).hexdigest()
                with (profile/"reload.log").open("xb") as log:
                    rc=subprocess.run([str(game/"Game.exe")],cwd=game,
                                      env={**env,"BLUE_UNOVA_POSTGAME_RELOAD":"1"},stdin=subprocess.DEVNULL,
                                      stdout=log,stderr=subprocess.STDOUT,timeout=180,check=False).returncode
                cold=profile/"facilities-reload.txt"
                if rc or not cold.is_file():
                    detail=profile/"error.txt"
                    raise RuntimeError((detail if detail.is_file() else profile/"reload.log").read_text(errors="replace")[-7000:])
                require(cold.read_text().splitlines()==[nonce,"3|7|4|1000|1|3"] and sha256(slot.read_bytes()).hexdigest()==digest,
                        "cold service state or save changed")
    finally:
        for p,original in originals.items():
            p.write_bytes(original)
        for p in changed:
            p.unlink()
    require({p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}==stock_maps,
            "stock maps changed")
    require(all(p.read_bytes()==raw for p,raw in originals.items()) and all(not p.exists() for p in staged),
            "scratch cleanup changed original tables or left files")
    print("UNOVA_UN11_ROYAL_TUESDAY_AND_SUBWAY_NORMAL_SINGLE_NATIVE_COLD_OK",json.dumps({
        "engine_tested":True,"royal_tuesday_native_wins":3,"subway_normal_single_native_wins":7,
        "selected_party_size":3,"native_fare":1000,"royal_item_unique":True,"first_round_native_bp":3,
        "native_roundtrip_transfers":4,"cold_hash_unchanged":True,"all_seasons_or_lines_tested":False,
        "stock_maps_unchanged":207,"installed":False,"published":False},sort_keys=True))


if __name__=="__main__":
    run()
