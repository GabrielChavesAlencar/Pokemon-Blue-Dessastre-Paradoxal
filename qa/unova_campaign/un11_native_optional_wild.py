"""Actual optional White BW1 wild battles in isolated canonical MapID fixtures."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import secrets
import subprocess
from io import BytesIO
from struct import pack_into,unpack_from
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
from un11_optional_area_layouts import build as optional_zone,two_regions,SITES,CAVES
from un11_sage_kanto_layouts import probe as sage_sources
from un07_victory_road_neutral_layout import probe as road_source
from un04_pinwheel_kanto_layout import probe as pinwheel_source
from un06_mistralton_route7_layout import probe as route7_source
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
    outdoors,indoors=two_regions(archive)
    areas={name:loads(optional_zone(name,outdoors,indoors)[0]) for name in
           ("mistralton_cave","giant_chasm","abundant_shrine")}
    updates={}; road_source(archive,detached=updates)
    pinwheel_source(archive,detached=updates)
    route7_source(archive,detached=updates)
    sage_sources(archive,detached=updates)
    areas.update(victory_road=loads(updates["victory_road"]),pinwheel_forest=loads(updates["pinwheel_opened"]),
                 route_07=loads(updates["route7"]),relic_castle=loads(updates["relic_castle"]))
    spot={"mistralton_cave":(4031,(35,18),(7,22)), "giant_chasm":(4023,(25,8),(25,37)),
          "abundant_shrine":(4007,(35,12),(7,22)), "victory_road":(4074,(51,23),(46,25)),
          "pinwheel_forest":(4044,(9,7),(15,12)), "route_07":(4052,(17,21),(16,24)),
          "relic_castle":(4046,(31,13),(19,30))}
    sea_id=outdoors[0]["water_barrier"]
    outside_art=Image.open(BytesIO(blob)).convert("RGBA")
    pix_x=((sea_id-384)%8)*32
    pix_y=((sea_id-384)//8)*32
    water_picture=outside_art.crop((pix_x,pix_y,pix_x+32,pix_y+32))
    cave_bits=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Graphics/Tilesets/Caves.png"],
                                       stderr=subprocess.PIPE,timeout=35)
    require(sha256(cave_bits).hexdigest()==CAVES,"wrong Kanto cave source")
    variants={}
    used_for_all=set()
    for world in areas.values():
        tiles_raw=world.attrs["@data"].data
        total=unpack_from("<5I",tiles_raw)[4]
        used_for_all.update(unpack_from(f"<{total}H",tiles_raw,20))
    for is_cave,source,bits,used in ((True,indoors[1],cave_bits,set(indoors[0].values())),
                                      (False,outdoors[1],blob,set(outdoors[0].values()))):
        item=deepcopy(source)
        palette_name="BlueUnovaOptionalCavesQA" if is_cave else "BlueUnovaOptionalOutdoorsQA"
        item.attrs.update({"@name":palette_name.encode(),"@tileset_name":palette_name.encode(),
            "@autotile_names":[b""]*7,"@panorama_name":b"","@fog_name":b"","@battleback_name":b""})
        art=Image.open(BytesIO(bits)).convert("RGBA")
        # Only the private optional tileset receives the reserved sample and the native water tag.
        tables=[item.attrs[n] for n in ("@passages","@priorities","@terrain_tags")]
        maxid=min([384+art.height//32*8,*[unpack_from("<5I",tbl.data)[4] for tbl in tables]])
        water=next(id for id in range(maxid-1,383,-1) if id not in used and id not in used_for_all)
        art.paste(water_picture,(((water-384)%8)*32,((water-384)//8)*32))
        for table,value in zip(tables,(15,0,7)):
            data2=bytearray(table.data)
            pack_into("<H",data2,20+water*2,value)
            table.data=bytes(data2)
        png2=BytesIO()
        art.save(png2,format="PNG")
        staged[game/"Graphics"/"Tilesets"/(palette_name+".png")]=png2.getvalue()
        variants[is_cave]=(len(palettes),water)
        palettes.append(item)
    positions={}
    for name,world in areas.items():
        mid,goal,start=spot[name]
        tile,water=variants[name in ("mistralton_cave","victory_road")]
        world.attrs["@tileset_id"]=tile
        if name in ("mistralton_cave","abundant_shrine"):
            x1,x2=(17,22) if name=="mistralton_cave" else (20,25)
            terrain=world.attrs["@data"]
            dat=bytearray(terrain.data)
            _,width,height,_,_=unpack_from("<5I",dat)
            for x in range(x1,x2+1):
                pack_into("<H",dat,20+(22*width+x)*2,water)
                pack_into("<H",dat,20+(width*height+22*width+x)*2,0)
            terrain.data=bytes(dat)
        available=[(goal[0]+dx,goal[1]+dy) for dy in (0,1,-1,2,-2) for dx in (0,1,-1,2,-2)]
        safe=next(pos for pos in available if native_walkable(world,palettes,pos) and
                  native_walkable(world,palettes,(pos[0],pos[1]-1)))
        require(native_walkable(world,palettes,start),"optional start is not an actual tile")
        positions[mid]=[list(start),list(safe)]
        infos[mid]=ruby("RPG::MapInfo",name=name.encode(),parent_id=0,
                        order=len(infos)+1,expanded=False,scroll_x=0,scroll_y=0)
        staged[data/f"Map{mid}.rxdata"]=serialize(world,EVENT_CLASSES)
    staged[data/"blue-unova-optional-native-sites.dat"]=serialize(positions)
    staged[game/"Graphics"/"Characters"/"BlueUnovaOptionalEncounterQAKanto.png"]=walking("N")
    for mid,world in ((4040,storage),(4022,hub),(4045,annex)):
        infos[mid]=ruby("RPG::MapInfo",name=b"Unova QA Victory Road stairs",parent_id=0,
                        order=len(infos)+1,expanded=False,scroll_x=0,scroll_y=0)
        staged[data/f"Map{mid}.rxdata"]=serialize(world,EVENT_CLASSES)
    require(len(infos)==217 and not ({4012,4014,4025,4033,4034,4041,4053,4055,4068,4069}|set(range(4000,4007)))&infos.keys(),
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
        modules=("un03_kanto_fennel_cut","un09_castle_finale_bw1_rosters","un10_bw1_postgame_league_rosters","un10_postgame_attempt_and_return_contract","un11_optional_encores_contract")
        runtime=b"\n".join(Path(__file__).with_name(n+".rb").read_bytes() for n in modules)
        core=Path(__file__).with_name("un10_native_return_same_anchor.rb").read_bytes().replace(b"\r\n",b"\n")
        marker=b"\nbegin\n  $DEBUG=false"
        loc=core.rfind(marker)
        require(loc>0,"approved dual capture setup changed")
        core=core.replace(b"infos.size==210 && [4022,4040,4045].all?",b"infos.size==217 && [4007,4022,4023,4031,4040,4044,4045,4046,4052,4074].all?",1)
        core=core.replace(b"![4055,4074].any?",b"![4055].any?",1)
        loc=core.rfind(marker)
        scripts.write_bytes(patch(originals[scripts],parts[0]+b"end\n"+runtime+b"\n"+core[:loc]+b"\n"+
                                  Path(__file__).with_suffix(".rb").read_bytes()+core[loc:]))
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
                note=profile/"optional-wild.txt"
                require(note.is_file() and note.read_text().splitlines()==[nonce,"6|1|7|2|0"],
                        "optional White native encounter receipt mismatch")
                slot=profile/"saves"/"File A.rxdata"
                require(slot.is_file() and not slot.is_symlink() and
                        {f.name for f in (profile/"saves").iterdir()}<={"File A.rxdata","Auto 1.rxdata","Auto 2.rxdata","Auto 3.rxdata"},
                        "unexpected optional wild save profile")
                digest=sha256(slot.read_bytes()).hexdigest()
                with (profile/"reload.log").open("xb") as log:
                    rc=subprocess.run([str(game/"Game.exe")],cwd=game,
                                      env={**env,"BLUE_UNOVA_POSTGAME_RELOAD":"1"},stdin=subprocess.DEVNULL,
                                      stdout=log,stderr=subprocess.STDOUT,timeout=180,check=False).returncode
                cold=profile/"optional-wild-reload.txt"
                if rc or not cold.is_file():
                    detail=profile/"error.txt"
                    raise RuntimeError((detail if detail.is_file() else profile/"reload.log").read_text(errors="replace")[-5500:])
                require(cold.read_text().splitlines()==[nonce,"6|1|7|2|0"] and sha256(slot.read_bytes()).hexdigest()==digest,
                        "cold optional encounter replay lost ownership or changed the save")
    finally:
        for p,original in originals.items():
            p.write_bytes(original)
        for p in changed:
            p.unlink()
    require({p:sha256(p.read_bytes()).hexdigest() for p in data.glob("Map[0-9]*.rxdata")}==stock_maps,
            "stock maps changed")
    require(all(p.read_bytes()==raw for p,raw in originals.items()) and all(not p.exists() for p in staged),
            "scratch cleanup changed original tables or left files")
    print("UNOVA_UN11_SIX_OPTIONAL_LEGENDS_AND_VOLCARONA_NATIVE_CAPTURE_OK",json.dumps({
        "engine_tested":True,"native_legend_captures":6,"volcarona_not_legendary":True,
        "actual_surf_approaches":2,"actual_party_species_gate":True,"native_cold_save_reloaded":True,
        "thundurus_roaming_not_tested":True,"tornadus_was_import_fixture_only":True,
        "qa_scenario_transfers_not_campaign_routes":True,"stock_maps_unchanged":207,"installed":False,"published":False},sort_keys=True))


if __name__=="__main__":
    run()
