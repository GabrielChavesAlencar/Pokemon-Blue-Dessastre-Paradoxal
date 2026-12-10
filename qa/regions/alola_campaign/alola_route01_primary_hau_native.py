"""Walk from the new home to Hau, then verify native loss/rematch and cold save."""
import json
import os
from pathlib import Path
import secrets
import shutil

from alola_home_native import boot, inject, require, sha, snap, validate_palette
from alola_home_compile import compile_source
from alola_home_layout import PATH
from al00_baseline import LAB, ROOT, check
from server.ruby_marshal import RubyObject, loads
from stage import serialize
from alola_route01_primary_home import ROUTE_WALK
from alola_route01_primary_opening import compose_opening
from alola_route01_primary_starter import path, route_floor, SITE, OFFER
from alola_route_outskirts_compose import school
from alola_route01_primary import engine_bytes
import re
import subprocess
from alola_route01_primary_hau import hau_walk

CASE="ALOLA_PRIMARY_HAU_NATIVE_ROUNDTRIP_OK"
BASE="ALOLA_PRIMARY_STARTER_STOCK_OK"


def route_bytes(game):
    from hashlib import sha256
    data = game / "Data"
    midi = loads((data / "Map276.rxdata").read_bytes())
    slot = midi.attrs["@tileset_id"]
    sheet = loads((data / "Tilesets.rxdata").read_bytes())[slot]
    name = sheet.attrs["@tileset_name"].decode("ascii")
    sea = sheet.attrs["@autotile_names"][0].decode("ascii")
    require(re.fullmatch(r"(?:[A-Za-z0-9]+_)*Outside", name) and
            re.fullmatch(r"(?:[A-Za-z0-9]+_)*Sea", sea), "wrong staged palette names")
    require(sha256((game / "Graphics/Autotiles" / (sea+".png")).read_bytes()).hexdigest() ==
            "abedadfe35d9d8bea6b3f46a076297c9b42ebd5a68fcc28703b13397d3478da0",
            "changed Sea autotile")
    return sheet, engine_bytes(sheet, (game / "Graphics/Tilesets" / (name+".png")).read_bytes(),
                        (slot, school.map_bytes))


