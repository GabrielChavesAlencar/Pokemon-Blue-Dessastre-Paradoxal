"""Exercise persisted native home transfers on the approved Route 1B terrain."""
from collections import deque
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess

from alola_home_native import boot, inject, require, sha, snap, validate_palette
from alola_home_compile import compile_source
from alola_home_layout import PATH
from alola_route01_primary_home import wire_home
from alola_route01_primary_starter import wire_starter, path, route_floor
from alola_route01_primary_hau import wire_hau
from alola_primary_v01_zones import game_table, native_cells, grass_cells
from alola_primary_v01_iki_mahalo import wire as wire_iki_mahalo
from alola_primary_v01_lillie import wire_lillie
from alola_primary_v01_rescue import wire_rescue
from alola_primary_v01_hala import wire_hala, wire_festival
from alola_primary_v01_kukui import wire_kukui
from alola_primary_v01_lab import wire_lab
from alola_primary_v01_eclipse import wire_eclipse_lab
from alola_primary_v01_outskirts import wire_outskirts
from alola_primary_v01_schoolyard import SCHOOL as SCHOOL_MAP, compile_yard
from alola_primary_v01_school_interior import MAP as SCHOOL_BUILDING, build_interior, reserve_school
from alola_primary_v01_school_story_movement import proven_story_legs
from alola_primary_v01_hauoli_commercial import mount_commercial
from alola_primary_v01_hauoli_battles import mount_battles
from alola_primary_v01_big_wave_skull import mount as mount_big_wave_skull
from alola_primary_v01_berry_fields import MAP as BERRY_MAP, mount as mount_berry_fields
from alola_primary_v01_berry_fields_items import mount as mount_berry_items
from alola_primary_v01_route2_recon import mount as mount_recon
from alola_primary_v01_kukui_z_demo import mount as mount_kukui_z_demo
from alola_primary_v01_route3_seam import mount as mount_route03
from alola_primary_v01_meadow_path import mount as mount_meadow_path
from alola_primary_v01_seaward_rescue import mount as mount_seaward_rescue
from alola_primary_v01_melemele_wild import stage as stage_melemele_wild
from alola_primary_v01_route3_hau import mount as mount_route3_hau
from alola_primary_v01_route3_bridge import stage as stage_route3_bridge
from alola_primary_v01_route3_return import mount as mount_route3_return
from alola_primary_v01_iki_grand_trial import mount as mount_iki_grand_trial
from alola_primary_v01_tauros_iki import mount as mount_tauros_iki
from alola_primary_v01_photo_club import mount as mount_photo_club, approaches as photo_approaches
from alola_primary_v01_mantine_crossing import mount as mount_mantine, approaches as mantine_approaches
from alola_primary_v01_heahea_story import mount as mount_heahea_story
from alola_primary_v01_route4_corridor import mount as mount_route4_corridor
from alola_primary_v01_paniola_story import mount as mount_paniola_story
from alola_primary_v01_stoutland_search import mount as mount_stoutland_search
from alola_primary_v01_route5_story import mount as mount_route5_story
from alola_primary_v01_brooklet_lana import mount as mount_brooklet_lana
from alola_primary_v01_brooklet_trial import mount as mount_brooklet_trial
from alola_primary_v01_route6_corridor import mount as mount_route6_corridor
from alola_primary_v01_royal_dome import mount as mount_royal_dome
from alola_primary_v01_wela_corridor import mount as mount_wela_corridor
from alola_primary_v01_wela_summit import mount as mount_wela_summit
from alola_primary_v01_wela_trial import mount as mount_wela_trial
from alola_primary_v01_dividing_peak import mount as mount_dividing_peak
from alola_primary_v01_lush_corridor import mount as mount_lush_corridor
from alola_primary_v01_lush_forage import mount as mount_lush_forage
from alola_primary_v01_lush_totem import mount as mount_lush_totem
from alola_primary_v01_dimensional_lab import mount as mount_dimensional_lab
from alola_primary_v01_diglett_route9 import mount as mount_diglett_route9
from alola_primary_v01_konikoni_shop import mount as mount_konikoni_shop
from alola_primary_v01_life_corridor import mount as mount_life_corridor
from alola_primary_v01_hano_resort import mount as mount_hano_resort, ATLAS as HANO_MANSION_ATLAS
from alola_primary_v01_aether_visit import mount as mount_aether_visit
from alola_primary_v01_first_nihilego import mount as mount_first_nihilego
from alola_primary_v01_ulaula_arrival import mount as mount_ulaula_arrival
from alola_primary_v01_malie_library import mount as mount_malie_library
from alola_primary_v01_hokulani_bus import mount as mount_hokulani_bus
from alola_primary_v01_hokulani_observatory import mount as mount_hokulani_obs
from alola_primary_v01_sophocles_trial import mount as mount_sophocles_trial
from alola_primary_v01_malie_guzma import mount as mount_malie_guzma
from alola_primary_v01_route11 import mount as mount_route11
from alola_primary_v01_mudsdale import mount as mount_mudsdale
from alola_primary_v01_route13 import mount as mount_route13
from alola_primary_v01_tapu_village import mount as mount_tapu_village
from alola_primary_v01_aether_approach import mount as mount_aether_approach
from alola_primary_v01_aether_house import mount as mount_aether_house
from alola_primary_v01_aether_house_skull import mount as mount_aether_skull
from alola_primary_v01_megamart_approach import mount as mount_megamart_approach
from alola_primary_v01_megamart_trial import mount as mount_megamart_trial
from alola_primary_v01_mimikyu_trial import mount as mount_mimikyu_trial
from alola_primary_v01_po_town_request import mount as mount_po_request
from alola_primary_v01_sharpedo import mount as mount_sharpedo
from alola_primary_v01_po_town_corridor import mount as mount_po_corridor
from alola_primary_v01_po_town_gate import mount as mount_po_gate
from alola_primary_v01_shady_clues import mount as mount_shady_clues
from alola_primary_v01_shady_roof import mount as mount_shady_roof
from alola_primary_v01_shady_guzma import mount as mount_shady_guzma
from alola_primary_v01_aether_gladion import mount as mount_aether_gladion
from alola_primary_v01_nanu_trial import mount as mount_nanu_trial
from alola_primary_v01_aether_rescue_dock import mount as mount_aether_rescue_dock
from alola_primary_v01_aether_rescue_faba import mount as mount_aether_rescue_faba
from alola_primary_v01_aether_rescue_labs import mount as mount_aether_rescue_labs
from alola_primary_v01_aether_lab_search import mount as mount_aether_lab_search
from alola_primary_v01_aether_counterattack import mount as mount_aether_counterattack
from alola_primary_v01_aether_garden import mount as mount_aether_garden
from alola_primary_v01_aether_guzma import mount as mount_aether_guzma
from alola_primary_v01_aether_mansion import mount as mount_aether_mansion
from alola_primary_v01_aether_lusamine import mount as mount_aether_lusamine
from alola_primary_v01_aether_depart_poni import mount as mount_aether_depart_poni
from alola_primary_v01_poni_wilds import mount as mount_poni_wilds
from alola_primary_v01_poni_wild_encounters import trial as trial_poni_grass
from alola_primary_v01_poni_wilds_trainers import mount as mount_poni_trainers
from alola_primary_v01_poni_pickups import mount as mount_poni_pickups
from alola_primary_v01_poni_berry_piles import mount as mount_poni_berries
from alola_primary_v01_ancient_poni_path import mount as mount_ancient_poni
from alola_primary_v01_poni_hope_approach import mount as mount_poni_hope
from alola_primary_v01_hapu_ceremony import mount as mount_hapu_ceremony
from alola_primary_v01_exeggutor_ferry import mount as mount_exeggutor_ferry
from alola_primary_v01_exeggutor_rescue import mount as mount_exeggutor_rescue
from alola_primary_v01_exeggutor_flute import mount as mount_exeggutor_flute
from alola_primary_v01_poni_skull_gate import mount as mount_poni_skull_gate
from alola_primary_v01_vast_poni_entry import mount as mount_vast_poni_entry
from alola_primary_v01_vast_poni_caves import mount as mount_vast_poni_caves, ATLAS as PONI_CAVES_ATLAS
from alola_primary_v01_vast_poni_third import mount as mount_vast_poni_third
from alola_primary_v01_vast_poni_final_valley import mount as mount_vast_poni_final_valley
from alola_primary_v01_captainless_trial import mount as mount_captainless_trial
from alola_primary_v01_altar_ceremony import mount as mount_poni_altar
from alola_primary_v01_ultra_warp_ride import mount as mount_ultra_warp_ride
from alola_primary_v01_lanakila_necrozma import mount as mount_lanakila_necrozma
from alola_primary_v01_lanakila_pass import mount as mount_lanakila_pass
from alola_primary_v01_lanakila_base import mount as mount_lanakila_base
from alola_primary_v01_hapu_grand_trial import mount as mount_hapu_grand_trial
from alola_primary_v01_mina_totem import mount as mount_mina_totem
from alola_primary_v01_final_petals import mount as mount_final_petals
from alola_primary_v01_wela_petals import mount as mount_wela_petals
from alola_primary_v01_lush_petals import mount as mount_lush_petals
from alola_primary_v01_hauoli_cemetery import mount as mount_cemetery
from alola_primary_v01_mina_trial import mount as mount_mina_trial
from alola_primary_v01_mina_houseboat import mount as mount_mina_houseboat
from alola_primary_v01_ultra_return import mount as mount_ultra_return
from alola_primary_v01_ultra_necrozma import mount as mount_ultra_necrozma
from alola_primary_v01_megalo_tower import mount as mount_megalo_tower
from alola_primary_v01_poni_stone_puzzle import mount as mount_hope_puzzle, isolated_floor as isolated_hope_floor, ATLAS as HOPE_RUINS_ATLAS
from alola_primary_v01_verdant_gallery import MAP as VERDANT, mount as mount_verdant, palette as verdant_palette
from alola_primary_v01_route2_center_hau import mount as mount_center_hau
from alola_primary_v01_verdant_offer import mount as mount_verdant_offer
from alola_primary_v01_verdant_first_den import mount as mount_first_den
from alola_primary_v01_verdant_second_den import mount as mount_second_den
from alola_primary_v01_verdant_skull import mount as mount_verdant_skull
from alola_primary_v01_verdant_final_den import mount as mount_verdant_final_den
from alola_primary_v01_verdant_chamber import MAP as CHAMBER, mount as mount_verdant_chamber, reserve_room
from alola_primary_v01_verdant_totem import mount as mount_verdant_totem
from alola_primary_v01_verdant_reward import mount as mount_verdant_reward
from alola_primary_v01_verdant_post_recon import mount as mount_verdant_post_recon
from alola_primary_v01_hauoli_bureau import KEY as BUREAU_KEY, CENTER_KEY, SCHOOL_KEY
from alola_primary_v01_verdant_bridge import walk as walk_verdant_bridge
from alola_primary_v01_hauoli_north import mount_north
from alola_primary_v01_route2_seam import mount_route02
from alola_primary_v01_route2_field import capture_approach
from alola_primary_v01_route2_beach import mount as mount_big_wave
from alola_primary_v01_hauoli_bureau import MAP as TOURIST_BUREAU, mount_bureau, reserve_bureau
from alola_primary_v01_hauoli_entry import CITY as HAUOLI, mount_city
from alola_primary_v01_school_exit import TAUROS_GIT_BLOB, TAUROS_SIZE, exit_events
from alola_primary_v01_school_actors import add_student_content
from alola_primary_v01_outskirts_center import center_palette_for_candidate
from alola_primary_v01_outskirts_center import MAP as CENTER_MAP, temporary_reservation, wire_center
from alola_primary_v01_opening import promote, dry, HOME_SPAWN, HOME_ARRIVAL, SPRITES, SPRITE_ALIASES
from alola_route_outskirts_compose import school
from alola_route01_primary import engine_bytes
from al00_baseline import LAB, ROOT, check
from server.ruby_marshal import RubyObject, loads
from stage import serialize

CASE="ALOLA_PRIMARY_V01_HOME_ROUTE_CONTENT_NATIVE_OK"
BASE="ALOLA_PRIMARY_V01_STOCK_OK"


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
    return engine_bytes(sheet, (game / "Graphics/Tilesets" / (name+".png")).read_bytes(),
                        (slot, school.map_bytes))


def main():
    require(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
            os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and
            os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
            os.getenv("GITHUB_REF")=="refs/heads/qa/alola-mapas-principais-v01",
            "runner/branch only; no personal data")
    read_json=lambda p:json.loads(p.read_text(encoding="utf8"))
    check(read_json(LAB/"alola_lab_candidate.json"),read_json(LAB/"extended_registry.json"))
    runner=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    legacy=(ROOT/"alola-native-harness").resolve(strict=True)
    source=(legacy/".blue-work/frlg-source/Essentials FRLG").resolve(strict=True)
    require(legacy.parent==ROOT and source.is_relative_to(legacy),"bad checkout/source")
    game=runner/"blue-alola-primary-home-runtime"
    profile=runner/"blue-alola-primary-home-profile"
    original=legacy/".blue-work/kanto-mapid-reindexed-178"
    receipt=runner/"blue-alola-primary-v01-native.json"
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
    shutil.copy2(Path(__file__).with_suffix(".rb"),data/"alola_home_native.rb")
    shutil.copy2(legacy/"qa/mapid_lab/alola_seam_iki_diagnose.rb",data/"alola_seam_iki_diagnose.rb")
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
    require(set(stock)==set(original_hash) and len(old)==385 and not ({6010,6027}&set(old)),
            "an existing owner would be replaced")
    require(276 in old and not ({6010,6030,6000,6027,6028}&set(old)),
            "existing IDs would be overwritten or an external exit was found")
    room=read_json(PATH)
    require(room["anchor"]["front_door_approach"] == [11,14] and
            room["grid"][13][11] == "." and room["grid"][15][11] == "#",
            "starter home layout changed")
    home_slot=validate_palette(data,source)
    home=compile_source(source,room,home_slot,return_bytes=True)
    base_maps=wire_home(home,route_bytes(game))
    tiles=loads((data/"Tilesets.rxdata").read_bytes())
    route_slot=loads(base_maps[6010]).attrs["@tileset_id"]
    base_maps[6010]=wire_hau(wire_starter(base_maps[6010]),tiles[route_slot])
    base_event_fingerprints={m:loads(b).attrs["@events"] for m,b in base_maps.items()}
    def atlas(slot):
        return (game/"Graphics/Tilesets"/(tiles[slot].attrs["@tileset_name"].decode("ascii")+".png")).read_bytes()
    sprites={}
    for name in SPRITES:
        stock_sprite=source/"Graphics/Characters"/(name+".png")
        sprite=stock_sprite.read_bytes()
        import hashlib
        require(hashlib.sha256(sprite).hexdigest()==SPRITES[name],"Kanto sprite source differs")
        dst=game/"Graphics/Characters"/(SPRITE_ALIASES[name]+".png")
        with dst.open("xb") as f:f.write(sprite)
        sprites[name]=sprite
    payloads=promote(base_maps[6027],base_maps[6010],home_sheet=tiles[home_slot],
        route_sheet=tiles[route_slot],home_atlas=atlas(home_slot),route_atlas=atlas(route_slot),
        source_sprites=sprites,mounted_names=SPRITE_ALIASES)
    compiled_route=loads(payloads[6010])
    staged_table=game_table(compiled_route,tiles[route_slot])
    (data/"alola-primary-v01-6010-zones.csv").write_bytes(staged_table.encode("ascii"))
    for name in ("alola_primary_v01_field_native.rb","alola_primary_v01_native_zones.rb","alola_starter_event.rb",
                 "alola_starter_delivery.rb","alola_starter_transaction.rb"):
        shutil.copy2(Path(__file__).with_name(name),data/name)
    for m,v in base_event_fingerprints.items():
        assert all(loads(payloads[m]).attrs["@events"][i]==ev for i,ev in v.items())
    floor=dry(loads(payloads[6027]),tiles[home_slot])-{(7,10),(17,12),(11,14)}
    steps=path(HOME_SPAWN,HOME_ARRIVAL,floor)
    (data/"alola-primary-v01-home-walk.txt").write_text("\n".join(" ".join(map(str,d)) for d in steps)+"\n",encoding="ascii")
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
    boot(game,profile,"seam",f"{nonce},{CASE},6027,6010,2,{len(steps)}",env,1)
    require(not any((profile/"saves").iterdir()), "opening movement unexpectedly wrote a save")
    boot(game,profile,"pickup_grant",f"{nonce},ALOLA_PRIMARY_V01_TWO_NATIVE_PICKUPS_OK,6010,2",env,1)
    after_grant={p.name:sha(p) for p in (profile/"saves").iterdir() if p.is_file()}
    require(len(after_grant)==1,"pickup save not isolated")
    grass_file = data/"alola-primary-v01-6010-grass.csv"
    grass = [tuple(map(int, line.split(","))) for line in grass_file.read_text(encoding="ascii").splitlines()]
    require(0<len(grass)==len(set(grass)) and all(0<=x<68 and 0<=y<65 for x,y in grass),
            "invalid native terrain census")
    shutil.copyfile(grass_file,runner/grass_file.name)
    boot(game,profile,"pickup_reopen",f"{nonce},ALOLA_PRIMARY_V01_TWO_NATIVE_PICKUPS_REOPEN_OK,6010,2",env,1)
    with grass_file.open(encoding="ascii",newline="") as f:
        require(native_cells(f)==grass_cells(compiled_route,tiles[route_slot]),"native grass cells differ")
    boot(game,profile,"zones",f"{nonce},ALOLA_PRIMARY_V01_NATIVE_ZONES_TWO_TABLES_OK,6010,78,960",env,1)
    try:
        boot(game,profile,"field_capture",f"{nonce},ALOLA_PRIMARY_V01_WILD_FIELD_CAPTURE_OK,6010,4",env,1,timeout=180)
    finally:
        field_trace=data/"alola-primary-v01-field-trace.txt"
        if field_trace.is_file():
            print(field_trace.read_text(encoding="utf8",errors="replace")[-24000:],flush=True)
    require({p.name:sha(p) for p in (profile/"saves").iterdir() if p.is_file()}==after_grant,
            "scratch save changed after re-open")
    require(snap(data)=={**stock,**issued} and loads(infos.read_bytes())==index
            and sha(data/"Tilesets.rxdata")==original_palette,
            "maps, palette or saves changed unexpectedly after native test")
    # Stage the new transit phase only after the opening checks passed on their
    # own untouched entrance set. All mounts remain in the disposable copy.
    transit, itinerary=wire_iki_mahalo(payloads[6010],tiles[route_slot],
                                      read_json(LAB/"extended_registry.json"))
    require(set(transit)=={6000,6010,6028} and 6029 not in index and
            not (data/"Map6029.rxdata").exists(),"unexpected transit owner")
    require(30<=len(itinerary)<=290,"invalid verified transit walk length")
    for mid,raw in sorted(transit.items()):
        f=data/f"Map{mid}.rxdata"
        if mid==6010:
            require(sha(f)==issued[f.name.casefold()],"prior route revision changed")
            f.write_bytes(raw)
        else:
            require(mid not in index,"neighbor already owned by runtime")
            with f.open("xb") as out:
                out.write(raw)
            index[mid]=RubyObject("RPG::MapInfo",{
                "@name":f"[Alola QA] {mid}".encode("ascii"),"@parent_id":0,
                "@order":max(v.attrs["@order"] for v in index.values())+1,
                "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        issued[f.name.casefold()]=sha(f)
    infos.write_bytes(serialize(index))
    (data/"alola-primary-v01-iki-mahalo-walk.csv").write_text(
        "\n".join(",".join(map(str,row)) for row in itinerary)+"\n",encoding="ascii")
    for n in ("alola_primary_v01_iki_mahalo_native.rb","alola_primary_v01_iki_transit.rb",
              "alola_route01_primary_iki_event.rb","alola_route01_primary_hau_event.rb",
              "alola_first_hau_gate.rb"):
        src=Path(__file__).with_name(n)
        require(src.is_file(),f"missing transit dependency: {n}")
        shutil.copy2(src,data/n)
    # The prior Hau test also loads this AP06 dependency from its pinned
    # checkout, not from qa/regions/alola_campaign.
    from hashlib import sha1
    hau_helper=(legacy/"qa/mapid_lab/alola_hau_scaler_exemption.rb").read_bytes().replace(b"\r\n",b"\n")
    require(sha1(f"blob {len(hau_helper)}\0".encode("ascii")+hau_helper).hexdigest()==
            "35c4af71476210fc28d67791a0d1c80b90eca29f","pinned Hau dependency differs")
    (data/"alola_hau_scaler_exemption.rb").write_bytes(hau_helper)
    transit_marker="ALOLA_PRIMARY_V01_IKI_MAHALO_TRANSIT_NATIVE_OK"
    boot(game,profile,"transit",f"{nonce},{transit_marker},6,2",env,1)
    require(snap(data)=={**stock,**issued} and loads(infos.read_bytes())==index
            and sha(data/"Tilesets.rxdata")==original_palette,
            "transit altered original maps or metadata")
    require({p.name:sha(p) for p in (profile/"saves").iterdir() if p.is_file()}==after_grant,
            "transit rewrote the opening scratch save")
    # Exercise real Hau after the map-only round passes. This branch never
    # installs the scaler adapter outside the disposable GitHub runner.
    probe=legacy/"qa/mapid_lab/alola_hau_scaler_source_probe.rb"
    probe_blob=probe.read_bytes().replace(b"\r\n",b"\n")
    require(sha1(f"blob {len(probe_blob)}\0".encode("ascii")+probe_blob).hexdigest()==
            "3d468a0c3afb1f27fcf3b9e32cb022487da8d1fc","pinned AP06 source probe differs")
    for rel,n,want in (
          ("Graphics/Characters/NPC_USUM_Hau.png",7731,"2b75a16b324c7c8b71e94c412dad19d780407381"),
          ("Graphics/Trainers/ALOLAN_USUM_HAU.png",2419,"a0f2c19bef92e3d910dce4d18ea0640d123beb2e")):
        raw=(game/rel).read_bytes()
        require(len(raw)==n and sha1(f"blob {len(raw)}\0".encode("ascii")+raw).hexdigest()==want,
                "native Hau art differs: "+rel)
    plugin_cache=data/"PluginScripts.rxdata"
    stock_cache=plugin_cache.read_bytes()
    stock_plugin_sources=original/"Plugins/ZZZZ Blue Story and Presentation"
    patch=subprocess.run(["ruby","-r",str(probe),
                          str(Path(__file__).with_name("alola_primary_v01_hau_plugin_cache.rb")),
                          str(stock_plugin_sources)],input=stock_cache,capture_output=True)
    trace=patch.stderr.decode("utf8",errors="replace")[-3200:]
    require(patch.returncode==0 and patch.stdout[:2]==b"\x04\x08" and
            all(f"ALOLA_PRIMARY_V01_HAU_PACKED_ROSTER_LAYER {role}" in trace
                for role in ("campaign","story","journey")),
            "pinned Hau packed adapter did not apply: "+trace)
    print(trace,flush=True)
    shutil.copy2(Path(__file__).with_name("alola_primary_v01_hau_native.rb"),data/"alola_primary_v01_hau_native.rb")
    route_hau=path((9,10),(8,4),route_floor(tiles[route_slot])-{(10,10),(14,10),(14,8),(9,5),(8,3),(42,36)})
    (data/"alola-primary-v01-hau-to-iki.csv").write_text(
        "\n".join(",".join(map(str,row)) for row in route_hau)+"\n",encoding="ascii")
    hau=runner/"blue-alola-primary-hau-profile"
    for d in ("appdata","local","home","saves"):
        (hau/d).mkdir(parents=True)
    hau_env=dict(env,APPDATA=str(hau/"appdata"),LOCALAPPDATA=str(hau/"local"),
                 USERPROFILE=str(hau/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(hau))
    hau_marker="ALOLA_PRIMARY_V01_HAU_NATIVE_RETRY_AND_WIN_OK"
    cold_hau="ALOLA_PRIMARY_V01_HAU_NATIVE_REOPEN_OK"
    try:
        plugin_cache.write_bytes(patch.stdout)
        boot(game,hau,"hau_v01",f"{nonce},{hau_marker},ROWLET",hau_env,1,timeout=210)
        hau_slot=list((hau/"saves").iterdir())
        require(len(hau_slot)==1 and hau_slot[0].is_file(),"expected one isolated Hau slot")
        hau_hash=sha(hau_slot[0])
        boot(game,hau,"hau_v01_cold",f"{nonce},{cold_hau},ROWLET",hau_env,1)
        require(list((hau/"saves").iterdir())==hau_slot and sha(hau_slot[0])==hau_hash,
                "Hau save was rewritten on reopen")
        # Preserve the previously verified transit receipt by adding the actor
        # only in the next phase. Retain the same exact compiled terrain.
        lillie_sprite=game/"Graphics/Characters/AlolaV01LillieKanto.png"
        with lillie_sprite.open("xb") as stream:
            stream.write(sprites["NPC 28"])
        mahalo=data/"Map6028.rxdata"
        require(sha(mahalo)==issued[mahalo.name.casefold()],"prior Mahalo bytes differ")
        mounted,lillie_leg=wire_lillie(mahalo.read_bytes(),tiles[route_slot])
        mahalo.write_bytes(mounted)
        issued[mahalo.name.casefold()]=sha(mahalo)
        for name in ("alola_nebby_rescue.rb","alola_route01_primary_nebby_event.rb",
                     "alola_route01_primary_spearow_event.rb","alola_primary_v01_lillie_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        bridge_start=(8,6028,41,37,8)
        bridge_index=itinerary.index(list(bridge_start))
        lillie_steps=([d,6010,x,y,0] for d,x,y in route_hau)
        steplist=[*lillie_steps,*itinerary[:bridge_index+1],
                  *([d,6028,x,y,0] for d,x,y in lillie_leg)]
        require(30<=len(steplist)<=220,"unverified Lillie path length")
        (data/"alola-primary-v01-to-lillie.csv").write_text(
            "\n".join(",".join(map(str,row)) for row in steplist)+"\n",encoding="ascii")
        lillie_marker="ALOLA_PRIMARY_V01_LILLIE_HEAL_AND_SPEAROW_NATIVE_OK"
        boot(game,hau,"lillie_v01",f"{nonce},{lillie_marker},6028,2",hau_env,1,timeout=210)
        require(list((hau/"saves").iterdir())==hau_slot and sha(hau_slot[0])==hau_hash,
                "Lillie stage rewrote the authenticated Hau save")
        # Rescue reopens a byte-for-byte COPY of the verified Hau slot. The
        # original Hau profile is read only and never receives the item.
        for src_name,dst_name,expected in (
                ("COSMOG","AlolaV01Nebby","be7566ad7f1801d08e2a3aad9860afdd476e695e372615a805680c0fe56b08b9"),
                ("TAPUKOKO","AlolaV01TapuKoko","030d0f31fb6010ce5c0e80d0a3d6853267b845c20799352d2c4e45bb46b799cc")):
            src=game/"Graphics/Characters/Followers"/(src_name+".png")
            require(sha(src)==expected,"wrong stock rescue sprite: "+src_name)
            with (game/"Graphics/Characters"/(dst_name+".png")).open("xb") as stream:
                stream.write(src.read_bytes())
        require(sha(mahalo)==issued[mahalo.name.casefold()],"Lillie phase geometry changed")
        mahalo.write_bytes(wire_rescue(mahalo.read_bytes(),tiles[route_slot]))
        issued[mahalo.name.casefold()]=sha(mahalo)
        for name in ("alola_route01_primary_rescue_event.rb","alola_route01_primary_nebby_reward.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        rescue=runner/"blue-alola-primary-rescue-profile"
        for d in ("appdata","local","home","saves"):
            (rescue/d).mkdir(parents=True)
        rescue_file=rescue/"saves"/hau_slot[0].name
        shutil.copyfile(hau_slot[0],rescue_file)
        require(sha(rescue_file)==hau_hash,"bad original victory copy for rescue")
        rescue_env=dict(env,APPDATA=str(rescue/"appdata"),LOCALAPPDATA=str(rescue/"local"),
                        USERPROFILE=str(rescue/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(rescue))
        rescue_marker="ALOLA_PRIMARY_V01_NEBBY_RESCUE_STONE_NATIVE_OK"
        stone_reopen="ALOLA_PRIMARY_V01_NEBBY_STONE_REOPEN_OK"
        boot(game,rescue,"rescue_v01",f"{nonce},{rescue_marker},6028,2",rescue_env,1,timeout=210)
        require(sha(rescue_file)!=hau_hash and list((rescue/"saves").iterdir())==[rescue_file],
                "rescue should preserve exactly one isolated slot")
        stone_hash=sha(rescue_file)
        boot(game,rescue,"rescue_v01_cold",f"{nonce},{stone_reopen},6028,1",rescue_env,1)
        require(sha(rescue_file)==stone_hash and sha(hau_slot[0])==hau_hash,
                "cold stone check rewrote the original or rescue scratch slot")
        town=data/"Map6000.rxdata"
        require(sha(town)==issued[town.name.casefold()],"prior Iki bytes differ")
        town.write_bytes(wire_hala(town.read_bytes(),tiles[route_slot]))
        issued[town.name.casefold()]=sha(town)
        for actor in ("AlolaV01HalaKanto","AlolaV01IkiKukuiKanto"):
            with (game/"Graphics/Characters"/(actor+".png")).open("xb") as stream:
                stream.write(sprites["NPC 28"])
        for name in ("alola_primary_v01_hala_native.rb","alola_route01_primary_hala_event.rb",
                     "alola_route01_primary_festival_admission.rb","alola_iki_festival.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        bridge_floor=dry(loads(mahalo.read_bytes()),tiles[route_slot])-{(41,22)}
        leave=path((41,23),(41,37),bridge_floor)
        back_start=itinerary.index([2,6028,12,1,2])
        back_end=itinerary.index([2,6000,17,1,2])
        hala_walk=[*([d,6028,x,y,0] for d,x,y in leave),*itinerary[back_start:back_end+1],[2,6000,17,2,0]]
        require(30<=len(hala_walk)<=100,"unverified Hala route length")
        (data/"alola-primary-v01-hala-return.csv").write_text(
            "\n".join(",".join(map(str,row)) for row in hala_walk)+"\n",encoding="ascii")
        hala=runner/"blue-alola-primary-hala-profile"
        for d in ("appdata","local","home","saves"):
            (hala/d).mkdir(parents=True)
        hala_file=hala/"saves"/rescue_file.name
        shutil.copyfile(rescue_file,hala_file)
        require(sha(hala_file)==stone_hash,"bad rescue copy for Hala")
        hala_env=dict(env,APPDATA=str(hala/"appdata"),LOCALAPPDATA=str(hala/"local"),
                      USERPROFILE=str(hala/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(hala))
        hala_marker="ALOLA_PRIMARY_V01_HALA_HANDOFF_INVITATION_NATIVE_OK"
        hala_reopen="ALOLA_PRIMARY_V01_HALA_INVITATION_REOPEN_OK"
        boot(game,hala,"hala_v01",f"{nonce},{hala_marker},6000,1",hala_env,1)
        hala_hash=sha(hala_file)
        require(hala_hash!=stone_hash and list((hala/"saves").iterdir())==[hala_file],
                "Hala should save only to the isolated copy")
        boot(game,hala,"hala_v01_cold",f"{nonce},{hala_reopen},6000,1",hala_env,1)
        require(sha(hala_file)==hala_hash and sha(rescue_file)==stone_hash and sha(hau_slot[0])==hau_hash,
                "Hala replay rewrote a verified save")
        fest_map,go,back=wire_festival(town.read_bytes(),tiles[route_slot])
        require(sha(town)==issued[town.name.casefold()],"Hala map bytes changed")
        town.write_bytes(fest_map)
        issued[town.name.casefold()]=sha(town)
        for tag,leg in (("go",go),("back",back)):
            (data/f"alola-primary-v01-festival-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_festival_native.rb","alola_route01_primary_festival_battle.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        route_map=data/"Map6010.rxdata"
        require(sha(route_map)==issued[route_map.name.casefold()],"pre-tutorial route bytes changed")
        tutor_route,tutor_walk,tutor_back=wire_kukui(route_map.read_bytes(),town.read_bytes(),tiles[route_slot])
        route_map.write_bytes(tutor_route)
        issued[route_map.name.casefold()]=sha(route_map)
        (data/"alola-primary-v01-kukui-from-iki.csv").write_text(
            "\n".join(",".join(map(str,row)) for row in tutor_walk)+"\n",encoding="ascii")
        (data/"alola-primary-v01-kukui-return-to-iki.csv").write_text(
            "\n".join(",".join(map(str,row)) for row in tutor_back)+"\n",encoding="ascii")
        with (game/"Graphics/Characters/AlolaV01KukuiKanto.png").open("xb") as f:
            f.write(sprites["NPC 28"])
        for name in ("alola_primary_v01_kukui_native.rb","alola_primary_v01_kukui_tutorial.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        tutor=runner/"blue-alola-primary-kukui-profile"
        for d in ("appdata","local","home","saves"):
            (tutor/d).mkdir(parents=True)
        tutor_file=tutor/"saves"/hala_file.name
        shutil.copyfile(hala_file,tutor_file)
        require(sha(tutor_file)==hala_hash,"bad pre-festival invitation copy")
        tutor_env=dict(env,APPDATA=str(tutor/"appdata"),LOCALAPPDATA=str(tutor/"local"),
                       USERPROFILE=str(tutor/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(tutor))
        kukui_mark="ALOLA_PRIMARY_V01_KUKUI_TUTORIAL_NATIVE_OK"
        kukui_cold="ALOLA_PRIMARY_V01_KUKUI_TUTORIAL_REOPEN_OK"
        boot(game,tutor,"kukui_v01",f"{nonce},{kukui_mark},6010,1",tutor_env,1,timeout=235)
        tutor_hash=sha(tutor_file)
        require(tutor_hash!=hala_hash and list((tutor/"saves").iterdir())==[tutor_file],
                "Kukui did not write to the isolated copy")
        boot(game,tutor,"kukui_v01_cold",f"{nonce},{kukui_cold},6010,1",tutor_env,1)
        require(sha(tutor_file)==tutor_hash and sha(hala_file)==hala_hash and
                sha(rescue_file)==stone_hash and sha(hau_slot[0])==hau_hash,
                "tutorial replay changed a verified scratch save")
        festival=runner/"blue-alola-primary-festival-profile"
        for d in ("appdata","local","home","saves"):
            (festival/d).mkdir(parents=True)
        fest_file=festival/"saves"/hala_file.name
        shutil.copyfile(tutor_file,fest_file)
        require(sha(fest_file)==tutor_hash,"bad authenticated tutorial copy for festival")
        fest_env=dict(env,APPDATA=str(festival/"appdata"),LOCALAPPDATA=str(festival/"local"),
                      USERPROFILE=str(festival/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(festival))
        fest_mark="ALOLA_PRIMARY_V01_FESTIVAL_RING_NATIVE_OK"
        fest_cold="ALOLA_PRIMARY_V01_FESTIVAL_RING_REOPEN_OK"
        boot(game,festival,"festival_v01",f"{nonce},{fest_mark},6000,1",fest_env,1,timeout=215)
        fest_hash=sha(fest_file)
        require(fest_hash!=tutor_hash and list((festival/"saves").iterdir())==[fest_file],
                "festival did not save to the isolated copy")
        boot(game,festival,"festival_v01_cold",f"{nonce},{fest_cold},6000,1",fest_env,1)
        require(sha(fest_file)==fest_hash and sha(tutor_file)==tutor_hash and sha(hala_file)==hala_hash and
                sha(rescue_file)==stone_hash and sha(hau_slot[0])==hau_hash,
                "festival replay changed a verified scratch save")
        # Only after the native festival and post-reload witness are green.
        lab_route,lab_map,lab_legs=wire_lab(route_map.read_bytes(),
            Path(__file__).with_name("primary_v01").joinpath("map6031_usum_v01.json").read_bytes(),
            read_json(LAB/"extended_registry.json"),tiles[route_slot],tiles[home_slot],atlas(home_slot))
        require(sha(route_map)==issued[route_map.name.casefold()] and 6031 not in index,
                "lab would overwrite previous maps or owner")
        route_map.write_bytes(lab_route)
        issued[route_map.name.casefold()]=sha(route_map)
        lab_path=data/"Map6031.rxdata"
        with lab_path.open("xb") as out:
            out.write(lab_map)
        issued[lab_path.name.casefold()]=sha(lab_path)
        index[6031]=RubyObject("RPG::MapInfo",{
            "@name":b"[Alola QA] 6031 Laboratorio de Kukui","@parent_id":0,
            "@order":max(v.attrs["@order"] for v in index.values())+1,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        # Walk from the actual festival save to the Iki seam first.
        crossing=next(i for i,row in enumerate(tutor_walk) if row[1]==6010)
        require(tutor_walk[crossing]==[2,6010,8,4,2],"lab itinerary lost the Iki border")
        for tag,leg in lab_legs.items():
            inside=tag in {"to-kukui","to-exit"}
            walk=[[d,6031 if inside else 6010,x,y,0] for d,x,y in leg]
            if tag=="iki-to-home":
                walk=tutor_walk[:crossing+1]+walk
            require(len(walk)<=145,"lab leg exceeds its physical proof window")
            (data/f"alola-primary-v01-lab-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in walk)+"\n",encoding="ascii")
        for src in ("alola_primary_v01_lab_native.rb","alola_primary_v01_lab_runtime.rb",
                    "alola_route01_primary_lab_admission.rb","alola_route01_primary_rotom_dex.rb"):
            shutil.copy2(Path(__file__).with_name(src),data/src)
        lab=runner/"blue-alola-primary-lab-profile"
        for d in ("appdata","local","home","saves"):
            (lab/d).mkdir(parents=True)
        lab_file=lab/"saves"/fest_file.name
        shutil.copyfile(fest_file,lab_file)
        require(sha(lab_file)==fest_hash,"lab did not start from authentic festival save")
        lab_env=dict(env,APPDATA=str(lab/"appdata"),LOCALAPPDATA=str(lab/"local"),
                     USERPROFILE=str(lab/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(lab))
        lab_mark="ALOLA_PRIMARY_V01_APPROVED_LAB_NATIVE_OK"
        lab_cold="ALOLA_PRIMARY_V01_ROTOM_DEX_REOPEN_OK"
        boot(game,lab,"lab_v01",f"{nonce},{lab_mark},6031,1",lab_env,1,timeout=235)
        lab_hash=sha(lab_file)
        require(lab_hash!=fest_hash and list((lab/"saves").iterdir())==[lab_file],"lab slot did not persist")
        boot(game,lab,"lab_v01_cold",f"{nonce},{lab_cold},6010,1",lab_env,1)
        require(sha(lab_file)==lab_hash and sha(fest_file)==fest_hash and
                sha(tutor_file)==tutor_hash and sha(hala_file)==hala_hash and
                sha(rescue_file)==stone_hash and sha(hau_slot[0])==hau_hash,
                "lab phase rewrote a protected save")
        require(sha(lab_path)==issued[lab_path.name.casefold()],"prior lab map changed")
        lab_path.write_bytes(wire_eclipse_lab(lab_path.read_bytes()))
        issued[lab_path.name.casefold()]=sha(lab_path)
        (data/"alola-primary-v01-lab-from-entry-to-exit.csv").write_text("2,6031,10,13,0\n",encoding="ascii")
        for src in ("alola_primary_v01_eclipse.rb","alola_primary_v01_eclipse_native.rb"):
            shutil.copy2(Path(__file__).with_name(src),data/src)
        eclipse=runner/"blue-alola-primary-eclipse-profile"
        for d in ("appdata","local","home","saves"):
            (eclipse/d).mkdir(parents=True)
        eclipse_file=eclipse/"saves"/lab_file.name
        shutil.copyfile(lab_file,eclipse_file)
        require(sha(eclipse_file)==lab_hash,"eclipse did not start from the authenticated Rotom Dex save")
        eclipse_env=dict(env,APPDATA=str(eclipse/"appdata"),LOCALAPPDATA=str(eclipse/"local"),
                         USERPROFILE=str(eclipse/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(eclipse))
        eclipse_mark="ALOLA_PRIMARY_V01_ECLIPSE_AFTER_ROTOM_NATIVE_OK"
        eclipse_cold="ALOLA_PRIMARY_V01_ECLIPSE_REOPEN_OK"
        boot(game,eclipse,"eclipse_v01",f"{nonce},{eclipse_mark},6010,1",eclipse_env,1,timeout=235)
        eclipse_hash=sha(eclipse_file)
        require(eclipse_hash!=lab_hash and list((eclipse/"saves").iterdir())==[eclipse_file],
                "eclipse did not persist in the disposable slot")
        boot(game,eclipse,"eclipse_v01_cold",f"{nonce},{eclipse_cold},6010,1",eclipse_env,1)
        require(sha(eclipse_file)==eclipse_hash and sha(lab_file)==lab_hash and sha(fest_file)==fest_hash and
                sha(tutor_file)==tutor_hash and sha(hala_file)==hala_hash and
                sha(rescue_file)==stone_hash and sha(hau_slot[0])==hau_hash,
                "eclipse replay rewrote a protected save")
        require(sha(route_map)==issued[route_map.name.casefold()],"pre-outskirts route drift")
        outskirts_blob,outskirts_legs=wire_outskirts(route_map.read_bytes(),tiles[route_slot])
        route_map.write_bytes(outskirts_blob)
        issued[route_map.name.casefold()]=sha(route_map)
        for tag,leg in outskirts_legs.items():
            require(0<len(leg)<=55,"unreviewed training walk")
            (data/f"alola-primary-v01-outskirts-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for src in ("alola_primary_v01_outskirts.rb","alola_primary_v01_outskirts_native.rb"):
            shutil.copy2(Path(__file__).with_name(src),data/src)
        outskirts=runner/"blue-alola-primary-outskirts-profile"
        for d in ("appdata","local","home","saves"):
            (outskirts/d).mkdir(parents=True)
        outskirts_file=outskirts/"saves"/eclipse_file.name
        shutil.copyfile(eclipse_file,outskirts_file)
        require(sha(outskirts_file)==eclipse_hash,"training must start from the real post-eclipse save")
        outskirts_env=dict(env,APPDATA=str(outskirts/"appdata"),LOCALAPPDATA=str(outskirts/"local"),
                           USERPROFILE=str(outskirts/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(outskirts))
        outskirts_mark="ALOLA_PRIMARY_V01_OUTSKIRTS_TRAINERS_ITEM_NATIVE_OK"
        outskirts_cold="ALOLA_PRIMARY_V01_OUTSKIRTS_REOPEN_OK"
        boot(game,outskirts,"outskirts_v01",f"{nonce},{outskirts_mark},6010,1",outskirts_env,1,timeout=250)
        outskirts_hash=sha(outskirts_file)
        require(outskirts_hash!=eclipse_hash and list((outskirts/"saves").iterdir())==[outskirts_file],
                "training proof did not persist in the isolated slot")
        boot(game,outskirts,"outskirts_v01_cold",f"{nonce},{outskirts_cold},6010,1",outskirts_env,1)
        require(sha(outskirts_file)==outskirts_hash and sha(eclipse_file)==eclipse_hash and
                sha(lab_file)==lab_hash and sha(fest_file)==fest_hash and sha(tutor_file)==tutor_hash and
                sha(hala_file)==hala_hash and sha(rescue_file)==stone_hash and sha(hau_slot[0])==hau_hash,
                "route trainers modified previous proof saves")
        reg=read_json(LAB/"extended_registry.json")
        center_claim=temporary_reservation(reg,index,snap(data))
        center_slot,center_sheet,center_png,candidate_palette,center_palette_added=center_palette_for_candidate(source,game)
        require(center_sheet.attrs["@id"]==center_slot and 6030 not in index,
                "Centre alias must not alter the proof scope or open School")
        cc_route,cc_room,cc_legs=wire_center(route_map.read_bytes(),
            Path(__file__).with_name("primary_v01").joinpath("outskirts_center_usum_v01.json").read_bytes(),
            center_claim,tiles[route_slot],center_sheet,center_png.read_bytes())
        require(sha(route_map)==issued[route_map.name.casefold()],"Centre lost prior Rota 1B map")
        route_map.write_bytes(cc_route)
        issued[route_map.name.casefold()]=sha(route_map)
        center_path=data/f"Map{CENTER_MAP}.rxdata"
        with center_path.open("xb") as f:
            f.write(cc_room)
        issued[center_path.name.casefold()]=sha(center_path)
        index[CENTER_MAP]=RubyObject("RPG::MapInfo",{
            "@name":b"[Alola QA] Centro Pokemon dos Arredores","@parent_id":0,
            "@order":max(v.attrs["@order"] for v in index.values())+1,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,leg in cc_legs.items():
            require(0<len(leg)<=100,"unchecked Centre walk")
            destination=6010 if tag=="route" else CENTER_MAP
            (data/f"alola-primary-v01-center-{tag}.csv").write_text(
                "\n".join(",".join(map(str,(d,destination,x,y))) for d,x,y in leg)+"\n",encoding="ascii")
        for src in ("alola_primary_v01_outskirts_center.rb","alola_primary_v01_outskirts_center_native.rb"):
            shutil.copy2(Path(__file__).with_name(src),data/src)
        center=runner/"blue-alola-primary-center-profile"
        for d in ("appdata","local","home","saves"):
            (center/d).mkdir(parents=True)
        center_file=center/"saves"/outskirts_file.name
        shutil.copyfile(outskirts_file,center_file)
        require(sha(center_file)==outskirts_hash,"Center did not start from proven route content")
        center_env=dict(env,APPDATA=str(center/"appdata"),LOCALAPPDATA=str(center/"local"),
                         USERPROFILE=str(center/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(center))
        center_mark="ALOLA_PRIMARY_V01_OUTSKIRTS_CENTER_NATIVE_OK"
        center_cold="ALOLA_PRIMARY_V01_OUTSKIRTS_CENTER_REOPEN_OK"
        boot(game,center,"outskirts_center_v01",f"{nonce},{center_mark},{CENTER_MAP},1",center_env,1,timeout=225)
        center_hash=sha(center_file)
        require(center_hash!=outskirts_hash and list((center/"saves").iterdir())==[center_file],
                "Center proof did not save exactly to its slot")
        boot(game,center,"outskirts_center_v01_cold",f"{nonce},{center_cold},6010,1",center_env,1)
        require(sha(center_file)==center_hash and sha(outskirts_file)==outskirts_hash and
                sha(eclipse_file)==eclipse_hash and sha(lab_file)==lab_hash and sha(fest_file)==fest_hash and
                sha(tutor_file)==tutor_hash and sha(hala_file)==hala_hash and
                sha(rescue_file)==stone_hash and sha(hau_slot[0])==hau_hash,
                "Centre proof edited older saves")
        require(SCHOOL_MAP not in index and sha(route_map)==issued[route_map.name.casefold()],
                "Schoolyard already exists or Route 1B changed")
        school_route,school_room,school_legs=compile_yard(route_map.read_bytes(),
            Path(__file__).with_name("primary_v01").joinpath("schoolyard_usum_v01.json").read_bytes(),
            reg,tiles[route_slot],atlas(route_slot))
        route_map.write_bytes(school_route)
        issued[route_map.name.casefold()]=sha(route_map)
        school_path=data/f"Map{SCHOOL_MAP}.rxdata"
        with school_path.open("xb") as f:
            f.write(school_room)
        issued[school_path.name.casefold()]=sha(school_path)
        index[SCHOOL_MAP]=RubyObject("RPG::MapInfo",{
            "@name":b"[Alola QA] Patio da Escola de Treinadores","@parent_id":0,
            "@order":max(v.attrs["@order"] for v in index.values())+1,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,leg in school_legs.items():
            require(0<len(leg)<=100,"unchecked Schoolyard walk")
            destination=6010 if tag=="approach" else SCHOOL_MAP
            (data/f"alola-primary-v01-schoolyard-{tag}.csv").write_text(
                "\n".join(",".join(map(str,(d,destination,x,y))) for d,x,y in leg)+"\n",encoding="ascii")
        src="alola_primary_v01_schoolyard_native.rb"
        shutil.copy2(Path(__file__).with_name(src),data/src)
        school=runner/"blue-alola-primary-schoolyard-profile"
        for d in ("appdata","local","home","saves"):
            (school/d).mkdir(parents=True)
        school_file=school/"saves"/center_file.name
        shutil.copyfile(center_file,school_file)
        require(sha(school_file)==center_hash,"School did not use the authentic Centre save")
        school_env=dict(env,APPDATA=str(school/"appdata"),LOCALAPPDATA=str(school/"local"),
                        USERPROFILE=str(school/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(school))
        school_mark="ALOLA_PRIMARY_V01_APPROVED_SCHOOLYARD_NATIVE_OK"
        school_cold="ALOLA_PRIMARY_V01_APPROVED_SCHOOLYARD_REOPEN_OK"
        boot(game,school,"schoolyard_v01",f"{nonce},{school_mark},{SCHOOL_MAP},1",school_env,1,timeout=225)
        school_hash=sha(school_file)
        require(school_hash!=center_hash and list((school/"saves").iterdir())==[school_file],
                "Schoolyard proof did not save exactly its test slot")
        boot(game,school,"schoolyard_v01_cold",f"{nonce},{school_cold},6010,1",school_env,1)
        require(sha(school_file)==school_hash and sha(center_file)==center_hash,
                "Schoolyard proof rewrote a save after reopening")
        interior_claim=reserve_school(reg,index,snap(data),center_claim)
        sr_yard,sr_building,_=build_interior(school_path.read_bytes(),
            Path(__file__).with_name("primary_v01").joinpath("school_interior_usum_v01.json").read_bytes(),
            interior_claim,tiles[home_slot],atlas(home_slot),tiles[route_slot])
        (next_yard,next_building),(school_grass,school_reserved)=add_student_content(
            sr_yard,sr_building,tiles[route_slot],tiles[home_slot])
        yard_obj,building_obj=(loads(x) for x in (next_yard,next_building))
        def event_floor(obj,slot):
            return dry(obj,tiles[slot])-{(e.attrs["@x"],e.attrs["@y"]) for e in obj.attrs["@events"].values()}
        fy,fb=event_floor(yard_obj,route_slot),event_floor(building_obj,home_slot)
        grass_anchor,grass_leg=min(((xy,path((23,16),xy,fy)) for xy in school_grass),
                                   key=lambda item:(len(item[1]),item[0]))
        entry_legs={
            "side-host":(SCHOOL_MAP,path((8,12),(26,24),fy)),
            "host-potion":(SCHOOL_MAP,path((26,24),(23,16),fy)),
            "potion-grass":(SCHOOL_MAP,grass_leg),
            "grass-side":(SCHOOL_MAP,path(grass_anchor,(8,12),fy)),
            "side-stairs":(SCHOOL_BUILDING,path((4,10),(28,6),fb)),
            "stairs-side":(SCHOOL_BUILDING,path((28,6),(4,10),fb)),
        }
        for tag,(mid,leg) in entry_legs.items():
            require(0<len(leg)<=100,"unchecked School entry path")
            (data/f"alola-primary-v01-school-entry-{tag}.csv").write_text(
                "\n".join(",".join(map(str,(d,mid,x,y))) for d,x,y in leg)+"\n",encoding="ascii")
        for suffix,coords in (("",school_grass),("-reserved",school_reserved)):
            (data/f"alola-primary-v01-school-entry-grass{suffix}.csv").write_text(
                "\n".join(f"{x},{y}" for x,y in coords)+"\n",encoding="ascii")
        require(sha(school_path)==issued[school_path.name.casefold()],"Schoolyard archive changed during entry staging")
        school_path.write_bytes(next_yard)
        issued[school_path.name.casefold()]=sha(school_path)
        building_path=data/f"Map{SCHOOL_BUILDING}.rxdata"
        with building_path.open("xb") as f:
            f.write(next_building)
        issued[building_path.name.casefold()]=sha(building_path)
        index[SCHOOL_BUILDING]=RubyObject("RPG::MapInfo",{
            "@name":b"[Alola QA] Escola de Treinadores","@parent_id":0,
            "@order":max(v.attrs["@order"] for v in index.values())+1,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for src in ("alola_school_progress.rb","alola_primary_v01_school_story.rb",
                    "alola_primary_v01_school_gifts.rb","alola_primary_v01_school_wild.rb",
                    "alola_primary_v01_school_entry_native.rb"):
            shutil.copy2(Path(__file__).with_name(src),data/src)
        entry=runner/"blue-alola-primary-school-entry-profile"
        for d in ("appdata","local","home","saves"):
            (entry/d).mkdir(parents=True)
        entry_file=entry/"saves"/school_file.name
        shutil.copyfile(school_file,entry_file)
        require(sha(entry_file)==school_hash,"School entry did not start from proved Schoolyard save")
        entry_env=dict(env,APPDATA=str(entry/"appdata"),LOCALAPPDATA=str(entry/"local"),
                      USERPROFILE=str(entry/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(entry))
        entry_mark="ALOLA_PRIMARY_V01_SCHOOL_INTERIOR_ENTRY_NATIVE_OK"
        entry_cold="ALOLA_PRIMARY_V01_SCHOOL_INTERIOR_ENTRY_REOPEN_OK"
        boot(game,entry,"school_entry_v01",f"{nonce},{entry_mark},{SCHOOL_BUILDING},1",entry_env,1,timeout=225)
        entry_hash=sha(entry_file)
        require(entry_hash!=school_hash and list((entry/"saves").iterdir())==[entry_file],
                "School entry proof did not save exactly its slot")
        boot(game,entry,"school_entry_v01_cold",f"{nonce},{entry_cold},{SCHOOL_MAP},1",entry_env,1)
        require(sha(entry_file)==entry_hash and sha(school_file)==school_hash and sha(center_file)==center_hash,
                "School entry proof rewrote an older save")
        story_legs=proven_story_legs(school_path.read_bytes(),building_path.read_bytes(),
                                      tiles[route_slot],tiles[home_slot])
        for tag,(mid,leg) in story_legs.items():
            (data/f"alola-primary-v01-school-story-{tag}.csv").write_text(
                "\n".join(",".join(map(str,(d,mid,x,y))) for d,x,y in leg)+"\n",encoding="ascii")
        src="alola_primary_v01_school_story_native.rb"
        shutil.copy2(Path(__file__).with_name(src),data/src)
        story=runner/"blue-alola-primary-school-story-profile"
        for d in ("appdata","local","home","saves"):
            (story/d).mkdir(parents=True)
        story_file=story/"saves"/entry_file.name
        shutil.copyfile(entry_file,story_file)
        require(sha(story_file)==entry_hash,"School story did not start from its proved lower corridor")
        story_env=dict(env,APPDATA=str(story/"appdata"),LOCALAPPDATA=str(story/"local"),
                       USERPROFILE=str(story/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(story))
        story_mark="ALOLA_PRIMARY_V01_SCHOOL_STORY_BATTLES_NATIVE_OK"
        story_cold="ALOLA_PRIMARY_V01_SCHOOL_STORY_REOPEN_OK"
        boot(game,story,"school_story_v01",f"{nonce},{story_mark},{SCHOOL_BUILDING},1",story_env,1,timeout=410)
        story_hash=sha(story_file)
        require(story_hash!=entry_hash and list((story/"saves").iterdir())==[story_file],
                "School battle proof did not save exactly its own test slot")
        boot(game,story,"school_story_v01_cold",f"{nonce},{story_cold},{SCHOOL_MAP},1",story_env,1)
        require(sha(story_file)==story_hash and sha(entry_file)==entry_hash and sha(school_file)==school_hash and
                sha(center_file)==center_hash,"School story proof rewrote a past save")
        from hashlib import sha1
        tauros_source=game/"Graphics/Characters/Followers/TAUROS.png"
        tauros=tauros_source.read_bytes()
        require(len(tauros)==TAUROS_SIZE and sha1(f"blob {len(tauros)}\0".encode("ascii")+tauros).hexdigest()==TAUROS_GIT_BLOB,
                "the exact pinned Decades normal Tauros field sprite is unavailable")
        with (game/"Graphics/Characters/AlolaV01SchoolTauros.png").open("xb") as stream:
            stream.write(tauros)
        paths={6010:route_map,SCHOOL_MAP:school_path,SCHOOL_BUILDING:building_path}
        blobs,leaves=exit_events(route_map.read_bytes(),school_path.read_bytes(),building_path.read_bytes(),
                                tiles[route_slot],tiles[home_slot])
        require(set(paths)==set(blobs) and all(sha(p)==issued[p.name.casefold()] for p in paths.values()),
                "Departure phase would overwrite a foreign or unchecked map")
        for mid,raw in blobs.items():
            p=paths[mid]
            p.write_bytes(raw)
            issued[p.name.casefold()]=sha(p)
        for tag,(mid,leg) in leaves.items():
            (data/f"alola-primary-v01-school-exit-{tag}.csv").write_text(
                "\n".join(",".join(map(str,(d,mid,x,y))) for d,x,y in leg)+"\n",encoding="ascii")
        for src in ("alola_school_exit.rb","alola_primary_v01_school_exit.rb","alola_primary_v01_school_exit_native.rb"):
            shutil.copy2(Path(__file__).with_name(src),data/src)
        leaving=runner/"blue-alola-primary-school-exit-profile"
        for d in ("appdata","local","home","saves"):
            (leaving/d).mkdir(parents=True)
        leaving_file=leaving/"saves"/story_file.name
        shutil.copyfile(story_file,leaving_file)
        require(sha(leaving_file)==story_hash,"School exit must start from real Emily story save")
        leaving_env=dict(env,APPDATA=str(leaving/"appdata"),LOCALAPPDATA=str(leaving/"local"),
                         USERPROFILE=str(leaving/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(leaving))
        exit_mark="ALOLA_PRIMARY_V01_SCHOOL_DEPARTURE_NATIVE_OK"
        exit_cold="ALOLA_PRIMARY_V01_SCHOOL_DEPARTURE_REOPEN_OK"
        boot(game,leaving,"school_exit_v01",f"{nonce},{exit_mark},6010,1",leaving_env,1,timeout=225)
        exit_hash=sha(leaving_file)
        require(exit_hash!=story_hash and list((leaving/"saves").iterdir())==[leaving_file],
                "School departure did not save only progress in the expected slot")
        boot(game,leaving,"school_exit_v01_cold",f"{nonce},{exit_cold},6010,1",leaving_env,1)
        require(sha(leaving_file)==exit_hash and sha(story_file)==story_hash and sha(entry_file)==entry_hash,
                "School departure proof rewrote a prior save")
        require(HAUOLI not in index and sha(route_map)==issued[route_map.name.casefold()] and 6011 not in index,
                "City or Route2 changed before its proof")
        hauoli_route,hauoli_room,hauoli_legs=mount_city(route_map.read_bytes(),
            Path(__file__).with_name("primary_v01").joinpath("hauoli_city_usum_v01.json").read_bytes(),
            reg,tiles[route_slot],atlas(route_slot))
        route_map.write_bytes(hauoli_route)
        issued[route_map.name.casefold()]=sha(route_map)
        hauoli_path=data/f"Map{HAUOLI}.rxdata"
        with hauoli_path.open("xb") as f:
            f.write(hauoli_room)
        issued[hauoli_path.name.casefold()]=sha(hauoli_path)
        index[HAUOLI]=RubyObject("RPG::MapInfo",{
            "@name":b"[Alola QA] Hauoli","@parent_id":0,
            "@order":max(v.attrs["@order"] for v in index.values())+1,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,leg in hauoli_legs.items():
            require(0<len(leg)<=120,"unchecked Hauoli approach")
            (data/f"alola-primary-v01-hauoli-entry-{tag}.csv").write_text(
                "\n".join(",".join(map(str,(d,HAUOLI,x,y))) for d,x,y in leg)+"\n",encoding="ascii")
        src="alola_primary_v01_hauoli_entry_native.rb"
        shutil.copy2(Path(__file__).with_name(src),data/src)
        city=runner/"blue-alola-primary-hauoli-entry-profile"
        for d in ("appdata","local","home","saves"):
            (city/d).mkdir(parents=True)
        city_file=city/"saves"/leaving_file.name
        shutil.copyfile(leaving_file,city_file)
        require(sha(city_file)==exit_hash,"City requires the actual School departure save")
        city_env=dict(env,APPDATA=str(city/"appdata"),LOCALAPPDATA=str(city/"local"),
                      USERPROFILE=str(city/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(city))
        city_mark="ALOLA_PRIMARY_V01_APPROVED_HAUOLI_ENTRY_NATIVE_OK"
        city_cold="ALOLA_PRIMARY_V01_APPROVED_HAUOLI_ENTRY_REOPEN_OK"
        boot(game,city,"hauoli_entry_v01",f"{nonce},{city_mark},{HAUOLI},1",city_env,1,timeout=265)
        city_hash=sha(city_file)
        require(city_hash!=exit_hash and list((city/"saves").iterdir())==[city_file],
                "City proof did not save exactly in its own slot")
        boot(game,city,"hauoli_entry_v01_cold",f"{nonce},{city_cold},6010,1",city_env,1)
        require(sha(city_file)==city_hash and sha(leaving_file)==exit_hash and sha(story_file)==story_hash,
                "City proof wrote into earlier saves")
        bureau_claim=reserve_bureau(reg,index,snap(data),center_claim,interior_claim)
        with_city,with_bureau,bureau_legs=mount_bureau(hauoli_path.read_bytes(),
            Path(__file__).with_name("primary_v01").joinpath("tourist_bureau_usum_v01.json").read_bytes(),
            bureau_claim,tiles[route_slot],tiles[home_slot],atlas(home_slot))
        require(sha(hauoli_path)==issued[hauoli_path.name.casefold()],
                "authentic Hauoli City changed during Bureau staging")
        hauoli_path.write_bytes(with_city)
        issued[hauoli_path.name.casefold()]=sha(hauoli_path)
        bureau_path=data/f"Map{TOURIST_BUREAU}.rxdata"
        with bureau_path.open("xb") as f:
            f.write(with_bureau)
        issued[bureau_path.name.casefold()]=sha(bureau_path)
        index[TOURIST_BUREAU]=RubyObject("RPG::MapInfo",{
            "@name":b"[Alola QA] Centro de Informacoes Turisticas","@parent_id":0,
            "@order":max(v.attrs["@order"] for v in index.values())+1,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,leg in bureau_legs.items():
            require(0<len(leg)<=100,"unchecked Bureau arrival path")
            dest=HAUOLI if tag in ("approach","to-photo") else TOURIST_BUREAU
            (data/f"alola-primary-v01-hauoli-bureau-{tag}.csv").write_text(
                "\n".join(",".join(map(str,(d,dest,x,y))) for d,x,y in leg)+"\n",encoding="ascii")
        for src in ("alola_primary_v01_hauoli_story.rb","alola_primary_v01_hauoli_bureau_native.rb"):
            shutil.copy2(Path(__file__).with_name(src),data/src)
        bureau=runner/"blue-alola-primary-hauoli-bureau-profile"
        for d in ("appdata","local","home","saves"):
            (bureau/d).mkdir(parents=True)
        bureau_save=bureau/"saves"/city_file.name
        shutil.copyfile(city_file,bureau_save)
        require(sha(bureau_save)==city_hash,"Bureau did not start in real City arrival")
        bureau_env=dict(env,APPDATA=str(bureau/"appdata"),LOCALAPPDATA=str(bureau/"local"),
                        USERPROFILE=str(bureau/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(bureau))
        bureau_mark="ALOLA_PRIMARY_V01_HAUOLI_FINDER_NATIVE_OK"
        bureau_cold="ALOLA_PRIMARY_V01_HAUOLI_FINDER_REOPEN_OK"
        boot(game,bureau,"hauoli_bureau_v01",f"{nonce},{bureau_mark},{HAUOLI},1",bureau_env,1,timeout=265)
        bureau_hash=sha(bureau_save)
        require(bureau_hash!=city_hash and list((bureau/"saves").iterdir())==[bureau_save],
                "Bureau did not save only its authenticated scene")
        boot(game,bureau,"hauoli_bureau_v01_cold",f"{nonce},{bureau_cold},{HAUOLI},1",bureau_env,1)
        require(sha(bureau_save)==bureau_hash and sha(city_file)==city_hash and sha(leaving_file)==exit_hash,
                "Bureau proof changed a past save")
        require(sha(hauoli_path)==issued[hauoli_path.name.casefold()] and 6011 not in index,
                "Hauoli changed or adjacent Route2 opened during commercial staging")
        actors,commercial_legs=mount_commercial(hauoli_path.read_bytes(),tiles[route_slot])
        hauoli_path.write_bytes(actors)
        issued[hauoli_path.name.casefold()]=sha(hauoli_path)
        for tag,leg in commercial_legs.items():
            require(0<len(leg)<=110,"unchecked commercial approach")
            (data/f"alola-primary-v01-hauoli-commercial-{tag}.csv").write_text(
                "\n".join(",".join(map(str,(d,HAUOLI,x,y))) for d,x,y in leg)+"\n",encoding="ascii")
        for src in ("alola_primary_v01_hauoli_commercial.rb","alola_primary_v01_hauoli_commercial_native.rb"):
            shutil.copy2(Path(__file__).with_name(src),data/src)
        commercial=runner/"blue-alola-primary-hauoli-commercial-profile"
        for d in ("appdata","local","home","saves"):
            (commercial/d).mkdir(parents=True)
        commercial_save=commercial/"saves"/bureau_save.name
        shutil.copyfile(bureau_save,commercial_save)
        require(sha(commercial_save)==bureau_hash,"commercial story must use the actual Finder save")
        commercial_env=dict(env,APPDATA=str(commercial/"appdata"),LOCALAPPDATA=str(commercial/"local"),
                            USERPROFILE=str(commercial/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(commercial))
        commercial_mark="ALOLA_PRIMARY_V01_HAUOLI_COMMERCIAL_NATIVE_OK"
        commercial_cold="ALOLA_PRIMARY_V01_HAUOLI_COMMERCIAL_REOPEN_OK"
        boot(game,commercial,"hauoli_commercial_v01",f"{nonce},{commercial_mark},{HAUOLI},1",commercial_env,1,timeout=265)
        commercial_hash=sha(commercial_save)
        require(commercial_hash!=bureau_hash and list((commercial/"saves").iterdir())==[commercial_save],
                "commercial story did not save exactly its own profile")
        boot(game,commercial,"hauoli_commercial_v01_cold",f"{nonce},{commercial_cold},{HAUOLI},1",commercial_env,1)
        require(sha(commercial_save)==commercial_hash and sha(bureau_save)==bureau_hash and sha(city_file)==city_hash,
                "commercial story modified an earlier save")
        battle_map,battle_legs=mount_battles(hauoli_path.read_bytes(),tiles[route_slot])
        require(sha(hauoli_path)==issued[hauoli_path.name.casefold()] and 6011 not in index,
                "Hauoli battle staging must preserve earlier candidate and keep Route2 sealed")
        hauoli_path.write_bytes(battle_map)
        issued[hauoli_path.name.casefold()]=sha(hauoli_path)
        for tag,leg in battle_legs.items():
            require(0<len(leg)<=24,"unchecked physical battle approach")
            (data/f"alola-primary-v01-hauoli-battles-{tag}.csv").write_text(
                "\n".join(",".join(map(str,(d,HAUOLI,x,y))) for d,x,y in leg)+"\n",encoding="ascii")
        for src in ("alola_primary_v01_hauoli_battles.rb","alola_primary_v01_hauoli_battles_native.rb"):
            shutil.copy2(Path(__file__).with_name(src),data/src)
        for original,destination,size,blob in (
            ("Graphics/Characters/NPC_USUM_Skull_Grunt_Man.png","Graphics/Characters/AlolaV01SkullGrunt.png",7092,"1047f4da7bccdd7786f97953c24d0418733bcd11"),
            ("Graphics/Trainers/YOUNGSTER.png","Graphics/Trainers/ALOLA_V01_ILIMA_QA.png",1847,"b430a0a4f6011a9a815b18c7c84d1407cc5b7617"),
        ):
            sprite=(game/original).read_bytes()
            require(len(sprite)==size and sha1(f"blob {size}\0".encode("ascii")+sprite).hexdigest()==blob,
                    f"Wrong pinned trainer sprite: {original}")
            with (game/destination).open("xb") as out:
                out.write(sprite)
        battles=runner/"blue-alola-primary-hauoli-battles-profile"
        for d in ("appdata","local","home","saves"):
            (battles/d).mkdir(parents=True)
        battle_save=battles/"saves"/commercial_save.name
        shutil.copyfile(commercial_save,battle_save)
        require(sha(battle_save)==commercial_hash,"battles must start from actual Malasada save")
        battle_env=dict(env,APPDATA=str(battles/"appdata"),LOCALAPPDATA=str(battles/"local"),
                        USERPROFILE=str(battles/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(battles))
        battle_mark="ALOLA_PRIMARY_V01_HAUOLI_MALASADA_BATTLES_NATIVE_OK"
        battle_cold="ALOLA_PRIMARY_V01_HAUOLI_MALASADA_BATTLES_REOPEN_OK"
        boot(game,battles,"hauoli_battles_v01",f"{nonce},{battle_mark},{HAUOLI},1",battle_env,1,timeout=395)
        battle_hash=sha(battle_save)
        require(battle_hash!=commercial_hash and list((battles/"saves").iterdir())==[battle_save],
                "Hauoli battles must persist exactly their own disposable save")
        boot(game,battles,"hauoli_battles_v01_cold",f"{nonce},{battle_cold},{HAUOLI},1",battle_env,1)
        require(sha(battle_save)==battle_hash and sha(commercial_save)==commercial_hash and sha(bureau_save)==bureau_hash,
                "Hauoli battles wrote outside their disposable progression")
        north_map,north_legs=mount_north(hauoli_path.read_bytes(),tiles[route_slot])
        require(sha(hauoli_path)==issued[hauoli_path.name.casefold()] and 6011 not in index,
                "Hauoli north staging must preserve earlier city and seal Route2")
        hauoli_path.write_bytes(north_map)
        issued[hauoli_path.name.casefold()]=sha(hauoli_path)
        for tag,leg in north_legs.items():
            require(0<len(leg)<=50,"unchecked Hauoli north approach")
            (data/f"alola-primary-v01-hauoli-north-{tag}.csv").write_text(
                "\n".join(",".join(map(str,(d,HAUOLI,x,y))) for d,x,y in leg)+"\n",encoding="ascii")
        for src in ("alola_primary_v01_hauoli_north.rb","alola_primary_v01_hauoli_north_native.rb"):
            shutil.copy2(Path(__file__).with_name(src),data/src)
        north=runner/"blue-alola-primary-hauoli-north-profile"
        for d in ("appdata","local","home","saves"):
            (north/d).mkdir(parents=True)
        north_save=north/"saves"/battle_save.name
        shutil.copyfile(battle_save,north_save)
        require(sha(north_save)==battle_hash,"Hauoli north must start from actual Ilima battle save")
        north_env=dict(env,APPDATA=str(north/"appdata"),LOCALAPPDATA=str(north/"local"),
                       USERPROFILE=str(north/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(north))
        north_mark="ALOLA_PRIMARY_V01_HAUOLI_NORTH_REVIVES_TAUROS_NATIVE_OK"
        north_cold="ALOLA_PRIMARY_V01_HAUOLI_NORTH_REOPEN_OK"
        boot(game,north,"hauoli_north_v01",f"{nonce},{north_mark},{HAUOLI},1",north_env,1,timeout=220)
        north_hash=sha(north_save)
        require(north_hash!=battle_hash and list((north/"saves").iterdir())==[north_save],
                "Hauoli north did not create exactly its own progression")
        boot(game,north,"hauoli_north_v01_cold",f"{nonce},{north_cold},{HAUOLI},1",north_env,1)
        require(sha(north_save)==north_hash and sha(battle_save)==battle_hash and sha(commercial_save)==commercial_hash,
                "Hauoli north wrote an earlier save")
        require(sha(hauoli_path)==issued[hauoli_path.name.casefold()],
                "Route2 connector out of date with actual Hauoli candidate")
        route2_id=6011
        matrix=Path(__file__).with_name("primary_v01").joinpath("route2_usum_v01.json").read_bytes()
        city_after,route2_blob,route2_legs=mount_route02(hauoli_path.read_bytes(),matrix,reg,
            tiles[route_slot],atlas(route_slot),index,snap(data))
        hauoli_path.write_bytes(city_after)
        issued[hauoli_path.name.casefold()]=sha(hauoli_path)
        route2_path=data/f"Map{route2_id}.rxdata"
        with route2_path.open("xb") as stream:
            stream.write(route2_blob)
        issued[route2_path.name.casefold()]=sha(route2_path)
        index[route2_id]=RubyObject("RPG::MapInfo",{
            "@name":b"[Alola QA] Rota 2","@parent_id":0,
            "@order":max(v.attrs["@order"] for v in index.values())+1,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,leg in route2_legs.items():
            require(0<len(leg)<=64,"unchecked Route2 approach")
            (data/f"alola-primary-v01-route2-seam-{tag}.csv").write_text(
                "\n".join(",".join(map(str,(d,route2_id,x,y))) for d,x,y in leg)+"\n",encoding="ascii")
        src="alola_primary_v01_route2_seam_native.rb"
        shutil.copy2(Path(__file__).with_name(src),data/src)
        route2=runner/"blue-alola-primary-route2-seam-profile"
        for d in ("appdata","local","home","saves"):
            (route2/d).mkdir(parents=True)
        route2_save=route2/"saves"/north_save.name
        shutil.copyfile(north_save,route2_save)
        require(sha(route2_save)==north_hash,"Route2 must start from verified Tauros gate save")
        route2_env=dict(env,APPDATA=str(route2/"appdata"),LOCALAPPDATA=str(route2/"local"),
                        USERPROFILE=str(route2/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(route2))
        route2_mark="ALOLA_PRIMARY_V01_APPROVED_ROUTE2_ROUNDTRIP_NATIVE_OK"
        route2_cold="ALOLA_PRIMARY_V01_APPROVED_ROUTE2_REOPEN_OK"
        boot(game,route2,"route2_seam_v01",f"{nonce},{route2_mark},{route2_id},1",route2_env,1,timeout=290)
        route2_sha=sha(route2_save)
        require(route2_sha!=north_hash and list((route2/"saves").iterdir())==[route2_save],
                "Route2 did not save exactly in its own fixture")
        boot(game,route2,"route2_seam_v01_cold",f"{nonce},{route2_cold},{HAUOLI},1",route2_env,1)
        require(sha(route2_save)==route2_sha and sha(north_save)==north_hash and sha(battle_save)==battle_hash,
                "Route2 wrote into an earlier proof")
        for src in ("alola_primary_v01_route2_land.rb","alola_primary_v01_route2_land_native.rb"):
            shutil.copy2(Path(__file__).with_name(src),data/src)
        land=runner/"blue-alola-primary-route2-land-profile"
        for d in ("appdata","local","home","saves"):
            (land/d).mkdir(parents=True)
        land_save=land/"saves"/route2_save.name
        shutil.copyfile(route2_save,land_save)
        require(sha(land_save)==route2_sha,"Route2 Land requires the real physical entry save")
        land_env=dict(env,APPDATA=str(land/"appdata"),LOCALAPPDATA=str(land/"local"),
                      USERPROFILE=str(land/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(land))
        land_mark="ALOLA_PRIMARY_V01_ROUTE2_SIX_USUM_LAND_TABLES_NATIVE_OK"
        try:
            # This phase generates 1,080 native Pokémon; runner speeds vary.
            # Keep every assertion and leave time to report a failed sample.
            boot(game,land,"route2_land_v01",f"{nonce},{land_mark},{route2_id},1080",land_env,1,timeout=390)
        except Exception:
            for diagnostic in (data/"alola-primary-v01-route2-land-trace.txt",
                               data/"alola-home6027-error.txt",
                               land/"route2_land_v01-0.log",game/"errorlog.txt"):
                if diagnostic.is_file():
                    print(diagnostic.name+":\n"+diagnostic.read_text(encoding="utf8",errors="replace")[-16000:],flush=True)
            raise
        require(sha(land_save)==route2_sha and sha(route2_save)==route2_sha and sha(north_save)==north_hash,
                "Route2 Land modified one of the read-only fixtures")
        approach=capture_approach(route2_path.read_bytes(),tiles[route_slot])
        (data/"alola-primary-v01-route2-field-approach.csv").write_text(
            "\n".join(",".join(map(str,step)) for step in approach)+"\n",encoding="ascii")
        src="alola_primary_v01_route2_field_native.rb"
        shutil.copy2(Path(__file__).with_name(src),data/src)
        field=runner/"blue-alola-primary-route2-field-profile"
        for d in ("appdata","local","home","saves"):
            (field/d).mkdir(parents=True)
        field_save=field/"saves"/route2_save.name
        shutil.copyfile(route2_save,field_save)
        require(sha(field_save)==route2_sha,"Route2 capture requires the real physical entry save")
        field_env=dict(env,APPDATA=str(field/"appdata"),LOCALAPPDATA=str(field/"local"),
                       USERPROFILE=str(field/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(field))
        field_mark="ALOLA_PRIMARY_V01_ROUTE2_STEP_CAPTURE_NATIVE_OK"
        try:
            boot(game,field,"route2_field_v01",f"{nonce},{field_mark},{route2_id},4",field_env,1,timeout=245)
        finally:
            field_trace=data/"alola-primary-v01-route2-field-trace.txt"
            if field_trace.is_file():
                print(field_trace.read_text(encoding="utf8",errors="replace")[-24000:],flush=True)
            field_log=field/"route2_field_v01-0.log"
            if field_log.is_file():
                print(field_log.read_text(encoding="utf8",errors="replace")[-8000:],flush=True)
        require(sha(field_save)==route2_sha and sha(land_save)==route2_sha and
                sha(route2_save)==route2_sha and sha(north_save)==north_hash,
                "Route2 capture modified a fixture")
        for src in ("alola_primary_v01_route2_ambush.rb","alola_primary_v01_route2_ambush_native.rb"):
            shutil.copy2(Path(__file__).with_name(src),data/src)
        ambush=runner/"blue-alola-primary-route2-ambush-profile"
        for d in ("appdata","local","home","saves"):
            (ambush/d).mkdir(parents=True)
        ambush_save=ambush/"saves"/route2_save.name
        shutil.copyfile(route2_save,ambush_save)
        require(sha(ambush_save)==route2_sha,"Route2 ambush requires verified entry save")
        ambush_env=dict(env,APPDATA=str(ambush/"appdata"),LOCALAPPDATA=str(ambush/"local"),
                        USERPROFILE=str(ambush/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(ambush))
        ambush_mark="ALOLA_PRIMARY_V01_ROUTE2_NATIVE_EKANS_AMBUSH_OK"
        ambush_cold="ALOLA_PRIMARY_V01_ROUTE2_EKANS_AMBUSH_COLD_OK"
        try:
            boot(game,ambush,"route2_ambush_v01",f"{nonce},{ambush_mark},{route2_id},1",ambush_env,1,timeout=245)
            ambush_sha=sha(ambush_save)
            require(ambush_sha!=route2_sha and list((ambush/"saves").iterdir())==[ambush_save],
                    "native Ekans capture did not persist in its own profile")
            boot(game,ambush,"route2_ambush_v01_cold",f"{nonce},{ambush_cold},{route2_id},1",ambush_env,1)
        finally:
            ambush_trace=data/"alola-primary-v01-route2-ambush-trace.txt"
            if ambush_trace.is_file():
                print(ambush_trace.read_text(encoding="utf8",errors="replace")[-12000:],flush=True)
        require(sha(ambush_save)==ambush_sha and sha(field_save)==route2_sha and
                sha(land_save)==route2_sha and sha(route2_save)==route2_sha and sha(north_save)==north_hash,
                "Route2 scripted encounter wrote to a read-only fixture")
        # Beach and its one Crabrawler blocker are a later isolated phase.
        # Earlier regressions must still see Map6035 as absent.
        beach_id=6035
        beach_src=Path(__file__).with_name("primary_v01").joinpath("big_wave_beach_usum_v01.json")
        followers=game/"Graphics/Characters/Followers"
        stock_crab=next((followers/(n+".png") for n in ("CRABRAWLER","KRABBY")
                         if (followers/(n+".png")).is_file()),None)
        require(stock_crab is not None,"missing stock Crabrawler/Kanto fallback sprite")
        crab_png=stock_crab.read_bytes()
        require(len(crab_png)>=24 and crab_png.startswith(b"\x89PNG\r\n\x1a\n") and
                crab_png[12:16]==b"IHDR" and all(
                    4<=int.from_bytes(crab_png[v:v+4],"big")<=512
                    and int.from_bytes(crab_png[v:v+4],"big")%4==0 for v in (16,20)),
                "stock Crabrawler sprite is not an RMXP four-direction sheet")
        crab_alias="AlolaV01Crabrawler"
        with (game/"Graphics/Characters"/(crab_alias+".png")).open("xb") as stream:
            stream.write(crab_png)
        require(sha(route2_path)==issued[route2_path.name.casefold()],"Route2 changed before Beach mount")
        route_candidate,beach_candidate,beach_legs=mount_big_wave(
            route2_path.read_bytes(),beach_src.read_bytes(),reg,tiles[route_slot],atlas(route_slot),
            index,snap(data),crab_alias)
        route2_path.write_bytes(route_candidate)
        issued[route2_path.name.casefold()]=sha(route2_path)
        beach_path=data/f"Map{beach_id}.rxdata"
        with beach_path.open("xb") as stream:
            stream.write(beach_candidate)
        issued[beach_path.name.casefold()]=sha(beach_path)
        index[beach_id]=RubyObject("RPG::MapInfo",{
            "@name":b"[Alola QA] Praia Big Wave","@parent_id":0,
            "@order":max(v.attrs["@order"] for v in index.values())+1,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,leg in beach_legs.items():
            map_id=route2_id if tag.startswith("route-") else beach_id
            (data/f"alola-primary-v01-route2-beach-{tag}.csv").write_text(
                "\n".join(",".join(map(str,(d,map_id,x,y))) for d,x,y in leg)+"\n",encoding="ascii")
        for src in ("alola_primary_v01_route2_beach.rb","alola_primary_v01_route2_beach_native.rb"):
            shutil.copy2(Path(__file__).with_name(src),data/src)
        beach=runner/"blue-alola-primary-route2-beach-profile"
        for d in ("appdata","local","home","saves"):
            (beach/d).mkdir(parents=True)
        beach_save=beach/"saves"/ambush_save.name
        shutil.copyfile(ambush_save,beach_save)
        require(sha(beach_save)==ambush_sha,"Beach requires the authentic Ekans save")
        beach_env=dict(env,APPDATA=str(beach/"appdata"),LOCALAPPDATA=str(beach/"local"),
                        USERPROFILE=str(beach/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(beach))
        beach_mark="ALOLA_PRIMARY_V01_CRAB_BEACH_NATIVE_ROUNDTRIP_OK"
        beach_cold="ALOLA_PRIMARY_V01_CRAB_BEACH_REOPEN_OK"
        try:
            boot(game,beach,"route2_beach_v01",f"{nonce},{beach_mark},{route2_id},1",beach_env,1,timeout=265)
            beach_sha=sha(beach_save)
            require(beach_sha!=ambush_sha and list((beach/"saves").iterdir())==[beach_save],
                    "Beach did not persist native return in its isolated slot")
            boot(game,beach,"route2_beach_v01_cold",f"{nonce},{beach_cold},{route2_id},1",beach_env,1,timeout=235)
        finally:
            beach_trace=data/"alola-primary-v01-route2-beach-trace.txt"
            if beach_trace.is_file():
                print(beach_trace.read_text(encoding="utf8",errors="replace")[-16000:],flush=True)
        require(sha(beach_save)==beach_sha and sha(ambush_save)==ambush_sha and
                sha(route2_save)==route2_sha and sha(north_save)==north_hash and
                (game/"Graphics/Characters"/(crab_alias+".png")).read_bytes()==crab_png,
                "Beach round trip altered a predecessor or the original Crabrawler sprite")
        # Keep the already-proven physical beach phases intact, then mount the story pages.
        require(sha(beach_path)==issued[beach_path.name.casefold()], "Big Wave map changed before story mount")
        for sprite in ("NPC 28","AlolaV01SkullGrunt"):
            require((game/"Graphics/Characters"/(sprite+".png")).is_file(), "missing proven Big Wave actor sprite")
        story_candidate, story_legs=mount_big_wave_skull(route2_path.read_bytes(),beach_path.read_bytes(),
            tiles[route_slot],"NPC 28","AlolaV01SkullGrunt")
        beach_path.write_bytes(story_candidate)
        issued[beach_path.name.casefold()]=sha(beach_path)
        for tag,leg in story_legs.items():
            map_id=route2_id if tag.startswith("route-") else beach_id
            (data/f"alola-primary-v01-big-wave-skull-{tag}.csv").write_text(
                "\n".join(",".join(map(str,(d,map_id,x,y))) for d,x,y in leg)+"\n",encoding="ascii")
        for src in ("alola_primary_v01_big_wave_skull.rb","alola_primary_v01_big_wave_skull_native.rb"):
            shutil.copy2(Path(__file__).with_name(src),data/src)
        skull=runner/"blue-alola-primary-big-wave-skull-profile"
        for d in ("appdata","local","home","saves"):
            (skull/d).mkdir(parents=True)
        skull_save=skull/"saves"/beach_save.name
        shutil.copyfile(beach_save,skull_save)
        require(sha(skull_save)==beach_sha,"Big Wave story requires verified arrival")
        skull_env=dict(env,APPDATA=str(skull/"appdata"),LOCALAPPDATA=str(skull/"local"),
                       USERPROFILE=str(skull/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(skull))
        skull_mark="ALOLA_PRIMARY_V01_BIG_WAVE_SKULL_NATIVE_OK"
        skull_cold="ALOLA_PRIMARY_V01_BIG_WAVE_SKULL_REOPEN_OK"
        boot(game,skull,"big_wave_skull_v01",f"{nonce},{skull_mark},{route2_id},1",skull_env,1,timeout=400)
        skull_sha=sha(skull_save)
        require(skull_sha!=beach_sha and list((skull/"saves").iterdir())==[skull_save],
                "Big Wave story could not persist in the isolated slot")
        boot(game,skull,"big_wave_skull_v01_cold",f"{nonce},{skull_cold},{route2_id},1",skull_env,1,timeout=240)
        require(sha(skull_save)==skull_sha and sha(beach_save)==beach_sha and sha(ambush_save)==ambush_sha and
                sha(route2_save)==route2_sha and sha(north_save)==north_hash,
                "Big Wave story mutated a prior harness save or its cold save")
        # This branch mounts the independent Berry Fields map after the Skull proof.
        berry_src=Path(__file__).with_name("primary_v01")/"berry_fields_usum_v01.json"
        bird_alias="AlolaV01Delibird"
        bird_png=(game/"Graphics/Characters/Followers/DELIBIRD.png").read_bytes()
        require(len(bird_png)>=24 and bird_png.startswith(b"\x89PNG\r\n\x1a\n") and bird_png[12:16]==b"IHDR" and
                all(4<=int.from_bytes(bird_png[i:i+4],"big")<=512 and int.from_bytes(bird_png[i:i+4],"big")%4==0
                    for i in (16,20)), "native Delibird is not an RMXP direction sheet")
        with (game/"Graphics/Characters"/(bird_alias+".png")).open("xb") as stream:
            stream.write(bird_png)
        require(sha(route2_path)==issued[route2_path.name.casefold()], "Route 2 changed before Fields mount")
        route_next, farm, berry_legs=mount_berry_fields(route2_path.read_bytes(),berry_src.read_bytes(),
            reg,tiles[route_slot],atlas(route_slot),index,snap(data),bird_alias)
        route2_path.write_bytes(route_next)
        issued[route2_path.name.casefold()]=sha(route2_path)
        farm_path=data/f"Map{BERRY_MAP}.rxdata"
        with farm_path.open("xb") as stream:
            stream.write(farm)
        issued[farm_path.name.casefold()]=sha(farm_path)
        index[BERRY_MAP]=RubyObject("RPG::MapInfo",{
            "@name":b"[Alola QA] Campos de Frutas","@parent_id":0,
            "@order":max(x.attrs["@order"] for x in index.values())+1,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,leg in berry_legs.items():
            mid=route2_id if tag.startswith("route-") else BERRY_MAP
            (data/f"alola-primary-v01-berry-fields-{tag}.csv").write_text(
                "\n".join(",".join(map(str,(d,mid,x,y))) for d,x,y in leg)+"\n",encoding="ascii")
        for src in ("alola_primary_v01_berry_fields.rb","alola_primary_v01_berry_fields_native.rb"):
            shutil.copy2(Path(__file__).with_name(src),data/src)
        berry=runner/"blue-alola-primary-berry-fields-profile"
        for suffix in ("appdata","local","home","saves"):
            (berry/suffix).mkdir(parents=True)
        berry_save=berry/"saves"/skull_save.name
        shutil.copyfile(skull_save,berry_save)
        require(sha(berry_save)==skull_sha,"Fields requires the authenticated Beach story save")
        berry_env=dict(env,APPDATA=str(berry/"appdata"),LOCALAPPDATA=str(berry/"local"),
                       USERPROFILE=str(berry/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(berry))
        berry_mark="ALOLA_PRIMARY_V01_BERRY_FIELDS_ELDER_NATIVE_OK"
        berry_cold="ALOLA_PRIMARY_V01_BERRY_FIELDS_REOPEN_OK"
        boot(game,berry,"berry_fields_v01",f"{nonce},{berry_mark},{route2_id},1",berry_env,1,timeout=240)
        berry_sha=sha(berry_save)
        require(berry_sha!=skull_sha and list((berry/"saves").iterdir())==[berry_save],"Fields did not persist in its own QA slot")
        boot(game,berry,"berry_fields_v01_cold",f"{nonce},{berry_cold},{route2_id},1",berry_env,1,timeout=225)
        require(sha(berry_save)==berry_sha and sha(skull_save)==skull_sha and sha(beach_save)==beach_sha and
                sha(ambush_save)==ambush_sha and sha(route2_save)==route2_sha,"Fields changed a predecessor save")
        print(berry_mark,flush=True)
        print(berry_cold,flush=True)
        # Retain the original elder/portal regressions, then add only surface objects.
        require(sha(farm_path)==issued[farm_path.name.casefold()], "Fields geometry changed before surface items")
        stage, surface_legs=mount_berry_items(farm_path.read_bytes(),tiles[route_slot])
        farm_path.write_bytes(stage)
        issued[farm_path.name.casefold()]=sha(farm_path)
        for tag,leg in surface_legs.items():
            (data/f"alola-primary-v01-berry-fields-items-{tag}.csv").write_text(
                "\n".join(",".join(map(str,(d,BERRY_MAP,x,y))) for d,x,y in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_berry_fields_items.rb","alola_primary_v01_berry_fields_items_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        proof=runner/"blue-alola-primary-berry-fields-items-profile"
        for d in ("appdata","local","home","saves"):
            (proof/d).mkdir(parents=True)
        proof_save=proof/"saves"/berry_save.name
        shutil.copyfile(berry_save,proof_save)
        require(sha(proof_save)==berry_sha,"surface items require the authenticated elder save")
        item_env=dict(env,APPDATA=str(proof/"appdata"),LOCALAPPDATA=str(proof/"local"),
                      USERPROFILE=str(proof/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(proof))
        item_mark="ALOLA_PRIMARY_V01_BERRY_FIELDS_PICKUPS_NATIVE_OK"
        item_cold="ALOLA_PRIMARY_V01_BERRY_FIELDS_PICKUPS_REOPEN_OK"
        boot(game,proof,"berry_fields_items_v01",f"{nonce},{item_mark},{route2_id},1",item_env,1,timeout=350)
        proof_sha=sha(proof_save)
        require(proof_sha!=berry_sha and list((proof/"saves").iterdir())==[proof_save],"surface items did not persist in their own slot")
        boot(game,proof,"berry_fields_items_v01_cold",f"{nonce},{item_cold},{route2_id},1",item_env,1,timeout=310)
        require(sha(proof_save)==proof_sha and sha(berry_save)==berry_sha and sha(skull_save)==skull_sha,
                "surface items changed an earlier save or its read-only cold slot")
        print(item_mark,flush=True)
        print(item_cold,flush=True)
        # Northern story starts from the authenticated Skull save; the Fields
        # visit and all its optional pickups must not be prerequisites.
        require(sha(route2_path)==issued[route2_path.name.casefold()],"Route 2 changed before Recon")
        for sprite in ("AlolaV01KukuiKanto","AlolaV01LillieKanto"):
            require((game/"Graphics/Characters"/(sprite+".png")).is_file(),"missing approved Kanto fallback actor")
        recon_blob,recon_legs=mount_recon(route2_path.read_bytes(),tiles[route_slot])
        route2_path.write_bytes(recon_blob)
        issued[route2_path.name.casefold()]=sha(route2_path)
        for tag,leg in recon_legs.items():
            (data/f"alola-primary-v01-route2-recon-{tag}.csv").write_text(
                "\n".join(",".join(map(str,(d,route2_id,x,y))) for d,x,y in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_route2_recon.rb","alola_primary_v01_route2_recon_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        recon=runner/"blue-alola-primary-route2-recon-profile"
        for d in ("appdata","local","home","saves"):
            (recon/d).mkdir(parents=True)
        recon_save=recon/"saves"/skull_save.name
        shutil.copyfile(skull_save,recon_save)
        require(sha(recon_save)==skull_sha,"Recon must begin from an authentic Skull victory")
        recon_env=dict(env,APPDATA=str(recon/"appdata"),LOCALAPPDATA=str(recon/"local"),
                       USERPROFILE=str(recon/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(recon))
        recon_mark="ALOLA_PRIMARY_V01_ROUTE2_RECON_DIALOGUE_NATIVE_OK"
        recon_cold="ALOLA_PRIMARY_V01_ROUTE2_RECON_REOPEN_OK"
        boot(game,recon,"route2_recon_v01",f"{nonce},{recon_mark},{route2_id},1",recon_env,1,timeout=235)
        recon_sha=sha(recon_save)
        require(recon_sha!=skull_sha and list((recon/"saves").iterdir())==[recon_save],
                "Recon did not persist a new checkpoint")
        boot(game,recon,"route2_recon_v01_cold",f"{nonce},{recon_cold},{route2_id},1",recon_env,1,timeout=220)
        require(sha(recon_save)==recon_sha and sha(skull_save)==skull_sha and
                sha(berry_save)==berry_sha and sha(proof_save)==proof_sha,"Recon mutated an earlier or cold save")
        print(recon_mark,flush=True)
        print(recon_cold,flush=True)
        # Only the approved gallery is mounted, not the Totem sector or its trial.
        approved=Path(__file__).with_name("primary_v01")/"verdant_usum_v01.json"
        require(sha(route2_path)==issued[route2_path.name.casefold()],"Route 2 changed before Verdant")
        cave_sheet,candidate_palette=verdant_palette(source,game)
        route_new, cave_blob, cave_legs=mount_verdant(
            route2_path.read_bytes(),approved.read_bytes(),reg,tiles[route_slot],cave_sheet,index,snap(data))
        route2_path.write_bytes(route_new)
        issued[route2_path.name.casefold()]=sha(route2_path)
        cave_path=data/f"Map{VERDANT}.rxdata"
        with cave_path.open("xb") as stream:
            stream.write(cave_blob)
        issued[cave_path.name.casefold()]=sha(cave_path)
        index[VERDANT]=RubyObject("RPG::MapInfo",{
            "@name":b"[Alola QA] Verdant - Galeria","@parent_id":0,
            "@order":max(v.attrs["@order"] for v in index.values())+1,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,leg in cave_legs.items():
            mid=route2_id if tag.startswith("route-") else VERDANT
            (data/f"alola-primary-v01-verdant-gallery-{tag}.csv").write_text(
                "\n".join(",".join(map(str,(d,mid,x,y))) for d,x,y in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_verdant_gallery.rb","alola_primary_v01_verdant_gallery_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        cave=runner/"blue-alola-primary-verdant-gallery-profile"
        for d in ("appdata","local","home","saves"):
            (cave/d).mkdir(parents=True)
        cave_save=cave/"saves"/recon_save.name
        shutil.copyfile(recon_save,cave_save)
        require(sha(cave_save)==recon_sha,"Verdant needs authentic Recon checkpoint")
        cave_env=dict(env,APPDATA=str(cave/"appdata"),LOCALAPPDATA=str(cave/"local"),
                      USERPROFILE=str(cave/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(cave))
        cave_mark="ALOLA_PRIMARY_V01_VERDANT_GALLERY_NATIVE_OK"
        cave_cold="ALOLA_PRIMARY_V01_VERDANT_GALLERY_REOPEN_OK"
        boot(game,cave,"verdant_gallery_v01",f"{nonce},{cave_mark},{route2_id},1",cave_env,1,timeout=295)
        cave_sha=sha(cave_save)
        require(cave_sha!=recon_sha and list((cave/"saves").iterdir())==[cave_save],"gallery could not reopen from isolated save")
        boot(game,cave,"verdant_gallery_v01_cold",f"{nonce},{cave_cold},{route2_id},1",cave_env,1,timeout=235)
        require(sha(cave_save)==cave_sha and sha(recon_save)==recon_sha and sha(skull_save)==skull_sha and
                sha(berry_save)==berry_sha and sha(proof_save)==proof_sha,"gallery changed predecessor or cold save")
        print(cave_mark,flush=True)
        print(cave_cold,flush=True)
        # Mount only Hau's exterior story gift; the Center and Route 3 stay closed.
        require(sha(route2_path)==issued[route2_path.name.casefold()] and
                (game/"Graphics/Characters/NPC_USUM_Hau.png").is_file(),
                "Route 2 Hau requires the accepted gallery and pinned sprite")
        route_new,hau_leg=mount_center_hau(route2_path.read_bytes(),tiles[route_slot])
        route2_path.write_bytes(route_new)
        issued[route2_path.name.casefold()]=sha(route2_path)
        (data/"alola-primary-v01-route2-center-hau.csv").write_text(
            "\n".join(",".join(map(str,step)) for step in hau_leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_route2_center_hau.rb","alola_primary_v01_route2_center_hau_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        center_hau=runner/"blue-alola-primary-route2-center-hau-profile"
        for d in ("appdata","local","home","saves"):
            (center_hau/d).mkdir(parents=True)
        center_hau_save=center_hau/"saves"/cave_save.name
        shutil.copyfile(cave_save,center_hau_save)
        require(sha(center_hau_save)==cave_sha,"Hau scene must start from proven gallery save")
        center_hau_env=dict(env,APPDATA=str(center_hau/"appdata"),LOCALAPPDATA=str(center_hau/"local"),
                           USERPROFILE=str(center_hau/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(center_hau))
        hau_mark="ALOLA_PRIMARY_V01_ROUTE2_CENTER_HAU_NATIVE_OK"
        hau_cold="ALOLA_PRIMARY_V01_ROUTE2_CENTER_HAU_REOPEN_OK"
        boot(game,center_hau,"route2_center_hau_v01",f"{nonce},{hau_mark},{route2_id},1",center_hau_env,1,timeout=260)
        center_hau_sha=sha(center_hau_save)
        require(center_hau_sha!=cave_sha and list((center_hau/"saves").iterdir())==[center_hau_save],
                "Hau did not write only his isolated save")
        boot(game,center_hau,"route2_center_hau_v01_cold",f"{nonce},{hau_cold},{route2_id},1",center_hau_env,1,timeout=200)
        require(sha(center_hau_save)==center_hau_sha and sha(cave_save)==cave_sha and
                sha(recon_save)==recon_sha and not (data/"Map6012.rxdata").exists(),
                "Hau scene changed predecessor, cold save or Route 3")
        print(hau_mark,flush=True)
        print(hau_cold,flush=True)
        require(sha(route2_path)==issued[route2_path.name.casefold()] and
                sha(cave_path)==issued[cave_path.name.casefold()], "Ilima expects the proved gallery and exterior")
        route_trial,cave_trial,ilima_leg=mount_verdant_offer(route2_path.read_bytes(),cave_path.read_bytes(),
                                                               tiles[route_slot],cave_sheet)
        for target,blob in ((route2_path,route_trial),(cave_path,cave_trial)):
            target.write_bytes(blob)
            issued[target.name.casefold()]=sha(target)
        (data/"alola-primary-v01-verdant-offer.csv").write_text(
            "\n".join(",".join(map(str,step)) for step in ilima_leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_verdant_offer.rb","alola_primary_v01_verdant_offer_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        offer=runner/"blue-alola-primary-verdant-offer-profile"
        for d in ("appdata","local","home","saves"):
            (offer/d).mkdir(parents=True)
        offer_save=offer/"saves"/center_hau_save.name
        shutil.copyfile(center_hau_save,offer_save)
        require(sha(offer_save)==center_hau_sha,"Ilima requires Hau's proven save")
        offer_env=dict(env,APPDATA=str(offer/"appdata"),LOCALAPPDATA=str(offer/"local"),
                       USERPROFILE=str(offer/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(offer))
        offer_mark="ALOLA_PRIMARY_V01_VERDANT_OFFER_NATIVE_OK"
        offer_cold="ALOLA_PRIMARY_V01_VERDANT_OFFER_REOPEN_OK"
        boot(game,offer,"verdant_offer_v01",f"{nonce},{offer_mark},{VERDANT},1",offer_env,1,timeout=260)
        offer_sha=sha(offer_save)
        require(offer_sha!=center_hau_sha and list((offer/"saves").iterdir())==[offer_save],
                "Ilima did not write the isolated trial save")
        boot(game,offer,"verdant_offer_v01_cold",f"{nonce},{offer_cold},{VERDANT},1",offer_env,1,timeout=200)
        require(sha(offer_save)==offer_sha and sha(center_hau_save)==center_hau_sha and
                sha(cave_save)==cave_sha and not (data/"Map6012.rxdata").exists(),
                "Ilima changed earlier saves, cold witness or Route 3")
        print(offer_mark,flush=True)
        print(offer_cold,flush=True)
        require(sha(cave_path)==issued[cave_path.name.casefold()],"first den expects the accepted gallery")
        first_blob,first_leg=mount_first_den(cave_path.read_bytes(),cave_sheet)
        cave_path.write_bytes(first_blob)
        issued[cave_path.name.casefold()]=sha(cave_path)
        (data/"alola-primary-v01-verdant-first-den.csv").write_text(
            "\n".join(",".join(map(str,step)) for step in first_leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_verdant_first_den.rb","alola_primary_v01_verdant_first_den_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        first_den=runner/"blue-alola-primary-verdant-first-den-profile"
        for d in ("appdata","local","home","saves"):
            (first_den/d).mkdir(parents=True)
        first_den_save=first_den/"saves"/offer_save.name
        shutil.copyfile(offer_save,first_den_save)
        require(sha(first_den_save)==offer_sha,"first den requires Ilima's genuine accepted QA save")
        den_env=dict(env,APPDATA=str(first_den/"appdata"),LOCALAPPDATA=str(first_den/"local"),
                     USERPROFILE=str(first_den/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(first_den))
        den_mark="ALOLA_PRIMARY_V01_VERDANT_FIRST_DEN_NATIVE_OK"
        den_cold="ALOLA_PRIMARY_V01_VERDANT_FIRST_DEN_REOPEN_OK"
        boot(game,first_den,"verdant_first_den_v01",f"{nonce},{den_mark},{VERDANT},1",den_env,1,timeout=310)
        den_sha=sha(first_den_save)
        require(den_sha!=offer_sha and list((first_den/"saves").iterdir())==[first_den_save],
                "first den could not write its own isolated save")
        boot(game,first_den,"verdant_first_den_v01_cold",f"{nonce},{den_cold},{VERDANT},1",den_env,1,timeout=200)
        require(sha(first_den_save)==den_sha and sha(offer_save)==offer_sha and sha(cave_save)==cave_sha and
                not (data/"Map6012.rxdata").exists(),"first den altered earlier saves, cold witness or Route 3")
        print(den_mark,flush=True)
        print(den_cold,flush=True)
        require(sha(cave_path)==issued[cave_path.name.casefold()],"second den expects the proved gallery")
        second_blob,second_leg=mount_second_den(cave_path.read_bytes(),cave_sheet)
        cave_path.write_bytes(second_blob)
        issued[cave_path.name.casefold()]=sha(cave_path)
        (data/"alola-primary-v01-verdant-second-den.csv").write_text(
            "\n".join(",".join(map(str,step)) for step in second_leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_verdant_second_den.rb","alola_primary_v01_verdant_second_den_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        second_den=runner/"blue-alola-primary-verdant-second-den-profile"
        for d in ("appdata","local","home","saves"):
            (second_den/d).mkdir(parents=True)
        second_save=second_den/"saves"/first_den_save.name
        shutil.copyfile(first_den_save,second_save)
        require(sha(second_save)==den_sha,"second den requires the verified first den save")
        second_env=dict(env,APPDATA=str(second_den/"appdata"),LOCALAPPDATA=str(second_den/"local"),
                        USERPROFILE=str(second_den/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(second_den))
        second_mark="ALOLA_PRIMARY_V01_VERDANT_SECOND_DEN_NATIVE_OK"
        second_cold="ALOLA_PRIMARY_V01_VERDANT_SECOND_DEN_REOPEN_OK"
        boot(game,second_den,"verdant_second_den_v01",f"{nonce},{second_mark},{VERDANT},1",second_env,1,timeout=355)
        second_sha=sha(second_save)
        require(second_sha!=den_sha and list((second_den/"saves").iterdir())==[second_save],
                "second den did not write its isolated save")
        boot(game,second_den,"verdant_second_den_v01_cold",f"{nonce},{second_cold},{VERDANT},1",second_env,1,timeout=225)
        require(sha(second_save)==second_sha and sha(first_den_save)==den_sha and sha(offer_save)==offer_sha and
                not (data/"Map6012.rxdata").exists(),"second den changed an earlier save or opened Route 3")
        print(second_mark,flush=True)
        print(second_cold,flush=True)
        require(sha(cave_path)==issued[cave_path.name.casefold()],"bridge census expects the proved gallery")
        bridge_map_sha=sha(cave_path)
        bridge_leg=walk_verdant_bridge(cave_path.read_bytes(),cave_sheet)
        (data/"alola-primary-v01-verdant-bridge.csv").write_text(
            "\n".join(",".join(map(str,step)) for step in bridge_leg)+"\n",encoding="ascii")
        name="alola_primary_v01_verdant_bridge_native.rb"
        shutil.copy2(Path(__file__).with_name(name),data/name)
        bridge=runner/"blue-alola-primary-verdant-bridge-profile"
        for d in ("appdata","local","home","saves"):
            (bridge/d).mkdir(parents=True)
        bridge_save=bridge/"saves"/second_save.name
        shutil.copyfile(second_save,bridge_save)
        require(sha(bridge_save)==second_sha,"bridge survey requires the proved second victory")
        bridge_env=dict(env,APPDATA=str(bridge/"appdata"),LOCALAPPDATA=str(bridge/"local"),
                        USERPROFILE=str(bridge/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(bridge))
        bridge_mark="ALOLA_PRIMARY_V01_VERDANT_BRIDGE_NATIVE_CENSUS_OK"
        bridge_cold="ALOLA_PRIMARY_V01_VERDANT_BRIDGE_REOPEN_OK"
        boot(game,bridge,"verdant_bridge_v01",f"{nonce},{bridge_mark},{VERDANT},1",bridge_env,1,timeout=270)
        bridge_sha=sha(bridge_save)
        require(bridge_sha!=second_sha and list((bridge/"saves").iterdir())==[bridge_save],
                "bridge survey did not isolate its checkpoint")
        boot(game,bridge,"verdant_bridge_v01_cold",f"{nonce},{bridge_cold},{VERDANT},1",bridge_env,1,timeout=225)
        require(sha(bridge_save)==bridge_sha and sha(second_save)==second_sha and sha(cave_path)==bridge_map_sha and
                not (data/"Map6012.rxdata").exists(),"bridge survey changed an earlier save, terrain or Route 3")
        bridge_census={}
        for phase,side,xs in (("verdant_bridge_v01",20,range(19,5,-1)),("verdant_bridge_v01_cold",5,range(6,20))):
            rows=[line.split(",") for line in
                  (data/f"alola-primary-v01-{phase}-census.csv").read_text(encoding="ascii").splitlines()]
            bank,*deck=rows
            require(len(bank)==4 and bank[:3]==["bank",str(side),"0"] and bank[3] in ("0","1") and
                    len(deck)==14 and all(len(row)==5 and row[:3]==["deck",str(x),"2"] and
                    set(row[3:])<={"0","1"} for x,row in zip(xs,deck)),"invalid native bridge census")
            bridge_census[str(side)]={"step_onto_bridge_at_height_zero":bool(int(bank[3])),
                "north_exit_x":[int(row[1]) for row in deck if row[3]=="1"],
                "south_exit_x":[int(row[1]) for row in deck if row[4]=="1"]}
        print(bridge_mark,flush=True)
        print(bridge_cold,flush=True)
        for name in ("alola_primary_v01_verdant_bridge_runtime.rb","alola_primary_v01_verdant_bridge_runtime_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        bridge_runtime=runner/"blue-alola-primary-verdant-bridge-runtime-profile"
        for d in ("appdata","local","home","saves"):
            (bridge_runtime/d).mkdir(parents=True)
        runtime_save=bridge_runtime/"saves"/bridge_save.name
        shutil.copyfile(bridge_save,runtime_save)
        require(sha(runtime_save)==bridge_sha,"bridge runtime requires verified bank save")
        runtime_env=dict(env,APPDATA=str(bridge_runtime/"appdata"),LOCALAPPDATA=str(bridge_runtime/"local"),
                         USERPROFILE=str(bridge_runtime/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(bridge_runtime))
        runtime_mark="ALOLA_PRIMARY_V01_VERDANT_BRIDGE_RUNTIME_OK"
        runtime_cold="ALOLA_PRIMARY_V01_VERDANT_BRIDGE_MIDSPAN_REOPEN_OK"
        boot(game,bridge_runtime,"verdant_bridge_runtime_v01",f"{nonce},{runtime_mark},{VERDANT},1",runtime_env,1,timeout=285)
        runtime_sha=sha(runtime_save)
        require(runtime_sha!=bridge_sha and list((bridge_runtime/"saves").iterdir())==[runtime_save],
                "bridge runtime could not isolate its midspan save")
        boot(game,bridge_runtime,"verdant_bridge_runtime_v01_cold",f"{nonce},{runtime_cold},{VERDANT},1",runtime_env,1,timeout=235)
        require(sha(runtime_save)==runtime_sha and sha(bridge_save)==bridge_sha and
                sha(second_save)==second_sha and sha(cave_path)==bridge_map_sha and not (data/"Map6012.rxdata").exists(),
                "bridge runtime changed an earlier save, terrain or Route 3")
        print(runtime_mark,flush=True)
        print(runtime_cold,flush=True)
        for name in ("alola_primary_v01_verdant_skull.rb","alola_primary_v01_verdant_skull_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        require((game/"Graphics/Characters/AlolaV01SkullGrunt.png").is_file(),
                "missing pinned Skull character graphic")
        skull_blob=mount_verdant_skull(cave_path.read_bytes(),cave_sheet)
        cave_path.write_bytes(skull_blob)
        skull_map_sha=sha(cave_path)
        issued[cave_path.name.casefold()]=skull_map_sha
        verdant_skull=runner/"blue-alola-primary-verdant-skull-profile"
        for subdir in ("appdata","local","home","saves"):
            (verdant_skull/subdir).mkdir(parents=True)
        skull_save=verdant_skull/"saves"/bridge_save.name
        shutil.copyfile(bridge_save,skull_save)
        require(sha(skull_save)==bridge_sha,"Verdant Skull requires the real west-bank trial save")
        skull_env=dict(env,APPDATA=str(verdant_skull/"appdata"),LOCALAPPDATA=str(verdant_skull/"local"),
                       USERPROFILE=str(verdant_skull/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(verdant_skull))
        skull_mark="ALOLA_PRIMARY_V01_VERDANT_SKULL_NATIVE_OK"
        skull_cold="ALOLA_PRIMARY_V01_VERDANT_SKULL_REOPEN_OK"
        boot(game,verdant_skull,"verdant_skull_v01",f"{nonce},{skull_mark},{VERDANT},1",skull_env,1,timeout=355)
        skull_sha=sha(skull_save)
        require(skull_sha!=bridge_sha and list((verdant_skull/"saves").iterdir())==[skull_save],
                "Verdant Skull victory did not create its own verified save")
        boot(game,verdant_skull,"verdant_skull_v01_cold",f"{nonce},{skull_cold},{VERDANT},1",skull_env,1,timeout=255)
        require(sha(skull_save)==skull_sha and sha(runtime_save)==runtime_sha and sha(bridge_save)==bridge_sha and
                sha(second_save)==second_sha and sha(cave_path)==skull_map_sha and not (data/"Map6012.rxdata").exists(),
                "Verdant Skull changed a previous save, map or the Route 3 lock")
        print(skull_mark,flush=True)
        print(skull_cold,flush=True)
        final_blob,final_leg=mount_verdant_final_den(cave_path.read_bytes(),cave_sheet)
        cave_path.write_bytes(final_blob)
        final_map_sha=sha(cave_path)
        issued[cave_path.name.casefold()]=final_map_sha
        for name in ("alola_primary_v01_verdant_final_den.rb","alola_primary_v01_verdant_final_den_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        (data/"alola-primary-v01-verdant-final-den.csv").write_text(
            "\n".join(",".join(map(str,step)) for step in final_leg)+"\n",encoding="ascii")
        final_den=runner/"blue-alola-primary-verdant-final-den-profile"
        for subdir in ("appdata","local","home","saves"):
            (final_den/subdir).mkdir(parents=True)
        final_save=final_den/"saves"/skull_save.name
        shutil.copyfile(skull_save,final_save)
        require(sha(final_save)==skull_sha,"final den must start from the saved native Skull victory")
        final_env=dict(env,APPDATA=str(final_den/"appdata"),LOCALAPPDATA=str(final_den/"local"),
                       USERPROFILE=str(final_den/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(final_den))
        final_mark="ALOLA_PRIMARY_V01_VERDANT_FINAL_DEN_NATIVE_OK"
        final_cold="ALOLA_PRIMARY_V01_VERDANT_FINAL_DEN_REOPEN_OK"
        boot(game,final_den,"verdant_final_den_v01",f"{nonce},{final_mark},{VERDANT},1",final_env,1,timeout=350)
        final_sha=sha(final_save)
        require(final_sha!=skull_sha and list((final_den/"saves").iterdir())==[final_save],"final den save not isolated")
        boot(game,final_den,"verdant_final_den_v01_cold",f"{nonce},{final_cold},{VERDANT},1",final_env,1,timeout=200)
        require(sha(final_save)==final_sha and sha(skull_save)==skull_sha and sha(runtime_save)==runtime_sha and
                sha(cave_path)==final_map_sha and not (data/"Map6012.rxdata").exists(),
                "final den wrote earlier saves, terrain, or unlocked Route 3")
        print(final_mark,flush=True)
        print(final_cold,flush=True)
        chamber_claim=reserve_room(reg,index,snap(data),
            ((CENTER_KEY,center_claim),(SCHOOL_KEY,interior_claim),(BUREAU_KEY,bureau_claim)))
        gallery_blob,chamber_blob,chamber_legs=mount_verdant_chamber(
            cave_path.read_bytes(),approved.read_bytes(),cave_sheet,chamber_claim)
        cave_path.write_bytes(gallery_blob)
        issued[cave_path.name.casefold()]=sha(cave_path)
        chamber_path=data/f"Map{CHAMBER}.rxdata"
        with chamber_path.open("xb") as stream:
            stream.write(chamber_blob)
        issued[chamber_path.name.casefold()]=sha(chamber_path)
        index[CHAMBER]=RubyObject("RPG::MapInfo",{
            "@name":b"[Alola QA] Verdant - Camara do Totem","@parent_id":VERDANT,
            "@order":max(v.attrs["@order"] for v in index.values())+1,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,leg in chamber_legs.items():
            mid=VERDANT if tag=="gallery" else CHAMBER
            (data/f"alola-primary-v01-verdant-chamber-{tag}.csv").write_text(
                "\n".join(",".join(map(str,(dir,mid,x,y))) for dir,x,y in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_verdant_chamber.rb","alola_primary_v01_verdant_chamber_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        chamber=runner/"blue-alola-primary-verdant-chamber-profile"
        for subdir in ("appdata","local","home","saves"):
            (chamber/subdir).mkdir(parents=True)
        chamber_save=chamber/"saves"/final_save.name
        shutil.copyfile(final_save,chamber_save)
        require(sha(chamber_save)==final_sha,"refuse chamber stage without the engine final-den receipt")
        chamber_env=dict(env,APPDATA=str(chamber/"appdata"),LOCALAPPDATA=str(chamber/"local"),
                         USERPROFILE=str(chamber/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(chamber))
        chamber_mark="ALOLA_PRIMARY_V01_VERDANT_CHAMBER_ROUNDTRIP_OK"
        chamber_cold="ALOLA_PRIMARY_V01_VERDANT_CHAMBER_REOPEN_OK"
        boot(game,chamber,"verdant_chamber_v01",f"{nonce},{chamber_mark},{CHAMBER},1",chamber_env,1,timeout=260)
        chamber_sha=sha(chamber_save)
        require(chamber_sha!=final_sha and list((chamber/"saves").iterdir())==[chamber_save],"chamber save not isolated")
        boot(game,chamber,"verdant_chamber_v01_cold",f"{nonce},{chamber_cold},{CHAMBER},1",chamber_env,1,timeout=235)
        require(sha(chamber_save)==chamber_sha and sha(final_save)==final_sha and sha(skull_save)==skull_sha and
                sha(chamber_path)==issued[chamber_path.name.casefold()] and sha(cave_path)==issued[cave_path.name.casefold()] and
                not (data/"Map6012.rxdata").exists(),"chamber roundtrip wrote progress outside its own QA save")
        print(chamber_mark,flush=True)
        print(chamber_cold,flush=True)
        totem_blob=mount_verdant_totem(chamber_path.read_bytes(),cave_sheet)
        chamber_path.write_bytes(totem_blob)
        issued[chamber_path.name.casefold()]=sha(chamber_path)
        for name in ("alola_primary_v01_verdant_totem.rb","alola_primary_v01_verdant_totem_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        totem=runner/"blue-alola-primary-verdant-totem-profile"
        for subdir in ("appdata","local","home","saves"):
            (totem/subdir).mkdir(parents=True)
        totem_save=totem/"saves"/chamber_save.name
        shutil.copyfile(chamber_save,totem_save)
        require(sha(totem_save)==chamber_sha,"Totem cannot start without a proven native chamber entry")
        totem_env=dict(env,APPDATA=str(totem/"appdata"),LOCALAPPDATA=str(totem/"local"),
                       USERPROFILE=str(totem/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(totem))
        totem_mark="ALOLA_PRIMARY_V01_VERDANT_TOTEM_NATIVE_OK"
        totem_cold="ALOLA_PRIMARY_V01_VERDANT_TOTEM_REOPEN_OK"
        boot(game,totem,"verdant_totem_v01",f"{nonce},{totem_mark},{CHAMBER},1",totem_env,1,timeout=440)
        totem_sha=sha(totem_save)
        require(totem_sha!=chamber_sha and list((totem/"saves").iterdir())==[totem_save],
                "Totem victory did not produce its own save")
        boot(game,totem,"verdant_totem_v01_cold",f"{nonce},{totem_cold},{CHAMBER},1",totem_env,1,timeout=220)
        require(sha(totem_save)==totem_sha and sha(chamber_save)==chamber_sha and sha(final_save)==final_sha and
                sha(cave_path)==issued[cave_path.name.casefold()] and not (data/"Map6012.rxdata").exists(),
                "Totem test altered the pre-trial save/geometry or Rota 3")
        print(totem_mark,flush=True)
        print(totem_cold,flush=True)
        reward_blob,reward_legs=mount_verdant_reward(chamber_path.read_bytes(),cave_sheet)
        chamber_path.write_bytes(reward_blob)
        issued[chamber_path.name.casefold()]=sha(chamber_path)
        for tag,leg in reward_legs.items():
            (data/f"alola-primary-v01-verdant-reward-{tag}.csv").write_text(
                "\n".join(",".join(map(str,(dir,CHAMBER,x,y))) for dir,x,y in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_verdant_reward.rb","alola_primary_v01_verdant_reward_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        reward=runner/"blue-alola-primary-verdant-reward-profile"
        for subdir in ("appdata","local","home","saves"):
            (reward/subdir).mkdir(parents=True)
        reward_save=reward/"saves"/totem_save.name
        shutil.copyfile(totem_save,reward_save)
        require(sha(reward_save)==totem_sha,"Ilima cannot start without a proved Totem victory")
        reward_env=dict(env,APPDATA=str(reward/"appdata"),LOCALAPPDATA=str(reward/"local"),
                        USERPROFILE=str(reward/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(reward))
        reward_mark="ALOLA_PRIMARY_V01_VERDANT_REWARD_NATIVE_OK"
        reward_cold="ALOLA_PRIMARY_V01_VERDANT_REWARD_REOPEN_OK"
        boot(game,reward,"verdant_reward_v01",f"{nonce},{reward_mark},{CHAMBER},1",reward_env,1,timeout=260)
        reward_sha=sha(reward_save)
        require(reward_sha!=totem_sha and list((reward/"saves").iterdir())==[reward_save],
                "Ilima reward did not write its own save")
        boot(game,reward,"verdant_reward_v01_cold",f"{nonce},{reward_cold},{CHAMBER},1",reward_env,1,timeout=220)
        require(sha(reward_save)==reward_sha and sha(totem_save)==totem_sha and sha(chamber_save)==chamber_sha and
                sha(chamber_path)==issued[chamber_path.name.casefold()] and
                sha(cave_path)==issued[cave_path.name.casefold()] and not (data/"Map6012.rxdata").exists(),
                "Ilima reward changed a predecessor save, map geometry or the Route 3 gate")
        print(reward_mark,flush=True)
        print(reward_cold,flush=True)
        post_blob,post_legs=mount_verdant_post_recon(cave_path.read_bytes(),cave_sheet)
        cave_path.write_bytes(post_blob)
        issued[cave_path.name.casefold()]=sha(cave_path)
        for tag,leg in post_legs.items():
            (data/f"alola-primary-v01-verdant-post-recon-{tag}.csv").write_text(
                "\n".join(",".join(map(str,(dir,VERDANT,x,y))) for dir,x,y in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_verdant_post_recon.rb","alola_primary_v01_verdant_post_recon_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        post=runner/"blue-alola-primary-verdant-post-recon-profile"
        for subdir in ("appdata","local","home","saves"):
            (post/subdir).mkdir(parents=True)
        post_save=post/"saves"/reward_save.name
        shutil.copyfile(reward_save,post_save)
        require(sha(post_save)==reward_sha,"post-Recon cannot start without Ilima's native reward")
        post_env=dict(env,APPDATA=str(post/"appdata"),LOCALAPPDATA=str(post/"local"),
                      USERPROFILE=str(post/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(post))
        post_mark="ALOLA_PRIMARY_V01_VERDANT_POST_RECON_NATIVE_OK"
        post_cold="ALOLA_PRIMARY_V01_VERDANT_POST_RECON_REOPEN_OK"
        boot(game,post,"verdant_post_recon_v01",f"{nonce},{post_mark},{VERDANT},1",post_env,1,timeout=320)
        post_sha=sha(post_save)
        require(post_sha!=reward_sha and list((post/"saves").iterdir())==[post_save],
                "post-Recon did not write its own save")
        boot(game,post,"verdant_post_recon_v01_cold",f"{nonce},{post_cold},{VERDANT},1",post_env,1,timeout=220)
        require(sha(post_save)==post_sha and sha(reward_save)==reward_sha and sha(totem_save)==totem_sha and
                sha(chamber_path)==issued[chamber_path.name.casefold()] and
                sha(cave_path)==issued[cave_path.name.casefold()] and not (data/"Map6012.rxdata").exists(),
                "post-Recon changed predecessor saves, proved maps or the Route 3 gate")
        print(post_mark,flush=True)
        print(post_cold,flush=True)
        for name in ("alola_primary_v01_verdant_wild.rb","alola_primary_v01_verdant_wild_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        wild=runner/"blue-alola-primary-verdant-wild-profile"
        for subdir in ("appdata","local","home","saves"):
            (wild/subdir).mkdir(parents=True)
        wild_save=wild/"saves"/post_save.name
        shutil.copyfile(post_save,wild_save)
        require(sha(wild_save)==post_sha,"cave encounters need the proved post-Recon return")
        wild_env=dict(env,APPDATA=str(wild/"appdata"),LOCALAPPDATA=str(wild/"local"),
                      USERPROFILE=str(wild/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(wild))
        wild_mark="ALOLA_PRIMARY_V01_VERDANT_USUM_CAVE_TABLE_NATIVE_OK"
        # Same 600 native draws as the verified run. It needed about five minutes
        # on the prior runner, so leave headroom before the real capture phase.
        boot(game,wild,"verdant_wild_v01",f"{nonce},{wild_mark},{VERDANT},600",wild_env,1,timeout=480)
        require(sha(wild_save)==post_sha and sha(post_save)==post_sha and sha(reward_save)==reward_sha and
                sha(cave_path)==issued[cave_path.name.casefold()] and sha(chamber_path)==issued[chamber_path.name.casefold()] and
                not (data/"Map6012.rxdata").exists(),"cave table wrote its proof save, changed the gallery or advanced Route 3")
        print(wild_mark,flush=True)
        name="alola_primary_v01_verdant_capture_native.rb"
        shutil.copy2(Path(__file__).with_name(name),data/name)
        capture=runner/"blue-alola-primary-verdant-capture-profile"
        for subdir in ("appdata","local","home","saves"):
            (capture/subdir).mkdir(parents=True)
        capture_save=capture/"saves"/post_save.name
        shutil.copyfile(post_save,capture_save)
        require(sha(capture_save)==post_sha and sha(wild_save)==post_sha,
                "native capture needs the same unedited save as the proved cave table")
        capture_env=dict(env,APPDATA=str(capture/"appdata"),LOCALAPPDATA=str(capture/"local"),
                         USERPROFILE=str(capture/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(capture))
        capture_mark="ALOLA_PRIMARY_V01_VERDANT_STEP_CAPTURE_NATIVE_OK"
        capture_cold="ALOLA_PRIMARY_V01_VERDANT_CAPTURE_REOPEN_OK"
        boot(game,capture,"verdant_capture_v01",f"{nonce},{capture_mark},{VERDANT},4",capture_env,1,timeout=290)
        capture_sha=sha(capture_save)
        witness=capture/"verdant-caught-session.csv"
        require(witness.is_file() and capture_sha!=post_sha and list((capture/"saves").iterdir())==[capture_save],
                "Verdant native catch did not write its own witness/save")
        rows=witness.read_text(encoding="ascii").splitlines()
        require(len(rows)>=4 and rows[0]==nonce,"Verdant witness came from a different session")
        position=tuple(map(int,rows[1].split(",")))
        party=tuple(map(int,rows[2].split(",")))
        uid,species,form,level,ball=rows[3].split(",")
        caught={"caught":[int(uid),species,int(form),int(level),ball]}
        require(position in ((VERDANT,15,26),(VERDANT,16,26)) and party and party[-1]==int(uid)
                and ball=="QUICKBALL" and int(level)>0,
                "Verdant native capture witness did not match the staged floor and item")
        boot(game,capture,"verdant_capture_v01_cold",f"{nonce},{capture_cold},{VERDANT},4",capture_env,1,timeout=210)
        require(sha(capture_save)==capture_sha and sha(post_save)==post_sha and sha(wild_save)==post_sha and
                sha(cave_path)==issued[cave_path.name.casefold()] and not (data/"Map6012.rxdata").exists(),
                "Verdant capture altered a predecessor save, the gallery or the Route 3 gate")
        print("ALOLA_PRIMARY_V01_VERDANT_NATIVE_CAUGHT",*caught["caught"][1:],flush=True)
        print(capture_mark,flush=True)
        print(capture_cold,flush=True)
        for name in ("alola_primary_v01_verdant_exit.rb","alola_primary_v01_verdant_exit_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        exit_proof=runner/"blue-alola-primary-verdant-ilima-profile"
        for subdir in ("appdata","local","home","saves"):
            (exit_proof/subdir).mkdir(parents=True)
        exit_save=exit_proof/"saves"/post_save.name
        # Ilima doesn't depend on capture. Exercise the earlier proof save.
        shutil.copyfile(post_save,exit_save)
        require(sha(exit_save)==post_sha,"Ilima needs the original post-Recon return")
        exit_env=dict(env,APPDATA=str(exit_proof/"appdata"),LOCALAPPDATA=str(exit_proof/"local"),
                      USERPROFILE=str(exit_proof/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(exit_proof))
        exit_mark="ALOLA_PRIMARY_V01_VERDANT_ILIMA_RELEASE_NATIVE_OK"
        exit_cold="ALOLA_PRIMARY_V01_VERDANT_ILIMA_RELEASE_REOPEN_OK"
        boot(game,exit_proof,"verdant_ilima_exit_v01",f"{nonce},{exit_mark},6011,27",exit_env,1,timeout=180)
        exit_sha=sha(exit_save)
        require(exit_sha!=post_sha and list((exit_proof/"saves").iterdir())==[exit_save],
                "Ilima didn't write its separate proof save")
        boot(game,exit_proof,"verdant_ilima_exit_v01_cold",f"{nonce},{exit_cold},6011,27",exit_env,1,timeout=150)
        require(sha(exit_save)==exit_sha and sha(post_save)==post_sha and sha(capture_save)==capture_sha and
                not (data/"Map6012.rxdata").exists(),"Ilima changed the previous save or opened an unverified map")
        print(exit_mark,flush=True)
        print(exit_cold,flush=True)
        require(sha(route2_path)==issued[route2_path.name.casefold()],
                "Kukui demo requires the exact tested Route 2")
        demo_blob=mount_kukui_z_demo(route2_path.read_bytes(),tiles[route_slot])
        route2_path.write_bytes(demo_blob)
        issued[route2_path.name.casefold()]=sha(route2_path)
        for name in ("alola_primary_v01_kukui_z_demo.rb","alola_primary_v01_kukui_z_demo_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        demo=runner/"blue-alola-primary-kukui-z-demo-profile"
        for subdir in ("appdata","local","home","saves"):
            (demo/subdir).mkdir(parents=True)
        demo_save=demo/"saves"/exit_save.name
        shutil.copyfile(exit_save,demo_save)
        require(sha(demo_save)==exit_sha,"Kukui needs a real Ilima release")
        demo_env=dict(env,APPDATA=str(demo/"appdata"),LOCALAPPDATA=str(demo/"local"),
                      USERPROFILE=str(demo/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(demo))
        demo_mark="ALOLA_PRIMARY_V01_KUKUI_Z_MOVE_NATIVE_OK"
        demo_cold="ALOLA_PRIMARY_V01_KUKUI_Z_MOVE_REOPEN_OK"
        boot(game,demo,"kukui_z_demo_v01",f"{nonce},{demo_mark},6011,28",demo_env,1,timeout=220)
        demo_sha=sha(demo_save)
        require(demo_sha!=exit_sha and list((demo/"saves").iterdir())==[demo_save],
                "Kukui did not write a disposable tutorial save")
        boot(game,demo,"kukui_z_demo_v01_cold",f"{nonce},{demo_cold},6011,28",demo_env,1,timeout=150)
        require(sha(demo_save)==demo_sha and sha(exit_save)==exit_sha and sha(post_save)==post_sha and
                not (data/"Map6012.rxdata").exists(),"Kukui changed an older save or opened an unverified map")
        print(demo_mark,flush=True)
        print(demo_cold,flush=True)
        route3_matrix=Path(__file__).with_name("primary_v01").joinpath("route3_usum_v02.json").read_bytes()
        require(sha(route2_path)==issued[route2_path.name.casefold()],
                "Route 3 needs the proved Route 2 with Kukui")
        patched_route2,route3_blob,route3_legs=mount_route03(route2_path.read_bytes(),route3_matrix,
            reg,tiles[route_slot],atlas(route_slot),index,snap(data))
        route2_path.write_bytes(patched_route2)
        issued[route2_path.name.casefold()]=sha(route2_path)
        route3_path=data/"Map6012.rxdata"
        with route3_path.open("xb") as stream:
            stream.write(route3_blob)
        issued[route3_path.name.casefold()]=sha(route3_path)
        index[6012]=RubyObject("RPG::MapInfo",{
            "@name":b"[Alola QA] Rota 3","@parent_id":0,
            "@order":max(m.attrs["@order"] for m in index.values())+1,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,leg in route3_legs.items():
            require(0<len(leg)<=75,"unvalidated edge itinerary")
            map_id=6012 if tag in ("east","west") else 6011
            (data/f"alola-primary-v01-route3-seam-{tag}.csv").write_text(
                "\n".join(",".join(map(str,(direction,map_id,x,y))) for direction,x,y in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_route3_seam.rb","alola_primary_v01_route3_seam_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        route3=runner/"blue-alola-primary-route3-seam-profile"
        for subdir in ("appdata","local","home","saves"):
            (route3/subdir).mkdir(parents=True)
        route3_save=route3/"saves"/demo_save.name
        shutil.copyfile(demo_save,route3_save)
        require(sha(route3_save)==demo_sha,"Route 3 needs the real Kukui demo completion")
        route3_env=dict(env,APPDATA=str(route3/"appdata"),LOCALAPPDATA=str(route3/"local"),
                        USERPROFILE=str(route3/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(route3))
        route3_mark="ALOLA_PRIMARY_V01_ROUTE3_WEST_SEAM_NATIVE_OK"
        route3_cold="ALOLA_PRIMARY_V01_ROUTE3_WEST_SEAM_REOPEN_OK"
        boot(game,route3,"route3_seam_v01",f"{nonce},{route3_mark},6012,2",route3_env,1,timeout=220)
        route3_sha=sha(route3_save)
        require(route3_sha!=demo_sha and list((route3/"saves").iterdir())==[route3_save],
                "Route 3 did not write one disposable arrival save")
        boot(game,route3,"route3_seam_v01_cold",f"{nonce},{route3_cold},6012,2",route3_env,1,timeout=185)
        require(sha(route3_save)==route3_sha and sha(demo_save)==demo_sha and sha(exit_save)==exit_sha and
                sha(route3_path)==issued[route3_path.name.casefold()] and
                sha(cave_path)==issued[cave_path.name.casefold()],
                "Route 3 changed an older save or approved terrain")
        print(route3_mark,flush=True)
        print(route3_cold,flush=True)
        maps_root=Path(__file__).with_name("primary_v01")
        require(sha(route3_path)==issued[route3_path.name.casefold()],"Meadow requires the approved Route 3")
        corridor,corridor_legs=mount_meadow_path(route3_path.read_bytes(),
            (maps_root/"melemele_meadow_usum_v01.json").read_bytes(),(maps_root/"seaward_cave_usum_v01.json").read_bytes(),
            reg,tiles[route_slot],cave_sheet,index,snap(data))
        route3_path.write_bytes(corridor[6012])
        issued[route3_path.name.casefold()]=sha(route3_path)
        for mid,label in ((6036,b"Prado de Melemele"),(6037,b"Seaward Cave")):
            dst=data/f"Map{mid}.rxdata"
            with dst.open("xb") as out:
                out.write(corridor[mid])
            issued[dst.name.casefold()]=sha(dst)
            index[mid]=RubyObject("RPG::MapInfo",{"@name":label,"@parent_id":0,
                "@order":max(m.attrs["@order"] for m in index.values())+1,
                "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,leg in corridor_legs.items():
            map_id=6012 if tag=="route3" else 6037 if tag in ("rope","nebby","back-cave") else 6036
            (data/f"alola-primary-v01-meadow-path-{tag}.csv").write_text(
                "\n".join(",".join(map(str,(direction,map_id,x,y))) for direction,x,y in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_meadow_path.rb","alola_primary_v01_meadow_path_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        meadow=runner/"blue-alola-primary-meadow-path-profile"
        for subdir in ("appdata","local","home","saves"):
            (meadow/subdir).mkdir(parents=True)
        meadow_save=meadow/"saves"/route3_save.name
        shutil.copyfile(route3_save,meadow_save)
        require(sha(meadow_save)==route3_sha,"Meadow needs a native Route 3 arrival")
        meadow_env=dict(env,APPDATA=str(meadow/"appdata"),LOCALAPPDATA=str(meadow/"local"),
                        USERPROFILE=str(meadow/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(meadow))
        meadow_mark="ALOLA_PRIMARY_V01_MEADOW_PATH_NATIVE_OK"
        meadow_cold="ALOLA_PRIMARY_V01_MEADOW_PATH_REOPEN_OK"
        boot(game,meadow,"meadow_path_v01",f"{nonce},{meadow_mark},6036,4",meadow_env,1,timeout=250)
        meadow_sha=sha(meadow_save)
        require(meadow_sha!=route3_sha and list((meadow/"saves").iterdir())==[meadow_save],
                "Meadow did not write a disposable save")
        boot(game,meadow,"meadow_path_v01_cold",f"{nonce},{meadow_cold},6036,4",meadow_env,1,timeout=215)
        require(sha(meadow_save)==meadow_sha and sha(route3_save)==route3_sha and
                sha(route3_path)==issued[route3_path.name.casefold()] and sha(cave_path)==issued[cave_path.name.casefold()],
                "Meadow path changed an earlier save or map")
        print(meadow_mark,flush=True)
        print(meadow_cold,flush=True)
        seaward_path=data/"Map6037.rxdata"
        require(sha(seaward_path)==issued[seaward_path.name.casefold()],
                "Seaward story needs the approved cave and inbound/outbound events")
        require((game/"Graphics/Characters/AlolaV01Nebby.png").is_file(),"Mahalo's audited Nebby graphic is missing")
        donor=(game/"Graphics/Trainers/YOUNGSTER.png").read_bytes()
        require(len(donor)==1847 and sha1(b"blob 1847\0"+donor).hexdigest()=="b430a0a4f6011a9a815b18c7c84d1407cc5b7617",
                "unexpected provisional trainer graphic")
        with (game/"Graphics/Trainers/ALOLA_V01_ULTRA_RECON_QA.png").open("xb") as out:
            out.write(donor)
        patched_seaward,seaward_legs=mount_seaward_rescue(seaward_path.read_bytes(),cave_sheet)
        seaward_path.write_bytes(patched_seaward)
        issued[seaward_path.name.casefold()]=sha(seaward_path)
        for tag,leg in seaward_legs.items():
            (data/f"alola-primary-v01-seaward-rescue-{tag}.csv").write_text(
                "\n".join(",".join(map(str,(direction,6037,x,y))) for direction,x,y in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_seaward_rescue.rb","alola_primary_v01_seaward_rescue_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        seaward=runner/"blue-alola-primary-seaward-rescue-profile"
        for subdir in ("appdata","local","home","saves"):
            (seaward/subdir).mkdir(parents=True)
        seaward_save=seaward/"saves"/meadow_save.name
        shutil.copyfile(meadow_save,seaward_save)
        require(sha(seaward_save)==meadow_sha,"Seaward needs Lillie's real dialogue flag")
        seaward_env=dict(env,APPDATA=str(seaward/"appdata"),LOCALAPPDATA=str(seaward/"local"),
                         USERPROFILE=str(seaward/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(seaward))
        seaward_mark="ALOLA_PRIMARY_V01_SEAWARD_RESCUE_NATIVE_OK"
        seaward_cold="ALOLA_PRIMARY_V01_SEAWARD_RESCUE_REOPEN_OK"
        boot(game,seaward,"seaward_rescue_v01",f"{nonce},{seaward_mark},6036,3",seaward_env,1,timeout=270)
        seaward_sha=sha(seaward_save)
        require(seaward_sha!=meadow_sha and list((seaward/"saves").iterdir())==[seaward_save],
                "Seaward did not write a disposable rescue save")
        boot(game,seaward,"seaward_rescue_v01_cold",f"{nonce},{seaward_cold},6036,3",seaward_env,1,timeout=220)
        require(sha(seaward_save)==seaward_sha and sha(meadow_save)==meadow_sha and
                sha(seaward_path)==issued[seaward_path.name.casefold()] and sha(cave_path)==issued[cave_path.name.casefold()],
                "Seaward changed an earlier save or map")
        print(seaward_mark,flush=True)
        print(seaward_cold,flush=True)
        encounter_csv,encounter_legs=stage_melemele_wild(
            (maps_root/"melemele_encounters_usum.json").read_bytes(),
            {mid:(data/f"Map{mid}.rxdata").read_bytes() for mid in (6012,6036,6037)},
            {6012:tiles[route_slot],6036:tiles[route_slot],6037:cave_sheet})
        (data/"alola-primary-v01-melemele-encounters.csv").write_text(encounter_csv,encoding="ascii")
        for tag,leg in encounter_legs.items():
            (data/f"alola-primary-v01-melemele-wild-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_melemele_wild.rb","alola_primary_v01_melemele_wild_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        field_mark="ALOLA_PRIMARY_V01_MELEMELE_WILD_SELECTION_OK"
        boot(game,seaward,"melemele_wild_v01",f"{nonce},{field_mark},6036,3",seaward_env,1,timeout=285)
        require(sha(seaward_save)==seaward_sha and sha(meadow_save)==meadow_sha,
                "Melemele wild selection wrote an earlier save")
        print(field_mark,flush=True)
        require(sha(route3_path)==issued[route3_path.name.casefold()] and
                (game/"Graphics/Characters/NPC_USUM_Hau.png").is_file(),"Route 3 Hau needs the approved route and sprite")
        story_route,hau_legs=mount_route3_hau(route3_path.read_bytes(),tiles[route_slot])
        route3_path.write_bytes(story_route)
        issued[route3_path.name.casefold()]=sha(route3_path)
        for tag,leg in hau_legs.items():
            (data/f"alola-primary-v01-route3-hau-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_route3_hau.rb","alola_primary_v01_route3_hau_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        route3_hau=runner/"blue-alola-primary-route3-hau-profile"
        for subdir in ("appdata","local","home","saves"):
            (route3_hau/subdir).mkdir(parents=True)
        route3_hau_save=route3_hau/"saves"/seaward_save.name
        shutil.copyfile(seaward_save,route3_hau_save)
        require(sha(route3_hau_save)==seaward_sha,"Route 3 Hau needs Nebby's authentic rescue")
        route3_hau_env=dict(env,APPDATA=str(route3_hau/"appdata"),LOCALAPPDATA=str(route3_hau/"local"),
                           USERPROFILE=str(route3_hau/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(route3_hau))
        rival_mark="ALOLA_PRIMARY_V01_ROUTE3_HAU_NATIVE_OK"
        rival_cold="ALOLA_PRIMARY_V01_ROUTE3_HAU_REOPEN_OK"
        boot(game,route3_hau,"route3_hau_v01",f"{nonce},{rival_mark},6036,2",route3_hau_env,1,timeout=250)
        rival_sha=sha(route3_hau_save)
        require(rival_sha!=seaward_sha and list((route3_hau/"saves").iterdir())==[route3_hau_save],
                "Hau did not write one disposable save")
        boot(game,route3_hau,"route3_hau_v01_cold",f"{nonce},{rival_cold},6036,2",route3_hau_env,1,timeout=185)
        require(sha(route3_hau_save)==rival_sha and sha(seaward_save)==seaward_sha and
                sha(meadow_save)==meadow_sha and sha(route3_path)==issued[route3_path.name.casefold()],
                "Route 3 Hau changed a predecessor save or map")
        print(rival_mark,flush=True)
        print(rival_cold,flush=True)
        require(sha(route3_path)==issued[route3_path.name.casefold()],"Route 3 bridge needs unchanged geometry")
        bridge_legs=stage_route3_bridge(route3_path.read_bytes(),tiles[route_slot])
        for tag,leg in bridge_legs.items():
            (data/f"alola-primary-v01-route3-bridge-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_route3_bridge.rb","alola_primary_v01_route3_bridge_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        route3_bridge=runner/"blue-alola-primary-route3-bridge-profile"
        for subdir in ("appdata","local","home","saves"):
            (route3_bridge/subdir).mkdir(parents=True)
        route3_bridge_save=route3_bridge/"saves"/route3_hau_save.name
        shutil.copyfile(route3_hau_save,route3_bridge_save)
        require(sha(route3_bridge_save)==rival_sha,"Route 3 bridge needs victory over Hau and Kukui's advice")
        route3_bridge_env=dict(env,APPDATA=str(route3_bridge/"appdata"),LOCALAPPDATA=str(route3_bridge/"local"),
                              USERPROFILE=str(route3_bridge/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(route3_bridge))
        r3_bridge_mark="ALOLA_PRIMARY_V01_ROUTE3_BRIDGE_NATIVE_OK"
        r3_bridge_cold="ALOLA_PRIMARY_V01_ROUTE3_BRIDGE_REOPEN_OK"
        boot(game,route3_bridge,"route3_bridge_v01",f"{nonce},{r3_bridge_mark},6012,6",route3_bridge_env,1,timeout=230)
        r3_bridge_sha=sha(route3_bridge_save)
        require(r3_bridge_sha!=rival_sha and list((route3_bridge/"saves").iterdir())==[route3_bridge_save],
                "Route 3 bridge did not save its midspan checkpoint")
        boot(game,route3_bridge,"route3_bridge_v01_cold",f"{nonce},{r3_bridge_cold},6036,6",route3_bridge_env,1,timeout=185)
        require(sha(route3_bridge_save)==r3_bridge_sha and sha(route3_hau_save)==rival_sha and
                sha(route3_path)==issued[route3_path.name.casefold()],"Route 3 crossing wrote a previous save or terrain")
        print(r3_bridge_mark,flush=True)
        print(r3_bridge_cold,flush=True)
        route_paths={6012:route3_path,6010:route_map}
        require(all(sha(p)==issued[p.name.casefold()] for p in route_paths.values()),
                "Route 3 return needs the approved Route 1 and Route 3")
        return_maps,return_legs=mount_route3_return(route3_path.read_bytes(),route_map.read_bytes(),tiles[route_slot])
        for mid,out in return_maps.items():
            p=route_paths[mid]
            p.write_bytes(out)
            issued[p.name.casefold()]=sha(p)
        for tag,leg in return_legs.items():
            (data/f"alola-primary-v01-route3-return-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_route3_return.rb","alola_primary_v01_route3_return_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        route3_return=runner/"blue-alola-primary-route3-return-profile"
        for subdir in ("appdata","local","home","saves"):
            (route3_return/subdir).mkdir(parents=True)
        route3_return_save=route3_return/"saves"/route3_bridge_save.name
        shutil.copyfile(route3_bridge_save,route3_return_save)
        require(sha(route3_return_save)==r3_bridge_sha,"Route 3 return needs its real bridge checkpoint")
        route3_return_env=dict(env,APPDATA=str(route3_return/"appdata"),LOCALAPPDATA=str(route3_return/"local"),
                              USERPROFILE=str(route3_return/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(route3_return))
        route3_return_mark="ALOLA_PRIMARY_V01_ROUTE3_TO_IKI_NATIVE_OK"
        route3_return_cold="ALOLA_PRIMARY_V01_ROUTE3_TO_IKI_REOPEN_OK"
        boot(game,route3_return,"route3_return_v01",f"{nonce},{route3_return_mark},6000,3",route3_return_env,1,timeout=225)
        route3_return_sha=sha(route3_return_save)
        require(route3_return_sha!=r3_bridge_sha and list((route3_return/"saves").iterdir())==[route3_return_save],
                "Route 3 return did not write a disposable Iki checkpoint")
        boot(game,route3_return,"route3_return_v01_cold",f"{nonce},{route3_return_cold},6000,3",route3_return_env,1,timeout=200)
        require(sha(route3_return_save)==route3_return_sha and sha(route3_bridge_save)==r3_bridge_sha and
                sha(route3_hau_save)==rival_sha and sha(route_map)==issued[route_map.name.casefold()],
                "Route 3 return changed an earlier save or previously mounted entry")
        print(route3_return_mark,flush=True)
        print(route3_return_cold,flush=True)
        require(sha(town)==issued[town.name.casefold()],"Grand Trial needs the already approved Iki")
        grand_map,grand_legs=mount_iki_grand_trial(town.read_bytes(),tiles[route_slot])
        town.write_bytes(grand_map)
        issued[town.name.casefold()]=sha(town)
        grand_graphic=(game/"Graphics/Trainers/GENTLEMAN.png").read_bytes()
        require(len(grand_graphic)==2166 and sha1(b"blob 2166\0"+grand_graphic).hexdigest()=="b2f7921723193ed2e6b8d5b6079fa4517c82d325",
                "wrong provisional Hala trainer art")
        with (game/"Graphics/Trainers/ALOLA_V01_KAHUNA_QA.png").open("xb") as out:
            out.write(grand_graphic)
        for tag,leg in grand_legs.items():
            (data/f"alola-primary-v01-iki-grand-trial-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_iki_grand_trial.rb","alola_primary_v01_iki_grand_trial_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        grand=runner/"blue-alola-primary-iki-grand-trial-profile"
        for subdir in ("appdata","local","home","saves"):
            (grand/subdir).mkdir(parents=True)
        grand_save=grand/"saves"/route3_return_save.name
        shutil.copyfile(route3_return_save,grand_save)
        require(sha(grand_save)==route3_return_sha,"Hala needs the native return from Route 3")
        grand_env=dict(env,APPDATA=str(grand/"appdata"),LOCALAPPDATA=str(grand/"local"),
                       USERPROFILE=str(grand/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(grand))
        grand_mark="ALOLA_PRIMARY_V01_IKI_GRAND_TRIAL_NATIVE_OK"
        grand_cold="ALOLA_PRIMARY_V01_IKI_GRAND_TRIAL_REOPEN_OK"
        boot(game,grand,"iki_grand_trial_v01",f"{nonce},{grand_mark},6000,3",grand_env,1,timeout=270)
        grand_sha=sha(grand_save)
        require(grand_sha!=route3_return_sha and list((grand/"saves").iterdir())==[grand_save],
                "Grand Trial did not write a disposable reward checkpoint")
        boot(game,grand,"iki_grand_trial_v01_cold",f"{nonce},{grand_cold},6000,3",grand_env,1,timeout=185)
        require(sha(grand_save)==grand_sha and sha(route3_return_save)==route3_return_sha and
                sha(town)==issued[town.name.casefold()],"Hala changed an earlier save or the approved Iki")
        print(grand_mark,flush=True)
        print(grand_cold,flush=True)
        require(sha(town)==issued[town.name.casefold()],"Tauros needs the approved Iki and Hala trial")
        for rel,size,digest in (
            ("Graphics/Characters/Followers/TAUROS.png",5056,"85cb5473961a02c10338447c23544d7179958179"),
            ("Graphics/Characters/Object_RockSmash.png",806,"e54be8fa2c06ec2dfc3bd13876a1643f5afa3ad5"),
        ):
            sprite=(game/rel).read_bytes()
            require(len(sprite)==size and sha1(f"blob {size}\0".encode("ascii")+sprite).hexdigest()==digest,
                    "wrong pinned Tauros or breakable rock graphic")
        tauros_map,tauros_leg=mount_tauros_iki(town.read_bytes(),tiles[route_slot])
        town.write_bytes(tauros_map)
        issued[town.name.casefold()]=sha(town)
        (data/"alola-primary-v01-tauros-iki-path.csv").write_text(
            "\n".join(",".join(map(str,row)) for row in tauros_leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_tauros_iki.rb","alola_primary_v01_tauros_iki_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        tauros=runner/"blue-alola-primary-tauros-iki-profile"
        for subdir in ("appdata","local","home","saves"):
            (tauros/subdir).mkdir(parents=True)
        tauros_save=tauros/"saves"/grand_save.name
        shutil.copyfile(grand_save,tauros_save)
        require(sha(tauros_save)==grand_sha,"Tauros needs the authentic trial awards")
        tauros_env=dict(env,APPDATA=str(tauros/"appdata"),LOCALAPPDATA=str(tauros/"local"),
                        USERPROFILE=str(tauros/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(tauros))
        tauros_mark="ALOLA_PRIMARY_V01_TAUROS_IKI_CHARGE_NATIVE_OK"
        tauros_cold="ALOLA_PRIMARY_V01_TAUROS_IKI_CHARGE_REOPEN_OK"
        boot(game,tauros,"tauros_iki_v01",f"{nonce},{tauros_mark},6000,2",tauros_env,1,timeout=200)
        tauros_sha=sha(tauros_save)
        require(tauros_sha!=grand_sha and list((tauros/"saves").iterdir())==[tauros_save],
                "Tauros did not save the rock and sticker receipts")
        boot(game,tauros,"tauros_iki_v01_cold",f"{nonce},{tauros_cold},6000,2",tauros_env,1,timeout=150)
        require(sha(tauros_save)==tauros_sha and sha(grand_save)==grand_sha and sha(town)==issued[town.name.casefold()],
                "Tauros changed a previous save or approved Iki")
        print(tauros_mark,flush=True)
        print(tauros_cold,flush=True)
        require(all(sha(p)==issued[p.name.casefold()] for p in (town,route_map,hauoli_path)),
                "Photo Club needs the approved home island and Hau'oli City")
        photo_maps,photo_legs=mount_photo_club(hauoli_path.read_bytes(),
            (maps_root/"photo_club_usum_v01.json").read_bytes(),reg,tiles[route_slot],tiles[home_slot],index,snap(data))
        photo_legs.update(photo_approaches(town.read_bytes(),route_map.read_bytes(),photo_maps[6001],tiles[route_slot]))
        hauoli_path.write_bytes(photo_maps[6001])
        issued[hauoli_path.name.casefold()]=sha(hauoli_path)
        photo_path=data/"Map6098.rxdata"
        with photo_path.open("xb") as out:
            out.write(photo_maps[6098])
        issued[photo_path.name.casefold()]=sha(photo_path)
        index[6098]=RubyObject("RPG::MapInfo",{"@name":b"[Alola QA] Photo Club","@parent_id":0,
                "@order":max(m.attrs["@order"] for m in index.values())+1,
                "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,leg in photo_legs.items():
            (data/f"alola-primary-v01-photo-club-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_photo_club.rb","alola_primary_v01_photo_club_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        photo=runner/"blue-alola-primary-photo-club-profile"
        for subdir in ("appdata","local","home","saves"):
            (photo/subdir).mkdir(parents=True)
        photo_save=photo/"saves"/tauros_save.name
        shutil.copyfile(tauros_save,photo_save)
        require(sha(photo_save)==tauros_sha,"Photo Club needs the genuine Hala-era save")
        photo_env=dict(env,APPDATA=str(photo/"appdata"),LOCALAPPDATA=str(photo/"local"),
                       USERPROFILE=str(photo/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(photo))
        photo_mark="ALOLA_PRIMARY_V01_PHOTO_CLUB_NATIVE_OK"
        photo_cold="ALOLA_PRIMARY_V01_PHOTO_CLUB_REOPEN_OK"
        boot(game,photo,"photo_club_v01",f"{nonce},{photo_mark},6001,2",photo_env,1,timeout=270)
        photo_sha=sha(photo_save)
        require(photo_sha!=tauros_sha and list((photo/"saves").iterdir())==[photo_save],
                "Photo Club did not save Hau's suggestion")
        boot(game,photo,"photo_club_v01_cold",f"{nonce},{photo_cold},6001,2",photo_env,1,timeout=155)
        require(sha(photo_save)==photo_sha and sha(tauros_save)==tauros_sha and
                sha(hauoli_path)==issued[hauoli_path.name.casefold()],"Photo Club changed an older save or map")
        print(photo_mark,flush=True)
        print(photo_cold,flush=True)
        require(all(sha(p)==issued[p.name.casefold()] for p in (route2_path,beach_path,hauoli_path)),
                "Mantine needs the authentic west entrance to Big Wave")
        for rel,size,digest in (
            ("Graphics/Characters/Followers/MANTINE.png",5008,"2aa567e9e58a123b2c52a4dea4c7b9ebb0434fb2"),
            ("Graphics/Characters/Followers/PYUKUMUKU.png",3416,"bc13efaa8eaeac72ed16571e622554e60729f71c"),
        ):
            sprite=(game/rel).read_bytes()
            require(len(sprite)==size and sha1(f"blob {size}\0".encode("ascii")+sprite).hexdigest()==digest,
                    "wrong Mantine or Pyukumuku field artwork")
        akala_maps,mantine_legs=mount_mantine(beach_path.read_bytes(),
            (maps_root/"heahea_beach_usum_v01.json").read_bytes(),(maps_root/"heahea_city_usum_v01.json").read_bytes(),
            reg,tiles[route_slot],index,snap(data))
        mantine_legs.update(mantine_approaches(hauoli_path.read_bytes(),route2_path.read_bytes(),tiles[route_slot]))
        beach_path.write_bytes(akala_maps[6035])
        issued[beach_path.name.casefold()]=sha(beach_path)
        for mid,label in ((6041,b"[Alola QA] Heahea Beach"),(6002,b"[Alola QA] Heahea City")):
            dst=data/f"Map{mid}.rxdata"
            with dst.open("xb") as out:
                out.write(akala_maps[mid])
            issued[dst.name.casefold()]=sha(dst)
            index[mid]=RubyObject("RPG::MapInfo",{"@name":label,"@parent_id":0,
                "@order":max(m.attrs["@order"] for m in index.values())+1,
                "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,leg in mantine_legs.items():
            (data/f"alola-primary-v01-mantine-crossing-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_mantine_course.rb","alola_primary_v01_mantine_crossing.rb",
                     "alola_primary_v01_mantine_crossing_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        mantine=runner/"blue-alola-primary-mantine-core-profile"
        for subdir in ("appdata","local","home","saves"):
            (mantine/subdir).mkdir(parents=True)
        mantine_save=mantine/"saves"/photo_save.name
        shutil.copyfile(photo_save,mantine_save)
        require(sha(mantine_save)==photo_sha,"Mantine needs the genuine Photo Club invitation")
        mantine_env=dict(env,APPDATA=str(mantine/"appdata"),LOCALAPPDATA=str(mantine/"local"),
                         USERPROFILE=str(mantine/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(mantine))
        mantine_mark="ALOLA_PRIMARY_V01_MANTINE_AKALA_NATIVE_OK"
        mantine_cold="ALOLA_PRIMARY_V01_MANTINE_AKALA_REOPEN_OK"
        boot(game,mantine,"mantine_crossing_v01",f"{nonce},{mantine_mark},6002,3",mantine_env,1,timeout=267)
        mantine_sha=sha(mantine_save)
        require(mantine_sha!=photo_sha and list((mantine/"saves").iterdir())==[mantine_save],
                "Mantine did not save its genuine Akala arrival")
        boot(game,mantine,"mantine_crossing_v01_cold",f"{nonce},{mantine_cold},6002,3",mantine_env,1,timeout=185)
        require(sha(mantine_save)==mantine_sha and sha(photo_save)==photo_sha and
                sha(beach_path)==issued[beach_path.name.casefold()],"Mantine changed earlier maps or saves")
        print(mantine_mark,flush=True)
        print(mantine_cold,flush=True)
        akala_paths={mid:data/f"Map{mid}.rxdata" for mid in (6041,6002)}
        require(all(sha(p)==issued[p.name.casefold()] for p in akala_paths.values()),
                "Heahea story needs the exact approved beach and city")
        story_maps,heahea_legs=mount_heahea_story(akala_paths[6041].read_bytes(),akala_paths[6002].read_bytes(),tiles[route_slot])
        for mid,raw in story_maps.items():
            p=akala_paths[mid]
            p.write_bytes(raw)
            issued[p.name.casefold()]=sha(p)
        kalos_art=(game/"Graphics/Trainers/YOUNGSTER.png").read_bytes()
        require(len(kalos_art)==1847 and sha1(b"blob 1847\0"+kalos_art).hexdigest()=="b430a0a4f6011a9a815b18c7c84d1407cc5b7617",
                "wrong placeholder Kalos trainer art")
        with (game/"Graphics/Trainers/ALOLA_V01_KALOS_GUEST_QA.png").open("xb") as out:
            out.write(kalos_art)
        for tag,leg in heahea_legs.items():
            (data/f"alola-primary-v01-heahea-story-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_heahea_story.rb","alola_primary_v01_heahea_story_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        heahea_story=runner/"blue-alola-primary-heahea-story-profile"
        for subdir in ("appdata","local","home","saves"):
            (heahea_story/subdir).mkdir(parents=True)
        heahea_story_save=heahea_story/"saves"/mantine_save.name
        shutil.copyfile(mantine_save,heahea_story_save)
        require(sha(heahea_story_save)==mantine_sha,"Heahea story needs real Mantine arrival")
        heahea_story_env=dict(env,APPDATA=str(heahea_story/"appdata"),LOCALAPPDATA=str(heahea_story/"local"),
                             USERPROFILE=str(heahea_story/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(heahea_story))
        heahea_story_mark="ALOLA_PRIMARY_V01_HEAHEA_USUM_STORY_NATIVE_OK"
        heahea_story_cold="ALOLA_PRIMARY_V01_HEAHEA_USUM_STORY_REOPEN_OK"
        boot(game,heahea_story,"heahea_story_v01",f"{nonce},{heahea_story_mark},6002,6",heahea_story_env,1,timeout=285)
        heahea_story_sha=sha(heahea_story_save)
        require(heahea_story_sha!=mantine_sha and list((heahea_story/"saves").iterdir())==[heahea_story_save],
                "Heahea did not save the Route 4 directions")
        boot(game,heahea_story,"heahea_story_v01_cold",f"{nonce},{heahea_story_cold},6002,6",heahea_story_env,1,timeout=170)
        require(sha(heahea_story_save)==heahea_story_sha and sha(mantine_save)==mantine_sha and
                all(sha(p)==issued[p.name.casefold()] for p in akala_paths.values()),
                "Heahea story changed an earlier arrival save or approved maps")
        print(heahea_story_mark,flush=True)
        print(heahea_story_cold,flush=True)
        base_city=akala_paths[6002]
        require(sha(base_city)==issued[base_city.name.casefold()],"Route 4 needs the authentic Heahea story geometry")
        route4_maps,route4_legs=mount_route4_corridor(base_city.read_bytes(),
            {6013:(maps_root/"route4_usum_v01.json").read_bytes(),
             6042:(maps_root/"pikachu_valley_usum_v01.json").read_bytes(),
             6003:(maps_root/"paniola_town_usum_v01.json").read_bytes()},
            reg,tiles[route_slot],index,snap(data))
        base_city.write_bytes(route4_maps[6002])
        issued[base_city.name.casefold()]=sha(base_city)
        for mid,label in ((6013,b"[Alola QA] Rota 4"),(6042,b"[Alola QA] Vale Pikachu"),(6003,b"[Alola QA] Paniola Town")):
            dst=data/f"Map{mid}.rxdata"
            with dst.open("xb") as out:
                out.write(route4_maps[mid])
            issued[dst.name.casefold()]=sha(dst)
            index[mid]=RubyObject("RPG::MapInfo",{"@name":label,"@parent_id":0,
                "@order":max(m.attrs["@order"] for m in index.values())+1,
                "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,leg in route4_legs.items():
            (data/f"alola-primary-v01-route4-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_route4_corridor.rb","alola_primary_v01_route4_corridor_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        route4=runner/"blue-alola-primary-route4-corridor-profile"
        for subdir in ("appdata","local","home","saves"):
            (route4/subdir).mkdir(parents=True)
        route4_save=route4/"saves"/heahea_story_save.name
        shutil.copyfile(heahea_story_save,route4_save)
        require(sha(route4_save)==heahea_story_sha,"Route 4 needs Lillie's genuine directions")
        route4_env=dict(env,APPDATA=str(route4/"appdata"),LOCALAPPDATA=str(route4/"local"),
                        USERPROFILE=str(route4/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(route4))
        route4_mark="ALOLA_PRIMARY_V01_ROUTE4_AKALA_CORRIDOR_NATIVE_OK"
        route4_cold="ALOLA_PRIMARY_V01_ROUTE4_AKALA_CORRIDOR_REOPEN_OK"
        boot(game,route4,"route4_corridor_v01",f"{nonce},{route4_mark},6003,6",route4_env,1,timeout=260)
        route4_sha=sha(route4_save)
        require(route4_sha!=heahea_story_sha and list((route4/"saves").iterdir())==[route4_save],
                "Route 4 did not save Paniola with its true opening")
        boot(game,route4,"route4_corridor_v01_cold",f"{nonce},{route4_cold},6003,6",route4_env,1,timeout=220)
        require(sha(route4_save)==route4_sha and sha(heahea_story_save)==heahea_story_sha and
                sha(base_city)==issued[base_city.name.casefold()],"Route 4 changed a previous save or geometry")
        print(route4_mark,flush=True)
        print(route4_cold,flush=True)
        paniola_path=data/"Map6003.rxdata"
        require(sha(paniola_path)==issued[paniola_path.name.casefold()],"Ranch requires the approved Paniola gate")
        paniola_maps,paniola_legs=mount_paniola_story(paniola_path.read_bytes(),
            (maps_root/"paniola_ranch_usum_v01.json").read_bytes(),reg,tiles[route_slot],index,snap(data))
        paniola_path.write_bytes(paniola_maps[6003])
        issued[paniola_path.name.casefold()]=sha(paniola_path)
        ranch_path=data/"Map6043.rxdata"
        with ranch_path.open("xb") as out:
            out.write(paniola_maps[6043])
        issued[ranch_path.name.casefold()]=sha(ranch_path)
        index[6043]=RubyObject("RPG::MapInfo",{"@name":b"[Alola QA] Rancho Paniola","@parent_id":0,
              "@order":max(m.attrs["@order"] for m in index.values())+1,
              "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,leg in paniola_legs.items():
            (data/f"alola-primary-v01-paniola-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_paniola_story.rb","alola_primary_v01_paniola_story_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        paniola=runner/"blue-alola-primary-paniola-ranch-profile"
        for subdir in ("appdata","local","home","saves"):
            (paniola/subdir).mkdir(parents=True)
        paniola_save=paniola/"saves"/route4_save.name
        shutil.copyfile(route4_save,paniola_save)
        require(sha(paniola_save)==route4_sha,"Paniola Ranch needs the true Route 4 arrival")
        paniola_env=dict(env,APPDATA=str(paniola/"appdata"),LOCALAPPDATA=str(paniola/"local"),
                         USERPROFILE=str(paniola/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(paniola))
        paniola_mark="ALOLA_PRIMARY_V01_PANIOLA_HAU_RANCH_NATIVE_OK"
        paniola_cold="ALOLA_PRIMARY_V01_PANIOLA_HAU_RANCH_REOPEN_OK"
        boot(game,paniola,"paniola_story_v01",f"{nonce},{paniola_mark},6043,3",paniola_env,1,timeout=285)
        paniola_sha=sha(paniola_save)
        require(paniola_sha!=route4_sha and list((paniola/"saves").iterdir())==[paniola_save],
                "Stoutland registration was not saved")
        boot(game,paniola,"paniola_story_v01_cold",f"{nonce},{paniola_cold},6043,3",paniola_env,1,timeout=205)
        require(sha(paniola_save)==paniola_sha and sha(route4_save)==route4_sha and
                sha(ranch_path)==issued[ranch_path.name.casefold()],"Paniola altered a previous save or art")
        print(paniola_mark,flush=True)
        print(paniola_cold,flush=True)
        require(sha(ranch_path)==issued[ranch_path.name.casefold()],"Stoutland needs approved Rancho geometry")
        stout_sprite=(game/"Graphics/Characters/Followers/STOUTLAND.png").read_bytes()
        require(len(stout_sprite)==5404 and sha1(b"blob 5404\0"+stout_sprite).hexdigest()=="46f10e94628c70d609c5961236f44d83b24ce270",
                "wrong Stoutland source sprite")
        scent_map,stout_legs=mount_stoutland_search(ranch_path.read_bytes(),tiles[route_slot])
        ranch_path.write_bytes(scent_map)
        issued[ranch_path.name.casefold()]=sha(ranch_path)
        for tag,leg in stout_legs.items():
            (data/f"alola-primary-v01-stoutland-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_stoutland_search.rb","alola_primary_v01_stoutland_search_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        stoutland=runner/"blue-alola-primary-stoutland-ranch-profile"
        for subdir in ("appdata","local","home","saves"):
            (stoutland/subdir).mkdir(parents=True)
        stoutland_save=stoutland/"saves"/paniola_save.name
        shutil.copyfile(paniola_save,stoutland_save)
        require(sha(stoutland_save)==paniola_sha,"Stoutland proof needs Mallow's real registration")
        stoutland_env=dict(env,APPDATA=str(stoutland/"appdata"),LOCALAPPDATA=str(stoutland/"local"),
                        USERPROFILE=str(stoutland/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(stoutland))
        stoutland_mark="ALOLA_PRIMARY_V01_STOUTLAND_RANCH_SEARCH_NATIVE_OK"
        stoutland_cold="ALOLA_PRIMARY_V01_STOUTLAND_RANCH_SEARCH_REOPEN_OK"
        boot(game,stoutland,"stoutland_search_v01",f"{nonce},{stoutland_mark},6043,3",stoutland_env,1,timeout=215)
        stoutland_sha=sha(stoutland_save)
        require(stoutland_sha!=paniola_sha and list((stoutland/"saves").iterdir())==[stoutland_save],
                "Stoutland finds did not save on the disposable profile")
        boot(game,stoutland,"stoutland_search_v01_cold",f"{nonce},{stoutland_cold},6043,3",stoutland_env,1,timeout=160)
        require(sha(stoutland_save)==stoutland_sha and sha(paniola_save)==paniola_sha and
                sha(ranch_path)==issued[ranch_path.name.casefold()],"Stoutland wrote an earlier save or map")
        print(stoutland_mark,flush=True)
        print(stoutland_cold,flush=True)
        require(sha(ranch_path)==issued[ranch_path.name.casefold()],"Route 5 needs the authentic north Ranch approach")
        route5_maps,route5_legs=mount_route5_story(ranch_path.read_bytes(),
            (maps_root/"route5_usum_v01.json").read_bytes(),(maps_root/"brooklet_hill_usum_v01.json").read_bytes(),
            reg,tiles[route_slot],index,snap(data))
        ranch_path.write_bytes(route5_maps[6043])
        issued[ranch_path.name.casefold()]=sha(ranch_path)
        for mid,label in ((6014,b"[Alola QA] Rota 5"),(6045,b"[Alola QA] Brooklet Hill")):
            dest=data/f"Map{mid}.rxdata"
            with dest.open("xb") as out:
                out.write(route5_maps[mid])
            issued[dest.name.casefold()]=sha(dest)
            index[mid]=RubyObject("RPG::MapInfo",{"@name":label,"@parent_id":0,
                "@order":max(m.attrs["@order"] for m in index.values())+1,
                "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        gladion_art=(game/"Graphics/Trainers/YOUNGSTER.png").read_bytes()
        require(len(gladion_art)==1847 and sha1(b"blob 1847\0"+gladion_art).hexdigest()=="b430a0a4f6011a9a815b18c7c84d1407cc5b7617",
                "wrong placeholder Gladion trainer art")
        with (game/"Graphics/Trainers/ALOLA_V01_GLADION_QA.png").open("xb") as out:
            out.write(gladion_art)
        for tag,leg in route5_legs.items():
            (data/f"alola-primary-v01-route5-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_route5_story.rb","alola_primary_v01_route5_story_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        route5=runner/"blue-alola-primary-route5-profile"
        for subdir in ("appdata","local","home","saves"):
            (route5/subdir).mkdir(parents=True)
        route5_save=route5/"saves"/stoutland_save.name
        shutil.copyfile(stoutland_save,route5_save)
        require(sha(route5_save)==stoutland_sha,"Route 5 needs Mallow's registered Ride")
        route5_env=dict(env,APPDATA=str(route5/"appdata"),LOCALAPPDATA=str(route5/"local"),
                        USERPROFILE=str(route5/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(route5))
        route5_mark="ALOLA_PRIMARY_V01_GLADION_BROOKLET_NATIVE_OK"
        route5_cold="ALOLA_PRIMARY_V01_GLADION_BROOKLET_REOPEN_OK"
        boot(game,route5,"route5_story_v01",f"{nonce},{route5_mark},6045,5",route5_env,1,timeout=280)
        route5_sha=sha(route5_save)
        require(route5_sha!=stoutland_sha and list((route5/"saves").iterdir())==[route5_save],
                "Route 5 did not save verified Brooklet entry")
        boot(game,route5,"route5_story_v01_cold",f"{nonce},{route5_cold},6045,5",route5_env,1,timeout=190)
        require(sha(route5_save)==route5_sha and sha(stoutland_save)==stoutland_sha and
                sha(ranch_path)==issued[ranch_path.name.casefold()],"Route 5 altered an older Ranch save or map")
        print(route5_mark,flush=True)
        print(route5_cold,flush=True)
        hill_path=data/"Map6045.rxdata"
        hill_and_lana,lana_legs=mount_brooklet_lana(hill_path.read_bytes(),tiles[route_slot])
        hill_path.write_bytes(hill_and_lana)
        issued[hill_path.name.casefold()]=sha(hill_path)
        require((game/"Graphics/Characters/NPC_USUM_Lana.png").is_file(),"missing pinned USUM Lana sprite")
        for tag,leg in lana_legs.items():
            (data/f"alola-primary-v01-brooklet-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_brooklet_lana.rb","alola_primary_v01_brooklet_lana_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        lana=runner/"blue-alola-primary-brooklet-lana-profile"
        for subdir in ("appdata","local","home","saves"):
            (lana/subdir).mkdir(parents=True)
        lana_save=lana/"saves"/route5_save.name
        shutil.copyfile(route5_save,lana_save)
        require(sha(lana_save)==route5_sha,"Brooklet needs an authenticated Route 5 ending")
        lana_env=dict(env,APPDATA=str(lana/"appdata"),LOCALAPPDATA=str(lana/"local"),
                      USERPROFILE=str(lana/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(lana))
        lana_mark="ALOLA_PRIMARY_V01_LANA_LAPRAS_NATIVE_OK"
        lana_cold="ALOLA_PRIMARY_V01_LANA_LAPRAS_REOPEN_OK"
        boot(game,lana,"brooklet_lana_v01",f"{nonce},{lana_mark},6045,4",lana_env,1,timeout=200)
        lana_sha=sha(lana_save)
        require(lana_sha!=route5_sha and list((lana/"saves").iterdir())==[lana_save],
                "no verified Lapras registration save")
        boot(game,lana,"brooklet_lana_v01_cold",f"{nonce},{lana_cold},6045,4",lana_env,1,timeout=120)
        require(sha(lana_save)==lana_sha and sha(route5_save)==route5_sha,"Lapras altered a prior QA save")
        print(lana_mark,flush=True)
        print(lana_cold,flush=True)
        trial_hill,trial_legs=mount_brooklet_trial(hill_path.read_bytes(),tiles[route_slot])
        hill_path.write_bytes(trial_hill)
        issued[hill_path.name.casefold()]=sha(hill_path)
        for label in ("NPC_SM_Wishiwashi","object_ARAQUANID"):
            require((game/f"Graphics/Characters/{label}.png").is_file(),f"missing Brooklet character {label}")
        for tag,leg in trial_legs.items():
            (data/f"alola-primary-v01-trial-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_brooklet_trial.rb","alola_primary_v01_brooklet_trial_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        brooklet_trial=runner/"blue-alola-primary-brooklet-trial-profile"
        for subdir in ("appdata","local","home","saves"):
            (brooklet_trial/subdir).mkdir(parents=True)
        brooklet_trial_save=brooklet_trial/"saves"/lana_save.name
        shutil.copyfile(lana_save,brooklet_trial_save)
        require(sha(brooklet_trial_save)==lana_sha,"Brooklet trial needs the authenticated Lapras save")
        brooklet_trial_env=dict(env,APPDATA=str(brooklet_trial/"appdata"),LOCALAPPDATA=str(brooklet_trial/"local"),
                        USERPROFILE=str(brooklet_trial/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(brooklet_trial))
        brooklet_trial_mark="ALOLA_PRIMARY_V01_BROOKLET_TRIAL_NATIVE_OK"
        brooklet_trial_cold="ALOLA_PRIMARY_V01_BROOKLET_TRIAL_REOPEN_OK"
        boot(game,brooklet_trial,"brooklet_trial_v01",f"{nonce},{brooklet_trial_mark},6045,12",brooklet_trial_env,1,timeout=500)
        brooklet_trial_sha=sha(brooklet_trial_save)
        require(brooklet_trial_sha!=lana_sha and list((brooklet_trial/"saves").iterdir())==[brooklet_trial_save],
                "no verified Brooklet victory and reward save")
        boot(game,brooklet_trial,"brooklet_trial_v01_cold",f"{nonce},{brooklet_trial_cold},6045,12",brooklet_trial_env,1,timeout=160)
        require(sha(brooklet_trial_save)==brooklet_trial_sha and sha(lana_save)==lana_sha,
                "Brooklet trial altered an earlier QA save")
        print(brooklet_trial_mark,flush=True)
        print(brooklet_trial_cold,flush=True)
        route6_maps,route6_legs=mount_route6_corridor(ranch_path.read_bytes(),hill_path.read_bytes(),
            (data/"Map6014.rxdata").read_bytes(),(maps_root/"route6_usum_v01.json").read_bytes(),
            (maps_root/"royal_avenue_usum_v01.json").read_bytes(),reg,tiles[route_slot],index,snap(data))
        ranch_path.write_bytes(route6_maps[6043])
        issued[ranch_path.name.casefold()]=sha(ranch_path)
        for mid,label in ((6015,b"[Alola QA] Rota 6"),(6004,b"[Alola QA] Royal Avenue")):
            dest=data/f"Map{mid}.rxdata"
            with dest.open("xb") as out:
                out.write(route6_maps[mid])
            issued[dest.name.casefold()]=sha(dest)
            index[mid]=RubyObject("RPG::MapInfo",{"@name":label,"@parent_id":0,
                "@order":max(m.attrs["@order"] for m in index.values())+1,
                "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for sprite in ("NPC_USUM_HAPU","object_SUDOWOODO"):
            require((game/f"Graphics/Characters/{sprite}.png").is_file(),f"missing pinned character {sprite}")
        for tag,leg in route6_legs.items():
            (data/f"alola-primary-v01-route6-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_route6_corridor.rb","alola_primary_v01_route6_corridor_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        route6=runner/"blue-alola-primary-route6-profile"
        for subdir in ("appdata","local","home","saves"):
            (route6/subdir).mkdir(parents=True)
        route6_save=route6/"saves"/brooklet_trial_save.name
        shutil.copyfile(brooklet_trial_save,route6_save)
        require(sha(route6_save)==brooklet_trial_sha,"Route 6 needs the authenticated Lana receipt")
        route6_env=dict(env,APPDATA=str(route6/"appdata"),LOCALAPPDATA=str(route6/"local"),
                        USERPROFILE=str(route6/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(route6))
        route6_mark="ALOLA_PRIMARY_V01_HAPU_ROYAL_NATIVE_OK"
        route6_cold="ALOLA_PRIMARY_V01_HAPU_ROYAL_REOPEN_OK"
        boot(game,route6,"route6_corridor_v01",f"{nonce},{route6_mark},6004,4",route6_env,1,timeout=460)
        route6_sha=sha(route6_save)
        require(route6_sha!=brooklet_trial_sha and list((route6/"saves").iterdir())==[route6_save],
                "Route 6 did not save verified Royal Avenue arrival")
        boot(game,route6,"route6_corridor_v01_cold",f"{nonce},{route6_cold},6004,4",route6_env,1,timeout=200)
        require(sha(route6_save)==route6_sha and sha(brooklet_trial_save)==brooklet_trial_sha,
                "Route 6 altered an earlier QA save")
        print(route6_mark,flush=True)
        print(route6_cold,flush=True)
        royal_path=data/"Map6004.rxdata"
        lobby_maps,lobby_legs=mount_royal_dome(royal_path.read_bytes(),
            (maps_root/"royal_dome_usum_v01.json").read_bytes(),reg,tiles[route_slot],tiles[home_slot],index,snap(data))
        royal_path.write_bytes(lobby_maps[6004])
        issued[royal_path.name.casefold()]=sha(royal_path)
        dome_path=data/"Map6056.rxdata"
        with dome_path.open("xb") as out:
            out.write(lobby_maps[6056])
        issued[dome_path.name.casefold()]=sha(dome_path)
        index[6056]=RubyObject("RPG::MapInfo",{"@name":b"[Alola QA] Battle Royal Dome","@parent_id":0,
            "@order":max(m.attrs["@order"] for m in index.values())+1,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,leg in lobby_legs.items():
            (data/f"alola-primary-v01-dome-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_royal_dome.rb","alola_primary_v01_royal_dome_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        royal_dome=runner/"blue-alola-primary-royal-dome-profile"
        for subdir in ("appdata","local","home","saves"):
            (royal_dome/subdir).mkdir(parents=True)
        royal_dome_save=royal_dome/"saves"/route6_save.name
        shutil.copyfile(route6_save,royal_dome_save)
        require(sha(royal_dome_save)==route6_sha,"Dome needs the authenticated Royal Avenue arrival")
        royal_dome_env=dict(env,APPDATA=str(royal_dome/"appdata"),LOCALAPPDATA=str(royal_dome/"local"),
                           USERPROFILE=str(royal_dome/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(royal_dome))
        royal_dome_mark="ALOLA_PRIMARY_V01_ROYAL_DOME_NATIVE_OK"
        royal_dome_cold="ALOLA_PRIMARY_V01_ROYAL_DOME_REOPEN_OK"
        boot(game,royal_dome,"royal_dome_v01",f"{nonce},{royal_dome_mark},6056,4",royal_dome_env,1,timeout=200)
        royal_dome_sha=sha(royal_dome_save)
        require(royal_dome_sha!=route6_sha and list((royal_dome/"saves").iterdir())==[royal_dome_save],
                "Battle Royal did not preserve its owned interior arrival")
        boot(game,royal_dome,"royal_dome_v01_cold",f"{nonce},{royal_dome_cold},6056,4",royal_dome_env,1,timeout=220)
        require(sha(royal_dome_save)==royal_dome_sha and sha(route6_save)==route6_sha,"Battle Royal altered a prior save")
        print(royal_dome_mark,flush=True)
        print(royal_dome_cold,flush=True)
        for name in ("alola_primary_v01_royal_round.rb","alola_primary_v01_royal_practice.rb",
                     "alola_primary_v01_royal_practice_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        royal_practice=runner/"blue-alola-primary-royal-practice-profile"
        for subdir in ("appdata","local","home","saves"):
            (royal_practice/subdir).mkdir(parents=True)
        royal_practice_save=royal_practice/"saves"/royal_dome_save.name
        shutil.copyfile(royal_dome_save,royal_practice_save)
        require(sha(royal_practice_save)==royal_dome_sha,"Royal practice needs the authentic arena arrival")
        royal_practice_env=dict(env,APPDATA=str(royal_practice/"appdata"),LOCALAPPDATA=str(royal_practice/"local"),
                               USERPROFILE=str(royal_practice/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(royal_practice))
        royal_practice_mark="ALOLA_PRIMARY_V01_ROYAL_FOUR_WAY_NATIVE_OK"
        royal_practice_cold="ALOLA_PRIMARY_V01_ROYAL_FOUR_WAY_REOPEN_OK"
        boot(game,royal_practice,"royal_practice_v01",f"{nonce},{royal_practice_mark},6056,4",royal_practice_env,1,timeout=350)
        royal_practice_sha=sha(royal_practice_save)
        require(royal_practice_sha!=royal_dome_sha and list((royal_practice/"saves").iterdir())==[royal_practice_save],
                "No physical four-way demo receipt")
        boot(game,royal_practice,"royal_practice_v01_cold",f"{nonce},{royal_practice_cold},6056,4",
             royal_practice_env,1,timeout=130)
        require(sha(royal_practice_save)==royal_practice_sha and sha(royal_dome_save)==royal_dome_sha,
                "Royal demonstration touched a previous save")
        print(royal_practice_mark,flush=True)
        print(royal_practice_cold,flush=True)
        wela_maps,wela_legs=mount_wela_corridor(royal_path.read_bytes(),dome_path.read_bytes(),
            (maps_root/"route7_usum_v01.json").read_bytes(),(maps_root/"wela_volcano_usum_v01.json").read_bytes(),
            reg,tiles[route_slot],tiles[home_slot],index,snap(data))
        for i,dest in ((6004,royal_path),(6056,dome_path)):
            dest.write_bytes(wela_maps[i])
            issued[dest.name.casefold()]=sha(dest)
        for mid,label in ((6016,b"[Alola QA] Rota 7"),(6046,b"[Alola QA] Wela Volcano Park")):
            dest=data/f"Map{mid}.rxdata"
            with dest.open("xb") as out:
                out.write(wela_maps[mid])
            issued[dest.name.casefold()]=sha(dest)
            index[mid]=RubyObject("RPG::MapInfo",{"@name":label,"@parent_id":0,
                "@order":max(m.attrs["@order"] for m in index.values())+1,
                "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        require((game/"Graphics/Characters/NPC_USUM_Kiawe.png").is_file(),"missing pinned Kiawe graphic")
        for tag,leg in wela_legs.items():
            (data/f"alola-primary-v01-wela-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_wela_corridor.rb","alola_primary_v01_wela_corridor_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        wela=runner/"blue-alola-primary-wela-corridor-profile"
        for subdir in ("appdata","local","home","saves"):
            (wela/subdir).mkdir(parents=True)
        wela_save=wela/"saves"/royal_practice_save.name
        shutil.copyfile(royal_practice_save,wela_save)
        require(sha(wela_save)==royal_practice_sha,"Wela needs the completed practice receipt")
        wela_env=dict(env,APPDATA=str(wela/"appdata"),LOCALAPPDATA=str(wela/"local"),
                      USERPROFILE=str(wela/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(wela))
        wela_mark="ALOLA_PRIMARY_V01_KIAWE_WELA_NATIVE_OK"
        wela_cold="ALOLA_PRIMARY_V01_KIAWE_WELA_REOPEN_OK"
        boot(game,wela,"wela_corridor_v01",f"{nonce},{wela_mark},6046,4",wela_env,1,timeout=260)
        wela_sha=sha(wela_save)
        require(wela_sha!=royal_practice_sha and list((wela/"saves").iterdir())==[wela_save],
                "Kiawe and arrival at Wela not authenticated")
        boot(game,wela,"wela_corridor_v01_cold",f"{nonce},{wela_cold},6046,4",wela_env,1,timeout=160)
        require(sha(wela_save)==wela_sha and sha(royal_practice_save)==royal_practice_sha,
                "Wela altered a prior profile")
        print(wela_mark,flush=True)
        print(wela_cold,flush=True)
        wela_path=data/"Map6046.rxdata"
        summit_map,summit_legs=mount_wela_summit(wela_path.read_bytes(),tiles[route_slot])
        wela_path.write_bytes(summit_map)
        issued[wela_path.name.casefold()]=sha(wela_path)
        for sprite in ("NPC_USUM_Hiker","object_MAROWAK_1"):
            require((game/f"Graphics/Characters/{sprite}.png").is_file(),f"missing Wela character {sprite}")
        for tag,leg in summit_legs.items():
            (data/f"alola-primary-v01-wela-summit-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_wela_summit.rb","alola_primary_v01_wela_summit_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        summit=runner/"blue-alola-primary-wela-summit-profile"
        for subdir in ("appdata","local","home","saves"):
            (summit/subdir).mkdir(parents=True)
        summit_save=summit/"saves"/wela_save.name
        shutil.copyfile(wela_save,summit_save)
        require(sha(summit_save)==wela_sha,"Wela summit needs authentic lower-trail arrival")
        summit_env=dict(env,APPDATA=str(summit/"appdata"),LOCALAPPDATA=str(summit/"local"),
                        USERPROFILE=str(summit/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(summit))
        summit_mark="ALOLA_PRIMARY_V01_WELA_SUMMIT_NATIVE_OK"
        summit_cold="ALOLA_PRIMARY_V01_WELA_SUMMIT_REOPEN_OK"
        boot(game,summit,"wela_summit_v01",f"{nonce},{summit_mark},6046,14",summit_env,1,timeout=240)
        summit_sha=sha(summit_save)
        require(summit_sha!=wela_sha and list((summit/"saves").iterdir())==[summit_save],
                "Wela summit arrival missing")
        boot(game,summit,"wela_summit_v01_cold",f"{nonce},{summit_cold},6046,14",summit_env,1,timeout=190)
        require(sha(summit_save)==summit_sha and sha(wela_save)==wela_sha,
                "Wela summit touched prior trail proof")
        print(summit_mark,flush=True)
        print(summit_cold,flush=True)
        wela_path.write_bytes(mount_wela_trial(wela_path.read_bytes(),tiles[route_slot]))
        issued[wela_path.name.casefold()]=sha(wela_path)
        for name in ("alola_primary_v01_wela_trial.rb","alola_primary_v01_wela_trial_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        kiawe_trial=runner/"blue-alola-primary-wela-trial-profile"
        for subdir in ("appdata","local","home","saves"):
            (kiawe_trial/subdir).mkdir(parents=True)
        kiawe_trial_save=kiawe_trial/"saves"/summit_save.name
        shutil.copyfile(summit_save,kiawe_trial_save)
        require(sha(kiawe_trial_save)==summit_sha,"Kiawe trial needs the authentic summit receipt")
        kiawe_trial_env=dict(env,APPDATA=str(kiawe_trial/"appdata"),LOCALAPPDATA=str(kiawe_trial/"local"),
                             USERPROFILE=str(kiawe_trial/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(kiawe_trial))
        kiawe_trial_mark="ALOLA_PRIMARY_V01_KIAWE_MAROWAK_NATIVE_OK"
        kiawe_trial_cold="ALOLA_PRIMARY_V01_KIAWE_MAROWAK_REOPEN_OK"
        boot(game,kiawe_trial,"wela_trial_v01",f"{nonce},{kiawe_trial_mark},6046,16",kiawe_trial_env,1,timeout=540)
        kiawe_trial_sha=sha(kiawe_trial_save)
        require(kiawe_trial_sha!=summit_sha and list((kiawe_trial/"saves").iterdir())==[kiawe_trial_save],
                "Kiawe's trials and prize did not produce an authentic save")
        boot(game,kiawe_trial,"wela_trial_v01_cold",f"{nonce},{kiawe_trial_cold},6046,16",kiawe_trial_env,1,timeout=160)
        require(sha(kiawe_trial_save)==kiawe_trial_sha and sha(summit_save)==summit_sha,
                "Kiawe trial altered the previous corridor save")
        print(kiawe_trial_mark,flush=True)
        print(kiawe_trial_cold,flush=True)
        r7_path=data/"Map6016.rxdata"
        peak_maps,peak_legs=mount_dividing_peak(r7_path.read_bytes(),wela_path.read_bytes(),
            (maps_root/"dividing_peak_usum_v01.json").read_bytes(),(maps_root/"route8_usum_v01.json").read_bytes(),
            reg,tiles[route_slot],cave_sheet,index,snap(data))
        r7_path.write_bytes(peak_maps[6016])
        issued[r7_path.name.casefold()]=sha(r7_path)
        for mid,label in ((6047,b"[Alola QA] Dividing Peak Tunnel"),(6017,b"[Alola QA] Rota 8")):
            dest=data/f"Map{mid}.rxdata"
            with dest.open("xb") as out:
                out.write(peak_maps[mid])
            issued[dest.name.casefold()]=sha(dest)
            index[mid]=RubyObject("RPG::MapInfo",{"@name":label,"@parent_id":0,
                "@order":max(m.attrs["@order"] for m in index.values())+1,
                "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,leg in peak_legs.items():
            (data/f"alola-primary-v01-dividing-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_dividing_peak.rb","alola_primary_v01_dividing_peak_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        peak=runner/"blue-alola-primary-dividing-peak-profile"
        for subdir in ("appdata","local","home","saves"):
            (peak/subdir).mkdir(parents=True)
        peak_save=peak/"saves"/kiawe_trial_save.name
        shutil.copyfile(kiawe_trial_save,peak_save)
        require(sha(peak_save)==kiawe_trial_sha,"Dividing Peak needs authenticated Firium Z/Glide receipt")
        peak_env=dict(env,APPDATA=str(peak/"appdata"),LOCALAPPDATA=str(peak/"local"),
                      USERPROFILE=str(peak/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(peak))
        peak_mark="ALOLA_PRIMARY_V01_MOHN_DIVIDING_PEAK_NATIVE_OK"
        peak_cold="ALOLA_PRIMARY_V01_MOHN_DIVIDING_PEAK_REOPEN_OK"
        boot(game,peak,"dividing_peak_v01",f"{nonce},{peak_mark},6017,5",peak_env,1,timeout=430)
        peak_sha=sha(peak_save)
        require(peak_sha!=kiawe_trial_sha and list((peak/"saves").iterdir())==[peak_save],
                "Dividing Peak did not preserve its complete dialogue/transfer chain")
        boot(game,peak,"dividing_peak_v01_cold",f"{nonce},{peak_cold},6017,5",peak_env,1,timeout=180)
        require(sha(peak_save)==peak_sha and sha(kiawe_trial_save)==kiawe_trial_sha,
                "Dividing Peak altered earlier Wela save")
        print(peak_mark,flush=True)
        print(peak_cold,flush=True)
        r8_path=data/"Map6017.rxdata"
        r5_path=data/"Map6014.rxdata"
        lush_maps,lush_legs=mount_lush_corridor(r8_path.read_bytes(),r5_path.read_bytes(),
            (maps_root/"lush_jungle_usum_v01.json").read_bytes(),reg,tiles[route_slot],index,snap(data))
        for i,dest in ((6017,r8_path),(6014,r5_path)):
            dest.write_bytes(lush_maps[i])
            issued[dest.name.casefold()]=sha(dest)
        lush_path=data/"Map6048.rxdata"
        with lush_path.open("xb") as out:
            out.write(lush_maps[6048])
        issued[lush_path.name.casefold()]=sha(lush_path)
        index[6048]=RubyObject("RPG::MapInfo",{"@name":b"[Alola QA] Lush Jungle","@parent_id":0,
            "@order":max(m.attrs["@order"] for m in index.values())+1,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        require((game/"Graphics/Characters/NPC_USUM_Colress.png").is_file(),"missing stock Colress sprite")
        for tag,leg in lush_legs.items():
            (data/f"alola-primary-v01-lush-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_lush_corridor.rb","alola_primary_v01_lush_corridor_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        lush=runner/"blue-alola-primary-lush-corridor-profile"
        for subdir in ("appdata","local","home","saves"):
            (lush/subdir).mkdir(parents=True)
        lush_save=lush/"saves"/peak_save.name
        shutil.copyfile(peak_save,lush_save)
        require(sha(lush_save)==peak_sha,"Lush Jungle needs the authenticated Route 8 entrance")
        lush_env=dict(env,APPDATA=str(lush/"appdata"),LOCALAPPDATA=str(lush/"local"),
                      USERPROFILE=str(lush/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(lush))
        lush_mark="ALOLA_PRIMARY_V01_COLRESS_LUSH_NATIVE_OK"
        lush_cold="ALOLA_PRIMARY_V01_COLRESS_LUSH_REOPEN_OK"
        boot(game,lush,"lush_corridor_v01",f"{nonce},{lush_mark},6048,5",lush_env,1,timeout=280)
        lush_sha=sha(lush_save)
        require(lush_sha!=peak_sha and list((lush/"saves").iterdir())==[lush_save],
                "Colress and Lush Jungle visits missing")
        boot(game,lush,"lush_corridor_v01_cold",f"{nonce},{lush_cold},6048,5",lush_env,1,timeout=220)
        require(sha(lush_save)==lush_sha and sha(peak_save)==peak_sha,"Lush Jungle altered a prior save")
        print(lush_mark,flush=True)
        print(lush_cold,flush=True)
        forage_map,forage_legs=mount_lush_forage(lush_path.read_bytes(),tiles[route_slot])
        lush_path.write_bytes(forage_map)
        issued[lush_path.name.casefold()]=sha(lush_path)
        require((game/"Graphics/Characters/berrytree_MAGOBERRY.png").is_file(),"missing stock Mago tree sprite")
        for tag,leg in forage_legs.items():
            (data/f"alola-primary-v01-lush-forage-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_lush_forage.rb","alola_primary_v01_lush_forage_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        forage=runner/"blue-alola-primary-lush-forage-profile"
        for subdir in ("appdata","local","home","saves"):
            (forage/subdir).mkdir(parents=True)
        forage_save=forage/"saves"/lush_save.name
        shutil.copyfile(lush_save,forage_save)
        require(sha(forage_save)==lush_sha,"Mallow foraging requires authenticated Jungle arrival")
        forage_env=dict(env,APPDATA=str(forage/"appdata"),LOCALAPPDATA=str(forage/"local"),
                        USERPROFILE=str(forage/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(forage))
        forage_mark="ALOLA_PRIMARY_V01_MALLOW_FORAGE_NATIVE_OK"
        forage_cold="ALOLA_PRIMARY_V01_MALLOW_FORAGE_REOPEN_OK"
        boot(game,forage,"lush_forage_v01",f"{nonce},{forage_mark},6048,15",forage_env,1,timeout=440)
        forage_sha=sha(forage_save)
        require(forage_sha!=lush_sha and list((forage/"saves").iterdir())==[forage_save],
                "Mallow did not preserve all three ingredient choices")
        boot(game,forage,"lush_forage_v01_cold",f"{nonce},{forage_cold},6048,15",forage_env,1,timeout=160)
        require(sha(forage_save)==forage_sha and sha(lush_save)==lush_sha,"foraging touched earlier Jungle save")
        print(forage_mark,flush=True)
        print(forage_cold,flush=True)
        totem_map,totem_legs=mount_lush_totem(lush_path.read_bytes(),tiles[route_slot])
        lush_path.write_bytes(totem_map)
        issued[lush_path.name.casefold()]=sha(lush_path)
        for tag,leg in totem_legs.items():
            (data/f"alola-primary-v01-lush-totem-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_owned_wild.rb","alola_primary_v01_lush_totem.rb","alola_primary_v01_lush_totem_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        lurantis=runner/"blue-alola-primary-lush-totem-profile"
        for subdir in ("appdata","local","home","saves"):
            (lurantis/subdir).mkdir(parents=True)
        lurantis_save=lurantis/"saves"/forage_save.name
        shutil.copyfile(forage_save,lurantis_save)
        require(sha(lurantis_save)==forage_sha,"Lurantis requires authentic cooking and forage receipts")
        lurantis_env=dict(env,APPDATA=str(lurantis/"appdata"),LOCALAPPDATA=str(lurantis/"local"),
                        USERPROFILE=str(lurantis/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(lurantis))
        lurantis_mark="ALOLA_PRIMARY_V01_MALLOW_LURANTIS_NATIVE_OK"
        lurantis_cold="ALOLA_PRIMARY_V01_MALLOW_LURANTIS_REOPEN_OK"
        boot(game,lurantis,"lush_totem_v01",f"{nonce},{lurantis_mark},6048,16",lurantis_env,1,timeout=510)
        lurantis_sha=sha(lurantis_save)
        require(lurantis_sha!=forage_sha and list((lurantis/"saves").iterdir())==[lurantis_save],
                "Lurantis or lab request missing")
        boot(game,lurantis,"lush_totem_v01_cold",f"{nonce},{lurantis_cold},6048,16",lurantis_env,1,timeout=180)
        require(sha(lurantis_save)==lurantis_sha and sha(forage_save)==forage_sha,
                "Lurantis altered earlier ingredient save")
        print(lurantis_mark,flush=True)
        print(lurantis_cold,flush=True)
        r6_path=data/"Map6015.rxdata"
        lab_city=data/"Map6002.rxdata"
        lab_maps,lab_legs=mount_dimensional_lab(r5_path.read_bytes(),r6_path.read_bytes(),lab_city.read_bytes(),
            (maps_root/"heahea_dimensional_lab_usum_v01.json").read_bytes(),reg,
            tiles[route_slot],tiles[home_slot],index,snap(data))
        for i,dest in ((6015,r6_path),(6002,lab_city)):
            dest.write_bytes(lab_maps[i])
            issued[dest.name.casefold()]=sha(dest)
        dim_path=data/"Map6099.rxdata"
        with dim_path.open("xb") as out:
            out.write(lab_maps[6099])
        issued[dim_path.name.casefold()]=sha(dim_path)
        index[6099]=RubyObject("RPG::MapInfo",{"@name":b"[Alola QA] Laboratorio Dimensional","@parent_id":0,
            "@order":max(m.attrs["@order"] for m in index.values())+1,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,leg in lab_legs.items():
            (data/f"alola-primary-v01-dimension-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_dimensional_lab.rb","alola_primary_v01_dimensional_lab_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        dim=runner/"blue-alola-primary-dimensional-lab-profile"
        for subdir in ("appdata","local","home","saves"):
            (dim/subdir).mkdir(parents=True)
        dim_save=dim/"saves"/lurantis_save.name
        shutil.copyfile(lurantis_save,dim_save)
        require(sha(dim_save)==lurantis_sha,"Burnet's lab needs an authentic Kukui request")
        dim_env=dict(env,APPDATA=str(dim/"appdata"),LOCALAPPDATA=str(dim/"local"),
                     USERPROFILE=str(dim/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(dim))
        dim_mark="ALOLA_PRIMARY_V01_BURNET_DIMENSIONAL_LAB_NATIVE_OK"
        dim_cold="ALOLA_PRIMARY_V01_BURNET_DIMENSIONAL_LAB_REOPEN_OK"
        boot(game,dim,"dimensional_lab_v01",f"{nonce},{dim_mark},6099,7",dim_env,1,timeout=410)
        dim_sha=sha(dim_save)
        require(dim_sha!=lurantis_sha and list((dim/"saves").iterdir())==[dim_save],
                "Burnet visit or one-way return not proved")
        boot(game,dim,"dimensional_lab_v01_cold",f"{nonce},{dim_cold},6099,7",dim_env,1,timeout=180)
        require(sha(dim_save)==dim_sha and sha(lurantis_save)==lurantis_sha,"Burnet altered the earlier jungle save")
        print(dim_mark,flush=True)
        print(dim_cold,flush=True)
        dig_maps,dig_legs=mount_diglett_route9(lab_city.read_bytes(),
            (maps_root/"diglett_tunnel_usum_v01.json").read_bytes(),(maps_root/"route9_usum_v01.json").read_bytes(),
            reg,tiles[route_slot],cave_sheet,index,snap(data))
        lab_city.write_bytes(dig_maps[6002])
        issued[lab_city.name.casefold()]=sha(lab_city)
        for mid,label in ((6050,b"[Alola QA] Tunel do Diglett"),(6018,b"[Alola QA] Rota 9")):
            dest=data/f"Map{mid}.rxdata"
            with dest.open("xb") as out:
                out.write(dig_maps[mid])
            issued[dest.name.casefold()]=sha(dest)
            index[mid]=RubyObject("RPG::MapInfo",{"@name":label,"@parent_id":0,
                "@order":max(m.attrs["@order"] for m in index.values())+1,
                "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for sprite in ("NPC_USUM_Olivia","NPC_USUM_Skull_Grunt_Woman","NPC_USUM_Skull_Grunt_Man","NPC_DPP_Looker"):
            require((game/f"Graphics/Characters/{sprite}.png").is_file(),f"missing Diglett character {sprite}")
        for tag,leg in dig_legs.items():
            (data/f"alola-primary-v01-diglett-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_diglett_route9.rb","alola_primary_v01_diglett_route9_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        dig=runner/"blue-alola-primary-diglett-route9-profile"
        for subdir in ("appdata","local","home","saves"):
            (dig/subdir).mkdir(parents=True)
        dig_save=dig/"saves"/dim_save.name
        shutil.copyfile(dim_save,dig_save)
        require(sha(dig_save)==dim_sha,"Diglett needs authenticated Burnet scene")
        dig_env=dict(env,APPDATA=str(dig/"appdata"),LOCALAPPDATA=str(dig/"local"),
                     USERPROFILE=str(dig/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(dig))
        dig_mark="ALOLA_PRIMARY_V01_DIGLETT_HAU_DOUBLE_ROUTE9_NATIVE_OK"
        dig_cold="ALOLA_PRIMARY_V01_DIGLETT_HAU_DOUBLE_ROUTE9_REOPEN_OK"
        boot(game,dig,"diglett_route9_v01",f"{nonce},{dig_mark},6018,8",dig_env,1,timeout=455)
        dig_sha=sha(dig_save)
        require(dig_sha!=dim_sha and list((dig/"saves").iterdir())==[dig_save],
                "Diglett, Hau or Looker result missing")
        boot(game,dig,"diglett_route9_v01_cold",f"{nonce},{dig_cold},6018,8",dig_env,1,timeout=180)
        require(sha(dig_save)==dig_sha and sha(dim_save)==dim_sha,
                "Diglett altered earlier Lab save")
        print(dig_mark,flush=True)
        print(dig_cold,flush=True)
        r9_path=data/"Map6018.rxdata"
        konikoni_maps,konikoni_legs=mount_konikoni_shop(r9_path.read_bytes(),
            (maps_root/"konikoni_usum_v01.json").read_bytes(),(maps_root/"olivia_jewellery_usum_v01.json").read_bytes(),
            reg,tiles[route_slot],tiles[home_slot],index,snap(data))
        r9_path.write_bytes(konikoni_maps[6018])
        issued[r9_path.name.casefold()]=sha(r9_path)
        for mid,label in ((6005,b"[Alola QA] Konikoni"),(6100,b"[Alola QA] Joalheria de Olivia")):
            dest=data/f"Map{mid}.rxdata"
            with dest.open("xb") as out:
                out.write(konikoni_maps[mid])
            issued[dest.name.casefold()]=sha(dest)
            index[mid]=RubyObject("RPG::MapInfo",{"@name":label,"@parent_id":0,
                "@order":max(m.attrs["@order"] for m in index.values())+1,
                "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        require((game/"Graphics/Characters/Followers/PROBOPASS.png").is_file(),"missing stock Probopass sprite")
        for tag,leg in konikoni_legs.items():
            (data/f"alola-primary-v01-konikoni-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_konikoni_shop.rb","alola_primary_v01_konikoni_shop_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        konikoni=runner/"blue-alola-primary-konikoni-shop-profile"
        for subdir in ("appdata","local","home","saves"):
            (konikoni/subdir).mkdir(parents=True)
        konikoni_save=konikoni/"saves"/dig_save.name
        shutil.copyfile(dig_save,konikoni_save)
        require(sha(konikoni_save)==dig_sha,"Konikoni requires an authentic Looker checkpoint")
        konikoni_env=dict(env,APPDATA=str(konikoni/"appdata"),LOCALAPPDATA=str(konikoni/"local"),
                          USERPROFILE=str(konikoni/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(konikoni))
        konikoni_mark="ALOLA_PRIMARY_V01_PROBOPASS_OLIVIA_LETTER_NATIVE_OK"
        konikoni_cold="ALOLA_PRIMARY_V01_PROBOPASS_OLIVIA_LETTER_REOPEN_OK"
        boot(game,konikoni,"konikoni_shop_v01",f"{nonce},{konikoni_mark},6100,3",konikoni_env,1,timeout=275)
        konikoni_sha=sha(konikoni_save)
        require(konikoni_sha!=dig_sha and list((konikoni/"saves").iterdir())==[konikoni_save],
                "Probopass letter/reward did not save")
        boot(game,konikoni,"konikoni_shop_v01_cold",f"{nonce},{konikoni_cold},6100,3",konikoni_env,1,timeout=210)
        require(sha(konikoni_save)==konikoni_sha and sha(dig_save)==dig_sha,
                "Konikoni changed earlier Route 9 save")
        print(konikoni_mark,flush=True)
        print(konikoni_cold,flush=True)
        life_maps,life_legs=mount_life_corridor(r9_path.read_bytes(),
            {i:(maps_root/p).read_bytes() for i,p in (
                (6051,"memorial_hill_usum_v01.json"),(6052,"akala_outskirts_usum_v01.json"),(6053,"ruins_life_usum_v01.json"))},
            reg,tiles[route_slot],index,snap(data))
        r9_path.write_bytes(life_maps[6018])
        issued[r9_path.name.casefold()]=sha(r9_path)
        for mid,label in ((6051,b"[Alola QA] Memorial Hill"),(6052,b"[Alola QA] Akala Outskirts"),(6053,b"[Alola QA] Ruinas da Vida")):
            dest=data/f"Map{mid}.rxdata"
            with dest.open("xb") as out:
                out.write(life_maps[mid])
            issued[dest.name.casefold()]=sha(dest)
            index[mid]=RubyObject("RPG::MapInfo",{"@name":label,"@parent_id":0,
                "@order":max(m.attrs["@order"] for m in index.values())+1,
                "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        art=(game/"Graphics/Trainers/ALOLAN_USUM_SKULL_GRUNT_WOMAN.png").read_bytes()
        with (game/"Graphics/Trainers/ALOLA_V01_PLUMERIA_QA.png").open("xb") as out:
            out.write(art)
        for tag,leg in life_legs.items():
            (data/f"alola-primary-v01-life-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_life_corridor.rb","alola_primary_v01_life_corridor_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        life=runner/"blue-alola-primary-life-corridor-profile"
        for subdir in ("appdata","local","home","saves"):
            (life/subdir).mkdir(parents=True)
        life_save=life/"saves"/konikoni_save.name
        shutil.copyfile(konikoni_save,life_save)
        require(sha(life_save)==konikoni_sha,"Memorial Hill needs the authenticated Olivia letter")
        life_env=dict(env,APPDATA=str(life/"appdata"),LOCALAPPDATA=str(life/"local"),
                      USERPROFILE=str(life/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(life))
        life_mark="ALOLA_PRIMARY_V01_MEMORIAL_PLUMERIA_LIFE_NATIVE_OK"
        life_cold="ALOLA_PRIMARY_V01_MEMORIAL_PLUMERIA_LIFE_REOPEN_OK"
        boot(game,life,"life_corridor_v01",f"{nonce},{life_mark},6053,8",life_env,1,timeout=530)
        life_sha=sha(life_save)
        require(life_sha!=konikoni_sha and list((life/"saves").iterdir())==[life_save],
                "Memorial Hill or Plumeria did not authenticate the exterior Ruins arrival")
        boot(game,life,"life_corridor_v01_cold",f"{nonce},{life_cold},6053,8",life_env,1,timeout=220)
        require(sha(life_save)==life_sha and sha(konikoni_save)==konikoni_sha,"Memorial altered the earlier letter save")
        print(life_mark,flush=True)
        print(life_cold,flush=True)
        for name in ("alola_primary_v01_olivia_grand_trial.rb","alola_primary_v01_olivia_grand_trial_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        olivia=runner/"blue-alola-primary-olivia-grand-trial-profile"
        for subdir in ("appdata","local","home","saves"):
            (olivia/subdir).mkdir(parents=True)
        olivia_save=olivia/"saves"/life_save.name
        shutil.copyfile(life_save,olivia_save)
        require(sha(olivia_save)==life_sha,"Olivia grand trial requires authentic Akala encounter chain")
        olivia_env=dict(env,APPDATA=str(olivia/"appdata"),LOCALAPPDATA=str(olivia/"local"),
                        USERPROFILE=str(olivia/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(olivia))
        olivia_mark="ALOLA_PRIMARY_V01_OLIVIA_ROCKIUM_NATIVE_OK"
        olivia_cold="ALOLA_PRIMARY_V01_OLIVIA_ROCKIUM_REOPEN_OK"
        boot(game,olivia,"olivia_grand_trial_v01",f"{nonce},{olivia_mark},6053,8",olivia_env,1,timeout=430)
        olivia_sha=sha(olivia_save)
        require(olivia_sha!=life_sha and list((olivia/"saves").iterdir())==[olivia_save],
                "Olivia victory, Rockium Z and Akala stamp receipt absent")
        boot(game,olivia,"olivia_grand_trial_v01_cold",f"{nonce},{olivia_cold},6053,8",olivia_env,1,timeout=160)
        require(sha(olivia_save)==olivia_sha and sha(life_save)==life_sha,"Olivia altered earlier Ruins save")
        print(olivia_mark,flush=True)
        print(olivia_cold,flush=True)
        for name in ("alola_primary_v01_charizard_glide.rb","alola_primary_v01_charizard_glide_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        glide=runner/"blue-alola-primary-charizard-glide-profile"
        for subdir in ("appdata","local","home","saves"):
            (glide/subdir).mkdir(parents=True)
        glide_save=glide/"saves"/olivia_save.name
        shutil.copyfile(olivia_save,glide_save)
        require(sha(glide_save)==olivia_sha,"Glide fixture requires authentic Olivia result and Kiawe ride receipt")
        glide_env=dict(env,APPDATA=str(glide/"appdata"),LOCALAPPDATA=str(glide/"local"),
                       USERPROFILE=str(glide/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(glide))
        glide_mark="ALOLA_PRIMARY_V01_CHARIZARD_GLIDE_NATIVE_OK"
        glide_cold="ALOLA_PRIMARY_V01_CHARIZARD_GLIDE_REOPEN_OK"
        boot(game,glide,"charizard_glide_v01",f"{nonce},{glide_mark},6002,12",glide_env,1,timeout=230)
        glide_sha=sha(glide_save)
        require(glide_sha!=olivia_sha and list((glide/"saves").iterdir())==[glide_save],
                "Charizard Glide did not preserve the verified Heahea arrival")
        boot(game,glide,"charizard_glide_v01_cold",f"{nonce},{glide_cold},6002,12",glide_env,1,timeout=130)
        require(sha(glide_save)==glide_sha and sha(olivia_save)==olivia_sha,"Charizard altered earlier Ruins profile")
        print(glide_mark,flush=True)
        print(glide_cold,flush=True)
        mansion_slots=[i for i,t in enumerate(tiles) if t is not None and getattr(t,"attrs",{}).get("@tileset_name")==b"Mansion interior"]
        require(len(mansion_slots)==1 and sha256(atlas(mansion_slots[0])).hexdigest()==HANO_MANSION_ATLAS,
                "Hano Mansion interior atlas differs from the approved artwork")
        hano_maps,hano_legs=mount_hano_resort(lab_city.read_bytes(),
            {i:(maps_root/p).read_bytes() for i,p in (
                (6054,"hano_resort_usum_v01.json"),(6055,"hano_beach_usum_v01.json"),(6101,"hano_lobby_usum_v01.json"))},
            reg,tiles[route_slot],tiles[mansion_slots[0]],index,snap(data))
        lab_city.write_bytes(hano_maps[6002])
        issued[lab_city.name.casefold()]=sha(lab_city)
        for mid,label in ((6054,b"[Alola QA] Hano Grand Resort"),(6055,b"[Alola QA] Hano Beach"),(6101,b"[Alola QA] Hano lobby")):
            dest=data/f"Map{mid}.rxdata"
            with dest.open("xb") as out:
                out.write(hano_maps[mid])
            issued[dest.name.casefold()]=sha(dest)
            index[mid]=RubyObject("RPG::MapInfo",{"@name":label,"@parent_id":0,
                "@order":max(m.attrs["@order"] for m in index.values())+1,
                "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        require((game/"Graphics/Characters/NPC_USUM_Aether_Foundation_Employee_Man.png").is_file(),"missing Faba QA fallback")
        for tag,leg in hano_legs.items():
            (data/f"alola-primary-v01-hano-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_hano_resort.rb","alola_primary_v01_hano_resort_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        hano=runner/"blue-alola-primary-hano-resort-profile"
        for subdir in ("appdata","local","home","saves"):
            (hano/subdir).mkdir(parents=True)
        hano_save=hano/"saves"/glide_save.name
        shutil.copyfile(glide_save,hano_save)
        require(sha(hano_save)==glide_sha,"Faba needs authentic Heahea after Olivia")
        hano_env=dict(env,APPDATA=str(hano/"appdata"),LOCALAPPDATA=str(hano/"local"),
                      USERPROFILE=str(hano/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(hano))
        hano_mark="ALOLA_PRIMARY_V01_HANO_FABA_NATIVE_OK"
        hano_cold="ALOLA_PRIMARY_V01_HANO_FABA_REOPEN_OK"
        boot(game,hano,"hano_resort_v01",f"{nonce},{hano_mark},6101,4",hano_env,1,timeout=420)
        hano_sha=sha(hano_save)
        require(hano_sha!=glide_sha and list((hano/"saves").iterdir())==[hano_save],
                "Faba invitation did not persist after approved hotel entry")
        boot(game,hano,"hano_resort_v01_cold",f"{nonce},{hano_cold},6101,4",hano_env,1,timeout=190)
        require(sha(hano_save)==hano_sha and sha(glide_save)==glide_sha,"Hano altered earlier Heahea flight save")
        print(hano_mark,flush=True)
        print(hano_cold,flush=True)
        aether_maps,aether_legs=mount_aether_visit((maps_root/"aether_first_visit_usum_v01.json").read_bytes(),
                                                  reg,tiles[home_slot],index,snap(data))
        for mid,label in ((6088,b"[Alola QA] Aether docks"),(6089,b"[Alola QA] Aether conservation")):
            dest=data/f"Map{mid}.rxdata"
            with dest.open("xb") as out:
                out.write(aether_maps[mid])
            issued[dest.name.casefold()]=sha(dest)
            index[mid]=RubyObject("RPG::MapInfo",{"@name":label,"@parent_id":0,
                "@order":max(m.attrs["@order"] for m in index.values())+1,
                "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        require((game/"Graphics/Characters/NPC_USUM_Aether_Foundation_Employee_Woman.png").is_file(),
                "Aether Wicke/Lusamine sprite fallback missing")
        for tag,leg in aether_legs.items():
            (data/f"alola-primary-v01-aether-first-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_aether_visit.rb","alola_primary_v01_aether_visit_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        aether=runner/"blue-alola-primary-aether-first-visit-profile"
        for subdir in ("appdata","local","home","saves"):
            (aether/subdir).mkdir(parents=True)
        aether_save=aether/"saves"/hano_save.name
        shutil.copyfile(hano_save,aether_save)
        require(sha(aether_save)==hano_sha,"the first Aether ferry needs a genuine Hano invitation")
        aether_env=dict(env,APPDATA=str(aether/"appdata"),LOCALAPPDATA=str(aether/"local"),
                        USERPROFILE=str(aether/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(aether))
        aether_mark="ALOLA_PRIMARY_V01_AETHER_FIRST_VISIT_NATIVE_OK"
        aether_cold="ALOLA_PRIMARY_V01_AETHER_FIRST_VISIT_REOPEN_OK"
        boot(game,aether,"aether_visit_v01",f"{nonce},{aether_mark},6089,7",aether_env,1,timeout=310)
        aether_sha=sha(aether_save)
        require(aether_sha!=hano_sha and list((aether/"saves").iterdir())==[aether_save],
                "the first Lusamine greeting did not persist")
        boot(game,aether,"aether_visit_v01_cold",f"{nonce},{aether_cold},6089,7",aether_env,1,timeout=210)
        require(sha(aether_save)==aether_sha and sha(hano_save)==hano_sha,
                "the first Aether visit altered the earlier Hano save")
        print(aether_mark,flush=True)
        print(aether_cold,flush=True)
        dock_path=data/"Map6088.rxdata"
        conservation_path=data/"Map6089.rxdata"
        farewell_map,wicke_steps,hall_exit=mount_first_nihilego(dock_path.read_bytes(),
            conservation_path.read_bytes(),tiles[home_slot])
        dock_path.write_bytes(farewell_map)
        issued[dock_path.name.casefold()]=sha(dock_path)
        for tag,leg in (("wicke",wicke_steps),("hall-exit",hall_exit)):
            (data/f"alola-primary-v01-nihilego-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_first_nihilego.rb","alola_primary_v01_first_nihilego_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        nihilego=runner/"blue-alola-primary-aether-nihilego-profile"
        for subdir in ("appdata","local","home","saves"):
            (nihilego/subdir).mkdir(parents=True)
        nihilego_save=nihilego/"saves"/aether_save.name
        shutil.copyfile(aether_save,nihilego_save)
        require(sha(nihilego_save)==aether_sha,"first Nihilego requires Lusamine's authentic garden greeting")
        nihilego_env=dict(env,APPDATA=str(nihilego/"appdata"),LOCALAPPDATA=str(nihilego/"local"),
                          USERPROFILE=str(nihilego/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(nihilego))
        nihilego_mark="ALOLA_PRIMARY_V01_NIHILEGO_FIRST_NATIVE_OK"
        nihilego_cold="ALOLA_PRIMARY_V01_NIHILEGO_FIRST_REOPEN_OK"
        boot(game,nihilego,"first_nihilego_v01",f"{nonce},{nihilego_mark},6088,8",nihilego_env,1,timeout=435)
        nihilego_sha=sha(nihilego_save)
        require(nihilego_sha!=aether_sha and list((nihilego/"saves").iterdir())==[nihilego_save],
                "Aether defense or Psychic reward missing")
        boot(game,nihilego,"first_nihilego_v01_cold",f"{nonce},{nihilego_cold},6088,8",nihilego_env,1,timeout=145)
        require(sha(nihilego_save)==nihilego_sha and sha(aether_save)==aether_sha,
                "Nihilego changed earlier Hano/Aether saves")
        print(nihilego_mark,flush=True)
        print(nihilego_cold,flush=True)
        malie_maps,malie_legs=mount_ulaula_arrival(
            {i:(maps_root/p).read_bytes() for i,p in (
                (6006,"malie_city_usum_v01.json"),(6057,"malie_garden_usum_v01.json"),(6058,"outer_cape_usum_v01.json"))},
            reg,tiles[route_slot],index,snap(data))
        for mid,label in ((6006,b"[Alola QA] Malie"),(6057,b"[Alola QA] Malie Garden"),(6058,b"[Alola QA] Outer Cape")):
            dest=data/f"Map{mid}.rxdata"
            with dest.open("xb") as out:
                out.write(malie_maps[mid])
            issued[dest.name.casefold()]=sha(dest)
            index[mid]=RubyObject("RPG::MapInfo",{"@name":label,"@parent_id":0,
                "@order":max(m.attrs["@order"] for m in index.values())+1,
                "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,leg in malie_legs.items():
            (data/f"alola-primary-v01-ulaula-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_ulaula_arrival.rb","alola_primary_v01_ulaula_arrival_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        malie=runner/"blue-alola-primary-ulaula-arrival-profile"
        for subdir in ("appdata","local","home","saves"):
            (malie/subdir).mkdir(parents=True)
        malie_save=malie/"saves"/nihilego_save.name
        shutil.copyfile(nihilego_save,malie_save)
        require(sha(malie_save)==nihilego_sha,"Malie ferry requires authenticated Wicke and Nihilego")
        malie_env=dict(env,APPDATA=str(malie/"appdata"),LOCALAPPDATA=str(malie/"local"),
                        USERPROFILE=str(malie/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(malie))
        malie_mark="ALOLA_PRIMARY_V01_MALIE_HAU_ULAULA_NATIVE_OK"
        malie_cold="ALOLA_PRIMARY_V01_MALIE_HAU_ULAULA_REOPEN_OK"
        boot(game,malie,"ulaula_arrival_v01",f"{nonce},{malie_mark},6057,6",malie_env,1,timeout=510)
        malie_sha=sha(malie_save)
        require(malie_sha!=nihilego_sha and list((malie/"saves").iterdir())==[malie_save],
                "Malie ferry, Hau or garden route receipt missing")
        boot(game,malie,"ulaula_arrival_v01_cold",f"{nonce},{malie_cold},6057,6",malie_env,1,timeout=330)
        require(sha(malie_save)==malie_sha and sha(nihilego_save)==nihilego_sha,"Malie altered earlier Aether save")
        print(malie_mark,flush=True)
        print(malie_cold,flush=True)
        malie_city=data/"Map6006.rxdata"
        library_maps,library_legs=mount_malie_library(malie_city.read_bytes(),
            (maps_root/"malie_library_usum_v01.json").read_bytes(),reg,tiles[route_slot],tiles[home_slot],index,snap(data))
        malie_city.write_bytes(library_maps[6006])
        issued[malie_city.name.casefold()]=sha(malie_city)
        library_path=data/"Map6102.rxdata"
        with library_path.open("xb") as out:
            out.write(library_maps[6102])
        issued[library_path.name.casefold()]=sha(library_path)
        index[6102]=RubyObject("RPG::MapInfo",{"@name":b"[Alola QA] Biblioteca de Malie","@parent_id":0,
            "@order":max(m.attrs["@order"] for m in index.values())+1,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,leg in library_legs.items():
            (data/f"alola-primary-v01-malie-library-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_malie_library.rb","alola_primary_v01_malie_library_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        library=runner/"blue-alola-primary-malie-library-profile"
        for subdir in ("appdata","local","home","saves"):
            (library/subdir).mkdir(parents=True)
        library_save=library/"saves"/malie_save.name
        shutil.copyfile(malie_save,library_save)
        require(sha(library_save)==malie_sha,"library reading needs a genuine Malie Garden visit")
        library_env=dict(env,APPDATA=str(library/"appdata"),LOCALAPPDATA=str(library/"local"),
                         USERPROFILE=str(library/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(library))
        library_mark="ALOLA_PRIMARY_V01_MALIE_LIBRARY_ACEROLA_NATIVE_OK"
        library_cold="ALOLA_PRIMARY_V01_MALIE_LIBRARY_ACEROLA_REOPEN_OK"
        boot(game,library,"malie_library_v01",f"{nonce},{library_mark},6102,5",library_env,1,timeout=305)
        library_sha=sha(library_save)
        require(library_sha!=malie_sha and list((library/"saves").iterdir())==[library_save],
                "Malie folklore receipt was not persisted")
        boot(game,library,"malie_library_v01_cold",f"{nonce},{library_cold},6102,5",library_env,1,timeout=210)
        require(sha(library_save)==library_sha and sha(malie_save)==malie_sha,"library changed earlier Malie Garden save")
        print(library_mark,flush=True)
        print(library_cold,flush=True)
        hokulani_maps,hokulani_legs=mount_hokulani_bus(malie_city.read_bytes(),
            {i:(maps_root/p).read_bytes() for i,p in ((6019,"route10_usum_v01.json"),(6059,"mount_hokulani_usum_v01.json"))},
            reg,tiles[route_slot],index,snap(data))
        malie_city.write_bytes(hokulani_maps[6006])
        issued[malie_city.name.casefold()]=sha(malie_city)
        for mid,label in ((6019,b"[Alola QA] Rota 10"),(6059,b"[Alola QA] Monte Hokulani")):
            dest=data/f"Map{mid}.rxdata"
            with dest.open("xb") as out:
                out.write(hokulani_maps[mid])
            issued[dest.name.casefold()]=sha(dest)
            index[mid]=RubyObject("RPG::MapInfo",{"@name":label,"@parent_id":0,
                "@order":max(m.attrs["@order"] for m in index.values())+1,
                "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,leg in hokulani_legs.items():
            (data/f"alola-primary-v01-hokulani-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_hokulani_bus.rb","alola_primary_v01_hokulani_bus_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        hokulani=runner/"blue-alola-primary-hokulani-bus-profile"
        for subdir in ("appdata","local","home","saves"):
            (hokulani/subdir).mkdir(parents=True)
        hokulani_save=hokulani/"saves"/library_save.name
        shutil.copyfile(library_save,hokulani_save)
        require(sha(hokulani_save)==library_sha,"Hokulani needs the genuine Library/Kukui handoff")
        hokulani_env=dict(env,APPDATA=str(hokulani/"appdata"),LOCALAPPDATA=str(hokulani/"local"),
                          USERPROFILE=str(hokulani/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(hokulani))
        hokulani_mark="ALOLA_PRIMARY_V01_HOKULANI_BUS_MOLAYNE_NATIVE_OK"
        hokulani_cold="ALOLA_PRIMARY_V01_HOKULANI_BUS_MOLAYNE_REOPEN_OK"
        boot(game,hokulani,"hokulani_bus_v01",f"{nonce},{hokulani_mark},6059,7",hokulani_env,1,timeout=515)
        hokulani_sha=sha(hokulani_save)
        require(hokulani_sha!=library_sha and list((hokulani/"saves").iterdir())==[hokulani_save],
                "Hokulani bus and Steelium Z receipt missing")
        boot(game,hokulani,"hokulani_bus_v01_cold",f"{nonce},{hokulani_cold},6059,7",hokulani_env,1,timeout=200)
        require(sha(hokulani_save)==hokulani_sha and sha(library_save)==library_sha,"Hokulani touched earlier Library save")
        print(hokulani_mark,flush=True)
        print(hokulani_cold,flush=True)
        summit_path=data/"Map6059.rxdata"
        observ_maps,observ_legs=mount_hokulani_obs(summit_path.read_bytes(),
            (maps_root/"hokulani_observatory_usum_v01.json").read_bytes(),reg,
            tiles[route_slot],tiles[home_slot],index,snap(data))
        summit_path.write_bytes(observ_maps[6059])
        issued[summit_path.name.casefold()]=sha(summit_path)
        observ_path=data/"Map6060.rxdata"
        with observ_path.open("xb") as out:
            out.write(observ_maps[6060])
        issued[observ_path.name.casefold()]=sha(observ_path)
        index[6060]=RubyObject("RPG::MapInfo",{"@name":b"[Alola QA] Observatorio Hokulani","@parent_id":0,
            "@order":max(m.attrs["@order"] for m in index.values())+1,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        require((game/"Graphics/Characters/Followers/CHARJABUG.png").is_file(),"missing pinned Charjabug sprite")
        for tag,leg in observ_legs.items():
            (data/f"alola-primary-v01-hokulani-obs-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_hokulani_observatory.rb","alola_primary_v01_hokulani_observatory_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        observ=runner/"blue-alola-primary-hokulani-observatory-profile"
        for subdir in ("appdata","local","home","saves"):
            (observ/subdir).mkdir(parents=True)
        observ_save=observ/"saves"/hokulani_save.name
        shutil.copyfile(hokulani_save,observ_save)
        require(sha(observ_save)==hokulani_sha,"Hokulani Observatory needs the authentic Steelium Z checkpoint")
        observ_env=dict(env,APPDATA=str(observ/"appdata"),LOCALAPPDATA=str(observ/"local"),
                        USERPROFILE=str(observ/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(observ))
        observ_mark="ALOLA_PRIMARY_V01_HOKULANI_CHARJABUG_FOUND_NATIVE_OK"
        observ_cold="ALOLA_PRIMARY_V01_HOKULANI_CHARJABUG_FOUND_REOPEN_OK"
        boot(game,observ,"hokulani_observatory_v01",f"{nonce},{observ_mark},6060,9",observ_env,1,timeout=405)
        observ_sha=sha(observ_save)
        require(observ_sha!=hokulani_sha and list((observ/"saves").iterdir())==[observ_save],
                "Hokulani Charjabug search or authentic trial room not saved")
        boot(game,observ,"hokulani_observatory_v01_cold",f"{nonce},{observ_cold},6060,9",observ_env,1,timeout=160)
        require(sha(observ_save)==observ_sha and sha(hokulani_save)==hokulani_sha,"Observatory changed earlier summit save")
        print(observ_mark,flush=True)
        print(observ_cold,flush=True)
        sophocles_map,sophocles_legs=mount_sophocles_trial(observ_path.read_bytes(),tiles[home_slot])
        observ_path.write_bytes(sophocles_map)
        issued[observ_path.name.casefold()]=sha(observ_path)
        for tag,leg in sophocles_legs.items():
            (data/f"alola-primary-v01-sophocles-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_charjabug_roller.rb","alola_primary_v01_sophocles_trial.rb","alola_primary_v01_sophocles_trial_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        sophocles=runner/"blue-alola-primary-sophocles-trial-profile"
        for subdir in ("appdata","local","home","saves"):
            (sophocles/subdir).mkdir(parents=True)
        sophocles_save=sophocles/"saves"/observ_save.name
        shutil.copyfile(observ_save,sophocles_save)
        require(sha(sophocles_save)==observ_sha,"Sophocles needs authentic collected Charjabug and Observatory door")
        sophocles_env=dict(env,APPDATA=str(sophocles/"appdata"),LOCALAPPDATA=str(sophocles/"local"),
                          USERPROFILE=str(sophocles/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(sophocles))
        sophocles_mark="ALOLA_PRIMARY_V01_SOPHOCLES_ROLLER_TOGEDEMARU_NATIVE_OK"
        sophocles_cold="ALOLA_PRIMARY_V01_SOPHOCLES_ROLLER_TOGEDEMARU_REOPEN_OK"
        boot(game,sophocles,"sophocles_trial_v01",f"{nonce},{sophocles_mark},6060,10",sophocles_env,1,timeout=525)
        sophocles_sha=sha(sophocles_save)
        require(sophocles_sha!=observ_sha and list((sophocles/"saves").iterdir())==[sophocles_save],
                "Sophocles mask or native trial result missing")
        boot(game,sophocles,"sophocles_trial_v01_cold",f"{nonce},{sophocles_cold},6060,10",sophocles_env,1,timeout=180)
        require(sha(sophocles_save)==sophocles_sha and sha(observ_save)==observ_sha,
                "Sophocles altered earlier Charjabug profile")
        print(sophocles_mark,flush=True)
        print(sophocles_cold,flush=True)
        garden_path=data/"Map6057.rxdata"
        guzma_map,guzma_paths=mount_malie_guzma(garden_path.read_bytes(),malie_city.read_bytes(),
            (data/"Map6019.rxdata").read_bytes(),summit_path.read_bytes(),observ_path.read_bytes(),tiles[route_slot],tiles[home_slot])
        garden_path.write_bytes(guzma_map)
        issued[garden_path.name.casefold()]=sha(garden_path)
        for tag,(mid,leg) in guzma_paths.items():
            (data/f"alola-primary-v01-guzma-{tag}.csv").write_text(
                "\n".join(",".join(map(str,[mid,*row])) for row in leg)+"\n",encoding="ascii")
        for kind,asset in (("Characters","NPC_USUM_Guzma"),("Trainers","ALOLAN_USUM_GUZMA")):
            require((game/"Graphics"/kind/(asset+".png")).is_file(),"original regional Guzma asset missing")
        for name in ("alola_primary_v01_malie_guzma.rb","alola_primary_v01_malie_guzma_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        guzma=runner/"blue-alola-primary-malie-guzma-profile"
        for subdir in ("appdata","local","home","saves"):
            (guzma/subdir).mkdir(parents=True)
        guzma_save=guzma/"saves"/sophocles_save.name
        shutil.copyfile(sophocles_save,guzma_save)
        require(sha(guzma_save)==sophocles_sha,"Guzma needs authentic Sophocles victory and mask")
        guzma_env=dict(env,APPDATA=str(guzma/"appdata"),LOCALAPPDATA=str(guzma/"local"),
                       USERPROFILE=str(guzma/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(guzma))
        guzma_mark="ALOLA_PRIMARY_V01_MALIE_GUZMA_MASK_NATIVE_OK"
        guzma_cold="ALOLA_PRIMARY_V01_MALIE_GUZMA_MASK_REOPEN_OK"
        boot(game,guzma,"malie_guzma_v01",f"{nonce},{guzma_mark},6057,8",guzma_env,1,timeout=525)
        guzma_sha=sha(guzma_save)
        require(guzma_sha!=sophocles_sha and list((guzma/"saves").iterdir())==[guzma_save],
                "Guzma victory, mask return, or starter crystal not saved")
        boot(game,guzma,"malie_guzma_v01_cold",f"{nonce},{guzma_cold},6057,8",guzma_env,1,timeout=150)
        require(sha(guzma_save)==guzma_sha and sha(sophocles_save)==sophocles_sha,
                "Guzma modified earlier Hokulani proof")
        print(guzma_mark,flush=True)
        print(guzma_cold,flush=True)
        eleven_maps,eleven_paths,eleven_grass=mount_route11((maps_root/"route11_usum_v01.json").read_bytes(),
            malie_city.read_bytes(),garden_path.read_bytes(),reg,tiles[route_slot],index,snap(data))
        malie_city.write_bytes(eleven_maps[6006])
        issued[malie_city.name.casefold()]=sha(malie_city)
        eleven_path=data/"Map6020.rxdata"
        with eleven_path.open("xb") as out:
            out.write(eleven_maps[6020])
        issued[eleven_path.name.casefold()]=sha(eleven_path)
        index[6020]=RubyObject("RPG::MapInfo",{"@name":b"[Alola QA] Rota 11","@parent_id":0,
            "@order":max(m.attrs["@order"] for m in index.values())+1,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,(mid,leg) in eleven_paths.items():
            (data/f"alola-primary-v01-route11-{tag}.csv").write_text(
                "\n".join(",".join(map(str,[mid,*row])) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_route11.rb","alola_primary_v01_route11_wild.rb","alola_primary_v01_route11_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        eleven=runner/"blue-alola-primary-route11-profile"
        for subdir in ("appdata","local","home","saves"):
            (eleven/subdir).mkdir(parents=True)
        eleven_save=eleven/"saves"/guzma_save.name
        shutil.copyfile(guzma_save,eleven_save)
        require(sha(eleven_save)==guzma_sha,"Route 11 needs authentic Malie victory")
        eleven_env=dict(env,APPDATA=str(eleven/"appdata"),LOCALAPPDATA=str(eleven/"local"),
                        USERPROFILE=str(eleven/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(eleven))
        eleven_mark="ALOLA_PRIMARY_V01_ROUTE11_TRAINERS_PICKUPS_NATIVE_OK"
        eleven_cold="ALOLA_PRIMARY_V01_ROUTE11_TRAINERS_PICKUPS_REOPEN_OK"
        boot(game,eleven,"route11_v01",f"{nonce},{eleven_mark},6020,15",eleven_env,1,timeout=605)
        eleven_sha=sha(eleven_save)
        require(eleven_sha!=guzma_sha and list((eleven/"saves").iterdir())==[eleven_save],
                "Route 11 guide, trainer and item receipts not persisted")
        boot(game,eleven,"route11_v01_cold",f"{nonce},{eleven_cold},6020,15",eleven_env,1,timeout=220)
        require(sha(eleven_save)==eleven_sha and sha(guzma_save)==guzma_sha,
                "Route 11 changed prior Malie save")
        print(f"Route 11 grass={len(eleven_grass)}")
        print(eleven_mark,flush=True)
        print(eleven_cold,flush=True)
        twelve_maps,twelve_paths=mount_mudsdale((maps_root/"route12_usum_v01.json").read_bytes(),
            eleven_path.read_bytes(),reg,tiles[route_slot],index,snap(data))
        eleven_path.write_bytes(twelve_maps[6020])
        issued[eleven_path.name.casefold()]=sha(eleven_path)
        twelve_path=data/"Map6021.rxdata"
        with twelve_path.open("xb") as out:
            out.write(twelve_maps[6021])
        issued[twelve_path.name.casefold()]=sha(twelve_path)
        index[6021]=RubyObject("RPG::MapInfo",{"@name":b"[Alola QA] Rota 12","@parent_id":0,
            "@order":max(m.attrs["@order"] for m in index.values())+1,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,(mid,leg) in twelve_paths.items():
            (data/f"alola-primary-v01-mudsdale-{tag}.csv").write_text(
                "\n".join(",".join(map(str,[mid,*row])) for row in leg)+"\n",encoding="ascii")
        for asset in ("NPC_USUM_HAPU","Followers/MUDSDALE"):
            require((game/"Graphics/Characters"/(asset+".png")).is_file(),"Hapu or Mudsdale sprite absent")
        for name in ("alola_primary_v01_mudsdale.rb","alola_primary_v01_mudsdale_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        twelve=runner/"blue-alola-primary-mudsdale-profile"
        for subdir in ("appdata","local","home","saves"):
            (twelve/subdir).mkdir(parents=True)
        twelve_save=twelve/"saves"/eleven_save.name
        shutil.copyfile(eleven_save,twelve_save)
        require(sha(twelve_save)==eleven_sha,"Route 12 needs the authentic Route 11 gate")
        twelve_env=dict(env,APPDATA=str(twelve/"appdata"),LOCALAPPDATA=str(twelve/"local"),
                        USERPROFILE=str(twelve/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(twelve))
        twelve_mark="ALOLA_PRIMARY_V01_ROUTE12_HAPU_GALLOP_NATIVE_OK"
        twelve_cold="ALOLA_PRIMARY_V01_ROUTE12_HAPU_GALLOP_REOPEN_OK"
        boot(game,twelve,"mudsdale_v01",f"{nonce},{twelve_mark},6021,2",twelve_env,1,timeout=375)
        twelve_sha=sha(twelve_save)
        require(twelve_sha!=eleven_sha and list((twelve/"saves").iterdir())==[twelve_save],
                "Mudsdale license receipt not persisted")
        boot(game,twelve,"mudsdale_v01_cold",f"{nonce},{twelve_cold},6021,2",twelve_env,1,timeout=310)
        require(sha(twelve_save)==twelve_sha and sha(eleven_save)==eleven_sha,
                "Mudsdale changed prior Route 11 proof")
        print(twelve_mark,flush=True)
        print(twelve_cold,flush=True)
        thirteen_maps,thirteen_paths=mount_route13((maps_root/"route13_usum_v01.json").read_bytes(),
            twelve_path.read_bytes(),reg,tiles[route_slot],index,snap(data))
        twelve_path.write_bytes(thirteen_maps[6021])
        issued[twelve_path.name.casefold()]=sha(twelve_path)
        thirteen_path=data/"Map6022.rxdata"
        with thirteen_path.open("xb") as out:
            out.write(thirteen_maps[6022])
        issued[thirteen_path.name.casefold()]=sha(thirteen_path)
        index[6022]=RubyObject("RPG::MapInfo",{"@name":b"[Alola QA] Rota 13","@parent_id":0,
            "@order":max(m.attrs["@order"] for m in index.values())+1,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,leg in thirteen_paths.items():
            (data/f"alola-primary-v01-route13-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_route13.rb","alola_primary_v01_route13_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        thirteen=runner/"blue-alola-primary-route13-profile"
        for subdir in ("appdata","local","home","saves"):
            (thirteen/subdir).mkdir(parents=True)
        thirteen_save=thirteen/"saves"/twelve_save.name
        shutil.copyfile(twelve_save,thirteen_save)
        require(sha(thirteen_save)==twelve_sha,"Route 13 needs authentic Hapu and Mudsdale")
        thirteen_env=dict(env,APPDATA=str(thirteen/"appdata"),LOCALAPPDATA=str(thirteen/"local"),
                          USERPROFILE=str(thirteen/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(thirteen))
        thirteen_mark="ALOLA_PRIMARY_V01_ROUTE13_GLADION_HAU_NATIVE_OK"
        thirteen_cold="ALOLA_PRIMARY_V01_ROUTE13_GLADION_HAU_REOPEN_OK"
        boot(game,thirteen,"route13_v01",f"{nonce},{thirteen_mark},6022,7",thirteen_env,1,timeout=420)
        thirteen_sha=sha(thirteen_save)
        require(thirteen_sha!=twelve_sha and list((thirteen/"saves").iterdir())==[thirteen_save],
                "Cosmog warning and Hau gift did not persist")
        boot(game,thirteen,"route13_v01_cold",f"{nonce},{thirteen_cold},6022,7",thirteen_env,1,timeout=250)
        require(sha(thirteen_save)==thirteen_sha and sha(twelve_save)==twelve_sha,
                "Route 13 changed prior Hapu proof")
        print(thirteen_mark,flush=True)
        print(thirteen_cold,flush=True)
        tapu_maps,tapu_paths,tapu_grass=mount_tapu_village((maps_root/"tapu_village_usum_v01.json").read_bytes(),
            thirteen_path.read_bytes(),reg,tiles[route_slot],index,snap(data))
        thirteen_path.write_bytes(tapu_maps[6022])
        issued[thirteen_path.name.casefold()]=sha(thirteen_path)
        tapu_path=data/"Map6007.rxdata"
        with tapu_path.open("xb") as out:
            out.write(tapu_maps[6007])
        issued[tapu_path.name.casefold()]=sha(tapu_path)
        index[6007]=RubyObject("RPG::MapInfo",{"@name":b"[Alola QA] Tapu Village","@parent_id":0,
            "@order":max(m.attrs["@order"] for m in index.values())+1,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,leg in tapu_paths.items():
            (data/f"alola-primary-v01-tapu-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_tapu_village.rb","alola_primary_v01_tapu_village_native.rb","alola_primary_v01_tapu_wild.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        for kind,asset in (("Characters","NPC_USUM_Veteran_Man"),("Trainers","ALOLAN_USUM_VETERAN_MAN")):
            require((game/"Graphics"/kind/(asset+".png")).is_file(),"original Tapu veteran asset missing")
        tapu=runner/"blue-alola-primary-tapu-village-profile"
        for subdir in ("appdata","local","home","saves"):
            (tapu/subdir).mkdir(parents=True)
        tapu_save=tapu/"saves"/thirteen_save.name
        shutil.copyfile(thirteen_save,tapu_save)
        require(sha(tapu_save)==thirteen_sha,"Tapu Village needs authentic Cosmog warning")
        tapu_env=dict(env,APPDATA=str(tapu/"appdata"),LOCALAPPDATA=str(tapu/"local"),
                      USERPROFILE=str(tapu/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(tapu))
        tapu_mark="ALOLA_PRIMARY_V01_TAPU_RECON_ANGUS_NATIVE_OK"
        tapu_cold="ALOLA_PRIMARY_V01_TAPU_RECON_ANGUS_REOPEN_OK"
        boot(game,tapu,"tapu_village_v01",f"{nonce},{tapu_mark},6007,4",tapu_env,1,timeout=505)
        tapu_sha=sha(tapu_save)
        require(tapu_sha!=thirteen_sha and list((tapu/"saves").iterdir())==[tapu_save],
                "Tapu Recon or Angus reward did not persist")
        boot(game,tapu,"tapu_village_v01_cold",f"{nonce},{tapu_cold},6007,4",tapu_env,1,timeout=245)
        require(sha(tapu_save)==tapu_sha and sha(thirteen_save)==thirteen_sha,"Tapu changed earlier Route 13 proof")
        print(f"Tapu Village grass={len(tapu_grass)}")
        print(tapu_mark,flush=True)
        print(tapu_cold,flush=True)
        approach_maps,approach_paths=mount_aether_approach(
            {i:(maps_root/name).read_bytes() for i,name in ((6024,"route15_usum_v01.json"),(6067,"aether_house_exterior_usum_v01.json"))},
            tapu_path.read_bytes(),reg,tiles[route_slot],index,snap(data))
        tapu_path.write_bytes(approach_maps[6007])
        issued[tapu_path.name.casefold()]=sha(tapu_path)
        for mid,label in ((6024,b"[Alola QA] Rota 15"),(6067,b"[Alola QA] Aether House exterior")):
            target=data/f"Map{mid}.rxdata"
            with target.open("xb") as out:
                out.write(approach_maps[mid])
            issued[target.name.casefold()]=sha(target)
            index[mid]=RubyObject("RPG::MapInfo",{"@name":label,"@parent_id":0,
                "@order":max(m.attrs["@order"] for m in index.values())+1,
                "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,(mid,leg) in approach_paths.items():
            (data/f"alola-primary-v01-aether-approach-{tag}.csv").write_text(
                "\n".join(",".join(map(str,[mid,*row])) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_aether_approach.rb","alola_primary_v01_aether_approach_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        approach=runner/"blue-alola-primary-aether-approach-profile"
        for subdir in ("appdata","local","home","saves"):
            (approach/subdir).mkdir(parents=True)
        approach_save=approach/"saves"/tapu_save.name
        shutil.copyfile(tapu_save,approach_save)
        require(sha(approach_save)==tapu_sha,"Aether House needs authentic Tapu Village")
        approach_env=dict(env,APPDATA=str(approach/"appdata"),LOCALAPPDATA=str(approach/"local"),
                          USERPROFILE=str(approach/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(approach))
        approach_mark="ALOLA_PRIMARY_V01_AETHER_HOUSE_COURTYARD_NATIVE_OK"
        approach_cold="ALOLA_PRIMARY_V01_AETHER_HOUSE_COURTYARD_REOPEN_OK"
        boot(game,approach,"aether_approach_v01",f"{nonce},{approach_mark},6067,2",approach_env,1,timeout=330)
        approach_sha=sha(approach_save)
        require(approach_sha!=tapu_sha and list((approach/"saves").iterdir())==[approach_save],
                "Aether House courtyard did not persist")
        boot(game,approach,"aether_approach_v01_cold",f"{nonce},{approach_cold},6067,2",approach_env,1,timeout=280)
        require(sha(approach_save)==approach_sha and sha(tapu_save)==tapu_sha,"Aether courtyard modified Tapu proof")
        print(approach_mark,flush=True)
        print(approach_cold,flush=True)
        yard_path=data/"Map6067.rxdata"
        house_maps,house_paths=mount_aether_house((maps_root/"aether_house_interior_usum_v01.json").read_bytes(),
            yard_path.read_bytes(),reg,tiles[route_slot],tiles[home_slot],index,snap(data))
        yard_path.write_bytes(house_maps[6067])
        issued[yard_path.name.casefold()]=sha(yard_path)
        house_path=data/"Map6103.rxdata"
        with house_path.open("xb") as out:
            out.write(house_maps[6103])
        issued[house_path.name.casefold()]=sha(house_path)
        index[6103]=RubyObject("RPG::MapInfo",{"@name":b"[Alola QA] Aether House interior","@parent_id":6067,
            "@order":max(m.attrs["@order"] for m in index.values())+1,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,leg in house_paths.items():
            (data/f"alola-primary-v01-aether-house-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_aether_house.rb","alola_primary_v01_aether_house_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        for s in ("Followers/ORANGURU","NPC_B2W2_Preschooler_Boy","NPC 28"):
            require((game/"Graphics/Characters"/(s+".png")).is_file(),"Aether House character asset missing")
        house=runner/"blue-alola-primary-aether-house-profile"
        for subdir in ("appdata","local","home","saves"):
            (house/subdir).mkdir(parents=True)
        house_save=house/"saves"/approach_save.name
        shutil.copyfile(approach_save,house_save)
        require(sha(house_save)==approach_sha,"Aether House needs authentic courtyard")
        house_env=dict(env,APPDATA=str(house/"appdata"),LOCALAPPDATA=str(house/"local"),
                          USERPROFILE=str(house/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(house))
        house_mark="ALOLA_PRIMARY_V01_AETHER_HOUSE_HUNTER_ACEROLA_NATIVE_OK"
        house_cold="ALOLA_PRIMARY_V01_AETHER_HOUSE_HUNTER_ACEROLA_REOPEN_OK"
        boot(game,house,"aether_house_v01",f"{nonce},{house_mark},6103,7",house_env,1,timeout=455)
        house_sha=sha(house_save)
        require(house_sha!=approach_sha and list((house/"saves").iterdir())==[house_save],
                "Hunter and Acerola receipts not persisted")
        boot(game,house,"aether_house_v01_cold",f"{nonce},{house_cold},6103,7",house_env,1,timeout=235)
        require(sha(house_save)==house_sha and sha(approach_save)==approach_sha,"Aether House modified courtyard proof")
        print(house_mark,flush=True)
        print(house_cold,flush=True)
        aether_skull_map,aether_skull_paths=mount_aether_skull(yard_path.read_bytes(),tiles[route_slot])
        yard_path.write_bytes(aether_skull_map)
        issued[yard_path.name.casefold()]=sha(yard_path)
        for tag,leg in aether_skull_paths.items():
            (data/f"alola-primary-v01-aether-skull-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_aether_house_skull.rb","alola_primary_v01_aether_house_skull_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        aether_skull=runner/"blue-alola-primary-aether-skull-profile"
        for subdir in ("appdata","local","home","saves"):
            (aether_skull/subdir).mkdir(parents=True)
        aether_skull_save=aether_skull/"saves"/house_save.name
        shutil.copyfile(house_save,aether_skull_save)
        require(sha(aether_skull_save)==house_sha,"Aether rescue needs authentic Acerola handoff")
        aether_skull_env=dict(env,APPDATA=str(aether_skull/"appdata"),LOCALAPPDATA=str(aether_skull/"local"),
                                USERPROFILE=str(aether_skull/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(aether_skull))
        aether_skull_mark="ALOLA_PRIMARY_V01_AETHER_HOUSE_LILLIE_SKULL_NATIVE_OK"
        aether_skull_cold="ALOLA_PRIMARY_V01_AETHER_HOUSE_LILLIE_SKULL_REOPEN_OK"
        boot(game,aether_skull,"aether_skull_v01",f"{nonce},{aether_skull_mark},6067,4",aether_skull_env,1,timeout=420)
        aether_skull_sha=sha(aether_skull_save)
        require(aether_skull_sha!=house_sha and list((aether_skull/"saves").iterdir())==[aether_skull_save],
                "Aether rescue battle and five Luxury Balls not saved")
        boot(game,aether_skull,"aether_skull_v01_cold",f"{nonce},{aether_skull_cold},6067,4",aether_skull_env,1,timeout=150)
        require(sha(aether_skull_save)==aether_skull_sha and sha(house_save)==house_sha,"Aether rescue modified prior house proof")
        print(aether_skull_mark,flush=True)
        print(aether_skull_cold,flush=True)
        megamart_maps,megamart_paths=mount_megamart_approach(
            {i:(maps_root/name).read_bytes() for i,name in ((6023,"route14_usum_v01.json"),(6066,"megamart_exterior_usum_v01.json"))},
            tapu_path.read_bytes(),reg,tiles[route_slot],index,snap(data))
        tapu_path.write_bytes(megamart_maps[6007])
        issued[tapu_path.name.casefold()]=sha(tapu_path)
        for mid,label in ((6023,b"[Alola QA] Rota 14"),(6066,b"[Alola QA] Megamart exterior")):
            target=data/f"Map{mid}.rxdata"
            with target.open("xb") as out:
                out.write(megamart_maps[mid])
            issued[target.name.casefold()]=sha(target)
            index[mid]=RubyObject("RPG::MapInfo",{"@name":label,"@parent_id":0,
                "@order":max(m.attrs["@order"] for m in index.values())+1,
                "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,(mid,leg) in megamart_paths.items():
            (data/f"alola-primary-v01-megamart-approach-{tag}.csv").write_text(
                "\n".join(",".join(map(str,[mid,*row])) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_megamart_approach.rb","alola_primary_v01_megamart_approach_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        m_approach=runner/"blue-alola-primary-megamart-approach-profile"
        for subdir in ("appdata","local","home","saves"):
            (m_approach/subdir).mkdir(parents=True)
        m_approach_save=m_approach/"saves"/aether_skull_save.name
        shutil.copyfile(aether_skull_save,m_approach_save)
        require(sha(m_approach_save)==aether_skull_sha,"Route 14 needs authentic Lillie rescue")
        m_approach_env=dict(env,APPDATA=str(m_approach/"appdata"),LOCALAPPDATA=str(m_approach/"local"),
                            USERPROFILE=str(m_approach/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(m_approach))
        m_approach_mark="ALOLA_PRIMARY_V01_ROUTE14_ACEROLA_MEGAMART_NATIVE_OK"
        m_approach_cold="ALOLA_PRIMARY_V01_ROUTE14_ACEROLA_MEGAMART_REOPEN_OK"
        boot(game,m_approach,"megamart_approach_v01",f"{nonce},{m_approach_mark},6066,2",m_approach_env,1,timeout=530)
        m_approach_sha=sha(m_approach_save)
        require(m_approach_sha!=aether_skull_sha and list((m_approach/"saves").iterdir())==[m_approach_save],
                "Route 14 and Megamart physical proof not saved")
        boot(game,m_approach,"megamart_approach_v01_cold",f"{nonce},{m_approach_cold},6066,2",m_approach_env,1,timeout=260)
        require(sha(m_approach_save)==m_approach_sha and sha(aether_skull_save)==aether_skull_sha,
                "Megamart approach modified the Aether rescue proof")
        print(m_approach_mark,flush=True)
        print(m_approach_cold,flush=True)
        megamart_exterior_path=data/"Map6066.rxdata"
        mart_maps,mart_paths=mount_megamart_trial((maps_root/"megamart_interior_usum_v01.json").read_bytes(),
            megamart_exterior_path.read_bytes(),reg,tiles[route_slot],tiles[mansion_slots[0]],index,snap(data))
        megamart_exterior_path.write_bytes(mart_maps[6066])
        issued[megamart_exterior_path.name.casefold()]=sha(megamart_exterior_path)
        mart_path=data/"Map6104.rxdata"
        with mart_path.open("xb") as out:
            out.write(mart_maps[6104])
        issued[mart_path.name.casefold()]=sha(mart_path)
        index[6104]=RubyObject("RPG::MapInfo",{"@name":b"[Alola QA] Megamart interior","@parent_id":6066,
            "@order":max(m.attrs["@order"] for m in index.values())+1,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,leg in mart_paths.items():
            (data/f"alola-primary-v01-megamart-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_megamart_trial.rb","alola_primary_v01_megamart_trial_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        require((game/"Graphics/Characters/Followers/MIMIKYU.png").is_file(),"Mimikyu overworld sprite absent")
        mart_photos=runner/"blue-alola-primary-megamart-photo-profile"
        for subdir in ("appdata","local","home","saves"):
            (mart_photos/subdir).mkdir(parents=True)
        mart_photos_save=mart_photos/"saves"/m_approach_save.name
        shutil.copyfile(m_approach_save,mart_photos_save)
        require(sha(mart_photos_save)==m_approach_sha,"Megamart photos need authentic exterior approach")
        mart_photos_env=dict(env,APPDATA=str(mart_photos/"appdata"),LOCALAPPDATA=str(mart_photos/"local"),
                            USERPROFILE=str(mart_photos/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(mart_photos))
        mart_photos_mark="ALOLA_PRIMARY_V01_MEGAMART_PHOTOS_ILLUSION_NATIVE_OK"
        mart_photos_cold="ALOLA_PRIMARY_V01_MEGAMART_PHOTOS_ILLUSION_REOPEN_OK"
        boot(game,mart_photos,"megamart_photos_v01",f"{nonce},{mart_photos_mark},6104,8",mart_photos_env,1,timeout=530)
        mart_photos_sha=sha(mart_photos_save)
        require(mart_photos_sha!=m_approach_sha and list((mart_photos/"saves").iterdir())==[mart_photos_save],
                "Megamart three photos or false Acerola not persisted")
        boot(game,mart_photos,"megamart_photos_v01_cold",f"{nonce},{mart_photos_cold},6104,8",mart_photos_env,1,timeout=240)
        require(sha(mart_photos_save)==mart_photos_sha and sha(m_approach_save)==m_approach_sha,
                "Megamart photos altered exterior proof")
        print(mart_photos_mark,flush=True)
        print(mart_photos_cold,flush=True)
        mimikyu_map,mimikyu_paths=mount_mimikyu_trial(megamart_exterior_path.read_bytes(),tiles[route_slot])
        megamart_exterior_path.write_bytes(mimikyu_map)
        issued[megamart_exterior_path.name.casefold()]=sha(megamart_exterior_path)
        for tag,leg in mimikyu_paths.items():
            (data/f"alola-primary-v01-mimikyu-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_mimikyu_trial.rb","alola_primary_v01_mimikyu_trial_native.rb","alola_primary_v01_megamart_wild.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        mimikyu=runner/"blue-alola-primary-mimikyu-profile"
        for subdir in ("appdata","local","home","saves"):
            (mimikyu/subdir).mkdir(parents=True)
        mimikyu_save=mimikyu/"saves"/mart_photos_save.name
        shutil.copyfile(mart_photos_save,mimikyu_save)
        require(sha(mimikyu_save)==mart_photos_sha,"Mimikyu needs authentic photo trial and opened back room")
        mimikyu_env=dict(env,APPDATA=str(mimikyu/"appdata"),LOCALAPPDATA=str(mimikyu/"local"),
                        USERPROFILE=str(mimikyu/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(mimikyu))
        mimikyu_mark="ALOLA_PRIMARY_V01_MIMIKYU_GHOSTIUM_NATIVE_OK"
        mimikyu_cold="ALOLA_PRIMARY_V01_MIMIKYU_GHOSTIUM_REOPEN_OK"
        boot(game,mimikyu,"mimikyu_v01",f"{nonce},{mimikyu_mark},6066,3",mimikyu_env,1,timeout=480)
        mimikyu_sha=sha(mimikyu_save)
        require(mimikyu_sha!=mart_photos_sha and list((mimikyu/"saves").iterdir())==[mimikyu_save],
                "Mimikyu victory/ghostium and post-trial native receipt not persisted")
        boot(game,mimikyu,"mimikyu_v01_cold",f"{nonce},{mimikyu_cold},6066,3",mimikyu_env,1,timeout=210)
        require(sha(mimikyu_save)==mimikyu_sha and sha(mart_photos_save)==mart_photos_sha,
                "Mimikyu changed the prior photo proof")
        print(mimikyu_mark,flush=True)
        print(mimikyu_cold,flush=True)
        po_request_paths={i:data/f"Map{i}.rxdata" for i in (6007,6024,6067,6103)}
        request_maps,request_paths=mount_po_request({i:p.read_bytes() for i,p in po_request_paths.items()},
            tiles[route_slot],tiles[home_slot])
        for i,v in request_maps.items():
            target=po_request_paths[i]
            target.write_bytes(v)
            issued[target.name.casefold()]=sha(target)
        for tag,(mid,leg) in request_paths.items():
            (data/f"alola-primary-v01-po-request-{tag}.csv").write_text(
                "\n".join(",".join(map(str,[mid,*row])) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_po_town_request.rb","alola_primary_v01_po_town_request_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        require((game/"Graphics/Characters/NPC_B2W2_Grimsley.png").is_file(),"regional Grimsley sprite missing")
        po_request=runner/"blue-alola-primary-po-request-profile"
        for subdir in ("appdata","local","home","saves"):
            (po_request/subdir).mkdir(parents=True)
        po_request_save=po_request/"saves"/mimikyu_save.name
        shutil.copyfile(mimikyu_save,po_request_save)
        require(sha(po_request_save)==mimikyu_sha,"Po Town request needs authentic Ghostium Z")
        po_request_env=dict(env,APPDATA=str(po_request/"appdata"),LOCALAPPDATA=str(po_request/"local"),
                            USERPROFILE=str(po_request/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(po_request))
        po_request_mark="ALOLA_PRIMARY_V01_PO_TOWN_REQUEST_GRIMSLEY_NATIVE_OK"
        po_request_cold="ALOLA_PRIMARY_V01_PO_TOWN_REQUEST_GRIMSLEY_REOPEN_OK"
        boot(game,po_request,"po_request_v01",f"{nonce},{po_request_mark},6024,3",po_request_env,1,timeout=645)
        po_request_sha=sha(po_request_save)
        require(po_request_sha!=mimikyu_sha and list((po_request/"saves").iterdir())==[po_request_save],
                "Plumeria, Yungoos and Sharpedo receipt not saved")
        boot(game,po_request,"po_request_v01_cold",f"{nonce},{po_request_cold},6024,3",po_request_env,1,timeout=150)
        require(sha(po_request_save)==po_request_sha and sha(mimikyu_save)==mimikyu_sha,
                "Po Town request altered prior Mimikyu proof")
        print(po_request_mark,flush=True)
        print(po_request_cold,flush=True)
        route15_path=data/"Map6024.rxdata"
        sharpedo_maps,sharpedo_paths=mount_sharpedo((maps_root/"route16_usum_v01.json").read_bytes(),
            route15_path.read_bytes(),reg,tiles[route_slot],index,snap(data))
        route15_path.write_bytes(sharpedo_maps[6024])
        issued[route15_path.name.casefold()]=sha(route15_path)
        sixteen_path=data/"Map6025.rxdata"
        with sixteen_path.open("xb") as out:
            out.write(sharpedo_maps[6025])
        issued[sixteen_path.name.casefold()]=sha(sixteen_path)
        index[6025]=RubyObject("RPG::MapInfo",{"@name":b"[Alola QA] Rota 16","@parent_id":0,
            "@order":max(m.attrs["@order"] for m in index.values())+1,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,(mid,leg) in sharpedo_paths.items():
            (data/f"alola-primary-v01-sharpedo-{tag}.csv").write_text(
                "\n".join(",".join(map(str,[mid,*row])) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_sharpedo.rb","alola_primary_v01_sharpedo_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        require((game/"Graphics/Characters/Followers/SHARPEDO.png").is_file(),"Sharpedo ride sprite missing")
        sharpedo=runner/"blue-alola-primary-sharpedo-profile"
        for subdir in ("appdata","local","home","saves"):
            (sharpedo/subdir).mkdir(parents=True)
        sharpedo_save=sharpedo/"saves"/po_request_save.name
        shutil.copyfile(po_request_save,sharpedo_save)
        require(sha(sharpedo_save)==po_request_sha,"Sharpedo passage needs authentic Grimsley")
        sharpedo_env=dict(env,APPDATA=str(sharpedo/"appdata"),LOCALAPPDATA=str(sharpedo/"local"),
                        USERPROFILE=str(sharpedo/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(sharpedo))
        sharpedo_mark="ALOLA_PRIMARY_V01_SHARPEDO_WATER_ROUTE16_NATIVE_OK"
        sharpedo_cold="ALOLA_PRIMARY_V01_SHARPEDO_WATER_ROUTE16_REOPEN_OK"
        boot(game,sharpedo,"sharpedo_v01",f"{nonce},{sharpedo_mark},6025,1",sharpedo_env,1,timeout=460)
        sharpedo_sha=sha(sharpedo_save)
        require(sharpedo_sha!=po_request_sha and list((sharpedo/"saves").iterdir())==[sharpedo_save],
                "Sharpedo marine crossing or Route 16 arrival not persisted")
        boot(game,sharpedo,"sharpedo_v01_cold",f"{nonce},{sharpedo_cold},6025,1",sharpedo_env,1,timeout=400)
        require(sha(sharpedo_save)==sharpedo_sha and sha(po_request_save)==po_request_sha,
                "Sharpedo modified any earlier save")
        print(sharpedo_mark,flush=True)
        print(sharpedo_cold,flush=True)
        po_corridor_maps,po_corridor_paths,red_flowers=mount_po_corridor(
            {i:(maps_root/name).read_bytes() for i,name in ((6068,"ulaula_meadow_usum_v01.json"),(6026,"route17_usum_v01.json"))},
            sixteen_path.read_bytes(),reg,tiles[route_slot],index,snap(data))
        sixteen_path.write_bytes(po_corridor_maps[6025])
        issued[sixteen_path.name.casefold()]=sha(sixteen_path)
        for mid,label in ((6068,b"[Alola QA] Prado de Ula'ula"),(6026,b"[Alola QA] Rota 17")):
            target=data/f"Map{mid}.rxdata"
            with target.open("xb") as out:
                out.write(po_corridor_maps[mid])
            issued[target.name.casefold()]=sha(target)
            index[mid]=RubyObject("RPG::MapInfo",{"@name":label,"@parent_id":0,
                "@order":max(m.attrs["@order"] for m in index.values())+1,
                "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,(mid,leg) in po_corridor_paths.items():
            (data/f"alola-primary-v01-po-corridor-{tag}.csv").write_text(
                "\n".join(",".join(map(str,[mid,*row])) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_po_town_corridor.rb","alola_primary_v01_po_town_corridor_native.rb","alola_primary_v01_po_town_corridor_wild.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        po_corridor=runner/"blue-alola-primary-po-corridor-profile"
        for subdir in ("appdata","local","home","saves"):
            (po_corridor/subdir).mkdir(parents=True)
        po_corridor_save=po_corridor/"saves"/sharpedo_save.name
        shutil.copyfile(sharpedo_save,po_corridor_save)
        require(sha(po_corridor_save)==sharpedo_sha,"Po corridor needs authentic Sharpedo crossing")
        po_corridor_env=dict(env,APPDATA=str(po_corridor/"appdata"),LOCALAPPDATA=str(po_corridor/"local"),
                             USERPROFILE=str(po_corridor/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(po_corridor))
        po_corridor_mark="ALOLA_PRIMARY_V01_FABA_MEADOW_ROUTE17_NATIVE_OK"
        po_corridor_cold="ALOLA_PRIMARY_V01_FABA_MEADOW_ROUTE17_REOPEN_OK"
        boot(game,po_corridor,"po_corridor_v01",f"{nonce},{po_corridor_mark},6026,3",po_corridor_env,1,timeout=445)
        po_corridor_sha=sha(po_corridor_save)
        require(po_corridor_sha!=sharpedo_sha and list((po_corridor/"saves").iterdir())==[po_corridor_save],
                "Faba or Route 17 approach not persisted")
        boot(game,po_corridor,"po_corridor_v01_cold",f"{nonce},{po_corridor_cold},6026,3",po_corridor_env,1,timeout=365)
        require(sha(po_corridor_save)==po_corridor_sha and sha(sharpedo_save)==sharpedo_sha,
                "Po corridor rewrote prior Sharpedo receipt")
        print(f"Ula'ula Meadow authorized flower cells={len(red_flowers)}")
        print(po_corridor_mark,flush=True)
        print(po_corridor_cold,flush=True)
        seventeen_path=data/"Map6026.rxdata"
        town_maps,town_paths=mount_po_gate((maps_root/"po_town_exterior_usum_v01.json").read_bytes(),
            seventeen_path.read_bytes(),reg,tiles[route_slot],index,snap(data))
        seventeen_path.write_bytes(town_maps[6026])
        issued[seventeen_path.name.casefold()]=sha(seventeen_path)
        po_town_path=data/"Map6008.rxdata"
        with po_town_path.open("xb") as out:
            out.write(town_maps[6008])
        issued[po_town_path.name.casefold()]=sha(po_town_path)
        index[6008]=RubyObject("RPG::MapInfo",{"@name":b"[Alola QA] Po Town","@parent_id":0,
            "@order":max(m.attrs["@order"] for m in index.values())+1,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,(mid,leg) in town_paths.items():
            (data/f"alola-primary-v01-po-gate-{tag}.csv").write_text(
                "\n".join(",".join(map(str,[mid,*row])) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_po_town_gate.rb","alola_primary_v01_po_town_gate_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        require((game/"Graphics/Characters/NPC_USUM_Nanu.png").is_file(),"regional Nanu field sprite missing")
        po_gate=runner/"blue-alola-primary-po-gate-profile"
        for subdir in ("appdata","local","home","saves"):
            (po_gate/subdir).mkdir(parents=True)
        po_gate_save=po_gate/"saves"/po_corridor_save.name
        shutil.copyfile(po_corridor_save,po_gate_save)
        require(sha(po_gate_save)==po_corridor_sha,"Po Town gate needs authentic Faba and Route 17")
        po_gate_env=dict(env,APPDATA=str(po_gate/"appdata"),LOCALAPPDATA=str(po_gate/"local"),
                         USERPROFILE=str(po_gate/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(po_gate))
        po_gate_mark="ALOLA_PRIMARY_V01_PO_TOWN_GUARDS_NANU_NATIVE_OK"
        po_gate_cold="ALOLA_PRIMARY_V01_PO_TOWN_GUARDS_NANU_REOPEN_OK"
        boot(game,po_gate,"po_gate_v01",f"{nonce},{po_gate_mark},6008,2",po_gate_env,1,timeout=520)
        po_gate_sha=sha(po_gate_save)
        require(po_gate_sha!=po_corridor_sha and list((po_gate/"saves").iterdir())==[po_gate_save],
                "Po Town double battle and Nanu gate receipt not persisted")
        boot(game,po_gate,"po_gate_v01_cold",f"{nonce},{po_gate_cold},6008,2",po_gate_env,1,timeout=250)
        require(sha(po_gate_save)==po_gate_sha and sha(po_corridor_save)==po_corridor_sha,
                "Po Town gate rewrote the prior Route 17 save")
        print(po_gate_mark,flush=True)
        print(po_gate_cold,flush=True)
        shady_maps,shady_paths=mount_shady_clues((maps_root/"shady_house_usum_v01.json").read_bytes(),
            po_town_path.read_bytes(),reg,tiles[route_slot],tiles[mansion_slots[0]],index,snap(data))
        po_town_path.write_bytes(shady_maps[6008])
        issued[po_town_path.name.casefold()]=sha(po_town_path)
        shady_path=data/"Map6070.rxdata"
        with shady_path.open("xb") as out:
            out.write(shady_maps[6070])
        issued[shady_path.name.casefold()]=sha(shady_path)
        index[6070]=RubyObject("RPG::MapInfo",{"@name":b"[Alola QA] Shady House","@parent_id":6008,
            "@order":max(m.attrs["@order"] for m in index.values())+1,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,leg in shady_paths.items():
            (data/f"alola-primary-v01-shady-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_shady_clues.rb","alola_primary_v01_shady_clues_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        shady=runner/"blue-alola-primary-shady-clues-profile"
        for subdir in ("appdata","local","home","saves"):
            (shady/subdir).mkdir(parents=True)
        shady_save=shady/"saves"/po_gate_save.name
        shutil.copyfile(po_gate_save,shady_save)
        require(sha(shady_save)==po_gate_sha,"Shady House needs authentic Po Town arrival")
        shady_env=dict(env,APPDATA=str(shady/"appdata"),LOCALAPPDATA=str(shady/"local"),
                       USERPROFILE=str(shady/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(shady))
        shady_mark="ALOLA_PRIMARY_V01_SHADY_USUM_PASSWORDS_NATIVE_OK"
        shady_cold="ALOLA_PRIMARY_V01_SHADY_USUM_PASSWORDS_REOPEN_OK"
        boot(game,shady,"shady_clues_v01",f"{nonce},{shady_mark},6070,7",shady_env,1,timeout=480)
        shady_sha=sha(shady_save)
        require(shady_sha!=po_gate_sha and list((shady/"saves").iterdir())==[shady_save],
                "Shady House password receipt not persisted")
        boot(game,shady,"shady_clues_v01_cold",f"{nonce},{shady_cold},6070,7",shady_env,1,timeout=275)
        require(sha(shady_save)==shady_sha and sha(po_gate_save)==po_gate_sha,"Shady altered the previous Po Town proof")
        print(shady_mark,flush=True)
        print(shady_cold,flush=True)
        shady_roof_maps,shady_roof_paths=mount_shady_roof((maps_root/"shady_roof_usum_v01.json").read_bytes(),
            shady_path.read_bytes(),reg,tiles[route_slot],tiles[mansion_slots[0]],index,snap(data))
        shady_path.write_bytes(shady_roof_maps[6070])
        issued[shady_path.name.casefold()]=sha(shady_path)
        shady_roof_path=data/"Map6105.rxdata"
        with shady_roof_path.open("xb") as out:
            out.write(shady_roof_maps[6105])
        issued[shady_roof_path.name.casefold()]=sha(shady_roof_path)
        index[6105]=RubyObject("RPG::MapInfo",{"@name":b"[Alola QA] Shady House telhado","@parent_id":6070,
            "@order":max(m.attrs["@order"] for m in index.values())+1,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,(mid,leg) in shady_roof_paths.items():
            (data/f"alola-primary-v01-shady-roof-{tag}.csv").write_text(
                "\n".join(",".join(map(str,[mid,*row])) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_shady_roof.rb","alola_primary_v01_shady_roof_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        shady_roof=runner/"blue-alola-primary-shady-roof-profile"
        for subdir in ("appdata","local","home","saves"):
            (shady_roof/subdir).mkdir(parents=True)
        shady_roof_save=shady_roof/"saves"/shady_save.name
        shutil.copyfile(shady_save,shady_roof_save)
        require(sha(shady_roof_save)==shady_sha,"roof needs authentic USUM passphrase")
        shady_roof_env=dict(env,APPDATA=str(shady_roof/"appdata"),LOCALAPPDATA=str(shady_roof/"local"),
                            USERPROFILE=str(shady_roof/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(shady_roof))
        shady_roof_mark="ALOLA_PRIMARY_V01_SHADY_ROOF_GUZMA_ROOM_NATIVE_OK"
        shady_roof_cold="ALOLA_PRIMARY_V01_SHADY_ROOF_GUZMA_ROOM_REOPEN_OK"
        boot(game,shady_roof,"shady_roof_v01",f"{nonce},{shady_roof_mark},6105,4",shady_roof_env,1,timeout=470)
        shady_roof_sha=sha(shady_roof_save)
        require(shady_roof_sha!=shady_sha and list((shady_roof/"saves").iterdir())==[shady_roof_save],
                "physical roof traversal and Guzma room receipt not persisted")
        boot(game,shady_roof,"shady_roof_v01_cold",f"{nonce},{shady_roof_cold},6105,4",shady_roof_env,1,timeout=300)
        require(sha(shady_roof_save)==shady_roof_sha and sha(shady_save)==shady_sha,
                "roof modified the prior password save")
        print(shady_roof_mark,flush=True)
        print(shady_roof_cold,flush=True)
        shady_guzma_maps,shady_guzma_paths=mount_shady_guzma(shady_path.read_bytes(),
            po_town_path.read_bytes(),tiles[route_slot],tiles[mansion_slots[0]])
        for mid,target in ((6070,shady_path),(6008,po_town_path)):
            target.write_bytes(shady_guzma_maps[mid])
            issued[target.name.casefold()]=sha(target)
        for tag,(mid,leg) in shady_guzma_paths.items():
            (data/f"alola-primary-v01-shady-guzma-{tag}.csv").write_text(
                "\n".join(",".join(map(str,[mid,*row])) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_shady_guzma.rb","alola_primary_v01_shady_guzma_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        for asset in ("Followers/YUNGOOS","object_PokeChest"):
            require((game/"Graphics/Characters"/(asset+".png")).is_file(),"Yungoos rescue or chest asset absent")
        shady_guzma=runner/"blue-alola-primary-shady-guzma-profile"
        for subdir in ("appdata","local","home","saves"):
            (shady_guzma/subdir).mkdir(parents=True)
        shady_guzma_save=shady_guzma/"saves"/shady_roof_save.name
        shutil.copyfile(shady_roof_save,shady_guzma_save)
        require(sha(shady_guzma_save)==shady_roof_sha,"Shady Guzma needs real roof window entrance")
        shady_guzma_env=dict(env,APPDATA=str(shady_guzma/"appdata"),LOCALAPPDATA=str(shady_guzma/"local"),
                             USERPROFILE=str(shady_guzma/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(shady_guzma))
        shady_guzma_mark="ALOLA_PRIMARY_V01_SHADY_GUZMA_YUNGOOS_NANU_NATIVE_OK"
        shady_guzma_cold="ALOLA_PRIMARY_V01_SHADY_GUZMA_YUNGOOS_NANU_REOPEN_OK"
        boot(game,shady_guzma,"shady_guzma_v01",f"{nonce},{shady_guzma_mark},6008,3",shady_guzma_env,1,timeout=530)
        shady_guzma_sha=sha(shady_guzma_save)
        require(shady_guzma_sha!=shady_roof_sha and list((shady_guzma/"saves").iterdir())==[shady_guzma_save],
                "Yungoos, Buginium or Nanu not saved")
        boot(game,shady_guzma,"shady_guzma_v01_cold",f"{nonce},{shady_guzma_cold},6008,3",shady_guzma_env,1,timeout=155)
        require(sha(shady_guzma_save)==shady_guzma_sha and sha(shady_roof_save)==shady_roof_sha,
                "Shady Guzma altered the roof-only proof")
        print(shady_guzma_mark,flush=True)
        print(shady_guzma_cold,flush=True)
        aether_return_maps,aether_return_paths=mount_aether_gladion(
            house_path.read_bytes(),yard_path.read_bytes(),route15_path.read_bytes(),tiles[route_slot],tiles[home_slot])
        for mid,target in ((6103,house_path),(6067,yard_path)):
            target.write_bytes(aether_return_maps[mid])
            issued[target.name.casefold()]=sha(target)
        for tag,(mid,leg) in aether_return_paths.items():
            (data/f"alola-primary-v01-aether-gladion-{tag}.csv").write_text(
                "\n".join(",".join(map(str,[mid,*row])) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_aether_gladion.rb","alola_primary_v01_aether_gladion_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        aether_gladion=runner/"blue-alola-primary-aether-gladion-profile"
        for subdir in ("appdata","local","home","saves"):
            (aether_gladion/subdir).mkdir(parents=True)
        aether_gladion_save=aether_gladion/"saves"/shady_guzma_save.name
        shutil.copyfile(shady_guzma_save,aether_gladion_save)
        require(sha(aether_gladion_save)==shady_guzma_sha,"Gladion requires the authentic return of Yungoos")
        aether_gladion_env=dict(env,APPDATA=str(aether_gladion/"appdata"),LOCALAPPDATA=str(aether_gladion/"local"),
                                USERPROFILE=str(aether_gladion/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(aether_gladion))
        aether_gladion_mark="ALOLA_PRIMARY_V01_AETHER_GLADION_NANU_REQUEST_NATIVE_OK"
        aether_gladion_cold="ALOLA_PRIMARY_V01_AETHER_GLADION_NANU_REQUEST_REOPEN_OK"
        boot(game,aether_gladion,"aether_gladion_v01",f"{nonce},{aether_gladion_mark},6067,8",aether_gladion_env,1,timeout=725)
        aether_gladion_sha=sha(aether_gladion_save)
        require(aether_gladion_sha!=shady_guzma_sha and list((aether_gladion/"saves").iterdir())==[aether_gladion_save],
                "Gladion or Nanu invitation not saved")
        boot(game,aether_gladion,"aether_gladion_v01_cold",f"{nonce},{aether_gladion_cold},6067,8",aether_gladion_env,1,timeout=155)
        require(sha(aether_gladion_save)==aether_gladion_sha and sha(shady_guzma_save)==shady_guzma_sha,
                "Aether reunion modified the prior rescue proof")
        print(aether_gladion_mark,flush=True)
        print(aether_gladion_cold,flush=True)
        nanu_map,nanu_paths=mount_nanu_trial(malie_city.read_bytes(),tiles[route_slot])
        malie_city.write_bytes(nanu_map)
        issued[malie_city.name.casefold()]=sha(malie_city)
        for tag,leg in nanu_paths.items():
            (data/f"alola-primary-v01-nanu-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_nanu_trial.rb","alola_primary_v01_nanu_trial_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        require((game/"Graphics/Trainers/ALOLAN_USUM_NANU.png").is_file(),"Nanu battle sprite not available")
        nanu=runner/"blue-alola-primary-nanu-trial-profile"
        for subdir in ("appdata","local","home","saves"):
            (nanu/subdir).mkdir(parents=True)
        nanu_save=nanu/"saves"/aether_gladion_save.name
        shutil.copyfile(aether_gladion_save,nanu_save)
        require(sha(nanu_save)==aether_gladion_sha,"Nanu needs authentic Gladion and challenge request")
        nanu_env=dict(env,APPDATA=str(nanu/"appdata"),LOCALAPPDATA=str(nanu/"local"),
                      USERPROFILE=str(nanu/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(nanu))
        nanu_mark="ALOLA_PRIMARY_V01_NANU_DARKINIUM_Z_NATIVE_OK"
        nanu_cold="ALOLA_PRIMARY_V01_NANU_DARKINIUM_Z_REOPEN_OK"
        boot(game,nanu,"nanu_grand_trial_v01",f"{nonce},{nanu_mark},6006,9",nanu_env,1,timeout=500)
        nanu_sha=sha(nanu_save)
        require(nanu_sha!=aether_gladion_sha and list((nanu/"saves").iterdir())==[nanu_save],
                "Nanu victory, Ula'ula stamp or ferry request did not persist")
        boot(game,nanu,"nanu_grand_trial_v01_cold",f"{nonce},{nanu_cold},6006,9",nanu_env,1,timeout=150)
        require(sha(nanu_save)==nanu_sha and sha(aether_gladion_save)==aether_gladion_sha,
                "Nanu trial rewrote the prior Aether House proof")
        print(nanu_mark,flush=True)
        print(nanu_cold,flush=True)
        rescue_dock_map,rescue_dock_legs=mount_aether_rescue_dock(dock_path.read_bytes(),tiles[home_slot])
        dock_path.write_bytes(rescue_dock_map)
        issued[dock_path.name.casefold()]=sha(dock_path)
        for tag,leg in rescue_dock_legs.items():
            (data/f"alola-primary-v01-rescue-dock-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_aether_rescue_dock.rb","alola_primary_v01_aether_rescue_dock_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        dock_runner=runner/"blue-alola-primary-aether-rescue-dock-profile"
        for subdir in ("appdata","local","home","saves"):
            (dock_runner/subdir).mkdir(parents=True)
        dock_save=dock_runner/"saves"/nanu_save.name
        shutil.copyfile(nanu_save,dock_save)
        require(sha(dock_save)==nanu_sha,"second Aether visit needs authentic Nanu checkpoint")
        dock_env=dict(env,APPDATA=str(dock_runner/"appdata"),LOCALAPPDATA=str(dock_runner/"local"),
                      USERPROFILE=str(dock_runner/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(dock_runner))
        dock_mark="ALOLA_PRIMARY_V01_AETHER_RESCUE_DOCK_NATIVE_OK"
        dock_cold="ALOLA_PRIMARY_V01_AETHER_RESCUE_DOCK_REOPEN_OK"
        boot(game,dock_runner,"aether_rescue_dock_v01",f"{nonce},{dock_mark},6088,9",dock_env,1,timeout=680)
        dock_sha=sha(dock_save)
        require(dock_sha!=nanu_sha and list((dock_runner/"saves").iterdir())==[dock_save],
                "Aether rescue did not write a single confined checkpoint")
        boot(game,dock_runner,"aether_rescue_dock_v01_cold",f"{nonce},{dock_cold},6088,9",dock_env,1,timeout=160)
        require(sha(dock_save)==dock_sha and sha(nanu_save)==nanu_sha,"Aether rescue modified an earlier checkpoint")
        print(dock_mark,flush=True)
        print(dock_cold,flush=True)
        faba_dock,faba_hall,faba_legs=mount_aether_rescue_faba(dock_path.read_bytes(),conservation_path.read_bytes(),tiles[home_slot])
        for dest,blob in ((dock_path,faba_dock),(conservation_path,faba_hall)):
            dest.write_bytes(blob)
            issued[dest.name.casefold()]=sha(dest)
        for tag,leg in faba_legs.items():
            (data/f"alola-primary-v01-aether-faba-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_aether_rescue_faba.rb","alola_primary_v01_aether_rescue_faba_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        faba_portrait=game/"Graphics/Trainers/ALOLAN_USUM_AETHER_BRANCH_CHIEF.png"
        if not faba_portrait.exists():
            placeholder=game/"Graphics/Trainers/ALOLAN_USUM_AETHER_FOUNDATION_EMPLOYEE_MAN.png"
            with faba_portrait.open("xb") as out:
                out.write(placeholder.read_bytes())
        faba_runner=runner/"blue-alola-primary-aether-rescue-faba-profile"
        for subdir in ("appdata","local","home","saves"):
            (faba_runner/subdir).mkdir(parents=True)
        faba_save=faba_runner/"saves"/dock_save.name
        shutil.copyfile(dock_save,faba_save)
        require(sha(faba_save)==dock_sha,"Faba needs genuine dock victory checkpoint")
        faba_env=dict(env,APPDATA=str(faba_runner/"appdata"),LOCALAPPDATA=str(faba_runner/"local"),
                      USERPROFILE=str(faba_runner/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(faba_runner))
        faba_mark="ALOLA_PRIMARY_V01_AETHER_FABA_AND_DOCK_ITEMS_NATIVE_OK"
        faba_cold="ALOLA_PRIMARY_V01_AETHER_FABA_AND_DOCK_ITEMS_REOPEN_OK"
        boot(game,faba_runner,"aether_rescue_faba_v01",f"{nonce},{faba_mark},6089,6",faba_env,1,timeout=480)
        faba_sha=sha(faba_save)
        require(faba_sha!=dock_sha and list((faba_runner/"saves").iterdir())==[faba_save],
                "Faba did not keep a single new safe save")
        boot(game,faba_runner,"aether_rescue_faba_v01_cold",f"{nonce},{faba_cold},6089,6",faba_env,1,timeout=160)
        require(sha(faba_save)==faba_sha and sha(dock_save)==dock_sha,"Faba altered the receipt of the dock")
        print(faba_mark,flush=True)
        print(faba_cold,flush=True)
        b2f_hall,b2f_blob,b2f_legs=mount_aether_rescue_labs((maps_root/"aether_first_visit_usum_v01.json").read_bytes(),
            reg,tiles[home_slot],index,snap(data),conservation_path.read_bytes())
        conservation_path.write_bytes(b2f_hall)
        issued[conservation_path.name.casefold()]=sha(conservation_path)
        b2f_path=data/"Map6090.rxdata"
        with b2f_path.open("xb") as out:
            out.write(b2f_blob)
        issued[b2f_path.name.casefold()]=sha(b2f_path)
        index[6090]=RubyObject("RPG::MapInfo",{"@name":b"[Alola QA] Aether secret labs","@parent_id":6089,
            "@order":max(m.attrs["@order"] for m in index.values())+1,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,leg in b2f_legs.items():
            (data/f"alola-primary-v01-aether-labs-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_aether_rescue_labs.rb","alola_primary_v01_aether_rescue_labs_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        b2f_runner=runner/"blue-alola-primary-aether-b2f-profile"
        for subdir in ("appdata","local","home","saves"):
            (b2f_runner/subdir).mkdir(parents=True)
        b2f_save=b2f_runner/"saves"/faba_save.name
        shutil.copyfile(faba_save,b2f_save)
        require(sha(b2f_save)==faba_sha,"Aether basement needs authentic Faba victory")
        b2f_env=dict(env,APPDATA=str(b2f_runner/"appdata"),LOCALAPPDATA=str(b2f_runner/"local"),
                      USERPROFILE=str(b2f_runner/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(b2f_runner))
        b2f_mark="ALOLA_PRIMARY_V01_AETHER_B2F_MAX_REVIVE_NATIVE_OK"
        b2f_cold="ALOLA_PRIMARY_V01_AETHER_B2F_MAX_REVIVE_REOPEN_OK"
        boot(game,b2f_runner,"aether_rescue_labs_v01",f"{nonce},{b2f_mark},6090,6",b2f_env,1,timeout=270)
        b2f_sha=sha(b2f_save)
        require(b2f_sha!=faba_sha and list((b2f_runner/"saves").iterdir())==[b2f_save],
                "Aether basement proof did not write a confined checkpoint")
        boot(game,b2f_runner,"aether_rescue_labs_v01_cold",f"{nonce},{b2f_cold},6090,6",b2f_env,1,timeout=170)
        require(sha(b2f_save)==b2f_sha and sha(faba_save)==faba_sha,"Aether B2F rewrote the Faba save")
        print(b2f_mark,flush=True)
        print(b2f_cold,flush=True)
        b2f_search_blob,b2f_search_legs=mount_aether_lab_search(b2f_path.read_bytes(),tiles[home_slot])
        b2f_path.write_bytes(b2f_search_blob)
        issued[b2f_path.name.casefold()]=sha(b2f_path)
        for tag,leg in b2f_search_legs.items():
            (data/f"alola-primary-v01-aether-search-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_aether_lab_search.rb","alola_primary_v01_aether_lab_search_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        search_runner=runner/"blue-alola-primary-aether-search-profile"
        for subdir in ("appdata","local","home","saves"):
            (search_runner/subdir).mkdir(parents=True)
        search_save=search_runner/"saves"/b2f_save.name
        shutil.copyfile(b2f_save,search_save)
        require(sha(search_save)==b2f_sha,"lab search needs the authentic Hau introduction")
        search_env=dict(env,APPDATA=str(search_runner/"appdata"),LOCALAPPDATA=str(search_runner/"local"),
                          USERPROFILE=str(search_runner/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(search_runner))
        search_mark="ALOLA_PRIMARY_V01_AETHER_LAB_SEARCH_NATIVE_OK"
        search_cold="ALOLA_PRIMARY_V01_AETHER_LAB_SEARCH_REOPEN_OK"
        boot(game,search_runner,"aether_lab_search_v01",f"{nonce},{search_mark},6089,6",search_env,1,timeout=570)
        search_sha=sha(search_save)
        require(search_sha!=b2f_sha and list((search_runner/"saves").iterdir())==[search_save],
                "lab search did not write one deferred Aether checkpoint")
        boot(game,search_runner,"aether_lab_search_v01_cold",f"{nonce},{search_cold},6089,6",search_env,1,timeout=150)
        require(sha(search_save)==search_sha and sha(b2f_save)==b2f_sha,"lab search rewrote the earlier Hau checkpoint")
        print(search_mark,flush=True)
        print(search_cold,flush=True)
        waves_blob,waves_legs=mount_aether_counterattack(conservation_path.read_bytes(),tiles[home_slot])
        conservation_path.write_bytes(waves_blob)
        issued[conservation_path.name.casefold()]=sha(conservation_path)
        for tag,leg in waves_legs.items():
            (data/f"alola-primary-v01-aether-counterattack-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_aether_counterattack.rb","alola_primary_v01_aether_counterattack_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        waves_runner=runner/"blue-alola-primary-aether-counterattack-profile"
        for subdir in ("appdata","local","home","saves"):
            (waves_runner/subdir).mkdir(parents=True)
        waves_save=waves_runner/"saves"/search_save.name
        shutil.copyfile(search_save,waves_save)
        require(sha(waves_save)==search_sha,"Aether 1F counterattack needs a completed lab search")
        waves_env=dict(env,APPDATA=str(waves_runner/"appdata"),LOCALAPPDATA=str(waves_runner/"local"),
                        USERPROFILE=str(waves_runner/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(waves_runner))
        waves_mark="ALOLA_PRIMARY_V01_AETHER_1F_COUNTERATTACK_NATIVE_OK"
        waves_cold="ALOLA_PRIMARY_V01_AETHER_1F_COUNTERATTACK_REOPEN_OK"
        boot(game,waves_runner,"aether_counterattack_v01",f"{nonce},{waves_mark},6089,12",waves_env,1,timeout=540)
        waves_sha=sha(waves_save)
        require(waves_sha!=search_sha and list((waves_runner/"saves").iterdir())==[waves_save],
                "Aether 1F did not write a confined checkpoint")
        boot(game,waves_runner,"aether_counterattack_v01_cold",f"{nonce},{waves_cold},6089,12",waves_env,1,timeout=145)
        require(sha(waves_save)==waves_sha and sha(search_save)==search_sha,"Aether 1F altered the lab search save")
        print(waves_mark,flush=True)
        print(waves_cold,flush=True)
        yard_hall, yard_blob, yard_legs=mount_aether_garden((maps_root/"aether_paradise_exterior_usum_v01.json").read_bytes(),
            reg,tiles[route_slot],tiles[home_slot],index,snap(data),conservation_path.read_bytes())
        conservation_path.write_bytes(yard_hall)
        issued[conservation_path.name.casefold()]=sha(conservation_path)
        yard_path=data/"Map6091.rxdata"
        with yard_path.open("xb") as out:
            out.write(yard_blob)
        issued[yard_path.name.casefold()]=sha(yard_path)
        index[6091]=RubyObject("RPG::MapInfo",{"@name":b"[Alola QA] Aether gardens","@parent_id":6089,
            "@order":max(m.attrs["@order"] for m in index.values())+1,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,leg in yard_legs.items():
            (data/f"alola-primary-v01-aether-garden-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_aether_garden.rb","alola_primary_v01_aether_garden_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        yard_runner=runner/"blue-alola-primary-aether-gardens-profile"
        for subdir in ("appdata","local","home","saves"):
            (yard_runner/subdir).mkdir(parents=True)
        yard_save=yard_runner/"saves"/waves_save.name
        shutil.copyfile(waves_save,yard_save)
        require(sha(yard_save)==waves_sha,"Aether gardens need authentic north clearance from Faba")
        yard_env=dict(env,APPDATA=str(yard_runner/"appdata"),LOCALAPPDATA=str(yard_runner/"local"),
                      USERPROFILE=str(yard_runner/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(yard_runner))
        yard_mark="ALOLA_PRIMARY_V01_AETHER_GARDENS_NATIVE_OK"
        yard_cold="ALOLA_PRIMARY_V01_AETHER_GARDENS_REOPEN_OK"
        boot(game,yard_runner,"aether_garden_v01",f"{nonce},{yard_mark},6091,4",yard_env,1,timeout=340)
        yard_sha=sha(yard_save)
        require(yard_sha!=waves_sha and list((yard_runner/"saves").iterdir())==[yard_save],
                "Aether gardens did not produce a single checkpoint")
        boot(game,yard_runner,"aether_garden_v01_cold",f"{nonce},{yard_cold},6091,4",yard_env,1,timeout=170)
        require(sha(yard_save)==yard_sha and sha(waves_save)==waves_sha,"Aether gardens modified the 1F save")
        print(yard_mark,flush=True)
        print(yard_cold,flush=True)
        garden_boss_blob,garden_boss_legs=mount_aether_guzma(yard_path.read_bytes(),tiles[route_slot])
        yard_path.write_bytes(garden_boss_blob)
        issued[yard_path.name.casefold()]=sha(yard_path)
        for tag,leg in garden_boss_legs.items():
            (data/f"alola-primary-v01-aether-guzma-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_aether_guzma.rb","alola_primary_v01_aether_guzma_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        aether_boss_runner=runner/"blue-alola-primary-aether-guzma-profile"
        for subdir in ("appdata","local","home","saves"):
            (aether_boss_runner/subdir).mkdir(parents=True)
        aether_boss_save=aether_boss_runner/"saves"/yard_save.name
        shutil.copyfile(yard_save,aether_boss_save)
        require(sha(aether_boss_save)==yard_sha,"aether_guzma needs authentic previous checkpoint")
        aether_boss_env=dict(env,APPDATA=str(aether_boss_runner/"appdata"),LOCALAPPDATA=str(aether_boss_runner/"local"),
                        USERPROFILE=str(aether_boss_runner/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(aether_boss_runner))
        aether_boss_mark="ALOLA_PRIMARY_V01_AETHER_GUZMA_NATIVE_OK"
        aether_boss_cold="ALOLA_PRIMARY_V01_AETHER_GUZMA_REOPEN_OK"
        boot(game,aether_boss_runner,"aether_guzma_v01",f"{nonce},{aether_boss_mark},6091,8",aether_boss_env,1,timeout=520)
        aether_boss_sha=sha(aether_boss_save)
        require(aether_boss_sha!=yard_sha and list((aether_boss_runner/"saves").iterdir())==[aether_boss_save],
                "aether_guzma did not produce a single checkpoint")
        boot(game,aether_boss_runner,"aether_guzma_v01_cold",f"{nonce},{aether_boss_cold},6091,8",aether_boss_env,1,timeout=170)
        require(sha(aether_boss_save)==aether_boss_sha and sha(yard_save)==yard_sha,"aether_guzma modified the earlier save")
        print(aether_boss_mark,flush=True)
        print(aether_boss_cold,flush=True)
        aether_mansion_maps,aether_mansion_legs=mount_aether_mansion((maps_root/"aether_first_visit_usum_v01.json").read_bytes(),
            reg,tiles[mansion_slots[0]],tiles[home_slot],tiles[route_slot],index,snap(data),yard_path.read_bytes())
        yard_path.write_bytes(aether_mansion_maps[0])
        issued[yard_path.name.casefold()]=sha(yard_path)
        for mid,label,parent,blob in ((6106,b"[Alola QA] Mansion foyer",6091,aether_mansion_maps[1]),
                                     (6107,b"[Alola QA] Mansion chamber",6106,aether_mansion_maps[2])):
            dest=data/f"Map{mid}.rxdata"
            with dest.open("xb") as out:
                out.write(blob)
            issued[dest.name.casefold()]=sha(dest)
            index[mid]=RubyObject("RPG::MapInfo",{"@name":label,"@parent_id":parent,
                "@order":max(m.attrs["@order"] for m in index.values())+1,
                "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        mansion_foyer_path=data/"Map6106.rxdata"
        mansion_chamber_path=data/"Map6107.rxdata"
        for tag,leg in aether_mansion_legs.items():
            (data/f"alola-primary-v01-aether-mansion-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_aether_mansion.rb","alola_primary_v01_aether_mansion_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        aether_mansion_runner=runner/"blue-alola-primary-aether-mansion-profile"
        for subdir in ("appdata","local","home","saves"):
            (aether_mansion_runner/subdir).mkdir(parents=True)
        aether_mansion_save=aether_mansion_runner/"saves"/aether_boss_save.name
        shutil.copyfile(aether_boss_save,aether_mansion_save)
        require(sha(aether_mansion_save)==aether_boss_sha,"aether_mansion needs authentic previous checkpoint")
        aether_mansion_env=dict(env,APPDATA=str(aether_mansion_runner/"appdata"),LOCALAPPDATA=str(aether_mansion_runner/"local"),
                        USERPROFILE=str(aether_mansion_runner/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(aether_mansion_runner))
        aether_mansion_mark="ALOLA_PRIMARY_V01_AETHER_MANSION_RECON_NATIVE_OK"
        aether_mansion_cold="ALOLA_PRIMARY_V01_AETHER_MANSION_RECON_REOPEN_OK"
        boot(game,aether_mansion_runner,"aether_mansion_v01",f"{nonce},{aether_mansion_mark},6107,3",aether_mansion_env,1,timeout=480)
        aether_mansion_sha=sha(aether_mansion_save)
        require(aether_mansion_sha!=aether_boss_sha and list((aether_mansion_runner/"saves").iterdir())==[aether_mansion_save],
                "aether_mansion did not produce a single checkpoint")
        boot(game,aether_mansion_runner,"aether_mansion_v01_cold",f"{nonce},{aether_mansion_cold},6107,3",aether_mansion_env,1,timeout=170)
        require(sha(aether_mansion_save)==aether_mansion_sha and sha(aether_boss_save)==aether_boss_sha,"aether_mansion modified the earlier save")
        print(aether_mansion_mark,flush=True)
        print(aether_mansion_cold,flush=True)
        lusamine_blob,lusamine_legs=mount_aether_lusamine(mansion_chamber_path.read_bytes(),tiles[home_slot])
        mansion_chamber_path.write_bytes(lusamine_blob)
        issued[mansion_chamber_path.name.casefold()]=sha(mansion_chamber_path)
        for tag,leg in lusamine_legs.items():
            (data/f"alola-primary-v01-aether-lusamine-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_aether_lusamine.rb","alola_primary_v01_aether_lusamine_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        aether_lusamine_runner=runner/"blue-alola-primary-aether-lusamine-profile"
        for subdir in ("appdata","local","home","saves"):
            (aether_lusamine_runner/subdir).mkdir(parents=True)
        aether_lusamine_save=aether_lusamine_runner/"saves"/aether_mansion_save.name
        shutil.copyfile(aether_mansion_save,aether_lusamine_save)
        require(sha(aether_lusamine_save)==aether_mansion_sha,"aether_lusamine needs authentic previous checkpoint")
        aether_lusamine_env=dict(env,APPDATA=str(aether_lusamine_runner/"appdata"),LOCALAPPDATA=str(aether_lusamine_runner/"local"),
                        USERPROFILE=str(aether_lusamine_runner/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(aether_lusamine_runner))
        aether_lusamine_mark="ALOLA_PRIMARY_V01_AETHER_LUSAMINE_COSMOEM_NATIVE_OK"
        aether_lusamine_cold="ALOLA_PRIMARY_V01_AETHER_LUSAMINE_COSMOEM_REOPEN_OK"
        boot(game,aether_lusamine_runner,"aether_lusamine_v01",f"{nonce},{aether_lusamine_mark},6107,6",aether_lusamine_env,1,timeout=570)
        aether_lusamine_sha=sha(aether_lusamine_save)
        require(aether_lusamine_sha!=aether_mansion_sha and list((aether_lusamine_runner/"saves").iterdir())==[aether_lusamine_save],
                "aether_lusamine did not produce a single checkpoint")
        boot(game,aether_lusamine_runner,"aether_lusamine_v01_cold",f"{nonce},{aether_lusamine_cold},6107,6",aether_lusamine_env,1,timeout=170)
        require(sha(aether_lusamine_save)==aether_lusamine_sha and sha(aether_mansion_save)==aether_mansion_sha,"aether_lusamine modified the earlier save")
        print(aether_lusamine_mark,flush=True)
        print(aether_lusamine_cold,flush=True)
        poni_travel_maps,poni_travel_legs=mount_aether_depart_poni((maps_root/"poni_seafolk_usum_v01.json").read_bytes(),
            reg,tiles[route_slot],tiles[home_slot],index,snap(data),{6088:dock_path.read_bytes(),6091:yard_path.read_bytes()},
            conservation_path.read_bytes())
        seafolk_path=data/"Map6009.rxdata"
        for mid,dest in ((6088,dock_path),(6091,yard_path),(6009,seafolk_path)):
            if mid==6009:
                with dest.open("xb") as out:
                    out.write(poni_travel_maps[mid])
            else:
                dest.write_bytes(poni_travel_maps[mid])
            issued[dest.name.casefold()]=sha(dest)
        index[6009]=RubyObject("RPG::MapInfo",{"@name":b"[Alola QA] Seafolk Village","@parent_id":0,
            "@order":max(m.attrs["@order"] for m in index.values())+1,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,leg in poni_travel_legs.items():
            (data/f"alola-primary-v01-aether-depart-poni-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_aether_depart_poni.rb","alola_primary_v01_aether_depart_poni_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        poni_arrival_runner=runner/"blue-alola-primary-aether-depart-poni-profile"
        for subdir in ("appdata","local","home","saves"):
            (poni_arrival_runner/subdir).mkdir(parents=True)
        poni_arrival_save=poni_arrival_runner/"saves"/aether_lusamine_save.name
        shutil.copyfile(aether_lusamine_save,poni_arrival_save)
        require(sha(poni_arrival_save)==aether_lusamine_sha,"aether_depart_poni needs authentic previous checkpoint")
        poni_arrival_env=dict(env,APPDATA=str(poni_arrival_runner/"appdata"),LOCALAPPDATA=str(poni_arrival_runner/"local"),
                        USERPROFILE=str(poni_arrival_runner/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(poni_arrival_runner))
        poni_arrival_mark="ALOLA_PRIMARY_V01_AETHER_PONI_FERRY_NATIVE_OK"
        poni_arrival_cold="ALOLA_PRIMARY_V01_AETHER_PONI_FERRY_REOPEN_OK"
        boot(game,poni_arrival_runner,"aether_depart_poni_v01",f"{nonce},{poni_arrival_mark},6009,3",poni_arrival_env,1,timeout=640)
        poni_arrival_sha=sha(poni_arrival_save)
        require(poni_arrival_sha!=aether_lusamine_sha and list((poni_arrival_runner/"saves").iterdir())==[poni_arrival_save],
                "aether_depart_poni did not produce a single checkpoint")
        boot(game,poni_arrival_runner,"aether_depart_poni_v01_cold",f"{nonce},{poni_arrival_cold},6009,3",poni_arrival_env,1,timeout=170)
        require(sha(poni_arrival_save)==poni_arrival_sha and sha(aether_lusamine_save)==aether_lusamine_sha,"aether_depart_poni modified the earlier save")
        print(poni_arrival_mark,flush=True)
        print(poni_arrival_cold,flush=True)
        poni_maps,poni_legs=mount_poni_wilds((maps_root/"poni_wilds_usum_v01.json").read_bytes(),
            (maps_root/"poni_beach_usum_v01.json").read_bytes(),reg,tiles[route_slot],index,snap(data),seafolk_path.read_bytes())
        seafolk_path.write_bytes(poni_maps[6009])
        issued[seafolk_path.name.casefold()]=sha(seafolk_path)
        for mid,label in ((6074,b"[Alola QA] Poni Wilds"),(6073,b"[Alola QA] Poni Beach")):
            dest=data/f"Map{mid}.rxdata"
            with dest.open("xb") as out:
                out.write(poni_maps[mid])
            issued[dest.name.casefold()]=sha(dest)
            index[mid]=RubyObject("RPG::MapInfo",{"@name":label,"@parent_id":0,
                "@order":max(m.attrs["@order"] for m in index.values())+1,
                "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        poni_wilds_path=data/"Map6074.rxdata"
        poni_beach_path=data/"Map6073.rxdata"
        for tag,leg in poni_legs.items():
            (data/f"alola-primary-v01-poni-wilds-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_poni_wilds.rb","alola_primary_v01_poni_wilds_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        poni_wilds_runner=runner/"blue-alola-primary-poni-wilds-profile"
        for subdir in ("appdata","local","home","saves"):
            (poni_wilds_runner/subdir).mkdir(parents=True)
        poni_wilds_save=poni_wilds_runner/"saves"/poni_arrival_save.name
        shutil.copyfile(poni_arrival_save,poni_wilds_save)
        require(sha(poni_wilds_save)==poni_arrival_sha,"poni_wilds needs authentic previous checkpoint")
        poni_wilds_env=dict(env,APPDATA=str(poni_wilds_runner/"appdata"),LOCALAPPDATA=str(poni_wilds_runner/"local"),
                        USERPROFILE=str(poni_wilds_runner/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(poni_wilds_runner))
        poni_wilds_mark="ALOLA_PRIMARY_V01_PONI_WILDS_BEACH_NATIVE_OK"
        poni_wilds_cold="ALOLA_PRIMARY_V01_PONI_WILDS_BEACH_REOPEN_OK"
        boot(game,poni_wilds_runner,"poni_wilds_v01",f"{nonce},{poni_wilds_mark},6074,2",poni_wilds_env,1,timeout=350)
        poni_wilds_sha=sha(poni_wilds_save)
        require(poni_wilds_sha!=poni_arrival_sha and list((poni_wilds_runner/"saves").iterdir())==[poni_wilds_save],
                "poni_wilds did not produce a single checkpoint")
        boot(game,poni_wilds_runner,"poni_wilds_v01_cold",f"{nonce},{poni_wilds_cold},6074,2",poni_wilds_env,1,timeout=170)
        require(sha(poni_wilds_save)==poni_wilds_sha and sha(poni_arrival_save)==poni_arrival_sha,"poni_wilds modified the earlier save")
        print(poni_wilds_mark,flush=True)
        print(poni_wilds_cold,flush=True)
        field_anchor,field_intro,field_back,field_rows=trial_poni_grass(poni_wilds_path.read_bytes(),tiles[route_slot],
            (maps_root/"poni_wild_encounters_usum.json").read_bytes())
        (data/"alola-primary-v01-poni-grass-anchor.txt").write_text(",".join(map(str,field_anchor)),encoding="ascii")
        (data/"alola-primary-v01-poni-grass.csv").write_text(field_rows,encoding="ascii")
        for tag,leg in (("intro",field_intro),("back",field_back)):
            (data/f"alola-primary-v01-poni-grass-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_poni_wild_encounters.rb","alola_primary_v01_poni_wild_encounters_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        poni_grass_runner=runner/"blue-alola-primary-poni-wild-encounters-profile"
        for subdir in ("appdata","local","home","saves"):
            (poni_grass_runner/subdir).mkdir(parents=True)
        poni_grass_save=poni_grass_runner/"saves"/poni_wilds_save.name
        shutil.copyfile(poni_wilds_save,poni_grass_save)
        require(sha(poni_grass_save)==poni_wilds_sha,"poni_wild_encounters needs authentic previous checkpoint")
        poni_grass_env=dict(env,APPDATA=str(poni_grass_runner/"appdata"),LOCALAPPDATA=str(poni_grass_runner/"local"),
                        USERPROFILE=str(poni_grass_runner/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(poni_grass_runner))
        poni_grass_mark="ALOLA_PRIMARY_V01_PONI_WILDS_GRASS_NATIVE_OK"
        poni_grass_cold="ALOLA_PRIMARY_V01_PONI_WILDS_GRASS_REOPEN_OK"
        boot(game,poni_grass_runner,"poni_wild_encounters_v01",f"{nonce},{poni_grass_mark},6074,2",poni_grass_env,1,timeout=420)
        poni_grass_sha=sha(poni_grass_save)
        require(poni_grass_sha==poni_wilds_sha and list((poni_grass_runner/"saves").iterdir())==[poni_grass_save],
                "poni_wild_encounters did not produce a single checkpoint")
        boot(game,poni_grass_runner,"poni_wild_encounters_v01_cold",f"{nonce},{poni_grass_cold},6074,2",poni_grass_env,1,timeout=170)
        require(sha(poni_grass_save)==poni_grass_sha and sha(poni_wilds_save)==poni_wilds_sha,"poni_wild_encounters modified the earlier save")
        print(poni_grass_mark,flush=True)
        print(poni_grass_cold,flush=True)
        poni_trainer_blob,poni_trainer_legs=mount_poni_trainers(poni_wilds_path.read_bytes(),tiles[route_slot])
        poni_wilds_path.write_bytes(poni_trainer_blob)
        issued[poni_wilds_path.name.casefold()]=sha(poni_wilds_path)
        for tag,leg in poni_trainer_legs.items():
            (data/f"alola-primary-v01-poni-trainers-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_poni_wilds_trainers.rb","alola_primary_v01_poni_wilds_trainers_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        poni_trainers_runner=runner/"blue-alola-primary-poni-wilds-trainers-profile"
        for subdir in ("appdata","local","home","saves"):
            (poni_trainers_runner/subdir).mkdir(parents=True)
        poni_trainers_save=poni_trainers_runner/"saves"/poni_grass_save.name
        shutil.copyfile(poni_grass_save,poni_trainers_save)
        require(sha(poni_trainers_save)==poni_grass_sha,"poni_wilds_trainers needs authentic previous checkpoint")
        poni_trainers_env=dict(env,APPDATA=str(poni_trainers_runner/"appdata"),LOCALAPPDATA=str(poni_trainers_runner/"local"),
                        USERPROFILE=str(poni_trainers_runner/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(poni_trainers_runner))
        poni_trainers_mark="ALOLA_PRIMARY_V01_PONI_WILDS_TRAINERS_NATIVE_OK"
        poni_trainers_cold="ALOLA_PRIMARY_V01_PONI_WILDS_TRAINERS_REOPEN_OK"
        boot(game,poni_trainers_runner,"poni_wilds_trainers_v01",f"{nonce},{poni_trainers_mark},6074,9",poni_trainers_env,1,timeout=720)
        poni_trainers_sha=sha(poni_trainers_save)
        require(poni_trainers_sha!=poni_grass_sha and list((poni_trainers_runner/"saves").iterdir())==[poni_trainers_save],
                "poni_wilds_trainers did not produce a single checkpoint")
        boot(game,poni_trainers_runner,"poni_wilds_trainers_v01_cold",f"{nonce},{poni_trainers_cold},6074,9",poni_trainers_env,1,timeout=170)
        require(sha(poni_trainers_save)==poni_trainers_sha and sha(poni_grass_save)==poni_grass_sha,"poni_wilds_trainers modified the earlier save")
        print(poni_trainers_mark,flush=True)
        print(poni_trainers_cold,flush=True)
        poni_item_maps,poni_item_legs=mount_poni_pickups(poni_wilds_path.read_bytes(),poni_beach_path.read_bytes(),tiles[route_slot])
        for mid,dest in ((6074,poni_wilds_path),(6073,poni_beach_path)):
            dest.write_bytes(poni_item_maps[mid])
            issued[dest.name.casefold()]=sha(dest)
        for tag,leg in poni_item_legs.items():
            (data/f"alola-primary-v01-poni-pickups-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_poni_pickups.rb","alola_primary_v01_poni_pickups_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        poni_items_runner=runner/"blue-alola-primary-poni-pickups-profile"
        for subdir in ("appdata","local","home","saves"):
            (poni_items_runner/subdir).mkdir(parents=True)
        poni_items_save=poni_items_runner/"saves"/poni_trainers_save.name
        shutil.copyfile(poni_trainers_save,poni_items_save)
        require(sha(poni_items_save)==poni_trainers_sha,"poni_pickups needs authentic previous checkpoint")
        poni_items_env=dict(env,APPDATA=str(poni_items_runner/"appdata"),LOCALAPPDATA=str(poni_items_runner/"local"),
                        USERPROFILE=str(poni_items_runner/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(poni_items_runner))
        poni_items_mark="ALOLA_PRIMARY_V01_PONI_WILDS_BEACH_ITEMS_NATIVE_OK"
        poni_items_cold="ALOLA_PRIMARY_V01_PONI_WILDS_BEACH_ITEMS_REOPEN_OK"
        boot(game,poni_items_runner,"poni_pickups_v01",f"{nonce},{poni_items_mark},6074,13",poni_items_env,1,timeout=480)
        poni_items_sha=sha(poni_items_save)
        require(poni_items_sha!=poni_trainers_sha and list((poni_items_runner/"saves").iterdir())==[poni_items_save],
                "poni_pickups did not produce a single checkpoint")
        boot(game,poni_items_runner,"poni_pickups_v01_cold",f"{nonce},{poni_items_cold},6074,13",poni_items_env,1,timeout=170)
        require(sha(poni_items_save)==poni_items_sha and sha(poni_trainers_save)==poni_trainers_sha,"poni_pickups modified the earlier save")
        print(poni_items_mark,flush=True)
        print(poni_items_cold,flush=True)
        poni_berry_blob,poni_berry_legs=mount_poni_berries(poni_wilds_path.read_bytes(),tiles[route_slot])
        poni_wilds_path.write_bytes(poni_berry_blob)
        issued[poni_wilds_path.name.casefold()]=sha(poni_wilds_path)
        for tag,leg in poni_berry_legs.items():
            (data/f"alola-primary-v01-poni-berries-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_poni_berry_piles.rb","alola_primary_v01_poni_berry_piles_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        poni_berries_runner=runner/"blue-alola-primary-poni-berries-profile"
        for subdir in ("appdata","local","home","saves"):
            (poni_berries_runner/subdir).mkdir(parents=True)
        poni_berries_save=poni_berries_runner/"saves"/poni_items_save.name
        shutil.copyfile(poni_items_save,poni_berries_save)
        require(sha(poni_berries_save)==poni_items_sha,"poni_berries needs authentic previous checkpoint")
        poni_berries_env=dict(env,APPDATA=str(poni_berries_runner/"appdata"),LOCALAPPDATA=str(poni_berries_runner/"local"),
                        USERPROFILE=str(poni_berries_runner/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(poni_berries_runner))
        poni_berries_mark="ALOLA_PRIMARY_V01_PONI_DAILY_BERRIES_NATIVE_OK"
        poni_berries_cold="ALOLA_PRIMARY_V01_PONI_DAILY_BERRIES_REOPEN_OK"
        boot(game,poni_berries_runner,"poni_berries_v01",f"{nonce},{poni_berries_mark},6074,16",poni_berries_env,1,timeout=630)
        poni_berries_sha=sha(poni_berries_save)
        require(poni_berries_sha!=poni_items_sha and list((poni_berries_runner/"saves").iterdir())==[poni_berries_save],
                "poni_berries did not produce a single checkpoint")
        boot(game,poni_berries_runner,"poni_berries_v01_cold",f"{nonce},{poni_berries_cold},6074,16",poni_berries_env,1,timeout=170)
        require(sha(poni_berries_save)==poni_berries_sha and sha(poni_items_save)==poni_items_sha,"poni_berries modified the earlier save")
        print(poni_berries_mark,flush=True)
        print(poni_berries_cold,flush=True)
        ancient_wilds,ancient_blob,ancient_legs=mount_ancient_poni((maps_root/"poni_ancient_usum_v01.json").read_bytes(),
            reg,tiles[route_slot],index,snap(data),poni_wilds_path.read_bytes())
        poni_wilds_path.write_bytes(ancient_wilds)
        issued[poni_wilds_path.name.casefold()]=sha(poni_wilds_path)
        ancient_poni_path=data/"Map6075.rxdata"
        with ancient_poni_path.open("xb") as out:
            out.write(ancient_blob)
        issued[ancient_poni_path.name.casefold()]=sha(ancient_poni_path)
        index[6075]=RubyObject("RPG::MapInfo",{"@name":b"[Alola QA] Ancient Poni Path","@parent_id":0,
            "@order":max(m.attrs["@order"] for m in index.values())+1,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,leg in ancient_legs.items():
            (data/f"alola-primary-v01-ancient-poni-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_ancient_poni_path.rb","alola_primary_v01_ancient_poni_path_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        ancient_poni_runner=runner/"blue-alola-primary-ancient-poni-path-profile"
        for subdir in ("appdata","local","home","saves"):
            (ancient_poni_runner/subdir).mkdir(parents=True)
        ancient_poni_save=ancient_poni_runner/"saves"/poni_berries_save.name
        shutil.copyfile(poni_berries_save,ancient_poni_save)
        require(sha(ancient_poni_save)==poni_berries_sha,"ancient_poni_path needs authentic previous checkpoint")
        ancient_poni_env=dict(env,APPDATA=str(ancient_poni_runner/"appdata"),LOCALAPPDATA=str(ancient_poni_runner/"local"),
                        USERPROFILE=str(ancient_poni_runner/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(ancient_poni_runner))
        ancient_poni_mark="ALOLA_PRIMARY_V01_ANCIENT_PONI_HAPU_NATIVE_OK"
        ancient_poni_cold="ALOLA_PRIMARY_V01_ANCIENT_PONI_HAPU_REOPEN_OK"
        boot(game,ancient_poni_runner,"ancient_poni_path_v01",f"{nonce},{ancient_poni_mark},6075,4",ancient_poni_env,1,timeout=330)
        ancient_poni_sha=sha(ancient_poni_save)
        require(ancient_poni_sha!=poni_berries_sha and list((ancient_poni_runner/"saves").iterdir())==[ancient_poni_save],
                "ancient_poni_path did not produce a single checkpoint")
        boot(game,ancient_poni_runner,"ancient_poni_path_v01_cold",f"{nonce},{ancient_poni_cold},6075,4",ancient_poni_env,1,timeout=170)
        require(sha(ancient_poni_save)==ancient_poni_sha and sha(poni_berries_save)==poni_berries_sha,"ancient_poni_path modified the earlier save")
        print(ancient_poni_mark,flush=True)
        print(ancient_poni_cold,flush=True)
        for name in ("alola_primary_v01_machamp_shove.rb","alola_primary_v01_machamp_shove_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        machamp_runner=runner/"blue-alola-primary-machamp-shove-profile"
        for subdir in ("appdata","local","home","saves"):
            (machamp_runner/subdir).mkdir(parents=True)
        machamp_save=machamp_runner/"saves"/ancient_poni_save.name
        shutil.copyfile(ancient_poni_save,machamp_save)
        require(sha(machamp_save)==ancient_poni_sha,"machamp_shove needs authentic previous checkpoint")
        machamp_env=dict(env,APPDATA=str(machamp_runner/"appdata"),LOCALAPPDATA=str(machamp_runner/"local"),
                        USERPROFILE=str(machamp_runner/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(machamp_runner))
        machamp_mark="ALOLA_PRIMARY_V01_MACHAMP_PAGER_NATIVE_OK"
        machamp_cold="ALOLA_PRIMARY_V01_MACHAMP_PAGER_REOPEN_OK"
        boot(game,machamp_runner,"machamp_shove_v01",f"{nonce},{machamp_mark},6075,4",machamp_env,1,timeout=260)
        machamp_sha=sha(machamp_save)
        require(machamp_sha!=ancient_poni_sha and list((machamp_runner/"saves").iterdir())==[machamp_save],
                "machamp_shove did not produce a single checkpoint")
        boot(game,machamp_runner,"machamp_shove_v01_cold",f"{nonce},{machamp_cold},6075,4",machamp_env,1,timeout=170)
        require(sha(machamp_save)==machamp_sha and sha(ancient_poni_save)==ancient_poni_sha,"machamp_shove modified the earlier save")
        print(machamp_mark,flush=True)
        print(machamp_cold,flush=True)
        hope_maps,hope_legs=mount_poni_hope((maps_root/"poni_breaker_coast_usum_v01.json").read_bytes(),
            (maps_root/"poni_hope_exterior_usum_v01.json").read_bytes(),reg,tiles[route_slot],index,snap(data),ancient_poni_path.read_bytes())
        ancient_poni_path.write_bytes(hope_maps[6075])
        issued[ancient_poni_path.name.casefold()]=sha(ancient_poni_path)
        for mid,label in ((6076,b"[Alola QA] Poni Breaker Coast"),(6077,b"[Alola QA] Hope exterior")):
            dest=data/f"Map{mid}.rxdata"
            with dest.open("xb") as out:
                out.write(hope_maps[mid])
            issued[dest.name.casefold()]=sha(dest)
            index[mid]=RubyObject("RPG::MapInfo",{"@name":label,"@parent_id":0,
                "@order":max(m.attrs["@order"] for m in index.values())+1,
                "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        poni_coast_path=data/"Map6076.rxdata"
        hope_exterior_path=data/"Map6077.rxdata"
        for tag,leg in hope_legs.items():
            (data/f"alola-primary-v01-poni-hope-approach-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_poni_hope_approach.rb","alola_primary_v01_poni_hope_approach_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        hope_approach_runner=runner/"blue-alola-primary-poni-hope-approach-profile"
        for subdir in ("appdata","local","home","saves"):
            (hope_approach_runner/subdir).mkdir(parents=True)
        hope_approach_save=hope_approach_runner/"saves"/machamp_save.name
        shutil.copyfile(machamp_save,hope_approach_save)
        require(sha(hope_approach_save)==machamp_sha,"poni_hope_approach needs authentic previous checkpoint")
        hope_approach_env=dict(env,APPDATA=str(hope_approach_runner/"appdata"),LOCALAPPDATA=str(hope_approach_runner/"local"),
                        USERPROFILE=str(hope_approach_runner/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(hope_approach_runner))
        hope_approach_mark="ALOLA_PRIMARY_V01_PONI_COAST_HOPE_APPROACH_NATIVE_OK"
        hope_approach_cold="ALOLA_PRIMARY_V01_PONI_COAST_HOPE_APPROACH_REOPEN_OK"
        boot(game,hope_approach_runner,"poni_hope_approach_v01",f"{nonce},{hope_approach_mark},6077,3",hope_approach_env,1,timeout=360)
        hope_approach_sha=sha(hope_approach_save)
        require(hope_approach_sha!=machamp_sha and list((hope_approach_runner/"saves").iterdir())==[hope_approach_save],
                "poni_hope_approach did not produce a single checkpoint")
        boot(game,hope_approach_runner,"poni_hope_approach_v01_cold",f"{nonce},{hope_approach_cold},6077,3",hope_approach_env,1,timeout=170)
        require(sha(hope_approach_save)==hope_approach_sha and sha(machamp_save)==machamp_sha,"poni_hope_approach modified the earlier save")
        print(hope_approach_mark,flush=True)
        print(hope_approach_cold,flush=True)
        palette_path=data/"Tilesets.rxdata"
        existing_palette=loads(palette_path.read_bytes())
        new_palette,hope_sheet,hope_slot=isolated_hope_floor(existing_palette)
        require(sha256(atlas(hope_slot)).hexdigest()==HOPE_RUINS_ATLAS,"wrong reviewed Ruins interior palette")
        hope_outer,hope_inner,hope_puzzle_legs=mount_hope_puzzle((maps_root/"poni_hope_interior_usum_v01.json").read_bytes(),
            reg,hope_sheet,tiles[route_slot],index,snap(data),hope_exterior_path.read_bytes())
        palette_path.write_bytes(serialize(new_palette))
        candidate_palette=sha(palette_path)
        require(loads(palette_path.read_bytes())[:-1]==existing_palette,"Hope alias modified a preexisting tileset")
        hope_exterior_path.write_bytes(hope_outer)
        issued[hope_exterior_path.name.casefold()]=sha(hope_exterior_path)
        hope_inner_path=data/"Map6108.rxdata"
        with hope_inner_path.open("xb") as out:
            out.write(hope_inner)
        issued[hope_inner_path.name.casefold()]=sha(hope_inner_path)
        index[6108]=RubyObject("RPG::MapInfo",{"@name":b"[Alola QA] Hope puzzle and altar","@parent_id":6077,
            "@order":max(m.attrs["@order"] for m in index.values())+1,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,leg in hope_puzzle_legs.items():
            (data/f"alola-primary-v01-hope-puzzle-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_poni_stone_puzzle.rb","alola_primary_v01_poni_stone_puzzle_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        hope_puzzle_runner=runner/"blue-alola-primary-poni-stone-puzzle-profile"
        for subdir in ("appdata","local","home","saves"):
            (hope_puzzle_runner/subdir).mkdir(parents=True)
        hope_puzzle_save=hope_puzzle_runner/"saves"/hope_approach_save.name
        shutil.copyfile(hope_approach_save,hope_puzzle_save)
        require(sha(hope_puzzle_save)==hope_approach_sha,"poni_stone_puzzle needs authentic previous checkpoint")
        hope_puzzle_env=dict(env,APPDATA=str(hope_puzzle_runner/"appdata"),LOCALAPPDATA=str(hope_puzzle_runner/"local"),
                        USERPROFILE=str(hope_puzzle_runner/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(hope_puzzle_runner))
        hope_puzzle_mark="ALOLA_PRIMARY_V01_HOPE_STONE_PUZZLE_NATIVE_OK"
        hope_puzzle_cold="ALOLA_PRIMARY_V01_HOPE_STONE_PUZZLE_REOPEN_OK"
        boot(game,hope_puzzle_runner,"poni_stone_puzzle_v01",f"{nonce},{hope_puzzle_mark},6108,5",hope_puzzle_env,1,timeout=350)
        hope_puzzle_sha=sha(hope_puzzle_save)
        require(hope_puzzle_sha!=hope_approach_sha and list((hope_puzzle_runner/"saves").iterdir())==[hope_puzzle_save],
                "poni_stone_puzzle did not produce a single checkpoint")
        boot(game,hope_puzzle_runner,"poni_stone_puzzle_v01_cold",f"{nonce},{hope_puzzle_cold},6108,5",hope_puzzle_env,1,timeout=170)
        require(sha(hope_puzzle_save)==hope_puzzle_sha and sha(hope_approach_save)==hope_approach_sha,"poni_stone_puzzle modified the earlier save")
        print(hope_puzzle_mark,flush=True)
        print(hope_puzzle_cold,flush=True)
        hapu_blob,hapu_legs=mount_hapu_ceremony(hope_inner_path.read_bytes(),hope_sheet)
        hope_inner_path.write_bytes(hapu_blob)
        issued[hope_inner_path.name.casefold()]=sha(hope_inner_path)
        for tag,leg in hapu_legs.items():
            (data/f"alola-primary-v01-hapu-ceremony-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_hapu_ceremony.rb","alola_primary_v01_hapu_ceremony_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        hapu_runner=runner/"blue-alola-primary-hapu-ceremony-profile"
        for subdir in ("appdata","local","home","saves"):
            (hapu_runner/subdir).mkdir(parents=True)
        hapu_save=hapu_runner/"saves"/hope_puzzle_save.name
        shutil.copyfile(hope_puzzle_save,hapu_save)
        require(sha(hapu_save)==hope_puzzle_sha,"hapu_ceremony needs authentic previous checkpoint")
        hapu_env=dict(env,APPDATA=str(hapu_runner/"appdata"),LOCALAPPDATA=str(hapu_runner/"local"),
                        USERPROFILE=str(hapu_runner/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(hapu_runner))
        hapu_mark="ALOLA_PRIMARY_V01_HAPU_CEREMONY_FLIGHT_NATIVE_OK"
        hapu_cold="ALOLA_PRIMARY_V01_HAPU_CEREMONY_FLIGHT_REOPEN_OK"
        boot(game,hapu_runner,"hapu_ceremony_v01",f"{nonce},{hapu_mark},6009,7",hapu_env,1,timeout=320)
        hapu_sha=sha(hapu_save)
        require(hapu_sha!=hope_puzzle_sha and list((hapu_runner/"saves").iterdir())==[hapu_save],
                "hapu_ceremony did not produce a single checkpoint")
        boot(game,hapu_runner,"hapu_ceremony_v01_cold",f"{nonce},{hapu_cold},6009,7",hapu_env,1,timeout=170)
        require(sha(hapu_save)==hapu_sha and sha(hope_puzzle_save)==hope_puzzle_sha,"hapu_ceremony modified the earlier save")
        print(hapu_mark,flush=True)
        print(hapu_cold,flush=True)
        exeggutor_village,exeggutor_blob,exeggutor_legs=mount_exeggutor_ferry((maps_root/"poni_exeggutor_island_usum_v01.json").read_bytes(),
            reg,tiles[route_slot],index,snap(data),seafolk_path.read_bytes())
        seafolk_path.write_bytes(exeggutor_village)
        issued[seafolk_path.name.casefold()]=sha(seafolk_path)
        exeggutor_path=data/"Map6078.rxdata"
        with exeggutor_path.open("xb") as out:
            out.write(exeggutor_blob)
        issued[exeggutor_path.name.casefold()]=sha(exeggutor_path)
        index[6078]=RubyObject("RPG::MapInfo",{"@name":b"[Alola QA] Exeggutor Island","@parent_id":0,
            "@order":max(m.attrs["@order"] for m in index.values())+1,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,leg in exeggutor_legs.items():
            (data/f"alola-primary-v01-exeggutor-ferry-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_exeggutor_ferry.rb","alola_primary_v01_exeggutor_ferry_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        exeggutor_ferry_runner=runner/"blue-alola-primary-exeggutor-ferry-profile"
        for subdir in ("appdata","local","home","saves"):
            (exeggutor_ferry_runner/subdir).mkdir(parents=True)
        exeggutor_ferry_save=exeggutor_ferry_runner/"saves"/hapu_save.name
        shutil.copyfile(hapu_save,exeggutor_ferry_save)
        require(sha(exeggutor_ferry_save)==hapu_sha,"exeggutor_ferry needs authentic previous checkpoint")
        exeggutor_ferry_env=dict(env,APPDATA=str(exeggutor_ferry_runner/"appdata"),LOCALAPPDATA=str(exeggutor_ferry_runner/"local"),
                        USERPROFILE=str(exeggutor_ferry_runner/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(exeggutor_ferry_runner))
        exeggutor_ferry_mark="ALOLA_PRIMARY_V01_EXEGGUTOR_FERRY_NATIVE_OK"
        exeggutor_ferry_cold="ALOLA_PRIMARY_V01_EXEGGUTOR_FERRY_REOPEN_OK"
        boot(game,exeggutor_ferry_runner,"exeggutor_ferry_v01",f"{nonce},{exeggutor_ferry_mark},6078,2",exeggutor_ferry_env,1,timeout=400)
        exeggutor_ferry_sha=sha(exeggutor_ferry_save)
        require(exeggutor_ferry_sha!=hapu_sha and list((exeggutor_ferry_runner/"saves").iterdir())==[exeggutor_ferry_save],
                "exeggutor_ferry did not produce a single checkpoint")
        boot(game,exeggutor_ferry_runner,"exeggutor_ferry_v01_cold",f"{nonce},{exeggutor_ferry_cold},6078,2",exeggutor_ferry_env,1,timeout=170)
        require(sha(exeggutor_ferry_save)==exeggutor_ferry_sha and sha(hapu_save)==hapu_sha,"exeggutor_ferry modified the earlier save")
        print(exeggutor_ferry_mark,flush=True)
        print(exeggutor_ferry_cold,flush=True)
        ex_rescue_blob,ex_rescue_legs=mount_exeggutor_rescue(exeggutor_path.read_bytes(),tiles[route_slot])
        exeggutor_path.write_bytes(ex_rescue_blob)
        issued[exeggutor_path.name.casefold()]=sha(exeggutor_path)
        for tag,leg in ex_rescue_legs.items():
            (data/f"alola-primary-v01-exeggutor-rescue-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_exeggutor_rescue.rb","alola_primary_v01_exeggutor_rescue_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        exeggutor_rescue_runner=runner/"blue-alola-primary-exeggutor-rescue-profile"
        for subdir in ("appdata","local","home","saves"):
            (exeggutor_rescue_runner/subdir).mkdir(parents=True)
        exeggutor_rescue_save=exeggutor_rescue_runner/"saves"/exeggutor_ferry_save.name
        shutil.copyfile(exeggutor_ferry_save,exeggutor_rescue_save)
        require(sha(exeggutor_rescue_save)==exeggutor_ferry_sha,"exeggutor_rescue needs authentic previous checkpoint")
        exeggutor_rescue_env=dict(env,APPDATA=str(exeggutor_rescue_runner/"appdata"),LOCALAPPDATA=str(exeggutor_rescue_runner/"local"),
                        USERPROFILE=str(exeggutor_rescue_runner/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(exeggutor_rescue_runner))
        exeggutor_rescue_mark="ALOLA_PRIMARY_V01_THREE_PINSIR_NATIVE_OK"
        exeggutor_rescue_cold="ALOLA_PRIMARY_V01_THREE_PINSIR_REOPEN_OK"
        boot(game,exeggutor_rescue_runner,"exeggutor_rescue_v01",f"{nonce},{exeggutor_rescue_mark},6078,5",exeggutor_rescue_env,1,timeout=460)
        exeggutor_rescue_sha=sha(exeggutor_rescue_save)
        require(exeggutor_rescue_sha!=exeggutor_ferry_sha and list((exeggutor_rescue_runner/"saves").iterdir())==[exeggutor_rescue_save],
                "exeggutor_rescue did not produce a single checkpoint")
        boot(game,exeggutor_rescue_runner,"exeggutor_rescue_v01_cold",f"{nonce},{exeggutor_rescue_cold},6078,5",exeggutor_rescue_env,1,timeout=170)
        require(sha(exeggutor_rescue_save)==exeggutor_rescue_sha and sha(exeggutor_ferry_save)==exeggutor_ferry_sha,"exeggutor_rescue modified the earlier save")
        print(exeggutor_rescue_mark,flush=True)
        print(exeggutor_rescue_cold,flush=True)
        flute_blob,flute_legs=mount_exeggutor_flute(exeggutor_path.read_bytes(),tiles[route_slot])
        exeggutor_path.write_bytes(flute_blob)
        issued[exeggutor_path.name.casefold()]=sha(exeggutor_path)
        for tag,leg in flute_legs.items():
            (data/f"alola-primary-v01-exeggutor-flute-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_exeggutor_flute.rb","alola_primary_v01_exeggutor_flute_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        exeggutor_flute_runner=runner/"blue-alola-primary-exeggutor-flute-profile"
        for subdir in ("appdata","local","home","saves"):
            (exeggutor_flute_runner/subdir).mkdir(parents=True)
        exeggutor_flute_save=exeggutor_flute_runner/"saves"/exeggutor_rescue_save.name
        shutil.copyfile(exeggutor_rescue_save,exeggutor_flute_save)
        require(sha(exeggutor_flute_save)==exeggutor_rescue_sha,"exeggutor_flute needs authentic previous checkpoint")
        exeggutor_flute_env=dict(env,APPDATA=str(exeggutor_flute_runner/"appdata"),LOCALAPPDATA=str(exeggutor_flute_runner/"local"),
                        USERPROFILE=str(exeggutor_flute_runner/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(exeggutor_flute_runner))
        exeggutor_flute_mark="ALOLA_PRIMARY_V01_EXEGGUTOR_EDITION_FLUTE_NATIVE_OK"
        exeggutor_flute_cold="ALOLA_PRIMARY_V01_EXEGGUTOR_EDITION_FLUTE_REOPEN_OK"
        boot(game,exeggutor_flute_runner,"exeggutor_flute_v01",f"{nonce},{exeggutor_flute_mark},6009,8",exeggutor_flute_env,1,timeout=410)
        exeggutor_flute_sha=sha(exeggutor_flute_save)
        require(exeggutor_flute_sha!=exeggutor_rescue_sha and list((exeggutor_flute_runner/"saves").iterdir())==[exeggutor_flute_save],
                "exeggutor_flute did not produce a single checkpoint")
        boot(game,exeggutor_flute_runner,"exeggutor_flute_v01_cold",f"{nonce},{exeggutor_flute_cold},6009,8",exeggutor_flute_env,1,timeout=170)
        require(sha(exeggutor_flute_save)==exeggutor_flute_sha and sha(exeggutor_rescue_save)==exeggutor_rescue_sha,"exeggutor_flute modified the earlier save")
        print(exeggutor_flute_mark,flush=True)
        print(exeggutor_flute_cold,flush=True)
        poni_skull_blob,poni_skull_legs=mount_poni_skull_gate(ancient_poni_path.read_bytes(),
            poni_wilds_path.read_bytes(),seafolk_path.read_bytes(),tiles[route_slot])
        ancient_poni_path.write_bytes(poni_skull_blob)
        issued[ancient_poni_path.name.casefold()]=sha(ancient_poni_path)
        for tag,leg in poni_skull_legs.items():
            (data/f"alola-primary-v01-poni-skull-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_poni_skull_gate.rb","alola_primary_v01_poni_skull_gate_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        poni_skull_runner=runner/"blue-alola-primary-poni-skull-gate-profile"
        for subdir in ("appdata","local","home","saves"):
            (poni_skull_runner/subdir).mkdir(parents=True)
        poni_skull_save=poni_skull_runner/"saves"/exeggutor_flute_save.name
        shutil.copyfile(exeggutor_flute_save,poni_skull_save)
        require(sha(poni_skull_save)==exeggutor_flute_sha,"poni_skull_gate needs authentic previous checkpoint")
        poni_skull_env=dict(env,APPDATA=str(poni_skull_runner/"appdata"),LOCALAPPDATA=str(poni_skull_runner/"local"),
                        USERPROFILE=str(poni_skull_runner/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(poni_skull_runner))
        poni_skull_mark="ALOLA_PRIMARY_V01_PONI_SKULL_POISONIUM_NATIVE_OK"
        poni_skull_cold="ALOLA_PRIMARY_V01_PONI_SKULL_POISONIUM_REOPEN_OK"
        boot(game,poni_skull_runner,"poni_skull_gate_v01",f"{nonce},{poni_skull_mark},6075,9",poni_skull_env,1,timeout=480)
        poni_skull_sha=sha(poni_skull_save)
        require(poni_skull_sha!=exeggutor_flute_sha and list((poni_skull_runner/"saves").iterdir())==[poni_skull_save],
                "poni_skull_gate did not produce a single checkpoint")
        boot(game,poni_skull_runner,"poni_skull_gate_v01_cold",f"{nonce},{poni_skull_cold},6075,9",poni_skull_env,1,timeout=170)
        require(sha(poni_skull_save)==poni_skull_sha and sha(exeggutor_flute_save)==exeggutor_flute_sha,"poni_skull_gate modified the earlier save")
        print(poni_skull_mark,flush=True)
        print(poni_skull_cold,flush=True)
        ancient_canyon_blob,canyon_entry_blob,canyon_entry_legs=mount_vast_poni_entry((maps_root/"vast_poni_canyon_usum_v01.json").read_bytes(),
            reg,tiles[route_slot],index,snap(data),ancient_poni_path.read_bytes())
        ancient_poni_path.write_bytes(ancient_canyon_blob)
        issued[ancient_poni_path.name.casefold()]=sha(ancient_poni_path)
        canyon_exterior_path=data/"Map6079.rxdata"
        with canyon_exterior_path.open("xb") as out:
            out.write(canyon_entry_blob)
        issued[canyon_exterior_path.name.casefold()]=sha(canyon_exterior_path)
        index[6079]=RubyObject("RPG::MapInfo",{"@name":b"[Alola QA] Vast Poni Canyon","@parent_id":0,
            "@order":max(m.attrs["@order"] for m in index.values())+1,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,leg in canyon_entry_legs.items():
            (data/f"alola-primary-v01-vast-poni-entry-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_vast_poni_entry.rb","alola_primary_v01_vast_poni_entry_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        canyon_entry_runner=runner/"blue-alola-primary-vast-poni-entry-profile"
        for subdir in ("appdata","local","home","saves"):
            (canyon_entry_runner/subdir).mkdir(parents=True)
        canyon_entry_save=canyon_entry_runner/"saves"/poni_skull_save.name
        shutil.copyfile(poni_skull_save,canyon_entry_save)
        require(sha(canyon_entry_save)==poni_skull_sha,"vast_poni_entry needs authentic previous checkpoint")
        canyon_entry_env=dict(env,APPDATA=str(canyon_entry_runner/"appdata"),LOCALAPPDATA=str(canyon_entry_runner/"local"),
                        USERPROFILE=str(canyon_entry_runner/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(canyon_entry_runner))
        canyon_entry_mark="ALOLA_PRIMARY_V01_VAST_PONI_RECON_NATIVE_OK"
        canyon_entry_cold="ALOLA_PRIMARY_V01_VAST_PONI_RECON_REOPEN_OK"
        boot(game,canyon_entry_runner,"vast_poni_entry_v01",f"{nonce},{canyon_entry_mark},6079,4",canyon_entry_env,1,timeout=400)
        canyon_entry_sha=sha(canyon_entry_save)
        require(canyon_entry_sha!=poni_skull_sha and list((canyon_entry_runner/"saves").iterdir())==[canyon_entry_save],
                "vast_poni_entry did not produce a single checkpoint")
        boot(game,canyon_entry_runner,"vast_poni_entry_v01_cold",f"{nonce},{canyon_entry_cold},6079,4",canyon_entry_env,1,timeout=170)
        require(sha(canyon_entry_save)==canyon_entry_sha and sha(poni_skull_save)==poni_skull_sha,"vast_poni_entry modified the earlier save")
        print(canyon_entry_mark,flush=True)
        print(canyon_entry_cold,flush=True)
        canyon_cave_slots=[i for i,t in enumerate(tiles) if getattr(t,"attrs",{}).get("@tileset_name")==b"Caves"]
        require(len(canyon_cave_slots)==1 and sha256(atlas(canyon_cave_slots[0])).hexdigest()==PONI_CAVES_ATLAS,
                "Vast Poni needs the exact approved Caves tileset")
        canyon_sheet=tiles[canyon_cave_slots[0]]
        canyon_outer,canyon_dry,canyon_dry_legs=mount_vast_poni_caves((maps_root/"vast_poni_canyon_interiors_usum_v01.json").read_bytes(),
            reg,canyon_sheet,tiles[route_slot],index,snap(data),canyon_exterior_path.read_bytes())
        canyon_exterior_path.write_bytes(canyon_outer)
        issued[canyon_exterior_path.name.casefold()]=sha(canyon_exterior_path)
        canyon_caves_path=data/"Map6109.rxdata"
        with canyon_caves_path.open("xb") as out:
            out.write(canyon_dry)
        issued[canyon_caves_path.name.casefold()]=sha(canyon_caves_path)
        index[6109]=RubyObject("RPG::MapInfo",{"@name":b"[Alola QA] Vast Poni caves","@parent_id":6079,
            "@order":max(m.attrs["@order"] for m in index.values())+1,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,leg in canyon_dry_legs.items():
            (data/f"alola-primary-v01-vast-poni-caves-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_vast_poni_caves.rb","alola_primary_v01_vast_poni_caves_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        canyon_galleries_runner=runner/"blue-alola-primary-vast-poni-caves-profile"
        for subdir in ("appdata","local","home","saves"):
            (canyon_galleries_runner/subdir).mkdir(parents=True)
        canyon_galleries_save=canyon_galleries_runner/"saves"/canyon_entry_save.name
        shutil.copyfile(canyon_entry_save,canyon_galleries_save)
        require(sha(canyon_galleries_save)==canyon_entry_sha,"vast_poni_caves needs authentic previous checkpoint")
        canyon_galleries_env=dict(env,APPDATA=str(canyon_galleries_runner/"appdata"),LOCALAPPDATA=str(canyon_galleries_runner/"local"),
                        USERPROFILE=str(canyon_galleries_runner/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(canyon_galleries_runner))
        canyon_galleries_mark="ALOLA_PRIMARY_V01_VAST_PONI_GALLERIES_NATIVE_OK"
        canyon_galleries_cold="ALOLA_PRIMARY_V01_VAST_PONI_GALLERIES_REOPEN_OK"
        boot(game,canyon_galleries_runner,"vast_poni_caves_v01",f"{nonce},{canyon_galleries_mark},6109,4",canyon_galleries_env,1,timeout=390)
        canyon_galleries_sha=sha(canyon_galleries_save)
        require(canyon_galleries_sha!=canyon_entry_sha and list((canyon_galleries_runner/"saves").iterdir())==[canyon_galleries_save],
                "vast_poni_caves did not produce a single checkpoint")
        boot(game,canyon_galleries_runner,"vast_poni_caves_v01_cold",f"{nonce},{canyon_galleries_cold},6109,4",canyon_galleries_env,1,timeout=170)
        require(sha(canyon_galleries_save)==canyon_galleries_sha and sha(canyon_entry_save)==canyon_entry_sha,"vast_poni_caves modified the earlier save")
        print(canyon_galleries_mark,flush=True)
        print(canyon_galleries_cold,flush=True)
        third_outer,third_inside,third_legs=mount_vast_poni_third((maps_root/"vast_poni_third_qa_v01.json").read_bytes(),
            reg,canyon_sheet,tiles[route_slot],index,snap(data),canyon_exterior_path.read_bytes())
        canyon_exterior_path.write_bytes(third_outer)
        issued[canyon_exterior_path.name.casefold()]=sha(canyon_exterior_path)
        canyon_third_path=data/"Map6110.rxdata"
        with canyon_third_path.open("xb") as out:
            out.write(third_inside)
        issued[canyon_third_path.name.casefold()]=sha(canyon_third_path)
        index[6110]=RubyObject("RPG::MapInfo",{"@name":b"[Alola QA] Canyon third gallery","@parent_id":6079,
            "@order":max(m.attrs["@order"] for m in index.values())+1,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,leg in third_legs.items():
            (data/f"alola-primary-v01-vast-poni-third-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_vast_poni_third.rb","alola_primary_v01_vast_poni_third_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        canyon_third_runner=runner/"blue-alola-primary-vast-poni-third-profile"
        for subdir in ("appdata","local","home","saves"):
            (canyon_third_runner/subdir).mkdir(parents=True)
        canyon_third_save=canyon_third_runner/"saves"/canyon_galleries_save.name
        shutil.copyfile(canyon_galleries_save,canyon_third_save)
        require(sha(canyon_third_save)==canyon_galleries_sha,"vast_poni_third needs authentic previous checkpoint")
        canyon_third_env=dict(env,APPDATA=str(canyon_third_runner/"appdata"),LOCALAPPDATA=str(canyon_third_runner/"local"),
                        USERPROFILE=str(canyon_third_runner/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(canyon_third_runner))
        canyon_third_mark="ALOLA_PRIMARY_V01_VAST_PONI_THIRD_GALLERY_NATIVE_OK"
        canyon_third_cold="ALOLA_PRIMARY_V01_VAST_PONI_THIRD_GALLERY_REOPEN_OK"
        boot(game,canyon_third_runner,"vast_poni_third_v01",f"{nonce},{canyon_third_mark},6110,5",canyon_third_env,1,timeout=410)
        canyon_third_sha=sha(canyon_third_save)
        require(canyon_third_sha!=canyon_galleries_sha and list((canyon_third_runner/"saves").iterdir())==[canyon_third_save],
                "vast_poni_third did not produce a single checkpoint")
        boot(game,canyon_third_runner,"vast_poni_third_v01_cold",f"{nonce},{canyon_third_cold},6110,5",canyon_third_env,1,timeout=170)
        require(sha(canyon_third_save)==canyon_third_sha and sha(canyon_galleries_save)==canyon_galleries_sha,"vast_poni_third modified the earlier save")
        print(canyon_third_mark,flush=True)
        print(canyon_third_cold,flush=True)
        valley_blob,valley_legs=mount_vast_poni_final_valley(canyon_exterior_path.read_bytes(),tiles[route_slot])
        canyon_exterior_path.write_bytes(valley_blob)
        issued[canyon_exterior_path.name.casefold()]=sha(canyon_exterior_path)
        for tag,leg in valley_legs.items():
            (data/f"alola-primary-v01-vast-poni-valley-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_vast_poni_final_valley.rb","alola_primary_v01_vast_poni_final_valley_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        canyon_valley_runner=runner/"blue-alola-primary-vast-poni-final-valley-profile"
        for subdir in ("appdata","local","home","saves"):
            (canyon_valley_runner/subdir).mkdir(parents=True)
        canyon_valley_save=canyon_valley_runner/"saves"/canyon_third_save.name
        shutil.copyfile(canyon_third_save,canyon_valley_save)
        require(sha(canyon_valley_save)==canyon_third_sha,"vast_poni_final_valley needs authentic previous checkpoint")
        canyon_valley_env=dict(env,APPDATA=str(canyon_valley_runner/"appdata"),LOCALAPPDATA=str(canyon_valley_runner/"local"),
                        USERPROFILE=str(canyon_valley_runner/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(canyon_valley_runner))
        canyon_valley_mark="ALOLA_PRIMARY_V01_VAST_PONI_VALLEY_NATIVE_OK"
        canyon_valley_cold="ALOLA_PRIMARY_V01_VAST_PONI_VALLEY_REOPEN_OK"
        boot(game,canyon_valley_runner,"vast_poni_final_valley_v01",f"{nonce},{canyon_valley_mark},6079,14",canyon_valley_env,1,timeout=480)
        canyon_valley_sha=sha(canyon_valley_save)
        require(canyon_valley_sha!=canyon_third_sha and list((canyon_valley_runner/"saves").iterdir())==[canyon_valley_save],
                "vast_poni_final_valley did not produce a single checkpoint")
        boot(game,canyon_valley_runner,"vast_poni_final_valley_v01_cold",f"{nonce},{canyon_valley_cold},6079,14",canyon_valley_env,1,timeout=170)
        require(sha(canyon_valley_save)==canyon_valley_sha and sha(canyon_third_save)==canyon_third_sha,"vast_poni_final_valley modified the earlier save")
        print(canyon_valley_mark,flush=True)
        print(canyon_valley_cold,flush=True)
        trial_ext,trial_inside,trial_legs=mount_captainless_trial(canyon_exterior_path.read_bytes(),canyon_caves_path.read_bytes(),
            canyon_sheet,tiles[route_slot])
        for dest,blob in ((canyon_exterior_path,trial_ext),(canyon_caves_path,trial_inside)):
            dest.write_bytes(blob)
            issued[dest.name.casefold()]=sha(dest)
        for tag,leg in trial_legs.items():
            (data/f"alola-primary-v01-captainless-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_captainless_trial.rb","alola_primary_v01_captainless_trial_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        canyon_trial_runner=runner/"blue-alola-primary-captainless-trial-profile"
        for subdir in ("appdata","local","home","saves"):
            (canyon_trial_runner/subdir).mkdir(parents=True)
        canyon_trial_save=canyon_trial_runner/"saves"/canyon_valley_save.name
        shutil.copyfile(canyon_valley_save,canyon_trial_save)
        require(sha(canyon_trial_save)==canyon_valley_sha,"captainless_trial needs authentic previous checkpoint")
        canyon_trial_env=dict(env,APPDATA=str(canyon_trial_runner/"appdata"),LOCALAPPDATA=str(canyon_trial_runner/"local"),
                        USERPROFILE=str(canyon_trial_runner/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(canyon_trial_runner))
        canyon_trial_mark="ALOLA_PRIMARY_V01_CAPTAINLESS_DRAGONIUM_NATIVE_OK"
        canyon_trial_cold="ALOLA_PRIMARY_V01_CAPTAINLESS_DRAGONIUM_REOPEN_OK"
        boot(game,canyon_trial_runner,"captainless_trial_v01",f"{nonce},{canyon_trial_mark},6109,10",canyon_trial_env,1,timeout=680)
        canyon_trial_sha=sha(canyon_trial_save)
        require(canyon_trial_sha!=canyon_valley_sha and list((canyon_trial_runner/"saves").iterdir())==[canyon_trial_save],
                "captainless_trial did not produce a single checkpoint")
        boot(game,canyon_trial_runner,"captainless_trial_v01_cold",f"{nonce},{canyon_trial_cold},6109,10",canyon_trial_env,1,timeout=170)
        require(sha(canyon_trial_save)==canyon_trial_sha and sha(canyon_valley_save)==canyon_valley_sha,"captainless_trial modified the earlier save")
        print(canyon_trial_mark,flush=True)
        print(canyon_trial_cold,flush=True)
        altar_trial_blob,altar_blob,altar_legs=mount_poni_altar((maps_root/"poni_altar_usum_v01.json").read_bytes(),
            reg,canyon_sheet,tiles[route_slot],index,snap(data),canyon_caves_path.read_bytes())
        canyon_caves_path.write_bytes(altar_trial_blob)
        issued[canyon_caves_path.name.casefold()]=sha(canyon_caves_path)
        altar_path=data/"Map6080.rxdata"
        with altar_path.open("xb") as out:
            out.write(altar_blob)
        issued[altar_path.name.casefold()]=sha(altar_path)
        index[6080]=RubyObject("RPG::MapInfo",{"@name":b"[Alola QA] Alola altar","@parent_id":0,
            "@order":max(m.attrs["@order"] for m in index.values())+1,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,leg in altar_legs.items():
            (data/f"alola-primary-v01-altar-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_altar_ceremony.rb","alola_primary_v01_altar_ceremony_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        altar_runner=runner/"blue-alola-primary-altar-ceremony-profile"
        for subdir in ("appdata","local","home","saves"):
            (altar_runner/subdir).mkdir(parents=True)
        altar_save=altar_runner/"saves"/canyon_trial_save.name
        shutil.copyfile(canyon_trial_save,altar_save)
        require(sha(altar_save)==canyon_trial_sha,"altar_ceremony needs authentic previous checkpoint")
        altar_env=dict(env,APPDATA=str(altar_runner/"appdata"),LOCALAPPDATA=str(altar_runner/"local"),
                        USERPROFILE=str(altar_runner/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(altar_runner))
        altar_mark="ALOLA_PRIMARY_V01_ALTAR_FUSION_DEFEAT_NATIVE_OK"
        altar_cold="ALOLA_PRIMARY_V01_ALTAR_FUSION_REOPEN_OK"
        boot(game,altar_runner,"altar_ceremony_v01",f"{nonce},{altar_mark},6080,8",altar_env,1,timeout=480)
        altar_sha=sha(altar_save)
        require(altar_sha!=canyon_trial_sha and list((altar_runner/"saves").iterdir())==[altar_save],
                "altar_ceremony did not produce a single checkpoint")
        boot(game,altar_runner,"altar_ceremony_v01_cold",f"{nonce},{altar_cold},6080,8",altar_env,1,timeout=170)
        require(sha(altar_save)==altar_sha and sha(canyon_trial_save)==canyon_trial_sha,"altar_ceremony modified the earlier save")
        print(altar_mark,flush=True)
        print(altar_cold,flush=True)
        altar_win_profile=runner/"blue-alola-primary-altar-win-profile"
        for subdir in ("appdata","local","home","saves"):
            (altar_win_profile/subdir).mkdir(parents=True)
        altar_win_save=altar_win_profile/"saves"/canyon_trial_save.name
        shutil.copyfile(canyon_trial_save,altar_win_save)
        win_env=dict(env,APPDATA=str(altar_win_profile/"appdata"),LOCALAPPDATA=str(altar_win_profile/"local"),
                     USERPROFILE=str(altar_win_profile/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(altar_win_profile))
        win_marker="ALOLA_PRIMARY_V01_ALTAR_FUSION_VICTORY_NATIVE_OK"
        boot(game,altar_win_profile,"altar_ceremony_v01_win",f"{nonce},{win_marker},6080,8",win_env,1,timeout=480)
        require(sha(altar_win_save)==canyon_trial_sha and sha(altar_save)==altar_sha,"altar win altered authoritative scenario saves")
        print(win_marker,flush=True)
        ultra_city_blob,ultra_city_legs=mount_ultra_warp_ride((maps_root/"ultra_megalopolis_usum_v01.json").read_bytes(),
            reg,tiles[route_slot],index,snap(data),altar_path.read_bytes())
        ultra_city_path=data/"Map6092.rxdata"
        with ultra_city_path.open("xb") as out:
            out.write(ultra_city_blob)
        issued[ultra_city_path.name.casefold()]=sha(ultra_city_path)
        index[6092]=RubyObject("RPG::MapInfo",{"@name":b"[Alola QA] Ultra Megalopolis","@parent_id":0,
            "@order":max(m.attrs["@order"] for m in index.values())+1,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,leg in ultra_city_legs.items():
            (data/f"alola-primary-v01-ultra-city-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_ultra_ride_course.rb","alola_primary_v01_ultra_warp_ride.rb","alola_primary_v01_ultra_warp_ride_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        ultra_city_runner=runner/"blue-alola-primary-ultra-warp-ride-profile"
        for subdir in ("appdata","local","home","saves"):
            (ultra_city_runner/subdir).mkdir(parents=True)
        ultra_city_save=ultra_city_runner/"saves"/altar_save.name
        shutil.copyfile(altar_save,ultra_city_save)
        require(sha(ultra_city_save)==altar_sha,"ultra_warp_ride needs authentic previous checkpoint")
        ultra_city_env=dict(env,APPDATA=str(ultra_city_runner/"appdata"),LOCALAPPDATA=str(ultra_city_runner/"local"),
                        USERPROFILE=str(ultra_city_runner/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(ultra_city_runner))
        ultra_city_mark="ALOLA_PRIMARY_V01_WARP_RIDE_FIRST_WHITE_NATIVE_OK"
        ultra_city_cold="ALOLA_PRIMARY_V01_WARP_RIDE_FIRST_WHITE_REOPEN_OK"
        boot(game,ultra_city_runner,"ultra_warp_ride_v01",f"{nonce},{ultra_city_mark},6092,2",ultra_city_env,1,timeout=360)
        ultra_city_sha=sha(ultra_city_save)
        require(ultra_city_sha!=altar_sha and list((ultra_city_runner/"saves").iterdir())==[ultra_city_save],
                "ultra_warp_ride did not produce a single checkpoint")
        boot(game,ultra_city_runner,"ultra_warp_ride_v01_cold",f"{nonce},{ultra_city_cold},6092,2",ultra_city_env,1,timeout=170)
        require(sha(ultra_city_save)==ultra_city_sha and sha(altar_save)==altar_sha,"ultra_warp_ride modified the earlier save")
        print(ultra_city_mark,flush=True)
        print(ultra_city_cold,flush=True)
        tower_city,tower_blob,tower_legs=mount_megalo_tower((maps_root/"megalo_tower_usum_v01.json").read_bytes(),
            reg,tiles[home_slot],tiles[route_slot],index,snap(data),ultra_city_path.read_bytes())
        ultra_city_path.write_bytes(tower_city)
        issued[ultra_city_path.name.casefold()]=sha(ultra_city_path)
        megalo_tower_path=data/"Map6093.rxdata"
        with megalo_tower_path.open("xb") as out:
            out.write(tower_blob)
        issued[megalo_tower_path.name.casefold()]=sha(megalo_tower_path)
        index[6093]=RubyObject("RPG::MapInfo",{"@name":b"[Alola QA] Megalo Tower","@parent_id":6092,
            "@order":max(m.attrs["@order"] for m in index.values())+1,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,leg in tower_legs.items():
            (data/f"alola-primary-v01-megalo-tower-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_megalo_tower.rb","alola_primary_v01_megalo_tower_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        megalo_tower_runner=runner/"blue-alola-primary-megalo-tower-profile"
        for subdir in ("appdata","local","home","saves"):
            (megalo_tower_runner/subdir).mkdir(parents=True)
        megalo_tower_save=megalo_tower_runner/"saves"/ultra_city_save.name
        shutil.copyfile(ultra_city_save,megalo_tower_save)
        require(sha(megalo_tower_save)==ultra_city_sha,"megalo_tower needs authentic previous checkpoint")
        megalo_tower_env=dict(env,APPDATA=str(megalo_tower_runner/"appdata"),LOCALAPPDATA=str(megalo_tower_runner/"local"),
                        USERPROFILE=str(megalo_tower_runner/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(megalo_tower_runner))
        megalo_tower_mark="ALOLA_PRIMARY_V01_MEGALO_TOWER_ELEVATOR_NATIVE_OK"
        megalo_tower_cold="ALOLA_PRIMARY_V01_MEGALO_TOWER_ELEVATOR_REOPEN_OK"
        boot(game,megalo_tower_runner,"megalo_tower_v01",f"{nonce},{megalo_tower_mark},6093,3",megalo_tower_env,1,timeout=350)
        megalo_tower_sha=sha(megalo_tower_save)
        require(megalo_tower_sha!=ultra_city_sha and list((megalo_tower_runner/"saves").iterdir())==[megalo_tower_save],
                "megalo_tower did not produce a single checkpoint")
        boot(game,megalo_tower_runner,"megalo_tower_v01_cold",f"{nonce},{megalo_tower_cold},6093,3",megalo_tower_env,1,timeout=170)
        require(sha(megalo_tower_save)==megalo_tower_sha and sha(ultra_city_save)==ultra_city_sha,"megalo_tower modified the earlier save")
        print(megalo_tower_mark,flush=True)
        print(megalo_tower_cold,flush=True)
        megalo_tower_path.write_bytes(mount_ultra_necrozma(megalo_tower_path.read_bytes(),tiles[home_slot]))
        issued[megalo_tower_path.name.casefold()]=sha(megalo_tower_path)
        for name in ("alola_primary_v01_ultra_necrozma.rb","alola_primary_v01_ultra_necrozma_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        ultra_boss_runner=runner/"blue-alola-primary-ultra-necrozma-profile"
        for subdir in ("appdata","local","home","saves"):
            (ultra_boss_runner/subdir).mkdir(parents=True)
        ultra_boss_save=ultra_boss_runner/"saves"/megalo_tower_save.name
        shutil.copyfile(megalo_tower_save,ultra_boss_save)
        require(sha(ultra_boss_save)==megalo_tower_sha,"ultra_necrozma needs authentic previous checkpoint")
        ultra_boss_env=dict(env,APPDATA=str(ultra_boss_runner/"appdata"),LOCALAPPDATA=str(ultra_boss_runner/"local"),
                        USERPROFILE=str(ultra_boss_runner/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(ultra_boss_runner))
        ultra_boss_mark="ALOLA_PRIMARY_V01_ULTRA_NECROZMA_NATIVE_OK"
        ultra_boss_cold="ALOLA_PRIMARY_V01_ULTRA_NECROZMA_REOPEN_OK"
        boot(game,ultra_boss_runner,"ultra_necrozma_v01",f"{nonce},{ultra_boss_mark},6093,4",ultra_boss_env,1,timeout=560)
        ultra_boss_sha=sha(ultra_boss_save)
        require(ultra_boss_sha!=megalo_tower_sha and list((ultra_boss_runner/"saves").iterdir())==[ultra_boss_save],
                "ultra_necrozma did not produce a single checkpoint")
        boot(game,ultra_boss_runner,"ultra_necrozma_v01_cold",f"{nonce},{ultra_boss_cold},6093,4",ultra_boss_env,1,timeout=170)
        require(sha(ultra_boss_save)==ultra_boss_sha and sha(megalo_tower_save)==megalo_tower_sha,"ultra_necrozma modified the earlier save")
        print(ultra_boss_mark,flush=True)
        print(ultra_boss_cold,flush=True)
        restored,return_legs=mount_ultra_return(altar_path.read_bytes(),ultra_city_path.read_bytes(),tiles[route_slot])
        altar_path.write_bytes(restored)
        issued[altar_path.name.casefold()]=sha(altar_path)
        for tag,leg in return_legs.items():
            (data/f"alola-primary-v01-ultra-return-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_ultra_return.rb","alola_primary_v01_ultra_return_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        ultra_back_runner=runner/"blue-alola-primary-ultra-return-profile"
        for subdir in ("appdata","local","home","saves"):
            (ultra_back_runner/subdir).mkdir(parents=True)
        ultra_back_save=ultra_back_runner/"saves"/ultra_boss_save.name
        shutil.copyfile(ultra_boss_save,ultra_back_save)
        require(sha(ultra_back_save)==ultra_boss_sha,"ultra_return needs authentic previous checkpoint")
        ultra_back_env=dict(env,APPDATA=str(ultra_back_runner/"appdata"),LOCALAPPDATA=str(ultra_back_runner/"local"),
                        USERPROFILE=str(ultra_back_runner/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(ultra_back_runner))
        ultra_back_mark="ALOLA_PRIMARY_V01_ULTRA_RETURN_NATIVE_OK"
        ultra_back_cold="ALOLA_PRIMARY_V01_ULTRA_RETURN_REOPEN_OK"
        boot(game,ultra_back_runner,"ultra_return_v01",f"{nonce},{ultra_back_mark},6080,3",ultra_back_env,1,timeout=470)
        ultra_back_sha=sha(ultra_back_save)
        require(ultra_back_sha!=ultra_boss_sha and list((ultra_back_runner/"saves").iterdir())==[ultra_back_save],
                "ultra_return did not produce a single checkpoint")
        boot(game,ultra_back_runner,"ultra_return_v01_cold",f"{nonce},{ultra_back_cold},6080,3",ultra_back_env,1,timeout=170)
        require(sha(ultra_back_save)==ultra_back_sha and sha(ultra_boss_save)==ultra_boss_sha,"ultra_return modified the earlier save")
        print(ultra_back_mark,flush=True)
        print(ultra_back_cold,flush=True)
        village,studio,studio_legs=mount_mina_houseboat((maps_root/"mina_houseboat_usum_v01.json").read_bytes(),
            reg,tiles[home_slot],tiles[route_slot],index,snap(data),seafolk_path.read_bytes())
        seafolk_path.write_bytes(village)
        issued[seafolk_path.name.casefold()]=sha(seafolk_path)
        mina_houseboat_path=data/"Map6111.rxdata"
        with mina_houseboat_path.open("xb") as out:
            out.write(studio)
        issued[mina_houseboat_path.name.casefold()]=sha(mina_houseboat_path)
        index[6111]=RubyObject("RPG::MapInfo",{"@name":b"[Alola QA] Mina Houseboat","@parent_id":6009,
            "@order":max(m.attrs["@order"] for m in index.values())+1,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        for tag,leg in studio_legs.items():
            (data/f"alola-primary-v01-mina-houseboat-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_mina_houseboat.rb","alola_primary_v01_mina_houseboat_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        mina_studio_runner=runner/"blue-alola-primary-mina-houseboat-profile"
        for subdir in ("appdata","local","home","saves"):
            (mina_studio_runner/subdir).mkdir(parents=True)
        mina_studio_save=mina_studio_runner/"saves"/ultra_back_save.name
        shutil.copyfile(ultra_back_save,mina_studio_save)
        require(sha(mina_studio_save)==ultra_back_sha,"mina_houseboat needs authentic previous checkpoint")
        mina_studio_env=dict(env,APPDATA=str(mina_studio_runner/"appdata"),LOCALAPPDATA=str(mina_studio_runner/"local"),
                        USERPROFILE=str(mina_studio_runner/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(mina_studio_runner))
        mina_studio_mark="ALOLA_PRIMARY_V01_MINA_HOUSEBOAT_NATIVE_OK"
        mina_studio_cold="ALOLA_PRIMARY_V01_MINA_HOUSEBOAT_REOPEN_OK"
        boot(game,mina_studio_runner,"mina_houseboat_v01",f"{nonce},{mina_studio_mark},6111,2",mina_studio_env,1,timeout=390)
        mina_studio_sha=sha(mina_studio_save)
        require(mina_studio_sha!=ultra_back_sha and list((mina_studio_runner/"saves").iterdir())==[mina_studio_save],
                "mina_houseboat did not produce a single checkpoint")
        boot(game,mina_studio_runner,"mina_houseboat_v01_cold",f"{nonce},{mina_studio_cold},6111,2",mina_studio_env,1,timeout=170)
        require(sha(mina_studio_save)==mina_studio_sha and sha(ultra_back_save)==ultra_back_sha,"mina_houseboat modified the earlier save")
        print(mina_studio_mark,flush=True)
        print(mina_studio_cold,flush=True)
        mina_blob,mina_leg=mount_mina_trial(mina_houseboat_path.read_bytes(),tiles[home_slot])
        mina_houseboat_path.write_bytes(mina_blob)
        issued[mina_houseboat_path.name.casefold()]=sha(mina_houseboat_path)
        (data/"alola-primary-v01-mina-trial-walk.csv").write_text(
            "\n".join(",".join(map(str,row)) for row in mina_leg)+"\n",encoding="ascii")
        mina_donor=game/"Graphics/Trainers/LASS.png"
        require(mina_donor.is_file(),"Authorized Kanto Mina placeholder not in the game fixture")
        with (game/"Graphics/Trainers/ALOLA_V01_MINA_QA.png").open("xb") as out:
            out.write(mina_donor.read_bytes())
        for name in ("alola_primary_v01_mina_trial.rb","alola_primary_v01_mina_trial_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        mina_pink_runner=runner/"blue-alola-primary-mina-trial-profile"
        for subdir in ("appdata","local","home","saves"):
            (mina_pink_runner/subdir).mkdir(parents=True)
        mina_pink_save=mina_pink_runner/"saves"/mina_studio_save.name
        shutil.copyfile(mina_studio_save,mina_pink_save)
        require(sha(mina_pink_save)==mina_studio_sha,"mina_trial needs authentic previous checkpoint")
        mina_pink_env=dict(env,APPDATA=str(mina_pink_runner/"appdata"),LOCALAPPDATA=str(mina_pink_runner/"local"),
                        USERPROFILE=str(mina_pink_runner/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(mina_pink_runner))
        mina_pink_mark="ALOLA_PRIMARY_V01_MINA_PINK_PETAL_NATIVE_OK"
        mina_pink_cold="ALOLA_PRIMARY_V01_MINA_PINK_PETAL_REOPEN_OK"
        boot(game,mina_pink_runner,"mina_trial_v01",f"{nonce},{mina_pink_mark},6111,3",mina_pink_env,1,timeout=560)
        mina_pink_sha=sha(mina_pink_save)
        require(mina_pink_sha!=mina_studio_sha and list((mina_pink_runner/"saves").iterdir())==[mina_pink_save],
                "mina_trial did not produce a single checkpoint")
        boot(game,mina_pink_runner,"mina_trial_v01_cold",f"{nonce},{mina_pink_cold},6111,3",mina_pink_env,1,timeout=170)
        require(sha(mina_pink_save)==mina_pink_sha and sha(mina_studio_save)==mina_studio_sha,"mina_trial modified the earlier save")
        print(mina_pink_mark,flush=True)
        print(mina_pink_cold,flush=True)
        cemetery_link,cemetery_blob,cemetery_legs=mount_cemetery((maps_root/"hauoli_cemetery_usum_v01.json").read_bytes(),
            reg,tiles[route_slot],index,snap(data),route2_path.read_bytes(),hauoli_path.read_bytes())
        route2_path.write_bytes(cemetery_link)
        issued[route2_path.name.casefold()]=sha(route2_path)
        cemetery_path=data/"Map6033.rxdata"
        with cemetery_path.open("xb") as out:
            out.write(cemetery_blob)
        issued[cemetery_path.name.casefold()]=sha(cemetery_path)
        index[6033]=RubyObject("RPG::MapInfo",{"@name":b"[Alola QA] Hauoli Cemetery","@parent_id":6011,
            "@order":max(v.attrs["@order"] for v in index.values())+1,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        mina_history=[(11,15)]+[(x,y) for _,x,y in mina_leg]
        cemetery_legs["leave_mina"]=[({2:8,8:2,4:6,6:4}[mina_leg[i][0]],*mina_history[i])
            for i in range(len(mina_leg)-1,-1,-1)]
        for tag,leg in cemetery_legs.items():
            mid={"hauoli":6001,"route2":6011,"leave_mina":6111}.get(tag,6033)
            (data/f"alola-primary-v01-cemetery-{tag}.csv").write_text(
                "\n".join(",".join(map(str,(direction,mid,x,y))) for direction,x,y in leg)+"\n",encoding="ascii")
        for name in ("alola_primary_v01_hauoli_cemetery.rb","alola_primary_v01_hauoli_cemetery_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        cemetery_petal_runner=runner/"blue-alola-primary-cemetery-petal-profile"
        for subdir in ("appdata","local","home","saves"):
            (cemetery_petal_runner/subdir).mkdir(parents=True)
        cemetery_petal_save=cemetery_petal_runner/"saves"/mina_pink_save.name
        shutil.copyfile(mina_pink_save,cemetery_petal_save)
        require(sha(cemetery_petal_save)==mina_pink_sha,"cemetery_petal needs authentic previous checkpoint")
        cemetery_petal_env=dict(env,APPDATA=str(cemetery_petal_runner/"appdata"),LOCALAPPDATA=str(cemetery_petal_runner/"local"),
                        USERPROFILE=str(cemetery_petal_runner/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(cemetery_petal_runner))
        cemetery_petal_mark="ALOLA_PRIMARY_V01_CEMETERY_ORANGE_PETAL_NATIVE_OK"
        cemetery_petal_cold="ALOLA_PRIMARY_V01_CEMETERY_ORANGE_PETAL_REOPEN_OK"
        boot(game,cemetery_petal_runner,"cemetery_petal_v01",f"{nonce},{cemetery_petal_mark},6033,3",cemetery_petal_env,1,timeout=600)
        cemetery_petal_sha=sha(cemetery_petal_save)
        require(cemetery_petal_sha!=mina_pink_sha and list((cemetery_petal_runner/"saves").iterdir())==[cemetery_petal_save],
                "cemetery_petal did not produce a single checkpoint")
        boot(game,cemetery_petal_runner,"cemetery_petal_v01_cold",f"{nonce},{cemetery_petal_cold},6033,3",cemetery_petal_env,1,timeout=170)
        require(sha(cemetery_petal_save)==cemetery_petal_sha and sha(mina_pink_save)==mina_pink_sha,"cemetery_petal modified the earlier save")
        print(cemetery_petal_mark,flush=True)
        print(cemetery_petal_cold,flush=True)
        two_petals,two_legs=mount_lush_petals(lush_path.read_bytes(),tiles[route_slot])
        lush_path.write_bytes(two_petals)
        issued[lush_path.name.casefold()]=sha(lush_path)
        for tag,leg in two_legs.items():
            (data/f"alola-primary-v01-lush-petals-{tag}.csv").write_text(
                "\n".join(",".join(map(str,row)) for row in leg)+"\n",encoding="ascii")
        for type_id in ("ALOLA_V01_MALLOW_QA","ALOLA_V01_LANA_QA"):
            with (game/f"Graphics/Trainers/{type_id}.png").open("xb") as out:
                out.write(mina_donor.read_bytes())
        for name in ("alola_primary_v01_lush_petals.rb","alola_primary_v01_lush_petals_native.rb"):
            shutil.copy2(Path(__file__).with_name(name),data/name)
        lush_petals_runner=runner/"blue-alola-primary-lush-petals-profile"
        for subdir in ("appdata","local","home","saves"):
            (lush_petals_runner/subdir).mkdir(parents=True)
        lush_petals_save=lush_petals_runner/"saves"/cemetery_petal_save.name
        shutil.copyfile(cemetery_petal_save,lush_petals_save)
        require(sha(lush_petals_save)==cemetery_petal_sha,"lush_petals needs authentic previous checkpoint")
        lush_petals_env=dict(env,APPDATA=str(lush_petals_runner/"appdata"),LOCALAPPDATA=str(lush_petals_runner/"local"),
                        USERPROFILE=str(lush_petals_runner/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(lush_petals_runner))
        lush_petals_mark="ALOLA_PRIMARY_V01_LUSH_TWO_PETALS_NATIVE_OK"
        lush_petals_cold="ALOLA_PRIMARY_V01_LUSH_TWO_PETALS_REOPEN_OK"
        boot(game,lush_petals_runner,"lush_petals_v01",f"{nonce},{lush_petals_mark},6048,2",lush_petals_env,1,timeout=600)
        lush_petals_sha=sha(lush_petals_save)
        require(lush_petals_sha!=cemetery_petal_sha and list((lush_petals_runner/"saves").iterdir())==[lush_petals_save],
                "lush_petals did not produce a single checkpoint")
        boot(game,lush_petals_runner,"lush_petals_v01_cold",f"{nonce},{lush_petals_cold},6048,2",lush_petals_env,1,timeout=170)
        require(sha(lush_petals_save)==lush_petals_sha and sha(cemetery_petal_save)==cemetery_petal_sha,"lush_petals modified the earlier save")
        print(lush_petals_mark,flush=True)
        print(lush_petals_cold,flush=True)
        wela_path.write_bytes(mount_wela_petals(wela_path.read_bytes(),tiles[route_slot]))
        issued[wela_path.name.casefold()]=sha(wela_path)
        for type_id in ("ALOLA_V01_KIAWE_PETAL_QA","ALOLA_V01_DAVID_PETAL_QA"):
            with (game/f"Graphics/Trainers/{type_id}.png").open("xb") as out:
                out.write(grand_graphic)
        shutil.copy2(Path(__file__).with_name("alola_primary_v01_wela_petals.rb"),data/"alola_primary_v01_wela_petals.rb")
        petal_yard=data/"Map6067.rxdata"
        late_house=mount_final_petals(petal_yard.read_bytes(),house_path.read_bytes(),tiles[route_slot],tiles[home_slot])
        for mid,target in ((6067,petal_yard),(6103,house_path)):
            target.write_bytes(late_house[mid])
            issued[target.name.casefold()]=sha(target)
        with (game/"Graphics/Trainers/ALOLA_V01_SOPHOCLES_PETAL_QA.png").open("xb") as out:
            out.write(donor)
        shutil.copy2(Path(__file__).with_name("alola_primary_v01_final_petals.rb"),data/"alola_primary_v01_final_petals.rb")
        mina_houseboat_path.write_bytes(mount_mina_totem(mina_houseboat_path.read_bytes(),tiles[home_slot]))
        issued[mina_houseboat_path.name.casefold()]=sha(mina_houseboat_path)
        shutil.copy2(Path(__file__).with_name("alola_primary_v01_mina_totem.rb"),data/"alola_primary_v01_mina_totem.rb")
        exeggutor_path.write_bytes(mount_hapu_grand_trial(exeggutor_path.read_bytes(),tiles[route_slot]))
        issued[exeggutor_path.name.casefold()]=sha(exeggutor_path)
        with (game/"Graphics/Trainers/ALOLA_V01_HAPU_GRAND_QA.png").open("xb") as out:
            out.write(mina_donor.read_bytes())
        shutil.copy2(Path(__file__).with_name("alola_primary_v01_hapu_grand_trial.rb"),data/"alola_primary_v01_hapu_grand_trial.rb")
        base_paths=mount_lanakila_base((maps_root/"lanakila_outside_usum_v01.json").read_bytes(),
            (maps_root/"lanakila_caves_usum_v01.json").read_bytes(),reg,tiles[route_slot],canyon_sheet,
            index,snap(data),tapu_path.read_bytes())
        tapu_path.write_bytes(base_paths[6007])
        issued[tapu_path.name.casefold()]=sha(tapu_path)
        lanakila_base_path=data/"Map6112.rxdata"
        lanakila_cave_path=data/"Map6071.rxdata"
        for mid,target,label,parent in ((6112,lanakila_base_path,b"Base de Lanakila",6007),
                                        (6071,lanakila_cave_path,b"Cavernas de Lanakila",6112)):
            with target.open("xb") as out:
                out.write(base_paths[mid])
            issued[target.name.casefold()]=sha(target)
            index[mid]=RubyObject("RPG::MapInfo",{"@name":b"[Alola QA] "+label,"@parent_id":parent,
                "@order":max(v.attrs["@order"] for v in index.values())+1,
                "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        shutil.copy2(Path(__file__).with_name("alola_primary_v01_lanakila.rb"),data/"alola_primary_v01_lanakila.rb")
        high_pass=mount_lanakila_pass((maps_root/"lanakila_outside_usum_v01.json").read_bytes(),
            (maps_root/"lanakila_caves_usum_v01.json").read_bytes(),reg,tiles[route_slot],canyon_sheet,
            index,snap(data),lanakila_cave_path.read_bytes())
        lanakila_cave_path.write_bytes(high_pass[6071])
        issued[lanakila_cave_path.name.casefold()]=sha(lanakila_cave_path)
        lanakila_crater_path=data/"Map6113.rxdata"
        lanakila_summit_path=data/"Map6114.rxdata"
        for mid,target,label,parent in ((6113,lanakila_crater_path,b"Cratera e patamares de Lanakila",6071),
                                        (6114,lanakila_summit_path,b"Pico de Lanakila",6113)):
            with target.open("xb") as out:
                out.write(high_pass[mid])
            issued[target.name.casefold()]=sha(target)
            index[mid]=RubyObject("RPG::MapInfo",{"@name":b"[Alola QA] "+label,"@parent_id":parent,
                "@order":max(v.attrs["@order"] for v in index.values())+1,
                "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        infos.write_bytes(serialize(index))
        shutil.copy2(Path(__file__).with_name("alola_primary_v01_lanakila_pass.rb"),data/"alola_primary_v01_lanakila_pass.rb")
        lanakila_crater_path.write_bytes(mount_lanakila_necrozma(lanakila_crater_path.read_bytes(),tiles[route_slot]))
        issued[lanakila_crater_path.name.casefold()]=sha(lanakila_crater_path)
        shutil.copy2(Path(__file__).with_name("alola_primary_v01_lanakila_necrozma.rb"),data/"alola_primary_v01_lanakila_necrozma.rb")
    finally:
        plugin_cache.write_bytes(stock_cache)
    require(plugin_cache.read_bytes()==stock_cache,"scratch plugin cache changed")
    require(snap(data)=={**stock,**issued} and loads(infos.read_bytes())==index
            and sha(data/"Tilesets.rxdata")==candidate_palette
            and {p.name:sha(p) for p in (profile/"saves").iterdir() if p.is_file()}==after_grant,
            "Hau replay altered map assets or the opening save")
    require(snap(original_data)==original_hash and
            all(sha(original_data/k)==v for k,v in protected.items()),"original harness changed")
    receipt.write_text(json.dumps({"marker":CASE,"native_warps":2,"old_maps":len(stock),
        "persisted_door_events":2,"approved_home_steps":len(steps),"npc_and_prop_events":4,"route_pickup_events":2,"item_activation_exercised":True,"full_bag_fixture":True,"cold_reload":True,"native_land_terrain_cells":len(grass),"wild_battles_exercised":True,"wild_capture_count":1,"wild_capture_fixture_ball":"QUICKBALL","no_captures_on_path_or_before_starter":True,"bound_native_grass_cells":78,"native_generated_wild_pokemon":960,"active_candidate_tables":2,"route_door":[42,36],"route_arrival":[42,37],
        "verdant_chamber_roundtrip":True,"verdant_chamber_cold":True,"verdant_chamber_candidate_id":CHAMBER,
        "verdant_final_den_native_battles":2,"verdant_final_den_cold":True,"verdant_final_den_native_edition":"ULTRA_SUN",
        "verdant_skull_native_battles":2,"verdant_skull_cold":True,"verdant_skull_double_crossing":True,
        "verdant_bridge_runtime_both_directions":True,"verdant_bridge_midspan_cold":True,
        "verdant_bridge_deck_width":14,"verdant_bridge_both_directions":True,"verdant_bridge_census":bridge_census,
        "verdant_second_den_native_battles":2,"verdant_second_den_cold":True,
        "verdant_first_den_native_battles":2,"verdant_first_den_cold":True,
        "verdant_offer_native":True,"verdant_offer_cold":True,"verdant_trial_exit_locked":True,
        "route2_center_hau_native":True,"route2_center_hau_cold":True,"route2_center_hau_revives":3,
        "verdant_capture_native":True,"verdant_capture_cold":True,"verdant_caught_species":caught["caught"][1],
        "verdant_caught_form":caught["caught"][2],"verdant_caught_ball":caught["caught"][4],"verdant_capture_route3_open":False,
        "verdant_ilima_release_native":True,"verdant_ilima_release_cold":True,
        "verdant_ilima_release_capture_required":False,"verdant_ilima_route3_mounted":False,
        "kukui_z_move_native":True,"kukui_z_move_cold":True,"kukui_z_move":"BREAKNECKBLITZ",
        "approved_route3_west_seam_native":True,"approved_route3_west_seam_cold":True,
        "approved_route3_verdant_return_safe":True,"approved_route3_other_exits_mounted":False,
        "verdant_wild_table_native":True,"verdant_wild_native_draws":600,"verdant_wild_source_range":[8,11],
        "verdant_wild_source_weights":[35,35,30],"verdant_wild_route3_open":False,
        "verdant_post_recon_native":True,"verdant_post_recon_cold":True,
        "verdant_post_recon_battles":0,"verdant_post_recon_exit_to_route2":True,"verdant_post_recon_route3_open":False,
        "verdant_reward_native":True,"verdant_reward_cold":True,"verdant_reward_normalium":1,
        "verdant_reward_great_balls":10,"verdant_reward_kept_route3_sealed":True,
        "verdant_gallery_native":True,"verdant_gallery_cold":True,"verdant_totem_open":True,"verdant_totem_native":True,"verdant_totem_cold":True,"verdant_totem_sos_count":1,"verdant_totem_route3_open":False,
        "route2_recon_native_dialogue":True,"route2_recon_cold":True,"route2_recon_battles":0,
        "berry_fields_surface_pickups":4,"berry_fields_surface_sticker":True,"berry_fields_surface_cold":True,
        "berry_fields_native":True,"berry_fields_cold":True,"berry_fields_oran_sitrus_once":True,
        "big_wave_skull_native":True,"big_wave_skull_cold":True,"big_wave_fresh_water_once":True,
        "route2_beach_native_roundtrip":True,"route2_beach_cold_return":True,
        "route2_crab_native_cut":True,"route2_crab_sprite_source":stock_crab.stem,
        "route2_native_ekans_ambush":True,"route2_native_ekans_ambush_cold":True,
        "route2_native_field_step_capture":True,"route2_native_land_tables":6,"route2_native_land_cells":15,"route2_native_wild_generated":1080,
        "approved_route2_native_grass_census":26,"approved_route2_roundtrip":True,"approved_route2_cold_return":True,"route2_adjacent_exits_sealed":True,
        "hauoli_north_revives_once":True,"hauoli_north_full_bag_retry":True,"hauoli_north_tauros_moved":True,"hauoli_north_cold_reopen":True,
        "hauoli_malasada_grunt_retry":True,"hauoli_ilima_heal_once":True,"hauoli_malasada_native_wins":2,"hauoli_malasada_battles_cold_reopen":True,
        "hauoli_commercial_sticker_once":True,"hauoli_malasada_intro":True,"hauoli_commercial_cold_reopen":True,
        "hauoli_bureau_entry":True,"hauoli_pikachu_seen_not_captured":True,"hauoli_finder_cold_reopen":True,
        "school_exit_owned_story_cues":4,"tauros_clears_approach":True,"school_exit_cold_reopen":True,"hauoli_first_entry":True,"hauoli_cold_reopen":True,"route02_sealed":True,
        "school_student_native_wins":5,"school_reward_transactions":True,"school_upper_unlock_after_students":True,"school_story_reopen":True,
        "school_building_entry_owned":True,"school_building_entry_cold_reopen":True,"school_native_wild_cells":len(school_grass),"school_upper_locked":True,
        "schoolyard_map_6030_approved":True,"schoolyard_native_roundtrip":True,"school_city_gate_preserved":True,"schoolyard_cold_reopen":True,
        "iki_mahalo_transfers":6,"iki_mahalo_physical_steps":len(itinerary),
        "iki_gate_denials":2,"hau_receipt_fixture":True,"hau_real_win":True,"hau_loss_retry":True,"hau_cold_reopen":True,
        "lillie_heal":True,"spearow_native_battles":2,"spearow_rescue_open":True,"nebby_reward_delivered":True,"nebby_rescue_cues":6,"sparkling_stone_unique":True,"stone_cold_reopen":True,"hala_handoff":True,"iki_native_pokedex":True,"iki_native_pokedex_cold_reopen":True,"festival_invitation":True,"hala_cold_reopen":True,"lab_map_6031_approved":True,"lab_lillie_guide":True,"lab_rotom_reopen":True,"lab_transfer_roundtrip":True,"eclipse_after_rotom_native":True,"eclipse_cold_reopen":True,"outskirts_trainer_wins":3,"outskirts_awakening_once":True,"outskirts_cold_reopen":True,"outskirts_center_qa_only_id":CENTER_MAP,"outskirts_center_palette_isolated_alias":center_palette_added,"outskirts_center_native_recovery":True,"outskirts_center_cold_reopen":True,"tutorial_before_festival":True,"festival_loss_retry":True,"festival_ring_unique":True,"festival_cold_reopen":True,"kukui_tutorial_caught_demo":True,"kukui_tutorial_pokeballs":10,"kukui_tutorial_potions":5,"kukui_tutorial_cold_reopen":True,"ruins_opened":False,
        "preserved":True,"save_files":1,"installed":False,"other_exits_opened":False},
        sort_keys=True)+"\n",encoding="utf8")
    print(receipt.read_text(encoding="utf8"))
    print(CASE)
    print("ALOLA_PRIMARY_V01_NATIVE_ZONES_TWO_TABLES_OK")
    print("ALOLA_PRIMARY_V01_WILD_FIELD_CAPTURE_OK")
    print(transit_marker)
    print(hau_marker)
    print(cold_hau)
    print(lillie_marker)
    print(rescue_marker)
    print(stone_reopen)
    print(hala_marker)
    print(hala_reopen)
    print("ALOLA_PRIMARY_V01_IKI_NATIVE_POKEDEX_REOPEN_OK")
    print(fest_mark)
    print(fest_cold)
    print(lab_mark)
    print(lab_cold)
    print(eclipse_mark)
    print(eclipse_cold)
    print(outskirts_mark)
    print(outskirts_cold)
    print(center_mark)
    print(center_cold)
    print(school_mark)
    print(school_cold)
    print(entry_mark)
    print(entry_cold)
    print(story_mark)
    print(story_cold)
    print(exit_mark)
    print(exit_cold)
    print(city_mark)
    print(city_cold)
    print(bureau_mark)
    print(bureau_cold)
    print(commercial_mark)
    print(commercial_cold)
    print(battle_mark)
    print(battle_cold)
    print(north_mark)
    print(north_cold)
    print(route2_mark)
    print(route2_cold)
    print(land_mark)
    print(field_mark)
    print(ambush_mark)
    print(ambush_cold)
    print(beach_mark)
    print(beach_cold)
    print("ALOLA_PRIMARY_V01_LOAN_TUTORIAL_FESTIVAL_ORDER_NATIVE_OK")
    print(kukui_mark)
    print(kukui_cold)


if __name__=="__main__":
    main()
