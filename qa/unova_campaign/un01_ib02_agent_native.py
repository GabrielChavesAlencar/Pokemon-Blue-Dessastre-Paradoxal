"""Prove only the Unova courier in the disposable 992-map Windows game."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import tempfile
import zlib

from source_inventory import ROOT, git_blob, loads, require
from stage import serialize
from un02_bianca_mount import ENTRY, TILESETS, PALETTE_FILE, EVENT_CLASSES, FRLG_PINS, unpack_source
from un01_ib02_unova_overlay import MAPS, PILOT, HOUSE, palette_id, signature
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump

TAG="UNOVA_IB02_AGENT_992_NATIVE_ROUNDTRIP_RELOAD_OK"
QA_ROOT=Path(__file__).resolve().parent
CANDIDATES=(4078,4047)
RESERVES={4018,4040,4066,4067}


def digest(raw):
    return sha256(raw).hexdigest()


def write_new(path, raw):
    with path.open("xb") as out:
        out.write(raw)


def native_index(game, overlay, source_palette):
    data=game/"Data"
    infos_path=game/ENTRY
    tiles_path=game/TILESETS
    original=loads(infos_path.read_bytes())
    source=loads((overlay/ENTRY).read_bytes())
    require(len(original)==990 and len(source)==992 and 9077 in original and
            not (set(CANDIDATES)|RESERVES)&original.keys(), "runtime map ownership changed")
    require({p for p in original if 4000<=p<5000}==set(range(4000,4007)),
            "native base Unova ownership changed")
    proposed=dict(original)
    last=max(row.attrs["@order"] for row in original.values())
    for inc,(n,parent) in enumerate(zip(CANDIDATES,(4002,4005)),1):
        entry=source[n]
        require(entry.attrs["@parent_id"]==parent,"wrong candidate map parent")
        entry.attrs["@order"]=last+inc
        proposed[n]=entry
    idx=serialize(proposed)
    reloaded=loads(idx)
    require(len(reloaded)==992 and all(reloaded[n]==v for n,v in original.items()),
            "original runtime index entries changed")

    original_tiles=loads(tiles_path.read_bytes())
    overlay_tiles=loads((overlay/TILESETS).read_bytes())
    tiles=list(original_tiles)
    native_pilot=palette_id(tiles,PILOT)
    overlay_pilot=palette_id(overlay_tiles,PILOT)
    require(signature(tiles[native_pilot])==signature(overlay_tiles[overlay_pilot]),"native palette drift")
    require(not any(t and t.attrs.get("@tileset_name")==HOUSE for t in tiles),"house already in runtime")
    house=overlay_tiles[palette_id(overlay_tiles,HOUSE)]
    old_house=house.attrs["@id"]
    house.attrs["@id"]=len(tiles)
    tiles.append(house)
    tile_data=serialize(tiles)
    require(loads(tile_data)[:-1]==original_tiles,"prior runtime palette entries changed")
    slots={overlay_pilot:native_pilot,old_house:house.attrs["@id"]}
    keep={p.name:digest(p.read_bytes()) for p in data.glob("Map*.rxdata")
          if (m:=re.fullmatch(r"Map([0-9]+)\.rxdata",p.name)) and int(m[1]) not in MAPS}
    require(len(keep)==983,"other native map inventory changed")
    require(not (overlay/PALETTE_FILE).exists() and not any(overlay.rglob("*.png")) and
            digest(source_palette)==FRLG_PINS["Graphics/Tilesets/Interior general.png"],
            "house palette must come from the pinned source, not from the map overlay")
    paths={ENTRY:idx,TILESETS:tile_data,PALETTE_FILE:source_palette}
    for n in sorted(MAPS):
        rel=f"Data/Map{n}.rxdata"
        world=loads((overlay/rel).read_bytes())
        world.attrs["@tileset_id"]=slots[world.attrs["@tileset_id"]]
        paths[rel]=serialize(world,EVENT_CLASSES)
        require((game/rel).is_file()==(n not in CANDIDATES),"native map target ownership differs")
    for rel,raw in paths.items():
        if rel in (ENTRY,TILESETS) or rel in {f"Data/Map{n}.rxdata" for n in range(4000,4007)}:
            (game/rel).write_bytes(raw)
        else:
            write_new(game/rel,raw)
    return sorted(proposed),paths,keep


def diagnostic_script():
    template=(ROOT/"qa/mapid_lab/unova_lab_native_doors.rb").read_bytes().replace(b"\r\n",b"\n")
    require(git_blob(template)=="3607f24045fe5fabc9180cfaa61fdd3868c241c6","historic native helper drift")
    parts=template.split(b"  def self.run\n")
    require(len(parts)==2,"historic native helper framing changed")
    return parts[0]+b"end\n"+(QA_ROOT/"un01_ib02_agent_native.rb").read_bytes()

def patched_main(raw):
    mar=Marshal(raw)
    rows=mar.read()
    main=[r for r in rows if r[1]==b"Main"]
    require(mar.i==len(raw) and len(main)==1,"native script archive drift")
    code=zlib.decompress(main[0][2]).decode("utf-8")
    anchor="    Game.set_up_system"
    startup="    Compiler.main"
    require(code.count(anchor)==1 and code.count(startup)==1 and "BlueUnovaIB02QA" not in code,
            "native startup anchors changed")
    # Keep the same boot as an installed game. Compiler.main also registers
    # RegionTravel's real map/scene hooks in non-debug mode on every process.
    code=code.replace(startup,"    $DEBUG=false\n"+startup,1)
    code=code.replace(anchor,'''    begin
      load "Data/blue-unova-ib02-agent-probe.rb"
      BlueUnovaIB02QA.prepare_profile
      Game.set_up_system
      BlueUnovaIB02QA.play
    rescue Exception => e
      parts=[]
      error=e
      4.times do
        break unless error
        parts<<error.class.to_s<<error.message
        parts.concat(Array(error.backtrace).first(8))
        error=error.cause
      end
      note=parts.join("\\n")
      path=File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"stage.txt")
      File.open(path,"ab") { |f| f.write("\\n"+note) }
      warn note
      exit! 1
    end
    exit
'''.rstrip(),1)
    main[0][2]=RubyString(zlib.compress(code.encode("utf-8")))
    return b"\x04\x08"+dump(rows)


def native_guard():
    text=(ROOT/"scripts/mapid_windows/JohtoTravel.rb").read_text(encoding="utf-8-sig")
    body,=re.findall(r"(?ms)^  def self\.unova_points\n.*?^  end\n",text)
    old="index.is_a?(Hash) && index.size == 990 &&"
    require(body.count(old)==1 and "metadata.outdoor_map" in body and "[30,23]" in body,
            "stock travel guard shape changed")
    body=body.replace(old,"BlueUnovaIB02QA.qa_index?(index) &&",1)
    return ("module BlueRegionTravel\n"+body+"end\n").encode("utf-8")


def run(temp, overlay, mesa, frlg_archive):
    require(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
            os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified" and
            os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
            temp==Path(os.environ["RUNNER_TEMP"]).resolve(strict=True) and
            ROOT==Path(os.environ["GITHUB_WORKSPACE"]).resolve(strict=True), "hosted Unova runtime only")
    from scripts.mapid_windows.runtime_prepare import prepare
    runtime=prepare(temp,mesa=mesa)
    require(runtime==ROOT/".blue-work/kanto-mapid-reindexed-182","not a disposable prepared game")
    # This runner-only tree is moved to a short path before any 992 patch.
    game=temp/"blue-unova-native"
    require(not game.exists(),"native scratch already exists")
    runtime.rename(game)
    with tempfile.TemporaryDirectory(dir=temp,prefix="unova-frlg-house-") as palette_temp:
        source=unpack_source(frlg_archive,Path(palette_temp))
        source_palette=source("Graphics/Tilesets/Interior general.png")
    ids,changed,unchanged=native_index(game,overlay,source_palette)
    from un01_ib02_story_bundle import compose
    from un01_ib02_original_art import assets, audit
    art_report=audit()
    art_files=assets()
    for rel,raw in art_files.items():
        write_new(game/rel,raw)
    bundle,bundle_receipt,story_config=compose(game)
    data=game/"Data"
    type_catalogs=[n for n in ("trainer_types.dat","trainertypes.dat") if (data/n).is_file()]
    require(len(type_catalogs)==1,"native trainer-type catalog missing or ambiguous")
    catalogs={n:digest((data/n).read_bytes()) for n in ("items.dat",type_catalogs[0],"trainers.dat")}
    print("UNOVA_IB02_STORY_BUNDLE_PREFLIGHT_ONLY",
          json.dumps({**bundle_receipt,"type_catalog":type_catalogs[0]},sort_keys=True),flush=True)
    write_new(game/"Data/blue-unova-ib02-story.rb",bundle)
    write_new(game/"Data/blue-mapid-un02-native-config.dat",serialize(story_config))
    starter=os.environ.get("BLUE_UNOVA_QA_STARTER","SNIVY")
    rivals={"SNIVY":("OSHAWOTT","TEPIG"),"TEPIG":("SNIVY","OSHAWOTT"),"OSHAWOTT":("TEPIG","SNIVY")}
    require(starter in rivals,"unsupported scratch starter")
    bianca,cheren=rivals[starter]
    nonce=secrets.token_hex(16)
    write_new(game/"Data/blue-unova-ib02-agent.cfg",serialize({b"ids":ids,b"nonce":nonce.encode("ascii"),b"starter":starter.encode("ascii")}))
    write_new(game/"Data/blue-unova-ib02-agent-guard.rb",native_guard())
    write_new(game/"Data/blue-unova-ib02-agent-probe.rb",diagnostic_script())
    scripts=game/"Data/Scripts.rxdata"
    original=scripts.read_bytes()
    scripts.write_bytes(patched_main(original))
    for name in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
        source=mesa/"x64"/name
        if source.is_file():
            write_new(game/name,source.read_bytes())
    require((game/"opengl32.dll").is_file(),"verified renderer missing")
    with tempfile.TemporaryDirectory(dir=temp,prefix="ua-") as local:
        profile=Path(local)
        for d in ("appdata","localappdata","saves"):
            (profile/d).mkdir()
        env={k:v for k,v in os.environ.items() if not any(t in k.upper() for t in ("TOKEN","SECRET","PASSWORD"))}
        env.update(APPDATA=str(profile/"appdata"),LOCALAPPDATA=str(profile/"localappdata"),
                   USERPROFILE=str(profile),BLUE_MAPID_PROFILE=str(profile),BLUE_MAPID_NONCE=nonce,
                   GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")
        log=profile/"native.log"
        with log.open("xb") as out:
            try:
                rc=subprocess.run([str(game/"Game.exe")],cwd=game,env=env,stdin=subprocess.DEVNULL,
                                  stdout=out,stderr=subprocess.STDOUT,timeout=420,check=False).returncode
            except subprocess.TimeoutExpired:
                rc="timeout"
        receipt=profile/"agent-proof.txt"
        if rc!=0 or not receipt.is_file():
            stage=profile/"stage.txt"
            detail=stage.read_text(encoding="utf-8",errors="replace")[-9500:] if stage.is_file() else "before Ruby"
            traces=[]
            for name in ("cheren-watch.txt","cheren-tail.txt"):
                evidence=profile/name
                if evidence.is_file():
                    traces.append(name+"\n"+evidence.read_text(encoding="utf-8",errors="replace")[-5500:])
            raise RuntimeError(f"Unova native courier failed ({rc}): {detail}\n"+
                               "\n".join(traces)+"\n"+log.read_text(errors="replace")[-2400:])
        proof=receipt.read_text(encoding="ascii").strip().split(",")
        require(proof[:2]==[nonce,"9077:4002:9077"] and len(proof)==32 and
                proof[2].isdigit() and int(proof[2])>0 and proof[3:6]==["1","2","1"] and proof[7:11]==["1","2:2:2:1:2:1","1","1"] and proof[11].isdigit() and int(proof[11])>0 and
                proof[12] in {"0","1"} and proof[13:20]==["1","3","1","1","5","2","1"] and proof[20] in {"1","2","3","4","5"} and proof[21:24]==["2","2","1"] and
                proof[24] in {"0","1"} and proof[25].isdigit() and int(proof[25])>=30 and proof[26:]==["1","2","1","3","1",starter] and
                re.fullmatch(r"[1-9][0-9]*(?::[1-9][0-9]*){33}",proof[6]) is not None,
                "native itinerary/reload receipt mismatch")
    require(all(digest((game/"Data"/n).read_bytes())==d for n,d in unchanged.items()),
            "runtime changed a map outside Unova")
    require(all((game/rel).read_bytes()==raw for rel,raw in changed.items()),
            "engine changed the compiled Unova overlay")
    require(all(digest((game/"Data"/n).read_bytes())==d for n,d in catalogs.items()),
            "runtime rewrote shared item or trainer catalogs")
    require(all((game/rel).read_bytes()==raw for rel,raw in art_files.items()),
            "native run modified provisional image bytes")
    scripts.write_bytes(original)
    print("UNOVA_IB02_STORY_BUNDLE_NATIVE_LOAD_ONLY",
          json.dumps({**bundle_receipt,"xtransceiver_in_memory":True,"shared_catalogs_unchanged":True,
                      "story_events_played":"starter_gift,rivals,xtransceiver,bianca_home,juniper,town_map,route1_group,capture,center,plasma,n_first,route2_shoes,route2_bianca","published":False},sort_keys=True),flush=True)
    print("UNOVA_IB02_ARRIVAL_HOME_STARTER_NATIVE_RELOAD_OK",
          json.dumps({"doors":[4002,4001,4000,4001,4002,4003,4002,4078,4002,4003,4002,4004,4005,4006,4005,4047,4005,4004,4002,
                                     4001,4000,4001,4002,4078,4002,4003,4002,4004,4005,4006,4005,4047,4005,4004,4002],"door_steps":[int(n) for n in proof[6].split(":")],
                      "starter":starter,"level":5,"grants":1,"from_npc":True,"disk_reload":1,
                      "canal_unchanged":True,"personal_saves":0,"published":False},sort_keys=True),flush=True)
    print("UNOVA_IB02_BEDROOM_BOTH_LOSSES_XTRANSCEIVER_NATIVE_RELOAD_OK",
          json.dumps({"opponents":[f"{bianca}:5",f"{cheren}:5"],"native_results":[2,2],
                      "cheren_loss_advances":True,"native_forced_switches":int(proof[30]),
                      "bianca_loss_advances":True,"bianca_rematch_blocked":True,"xtransceiver_absent_before_cheren":True,
                      "cheren_healed_before_battle":True,"xtransceiver_grants":1,
                      "native_stats_confirmations":int(proof[11]),
                      "rival_repeats":0,"reloaded":1,"canal_unchanged":True,
                      "personal_saves":0,"published":False},sort_keys=True),flush=True)
    print("UNOVA_IB02_BIANCA_HOME_JUNIPER_TOWN_MAP_NATIVE_RELOAD_OK",
          json.dumps({"house":4078,"bianca_lines":3,"juniper_pokedex":1,"town_map_before":int(proof[12]),
                      "town_map_after":1,"story_repeats":0,"door_traversals":34,"disk_reload":1,
                      "canal_unchanged":True,"personal_saves":0,"published":False},sort_keys=True),flush=True)
    print("UNOVA_IB02_ROUTE1_GROUP_CAPTURE_NATIVE_RELOAD_OK",
          json.dumps({"route":4004,"blocked_before_town_map":True,"group_lines":2,"native_animated_patrat":1,"native_throws":int(proof[20]),
                      "additional_pokeballs":5,"repeats":0,"door_traversals":34,"disk_reload":1,
                      "canal_unchanged":True,"personal_saves":0,"published":False},sort_keys=True),flush=True)
    print("UNOVA_IB02_ACCUMULA_PLASMA_N_LOSS_RETRY_NATIVE_RELOAD_OK",
          json.dumps({"center_lines":2,"plasma_lines":2,"n_opponent":"PURRLOIN:7",
                      "n_moves":["SCRATCH","GROWL"],"native_n_results":[2,1],"route2_blocked_before_n":True,
                      "route2_still_blocked_after_loss":True,"wallet_unchanged":True,
                      "route2_traversed":True,"repeats":0,"door_traversals":34,"disk_reload":1,
                      "canal_unchanged":True,"personal_saves":0,"published":False},sort_keys=True),flush=True)
    print("UNOVA_IB02_ROUTE2_SHOES_NORTH_CLOSED_NATIVE_RELOAD_OK",
          json.dumps({"route":4047,"route_round_trips":2,"corridor_steps":int(proof[25]),
                      "running_preexisting":bool(int(proof[24])),"running_enabled":True,"shoe_event_once":True,
                      "preference_unchanged":True,"striaton_closed":True,"bianca_route2_not_played":False,
                      "door_traversals":34,"disk_reload":1,"canal_unchanged":True,
                      "personal_saves":0,"published":False},sort_keys=True),flush=True)
    print("UNOVA_IB02_ROUTE2_BIANCA_LOSS_WIN_NATIVE_RELOAD_OK",
          json.dumps({"route":4047,"authored_opponents":["LILLIPUP:6",f"{bianca}:7"],
                      "effective_opponents":["LILLIPUP:7",f"{bianca}:7"],"native_results":[2,1],
                      "first_loss_did_not_advance":True,"repeats":0,"striaton_closed":True,
                      "disk_reload":1,"personal_saves":0,"published":False},sort_keys=True),flush=True)
    print("UNOVA_UN01_BIANCA_KANTO_DIRECT_SOURCE_NATIVE_992_OK",
          json.dumps({"source_member":"Graphics/Tilesets/Interior general.png","tileset_sha256":digest(source_palette),
                      "graphics_in_overlay":0,"house_map":4078,"house_scene_lines":int(proof[14]),
                      "door_traversals":34,"native_reloads":1,"other_maps_preserved":len(unchanged),
                      "other_mapinfos_preserved":990,"published":False},sort_keys=True),flush=True)
    print("UNOVA_UN01_ORIGINAL_PLACEHOLDERS_NATIVE_992_OK",
          json.dumps({**art_report,"native_bitmaps":len(art_files),"portraits_in_real_battles":int(proof[29]),
                      "bw1_identity_unchanged":True,"door_traversals":34,"native_reloads":1,
                      "other_maps_preserved":len(unchanged),"published":False},sort_keys=True),flush=True)
    print("UNOVA_IB02_CHOSEN_STARTER_END_TO_END_NATIVE_OK",
          json.dumps({"starter":starter,"opponents_in_bedroom":[bianca,cheren],"bianca_route2_partner":bianca,
                      "one_grant":True,"same_starter_after_reload":True,"native_save_fixture":True,
                      "published":False,"personal_saves":0},sort_keys=True),flush=True)
    print(TAG,json.dumps({"maps":len(ids),"route":[9077,4002,9077],"steps":int(proof[2]),
                         "disk_reload":1,"travel_menu_choices":2,"existing_maps_outside_unova_untouched":len(unchanged),
                         "candidate_story_scripts_mounted":True,"personal_saves":0,"published":False},sort_keys=True),flush=True)
