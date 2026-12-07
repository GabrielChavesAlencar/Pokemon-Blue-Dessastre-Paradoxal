"""Finish all six White BW1 Sage interactions with native island HMs and verified rewards."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import secrets
import subprocess
from io import BytesIO
from struct import unpack_from,pack_into
from PIL import Image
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
from unova_lab_windows_doors import stage as pilot_stage
from un11_sage_kanto_layouts import probe as later_source
from un05_cold_storage_layout import probe as cold_source,CAVES
from un06_chargestone_gallery_layout import probe as chargestone_source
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
    with TemporaryDirectory(dir=temp,prefix="blue-unova-pilot-copy-") as copy_dir:
        original_pilot,pilot_cfg=pilot_stage(game,Path(copy_dir)/"pilot")
    require(len(pilot_cfg["doors"])==12 and set(pilot_cfg["ids"])==set(range(4000,4007)),
            "the original seven-map pilot or its twelve doors drifted")
    index_pilot=loads(original_pilot["Data/MapInfos.rxdata"])
    pilot_tiles=loads(original_pilot["Data/Tilesets.rxdata"])
    pilot_slot=len(palettes)
    p_tile=deepcopy(pilot_tiles[-1])
    p_tile.attrs["@id"]=pilot_slot
    palettes.append(p_tile)
    staged[game/"Graphics"/"Tilesets"/"BlueLab_UnovaOpening.png"]=original_pilot["Graphics/Tilesets/BlueLab_UnovaOpening.png"]
    for mid in pilot_cfg["ids"]:
        basename=f"Data/Map{mid:03}.rxdata"
        source=loads(original_pilot[basename])
        baseline=deepcopy(source.attrs["@events"])
        source.attrs["@tileset_id"]=pilot_slot
        infos[mid]=index_pilot[mid]
        mapped=serialize(source,EVENT_CLASSES)
        require(loads(mapped).attrs["@events"]==baseline,"pilot event list was replaced")
        staged[game/basename]=mapped
    nuvema=loads(staged[game/"Data/Map4002.rxdata"])
    windows_baseline=sha256(staged[game/"Data/Map4002.rxdata"]).hexdigest()
    challenge={}
    _,_=outside_source(archive,detached_output=challenge)
    cold={}
    cold_source(archive,detached=cold)
    charged={}
    chargestone_source(archive,detached=charged)
    later={}
    later_source(archive,detached=later)
    interior=deepcopy(loads(src_table)[6])
    caves=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Graphics/Tilesets/Caves.png"],
                                    stderr=subprocess.PIPE,timeout=35)
    require(sha256(caves).hexdigest()==CAVES,"wrong Kanto caves tileset")
    cave_id=len(palettes)
    cave_name="BlueUnovaDrySageCavesQA"
    interior.attrs.update({"@id":cave_id,"@name":cave_name.encode(),"@tileset_name":cave_name.encode(),
        "@autotile_names":[b""]*7,"@panorama_name":b"","@fog_name":b"","@battleback_name":b""})
    palettes.append(interior)
    staged[game/"Graphics"/"Tilesets"/(cave_name+".png")]=caves
    cast=loads(later["relic_castle"])
    yard=loads(challenge["dreamyard"][0])
    warehouse=loads(cold["cold_storage"])
    gallery=loads(charged["after"])
    ecoast,coastal=outside_source(archive)
    coastal=deepcopy(coastal)
    coast_name="BlueUnovaSageCoastalHMsQA"
    coastal.attrs.update({"@name":coast_name.encode(),"@tileset_name":coast_name.encode(),"@autotile_names":[b""]*7,
        "@panorama_name":b"","@fog_name":b"","@battleback_name":b""})
    wet={4059:loads(later["route_14"]),4063:loads(later["route_18"])}
    slot_id=len(palettes)
    roles=ecoast["tiles"]
    water=roles["water_barrier"]["tile"]
    dry=roles["path"]["tile"]
    atlas=Image.open(BytesIO(blob)).convert("RGBA")
    gates=[coastal.attrs[key] for key in ("@passages","@priorities","@terrain_tags")]
    extents=[unpack_from("<5I",gate.data)[4] for gate in gates]
    occupied={row["tile"] for row in roles.values()}
    unused=[t for t in range(384,min(min(extents),384+atlas.height//32*8)) if t not in occupied]
    require(len(unused)>=2 and atlas.width==256,"no spare cells in private QA palette")
    fall,crest=unused[-2:]
    x,y=((water-384)%8)*32,((water-384)//8)*32
    pixel=atlas.crop((x,y,x+32,y+32))
    for ident in (fall,crest):
        atlas.paste(pixel,(((ident-384)%8)*32,((ident-384)//8)*32))
    for gate, values in zip(gates,((15,15,15),(0,0,0),(7,8,9))):
        cells=bytearray(gate.data)
        for ident,value in zip((water,fall,crest),values):
            pack_into("<H",cells,20+ident*2,value)
        gate.data=bytes(cells)
    buffer=BytesIO()
    atlas.save(buffer,format="PNG")
    staged[game/"Graphics"/"Tilesets"/(coast_name+".png")]=buffer.getvalue()
    palettes.append(coastal)
    # Route 14 test-only ascent off the dry central shelf. No map transfers.
    table=wet[4059].attrs["@data"]
    cells=bytearray(table.data)
    _,w,h,d,count=unpack_from("<5I",cells)
    require((w,h,d,count)==(46,34,3,4692),"unexpected coastal dimensions")
    for yy,ident in ((13,dry),(14,crest),(15,fall),(16,fall),(17,fall),(18,fall)):
        pack_into("<H",cells,20+(yy*w+22)*2,ident)
        # The neighboring lane begins in real water so native descent starts while surfing.
        pack_into("<H",cells,20+(yy*w+23)*2,water if yy==13 else ident)
    table.data=bytes(cells)
    areas={4018:(yard,annex.attrs["@tileset_id"],challenge["dreamyard"][3]),
           4046:(cast,annex.attrs["@tileset_id"],(19,10)),
           4015:(warehouse,cave_id,(24,7)),4014:(gallery,cave_id,(19,9)),
           4059:(wet[4059],slot_id,(38,10)),4063:(wet[4063],slot_id,(38,13))}
    def pair(world,pin,excluded=()):
        px,py=pin
        banned=set(excluded)|{(o.attrs["@x"],o.attrs["@y"]) for o in world.attrs["@events"].values()}
        for dy in (0,1,-1,2,-2,3,-3):
            for dx in (0,1,-1,2,-2,3,-3):
                x,y=px+dx,py+dy
                pos,actor=(x,y),(x,y-1)
                if pos not in banned and actor not in banned and all(
                    native_walkable(world,palettes,pt) for pt in (pos,actor)):
                    return pos
        raise RuntimeError("no safe source-proved landing for native dry Sage")
    where={4002:pair(nuvema,(18,16),((10,13),(25,15)))}
    for mid,(world,tile,pin) in areas.items():
        world.attrs["@tileset_id"]=tile
        where[mid]=pair(world,pin)
        infos[mid]=ruby("RPG::MapInfo",name=b"Unova dry Sage test",parent_id=0,
                        order=len(infos)+1,expanded=False,scroll_x=0,scroll_y=0)
        staged[data/f"Map{mid}.rxdata"]=serialize(world,EVENT_CLASSES)
    require(sha256(staged[game/"Data/Map4002.rxdata"]).hexdigest()==windows_baseline,
            "the staged original Nuvema changed")
    staged[data/"blue-unova-sage-native-coordinates.dat"]=serialize({k:list(v) for k,v in where.items()})
    staged[game/"Graphics"/"Characters"/"BlueUnovaLookerQAKanto.png"]=walking("Cheren")
    staged[game/"Graphics"/"Characters"/"BlueUnovaSageQAKanto.png"]=walking("Father")
    for mid,world in ((4040,storage),(4022,hub),(4045,annex)):
        infos[mid]=ruby("RPG::MapInfo",name=b"Unova QA Victory Road stairs",parent_id=0,
                        order=len(infos)+1,expanded=False,scroll_x=0,scroll_y=0)
        staged[data/f"Map{mid}.rxdata"]=serialize(world,EVENT_CLASSES)
    require(len(infos)==223 and not {4012,4025,4033,4034,4041,4053,4055,4068,4069}&infos.keys(),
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
        core=Path(__file__).with_name("un10_native_return_same_anchor.rb").read_bytes().replace(b"\r\n",b"\n")
        start=b"\nbegin\n  $DEBUG=false"
        position=core.rfind(start)
        require(position>0,"approved native return entry changed unexpectedly")
        core=core.replace(b"infos.size==210 && [4022,4040,4045].all?",b"infos.size==223 && [4022,4040,4045].all?",1)
        position=core.rfind(start)
        content=core[:position]+b"\n"+Path(__file__).with_name("un11_native_looker_dry_sages.rb").read_bytes()+b"\n"+Path(__file__).with_suffix(".rb").read_bytes()+core[position:]
        scripts.write_bytes(patch(originals[scripts],parts[0]+b"end\n"+runtime+b"\n"+content))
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
                exact=profile/"all-sages.txt"
                require(exact.is_file() and exact.read_text().splitlines()==[nonce,"1|6|6|1|1"],
                        "Looker, reward or dry Sage receipt was not exact")
                slot=profile/"saves"/"File A.rxdata"
                scratch={x.name for x in (profile/"saves").iterdir()}
                require(slot.is_file() and not slot.is_symlink() and
                        scratch<={"File A.rxdata","Auto 1.rxdata","Auto 2.rxdata","Auto 3.rxdata"},
                        "unexpected save output for isolated Sage QA")
                digest=sha256(slot.read_bytes()).hexdigest()
                restart={**env,"BLUE_UNOVA_POSTGAME_RELOAD":"1"}
                with (profile/"reload.log").open("xb") as log:
                    rc=subprocess.run([str(game/"Game.exe")],cwd=game,env=restart,stdin=subprocess.DEVNULL,
                                      stdout=log,stderr=subprocess.STDOUT,timeout=180,check=False).returncode
                durable=profile/"all-sages-reload.txt"
                if rc or not durable.is_file():
                    detail=profile/"error.txt"
                    raise RuntimeError((detail if detail.is_file() else profile/"reload.log").read_text(errors="replace")[-5000:])
                require(durable.read_text().splitlines()==[nonce,"1|6|6|1|1"] and sha256(slot.read_bytes()).hexdigest()==digest,
                        "cold restart lost Sage rewards or modified File A")
                results={"native_looker":True,"native_sages":6,"one_reward_each":True,
                         "not_complete_before_six":True,"actual_surf_and_waterfall":True,"route18_hm05_native_pickup":True,
                         "file_a_cold_hash_unchanged":True,"pilot_door_events_preserved":12}
    finally:
        for p,original in originals.items():
            p.write_bytes(original)
        for p in changed:
            p.unlink()
    require({p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}==stock_maps,
            "stock maps changed")
    require(all(p.read_bytes()==raw for p,raw in originals.items()) and all(not p.exists() for p in staged),
            "scratch cleanup changed original tables or left files")
    print("UNOVA_UN11_LOOKER_ALL_SIX_SAGES_WITH_NATIVE_HMS_AND_COLD_SAVE_OK",json.dumps({
        "engine_tested":True,"cases":results,"stock_maps_unchanged":207,"remaining_hm_sages":0,
        "qa_scenario_transfers_only":True,"original_nuvema_events_preserved_in_clone":True,
        "integrated_travel_agent_retested":False,"installed":False,"published":False},sort_keys=True))


if __name__=="__main__":
    run()