def main(*, iki=False, mahalo=False, nebby=False, spearow=False, rescue=False, stone=False, hala=False):
    require(not hala or stone, "Hala handoff requires the owned reward")
    require(not stone or rescue, "Sparkling Stone proof requires the completed scene")
    require(not rescue or spearow, "rescue requires the preceding native combat")
    require(not spearow or nebby, "Spearow requires the persisted Lillie event")
    require(not nebby or mahalo, "Lillie proof requires the authored Mahalo route")
    require(not mahalo or iki, "Mahalo proof requires the owned Iki route")
    require(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
            os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and
            os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
            os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-alola-campaign-unified",
            "runner/branch only; no personal data")
    read_json=lambda p:json.loads(p.read_text(encoding="utf8"))
    check(read_json(LAB/"alola_lab_candidate.json"),read_json(LAB/"extended_registry.json"))
    runner=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    legacy=(ROOT/"alola-native-harness").resolve(strict=True)
    source=(legacy/".blue-work/frlg-source/Essentials FRLG").resolve(strict=True)
    require(legacy.parent==ROOT and source.is_relative_to(legacy),"bad checkout/source")
    game=runner/"blue-alola-primary-hau-runtime"
    profile=runner/"blue-alola-primary-hau-profile"
    original=legacy/".blue-work/kanto-mapid-reindexed-178"
    marker = ("ALOLA_PRIMARY_HALA_HANDOFF_NATIVE_OK" if hala else
              "ALOLA_PRIMARY_STONE_NATIVE_OK" if stone else
              "ALOLA_PRIMARY_RESCUE_NATIVE_OK" if rescue else
              "ALOLA_PRIMARY_SPEAROW_NATIVE_OK" if spearow else
              "ALOLA_PRIMARY_NEBBY_ENTRY_NATIVE_OK" if nebby else
              "ALOLA_PRIMARY_MAHALO_NATIVE_ROUNDTRIP_OK" if mahalo else
              "ALOLA_PRIMARY_IKI_NATIVE_ROUNDTRIP_OK" if iki else CASE)
    slug = "hala" if hala else "stone" if stone else "rescue" if rescue else "spearow" if spearow else "nebby-entry" if nebby else "mahalo" if mahalo else "iki" if iki else "hau"
    receipt=runner/f"blue-alola-primary-{slug}-native.json"
    require(not game.exists() and not profile.exists() and not receipt.exists(),"scratch already used")
    original_data=original/"Data"
    original_hash=snap(original_data)
    protected={n:sha(original_data/n) for n in ("MapInfos.rxdata","Tilesets.rxdata","Scripts.rxdata")}
    require(len(original_hash)==385 and "map278.rxdata" in original_hash,"baseline mismatch")
    shutil.copytree(original,game)
    data=game/"Data"
    for d in ("appdata","local","home","saves"):
        (profile/d).mkdir(parents=True)
    for renderer in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
        src=runner/"blue-alola-home6027-mesa/x64"/renderer
        if src.is_file():
            shutil.copy2(src,game/renderer)
    require((game/"opengl32.dll").is_file(),"no checked Windows renderer")
    if iki:
        for name in ("alola_route01_primary_hau_native.rb","alola_route01_primary_iki_event.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        if mahalo:
            shutil.copy2(Path(__file__).with_name("alola_route01_primary_iki_native.rb"),data/"alola_route01_primary_iki_native.rb")
            entry = "alola_route01_primary_mahalo_native.rb"
            if nebby:
                for name in (entry,"alola_route01_primary_nebby_event.rb","alola_nebby_rescue.rb"):
                    shutil.copy2(Path(__file__).with_name(name),data/name)
                entry="alola_route01_primary_nebby_native.rb"
                if spearow:
                    for name in (entry,"alola_route01_primary_spearow_event.rb"):
                        shutil.copy2(Path(__file__).with_name(name),data/name)
                    entry="alola_route01_primary_spearow_native.rb"
                    if rescue:
                        for name in (entry,"alola_route01_primary_rescue_event.rb"):
                            shutil.copy2(Path(__file__).with_name(name),data/name)
                        entry="alola_route01_primary_rescue_native.rb"
                        if stone:
                            for name in (entry,"alola_route01_primary_nebby_reward.rb"):
                                shutil.copy2(Path(__file__).with_name(name),data/name)
                            entry="alola_route01_primary_stone_native.rb"
                            if hala:
                                for name in (entry, "alola_route01_primary_hala_event.rb",
                                             "alola_route01_primary_festival_admission.rb", "alola_iki_festival.rb",
                                             "alola_route01_primary_festival_battle.rb",
                                             "alola_route01_primary_lab_admission.rb",
                                             "alola_route01_primary_lab_door.rb",
                                             "alola_route01_primary_rotom_dex.rb",
                                             "alola_route01_primary_schoolyard.rb"):
                                    shutil.copy2(Path(__file__).with_name(name),data/name)
                                entry="alola_route01_primary_hala_native.rb"
                from alola_first_hau_native import blank_probe_sprite
                blank_probe_sprite(game/"Graphics/Characters/AlolaNeutralQASprite.png")
        else:
            entry = "alola_route01_primary_iki_native.rb"
        shutil.copy2(Path(__file__).with_name(entry),data/"alola_home_native.rb")
    else:
        shutil.copy2(Path(__file__).with_suffix(".rb"),data/"alola_home_native.rb")
    shutil.copy2(legacy/"qa/mapid_lab/alola_seam_iki_diagnose.rb",data/"alola_seam_iki_diagnose.rb")
    for name in ("alola_starter_delivery.rb","alola_starter_transaction.rb","alola_starter_event.rb",
                 "alola_route01_primary_starter_native.rb","alola_first_hau_gate.rb",
                 "alola_route01_primary_hau_event.rb"):
        shutil.copy2(Path(__file__).with_name(name),data/name)
    for rel,n,want in [
        ("Graphics/Characters/NPC_USUM_Hau.png",7731,"2b75a16b324c7c8b71e94c412dad19d780407381"),
        ("Graphics/Trainers/ALOLAN_USUM_HAU.png",2419,"a0f2c19bef92e3d910dce4d18ea0640d123beb2e")
    ]:
        import hashlib
        raw=(game/rel).read_bytes()
        content=hashlib.sha1(f"blob {len(raw)}\0".encode("ascii")+raw).hexdigest()
        require(len(raw)==n and content==want,"stock Hau sprite identity changed")
    ap06=(ROOT/"alola-hau-fixture/qa/mapid_lab").resolve(strict=True)
    shutil.copy2(ap06/"alola_hau_scaler_exemption.rb",data/"alola_hau_scaler_exemption.rb")
    for role,file in (("campaign","Campaign.rb"),("story","Story.rb")):
        rel=Path("Plugins/ZZZZ Blue Story and Presentation")/file
        plugin_source=(original/rel).read_bytes().replace(b"\r\n",b"\n")
        local=game/rel
        require(local.read_bytes().replace(b"\r\n",b"\n")==plugin_source,"baseline scaler differs")
        call=f'STDOUT.binmode; STDOUT.write AlolaHauScalerSourceProbe.preview(:{role},STDIN.binmode.read)'
        t=subprocess.run(["ruby","-r",str(ap06/"alola_hau_scaler_source_probe.rb"),"-e",call],
                         input=plugin_source,capture_output=True)
        require(t.returncode==0 and len(t.stdout)>len(plugin_source),
                "pinned AP06 scaler adapter did not match: "+t.stderr.decode("utf8","replace")[-2000:])
        local.write_bytes(t.stdout)
    if spearow:
        journey=Path("Plugins/ZZZZ Blue Story and Presentation/Journey.rb")
        stock_journey=(original/journey).read_bytes().replace(b"\r\n",b"\n")
        local=game/journey
        require(local.read_bytes().replace(b"\r\n",b"\n")==stock_journey,"stock Journey scaler differs")
        anchor=(b"  module WildTeams\n    def initialize(*args)\n"
                b"      if BlueCampaign.active? && (args[4].nil? || Array(args[4]).empty?)\n")
        adapter=(anchor.rstrip(b"\n")+b" &&\n"
                 b"          !(defined?(BlueAlolaPrimarySpearow) && BlueAlolaPrimarySpearow.keep_fixed_spearow?(self,args))\n")
        require(stock_journey.count(anchor)==1,"pinned Journey initializer not unique")
        local.write_bytes(stock_journey.replace(anchor,adapter,1))
    scripts=data/"Scripts.rxdata"
    scripts.write_bytes(inject(scripts.read_bytes()))
    nonce=secrets.token_hex(12)
    env={k:v for k,v in os.environ.items() if not any(w in k.upper() for w in ("TOKEN","SECRET"))}
    env.update(APPDATA=str(profile/"appdata"),LOCALAPPDATA=str(profile/"local"),USERPROFILE=str(profile/"home"),
               BLUE_ALOLA_HOME6027_PROFILE=str(profile),BLUE_ALOLA_HOME6027_NONCE=nonce,
               GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")
    boot(game,profile,"baseline",f"{nonce},{BASE},278",env,2)
    stock=snap(data)
    infos=data/"MapInfos.rxdata"
    old=loads(infos.read_bytes())
    original_palette=sha(data/"Tilesets.rxdata")
    expected_palette=original_palette
    campus_hashes=None
    new_ids = ({6000,6010,6027,6028} if mahalo else {6000,6010,6027} if iki else {6010,6027})
    if hala:
        new_ids.update({6030,6031})
    require(set(stock)==set(original_hash) and len(old)==385 and not (new_ids & set(old)),
            "an existing owner would be replaced")
    room_doc=read_json(PATH)
    require(room_doc["anchor"]["front_door_approach"]==[11,14] and
            room_doc["grid"][13][11]=="." and room_doc["grid"][15][11]=="#", "home anchor mismatch")
    sheet, route = route_bytes(game)
    home = compile_source(source,room_doc,validate_palette(data,source),return_bytes=True)
    town_input = trail_input = None
    indoor={(x,y) for y,line in enumerate(room_doc["grid"]) for x,t in enumerate(line) if t=="."}
    first = [(d,6027,x,y) for d,x,y in path((4,3),(11,13),indoor)]
    across = [(2,6010,*ROUTE_WALK)]
    next_leg = [(d,6010,x,y) for d,x,y in path(ROUTE_WALK,SITE,route_floor(sheet)-{OFFER,(10,10)})]
    require(len(next_leg)>45,"starter itinerary must walk between the panels")
    (data/"alola-primary-home-walk.csv").write_text(
        "".join(",".join(map(str,row))+"\n" for row in first+across+next_leg), encoding="ascii")
    hau = [(d,6010,x,y) for d,x,y in hau_walk(sheet)]
    require(len(hau)>4,"Hau itinerary is missing")
    (data/"alola-primary-hau-walk.csv").write_text(
        "".join(",".join(map(str,row))+"\n" for row in hau), encoding="ascii")
    iki_steps = 0
    if iki:
        from alola_iki_stage import audit_slots, cells
        from alola_route01_primary_iki import ROUTE_GATE, ROUTE_PAD, IKI_GATE, IKI_PAD, route_to_iki
        doc = read_json(ROOT/"alola-layout-reference/qa/mapid_lab/alola_iki_layout.json")
        require(doc["id"]==6000 and doc["south"]==list(IKI_GATE),"Iki reference south anchor changed")
        layers,blocked = cells(doc)
        floor = {(x,y) for x in range(29) for y in range(27)} - blocked
        slot = loads(route).attrs["@tileset_id"]
        name = sheet.attrs["@tileset_name"].decode("ascii")
        audit_slots(sheet,(game/"Graphics/Tilesets"/(name+".png")).read_bytes(),layers,blocked,doc)
        town = school.map_bytes(doc,layers,slot)
        town_input = (town, floor)
        forward = route_to_iki(sheet)
        require(forward[-1][1:]==ROUTE_PAD and forward[0][1:]!=(10,10),"Iki itinerary crosses wrong landmark")
        delta={2:(0,1),4:(-1,0),6:(1,0),8:(0,-1)}
        reverse_dir={2:8,4:6,6:4,8:2}
        backward=[(reverse_dir[dir],x-delta[dir][0],y-delta[dir][1]) for dir,x,y in reversed(forward)]
        into_iki=[(8,6000,*IKI_PAD)]
        round_trip=[(2,6010,*ROUTE_PAD),*((d,6010,x,y) for d,x,y in backward)]
        to_port=[(d,6010,x,y) for d,x,y in forward]
        denied=[(8,6010,*ROUTE_GATE),(2,6010,*ROUTE_PAD),*((d,6010,x,y) for d,x,y in backward)]
        for leg, rows in (("to",to_port),("open",into_iki),("return",round_trip),("denied",denied)):
            (data/f"alola-primary-iki-{leg}.csv").write_text(
                "".join(",".join(map(str,row))+"\n" for row in rows), encoding="ascii")
        iki_steps=len(forward)
    if mahalo:
        from alola_mahalo_stage import draw, verify, export_overlay
        from alola_route01_primary_mahalo import IKI_PORT, IKI_PAD, TRAIL_PORT, TRAIL_PAD
        trail_doc = read_json(ROOT/"alola-hau-fixture/qa/mapid_lab/alola_mahalo_layout.json")
        require(trail_doc["id"]==6028 and trail_doc["anchors"]["iki_approach"]==list(TRAIL_PORT),
                "Mahalo registration or southern anchor changed")
        trail_layers, trail_blocked, tread = draw(trail_doc)
        require(verify(trail_doc,trail_layers,trail_blocked,tread)>30,"Mahalo tread is incomplete")
        overlay=runner/"alola-primary-mahalo-terrain-overlay"
        export_overlay(game,overlay,trail_doc,276,trail_layers,trail_blocked)
        trail=(overlay/"Data/Map6028.rxdata").read_bytes()
        trail_floor={(x,y) for x in range(26) for y in range(31)}-trail_blocked
        trail_input = (trail, trail_floor, tread)
        if hala:
            from alola_route01_primary_hala import HALA, LILLIE, wire_festival_hau
        cap=tuple(trail_doc["anchors"]["plank_bridge_approach"])
        walkable=tread-{TRAIL_PORT}
        start=TRAIL_PAD
        if nebby:
            from alola_route01_primary_nebby import CAST, SITE as LILLIE_SITE, entry_path
            walkable=walkable-{CAST}
            start=LILLIE_SITE
        upper=[(d,6028,x,y) for d,x,y in path(start,cap,walkable)]
        lower=[(d,6028,x,y) for d,x,y in path(cap,TRAIL_PAD,walkable)]
        require(len(upper)>(10 if nebby else 30) and len(lower)>30,"native Mahalo itinerary skips landmark chain")
        iki_floor=floor-{IKI_PORT,IKI_GATE}
        if hala:
            iki_floor=iki_floor-{HALA,LILLIE}
        north=[(d,6000,x,y) for d,x,y in path((14,24),IKI_PAD,iki_floor)]
        south=[(d,6000,x,y) for d,x,y in path(IKI_PAD,(14,24),iki_floor)]
        start_rows=north+[(8,6028,*TRAIL_PAD)]
        if nebby:
            start_rows += [(d,6028,x,y) for d,x,y in entry_path(tread)]
            (data/"alola-primary-mahalo-nebby_to_cap.csv").write_text(
                "".join(",".join(map(str,row))+"\n" for row in upper), encoding="ascii")
        else:
            start_rows += upper
        end_rows=lower+[(2,6000,*IKI_PAD)]+south
        if hala:
            start_rows=start_rows[len(north):]
            end_rows=end_rows[:-len(south)]
            for leg,rows in (("hala_north",north),("hala_south",south)):
                (data/f"alola-primary-mahalo-{leg}.csv").write_text(
                    "".join(",".join(map(str,row))+"\n" for row in rows), encoding="ascii")
        for leg,rows in (("out",start_rows),("back",end_rows)):
            (data/f"alola-primary-mahalo-{leg}.csv").write_text(
                "".join(",".join(map(str,row))+"\n" for row in rows), encoding="ascii")
    payloads = compose_opening(home, route, sheet, read_json(LAB/"extended_registry.json"),
                                iki=town_input, mahalo=trail_input, lillie=nebby,
                                native_rescue=rescue, hala_report=hala)
    if hala:
        from alola_route01_primary_kukui_lab_plan import compile_sealed
        from alola_route01_primary_lab_door import wire_lab_door, wire_lab_exit
        payloads[6031] = wire_lab_exit(compile_sealed(source, read_json(LAB/"extended_registry.json"),
                                                      slot=validate_palette(data,source)))
        payloads[6000] = wire_festival_hau(payloads[6000], floor)
        payloads[6010], lab_to, lab_back = wire_lab_door(payloads[6010], sheet,
                                                       read_json(LAB/"extended_registry.json"))
        from alola_route01_primary_schoolyard import wire_yard
        from alola_school_private_atlas import NAME as CAMPUS_TEXTURE, build as campus_build, render as campus_render
        registry=read_json(LAB/"extended_registry.json")
        reference=ROOT/"alola-layout-reference/qa/mapid_lab"
        campus,campus_tables,campus_png,campus_layers,campus_report=campus_build(
            source,registry,reference,game=game,game_slot=loads(payloads[6010]).attrs["@tileset_id"])
        payloads[6010], payloads[6030], yard_to, yard_back = wire_yard(
            game,payloads[6010],sheet,registry,reference,campus)
        campus_art=game/"Graphics/Tilesets"/(CAMPUS_TEXTURE.decode("ascii")+".png")
        campus_preview=runner/"blue-alola-school-campus-preview.png"
        require(not campus_art.exists() and not campus_preview.exists() and
                sha(data/"Tilesets.rxdata")==original_palette,
                "private atlas or preview would overwrite an existing asset")
        with campus_art.open("xb") as fp:
            fp.write(campus_png)
        data.joinpath("Tilesets.rxdata").write_bytes(campus_tables)
        expected_palette=sha(data/"Tilesets.rxdata")
        with campus_preview.open("xb") as fp:
            fp.write(campus_render(campus_layers,campus_png))
        campus_hashes={str(campus_art):sha(campus_art),str(campus_preview):sha(campus_preview)}
        print("ALOLA_PRIMARY_SCHOOL_CAMPUS_RENDER_OK",json.dumps({
            **campus_report,"preview_sha256":campus_hashes[str(campus_preview)],
            "private_texture_qa_only":True,"interior_transfers":0},sort_keys=True))
        for leg,rows in (("to",yard_to),("back",yard_back)):
            (data/f"alola-primary-yard-{leg}.csv").write_text(
                "".join(f"{direction},6010,{x},{y}\n" for direction,x,y in rows),encoding="ascii")
        for leg, rows in (("to", lab_to), ("back", lab_back)):
            (data/f"alola-primary-lab-{leg}.csv").write_text(
                "".join(f"{direction},6010,{x},{y}\n" for direction,x,y in rows), encoding="ascii")
    require(set(payloads) == new_ids, "opening bundle does not match the registered build scope")
    index=dict(old)
    issued={}
    for offset,(mid,blob) in enumerate(sorted(payloads.items()),1):
        result=data/f"Map{mid:03}.rxdata"
        with result.open("xb") as out:
            out.write(blob)
        issued[result.name.casefold()]=sha(result)
        index[mid]=RubyObject("RPG::MapInfo",{"@name":f"[Alola QA] {mid}".encode("ascii"),
          "@parent_id":0,"@order":max(v.attrs["@order"] for v in old.values())+offset,
          "@expanded":False,"@scroll_x":0,"@scroll_y":0})
    infos.write_bytes(serialize(index))
    require(loads(infos.read_bytes())==index,"baseline MapInfos changed")
    checked={}
    for species in ("ROWLET","LITTEN","POPPLIO"):
        case=profile/species.lower()
        for d in ("appdata","local","home","saves"):
            (case/d).mkdir(parents=True)
        local=dict(env, APPDATA=str(case/"appdata"),LOCALAPPDATA=str(case/"local"),
                   USERPROFILE=str(case/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(case),
                   BLUE_ALOLA_STARTER=species)
        run="hau_"+species.lower()
        reopen="haucold_"+species.lower()
        win_marker = ("ALOLA_PRIMARY_HALA_LIVE_OK" if hala else
                      "ALOLA_PRIMARY_STONE_LIVE_OK" if stone else
                      "ALOLA_PRIMARY_RESCUE_LIVE_OK" if rescue else
                      "ALOLA_PRIMARY_SPEAROW_LIVE_OK" if spearow else
                      "ALOLA_PRIMARY_NEBBY_ENTRY_LIVE_OK" if nebby else
                      "ALOLA_PRIMARY_MAHALO_GATE_LIVE_OK" if mahalo else
                      "ALOLA_PRIMARY_IKI_GATE_LIVE_OK" if iki else "ALOLA_PRIMARY_HAU_WIN_RETRY_OK")
        cold_marker = ("ALOLA_PRIMARY_HALA_COLD_OK" if hala else
                       "ALOLA_PRIMARY_STONE_COLD_OK" if stone else
                       "ALOLA_PRIMARY_RESCUE_COLD_OK" if rescue else
                       "ALOLA_PRIMARY_SPEAROW_COLD_OK" if spearow else
                       "ALOLA_PRIMARY_NEBBY_ENTRY_COLD_OK" if nebby else
                       "ALOLA_PRIMARY_MAHALO_GATE_COLD_OK" if mahalo else
                       "ALOLA_PRIMARY_IKI_GATE_COLD_OK" if iki else "ALOLA_PRIMARY_HAU_COLD_OK")
        boot(game,case,run,f"{nonce},{win_marker},{species}",local,1,timeout=340)
        savefiles=list((case/"saves").iterdir())
        require(len(savefiles)==1 and savefiles[0].is_file() and not savefiles[0].is_symlink(),
                "expected exactly one disposable File A")
        original_save=sha(savefiles[0])
        boot(game,case,reopen,f"{nonce},{cold_marker},{species}",local,1,timeout=340 if spearow else 210)
        require(list((case/"saves").iterdir())==savefiles and sha(savefiles[0])==original_save,
                "cold reopening rewrote the disposable save")
        checked[species]={"decline":True,"loss_retry":True,"win":True,"repeat_blocked":True,
                          "cold_reopen":True,"save_unchanged":True}
    require(snap(data)=={**stock,**issued} and loads(infos.read_bytes())==index
            and sha(data/"Tilesets.rxdata")==expected_palette and not any((profile/"saves").iterdir())
            and (not campus_hashes or all(sha(Path(p))==v for p,v in campus_hashes.items())),
            "maps, palette or baseline saves changed unexpectedly")
    require(snap(original_data)==original_hash and
            all(sha(original_data/k)==v for k,v in protected.items()),"original harness changed")
    receipt.write_text(json.dumps({"marker":marker,"species":checked,"native_cases":len(checked),
        "stable_slots":len(checked),"old_maps":len(stock),"preserved":True,"personal_saves":0,
        "event_persisted":True,"physical_walk_from_home":True,"walk_steps":len(first)+len(next_leg)+1,"installed":False,"published":False,
        "hau_walk_steps":len(hau),"native_battles":2*len(checked),"iki_open":iki,"iki_walk_steps":iki_steps,"denied_before_or_after_loss":6 if iki else 0,
        "native_iki_transfers":12 if iki else 0,"native_mahalo_transfers":12 if mahalo else 0,
        "bridge_caps_checked":6 if mahalo else 0,"plank_bridge_open":False,
        "lillie_native_entries":6 if nebby else 0,"lillie_qa_only_sprite":nebby,"spearow_active":spearow,
        "spearow_native_battles":(6 if stone else 12) if spearow else 0,"nebby_reward_active":stone,
        "native_rescue_sequences":(3 if stone else 6) if rescue else 0,
        "native_rescue_cues":(18 if stone else 36) if rescue else 0,
        "unique_native_stone_grants":3 if stone else 0,"cold_stone_cases":3 if stone else 0,
        "native_hala_reports":3 if hala else 0,"cold_hala_cases":3 if hala else 0,
        "native_festival_invitations":3 if hala else 0,"cold_festival_checks":3 if hala else 0,
        "festival_battle_active":hala,"native_festival_victories":3 if hala else 0,
        "festivals_saved":False,"native_lab_roundtrips":3 if hala else 0,
        "lab_interior_story_active":hala,
        "scripted_menu_choices":True},sort_keys=True)+"\n",encoding="utf8")
    print(receipt.read_text(encoding="utf8"))
    print(marker)
    if hala:
        print("ALOLA_PRIMARY_FESTIVAL_INVITATION_NATIVE_OK")
        print("ALOLA_PRIMARY_FESTIVAL_BATTLE_NATIVE_OK")
        print("ALOLA_PRIMARY_LAB_ROUNDTRIP_NATIVE_OK")


if __name__=="__main__":
    main()
