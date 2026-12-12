"""G01V: stock forest encounters, fog and same-owner native rescue/Mom reward."""
import importlib
import importlib.util
from hashlib import sha1
import json
import os
import re
from pathlib import Path
import secrets
import shutil
import subprocess
import sys

import galar_g01l_windows_native as prior
import galar_g01m_windows_opening_trio as tri
from galar_postwick_pilot import ROOT,check,loads,obj,serialize
import galar_g01o_windows_home as home_runner

PREVIOUS="17c272921c58297ca0eb436dac7e5776fac0a7d4"
MARKER="MAPID_GALAR_G01V_NATIVE_WEALD_RESCUE_AND_MOM_OK"
NO_WIN=MARKER
U_CHASE_SHA="ac388dc64d65a30d4bff5edcb5c6a4ceadb979da"
CHAPTER_HEAD="e6b9c5b0af90d4f049ba0a557cfffdb48eba2fc5"
BATTLE_HEAD="6b07ea9bb953a326fee687d59f831545b9ca0bae"
REVISION="4e56a332e4a776ded829af6552e60165cae95459"
HOP_HEAD="6b132ca1fffacafd3edb041b058cf13b5db476b8"
FOREST_ACTIONS=[[7000,7022,48,66],[7022,7000,1,30]]
DETACHED_MAP="195bd9fac5bc8df066175f3e62c8aac2688d051e89758248a77969b5c7dc9261"

LEON_BLOB="28c1a7c27da23f9b7ce4a81905e68ec5b6f83401"
VARIANTS=("hop_scorbunny",)

def blob(data):
    return sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()

def pinned(path, expected):
    original=path.read_bytes()
    check(blob(original)==expected, "Pinned source bytes changed for "+path.name)
    return original

def chapter_for_native_frames(source):
    # This one guarded port is derived from both pinned source files:
    # Galar Weald Chapter and Decades Scripts.rxdata Overworld. The engine's
    # `waitComplete` argument is ignored; force_move_route is asynchronous.
    text=source.decode("utf8")
    old="    pbMoveRoute(wooloo,[PBMoveRoute::LEFT,PBMoveRoute::LEFT,PBMoveRoute::LEFT],true)"
    new='''    track=[PBMoveRoute::LEFT,PBMoveRoute::LEFT,PBMoveRoute::LEFT]
    route=pbMoveRoute(wooloo,track,false)
    return false unless route.is_a?(RPG::MoveRoute) && wooloo.move_route_forcing &&
      route.list.map(&:code)==[PBMoveRoute::THROUGH_ON,*track,PBMoveRoute::THROUGH_OFF,0]
    until_complete=System.uptime+5
    last=wooloo.x
    while wooloo.move_route_forcing || wooloo.moving?
      return false unless System.uptime<until_complete && current_context?(c) &&
        event_contact(interpreter,:chase).equal?(actor) &&
        cast(7210,false).equal?(wooloo) && wooloo.y==29 && wooloo.x.between?(0,last)
      last=wooloo.x
      pbWait(0.02)
    end'''
    check(text.count(old)==1 and "def play_chase(interpreter,actor,ix)" in text,
          "pinned authored chase source changed")
    text=text.replace(old,new)
    # Exact stock PokemonMapFactory#setup allocates its target object, emits
    # on_leave_map, then calls Game_Map#setup(id) and only then on_enter_map.
    edits={
       "d[1]==id && map && map.map_id==id && $game_map.equal?(p[:src])":
          "d[1]==id && map.is_a?(Game_Map) && [0,id].include?(map.map_id) && " +
          "$map_factory.maps.include?(map) && !map.equal?(p[:src]) && $game_map.equal?(p[:src])",
       "p[:target].equal?($game_map) && current_context?(p[:context])":
          "p[:target].equal?($game_map) && map_ok?(DEST.fetch(p[:kind])[1]) && current_context?(p[:context])"
    }
    for old,new in edits.items():
        check(text.count(old)==1,"pinned authored transfer attestation changed")
        text=text.replace(old,new)
    for line in ("Um som vindo de dentro da mata...",
                 "O Wooloo passou pela cerca. Hop: Vamos atrás dele!",
                 "Leon: Encontrei o Wooloo. Ele está são e salvo! Vamos voltar juntos."):
        token='pbMessage(_INTL("'+line+'"))'
        check(text.count(token)==1,"pinned authored chapter dialogue changed")
        text=text.replace(token,token[:-1]+".dup)")
    return text.encode("utf8")

def blueprint_for_bundled_mkxp(source):
    edits={
        b"Pathname.new(root).realpath":b"File.realpath(root)",
        b"p=base.join(rel)":b"p=File.join(base,rel)",
        b"p.file? && !p.symlink? && p.realpath.to_s.start_with?(base.to_s+File::SEPARATOR)":
            b"File.file?(p) && !File.symlink?(p) && File.realpath(p).start_with?(base+File::SEPARATOR)",
        b"p.size.between?(12,500_000)":b"File.size(p).between?(12,500_000)",
        b"data=p.binread":b"data=File.binread(p)",
        b"Digest::SHA1.hexdigest(":b"BlueGalarG01U.sha1_hexdigest("
    }
    for old,new in edits.items():
        check(source.count(old)==1,"pinned cast file/digest hook changed")
        source=source.replace(old,new)
    for line in ("Mãe: Leve estas cinco Poké Bolas na viagem.",
                 "Sua mochila está cheia. Volte quando tiver espaço."):
        token=('pbMessage(_INTL("'+line+'"))').encode("utf8")
        check(source.count(token)==1,"pinned authored Mom dialogue changed")
        source=source.replace(token,token[:-1]+b".dup)")
    return source

def module_at(path,sha,alias):
    pinned(path,sha)
    spec=importlib.util.spec_from_file_location(alias,path)
    check(spec is not None and spec.loader is not None, "missing explicit forest module")
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def battle_adapter_scoped_home(source):
    text=source.decode("utf8")
    moves='    setBattleRule(*WILD_RULES)\n'
    original='    result=WildBattle.start_core(species,level)'
    secured='''    # Native WildBattle accepts a real Pokemon with exact scripted level.
    foe=Pokemon.new(species,level)
    raise "authored wild constructor altered its fixed roster" unless foe.species==species && foe.level==level
    result=BlueGalarWealdNativeRecovery.with_safe_home(interpreter,ctx,foe) do
      raise "bad instance scope for authored wild opponent" unless
        BlueGalarWealdNativeRecovery.authored_party?([foe]) &&
        !BlueGalarWealdNativeRecovery.authored_party?([foe.clone])
      setBattleRule(*WILD_RULES)
      WildBattle.start_core(foe)
    end
    return :unsafe_home if result==:unsafe_home'''
    check(text.count(moves)==text.count(original)==1,
          "pinned ordinary wild native call changed")
    text=text.replace(moves,"").replace(original,secured)
    fog_constructor="    battle=Battle.new(scene,[starter],[foe],[ctx[0]],nil)"
    check(text.count(fog_constructor)==1,"pinned native fog battle constructor changed")
    text=text.replace(fog_constructor,'''    battle=BlueGalarWealdNativeRecovery.with_fog_appearance(interpreter,ctx,foe) do
      Battle.new(scene,[starter],[foe],[ctx[0]],nil)
    end
    return :not_ready unless battle''')
    fog_render="    pbFadeOutIn { pbSceneStandby { outcome=battle.pbStartBattle } }"
    check(text.count(fog_render)==1,"pinned actual fog frame wrapper changed")
    return text.replace(fog_render,'''    BlueGalarWealdNativeRecovery.during_fog_render(interpreter,ctx,foe,battle) do
      pbFadeOutIn { pbSceneStandby { outcome=battle.pbStartBattle } }
    end''').encode("utf8")

def full_native_chase(probe):
    raw=pinned(ROOT/"qa/mapid_lab/galar_g01u_windows_weald_chapter.rb",U_CHASE_SHA).decode("utf8")
    bind='    c.attach!(revision:c::REVISION,verify_map:verify_active,appearance:proc{|_|nil},recover_at:proc{|_,_|false})'
    check(raw.count(bind)==1,"pinned authored chapter runtime binder changed")
    raw=raw.replace(bind,'    g01v_bind_story(c::REVISION,verify_active,patched,roles)')
    mapping='kind={chase: :in,exit: :out}.fetch(side)'
    check(raw.count(mapping)==1,"pinned native chapter Action resolver changed")
    raw=raw.replace(mapping,'kind={chase: :in,exit: :out,rescue: :rescue}.fetch(side)')
    l=raw.index("    # Do not step on untested")
    r=raw.index("  end\nend\n",l)
    raw=raw[:l]+"    g01v_finish_after_enter(hop)\n"+raw[r:]
    return raw.encode("utf8")+b"\n"+probe.read_bytes()

def assemble_runtime(probe):
    # Replay immutable G01R actions/real emulator input. Add new test-only
    # checkpoints at verbatim anchors; never replace the Door implementation.
    text=pinned(ROOT/"qa/mapid_lab/galar_g01r_windows_hop_battle.rb",
                "94aa1186a4c6bde26cb22ce3f4f509df4af7d3c6").decode("utf8")
    def put(a,b):
        nonlocal text
        check(text.count(a)==1,"The exact G01R rehearsal anchor diverged")
        text=text.replace(a,b)
    put("MAPID_GALAR_G01R_NATIVE_FIRST_HOP_BATTLE_WON",MARKER)
    put("MAPID_GALAR_G01R_NATIVE_FIRST_HOP_NO_WIN",NO_WIN)
    put('    marker=BlueRegionStart::GALAR_OPENING_READY\n',
        '    forest_path="Data/Map7022.rxdata"\n    marker=BlueRegionStart::GALAR_OPENING_READY\n')
    put('originals=[data,town_path,inside_path,station_path]','originals=[data,town_path,inside_path,station_path,forest_path]')
    put('[7012,7022,7023,7024].none?','[7012,7023,7024].none?')
    put('      p.checkpoint("actual-G01Q-title-home-opening")\n',
        '      p.checkpoint("actual-G01Q-title-home-opening")\n      g01s_no_autosave_begin\n')
    put('      originals.each{|p,b|File.binwrite(p,b)}',
        '      originals.each{|p,b|File.binwrite(p,b)}\n      g01s_restore_autosave')
    put('      add_hop(town)\n      save_data(town,town_path)',
        '      add_hop(town)\n      forest=load_data(forest_path)\n'
        '      need(maps.key?(7022) && forest.events.empty? && forest.encounter_list.empty? &&\n'
        '           roles[forest.tileset_id].tileset_name=="QA_Galar_Weald_7022_V2" &&\n'
        '           defined?(BlueGalarWealdDoor),"approved forest map or production policy missing")\n'
        '      make_weald_action(town,:postwick)\n      make_weald_action(forest,:weald)\n'
        '      town,inside,forest=g01u_stage_blueprint(town,inside,forest,roles)\n'
        '      BlueGalarG01R.checkpoint("authentic-native-cast-and-chapter-blueprint-staged")\n'
        '      save_data(inside,inside_path)\n      save_data(forest,forest_path)\n      save_data(town,town_path)')
    put('      door_action(2,[14,13],p::OUT,[7000,9,18])\n      walk(42,16)',
        '      door_action(2,[14,13],p::OUT,[7000,9,18])\n'
        '      door_action(8,[9,17],p::IN,[7021,14,12])\n'
        '      g01u_early_mom\n'
        '      door_action(2,[14,13],p::OUT,[7000,9,18])\n'
        '      walk(42,16)')
    put('      p.checkpoint("native-Hop-early-rejected")','      g01u_pre_hop_wooloo_denial\n'
        '      p.checkpoint("native-Hop-early-rejected")')
    put('      p.checkpoint("actual-Hop-decline-before-battle")',
        '      before_forest=@moves\n      p.checkpoint("actual-Hop-decline-before-battle")')
    put('[7022,7023,7024].none?{|id|maps.key?(id)}','[7023,7024].none?{|id|maps.key?(id)}')
    put('      frames=Graphics.frame_count-frame\n      need(@crossings==',
        '      g01u_chase_enter_return(receipt)\n'
        '      frames=Graphics.frame_count-frame\n      need(@crossings==')
    put('\\\"physical_moves_before_battle\\\":#{@moves}', '\\\"physical_moves_before_battle\\\":#{before_forest}')
    put('        "\\\"proved_q_title\\\":true,',
        '        "\\\"native_chase\\\":true,\\\"early_mom_denied\\\":true,\\\"early_chase_denied\\\":true,"+\n'
        '        "\\\"weald_transfer_pair\\\":[[7000,7022,48,66],[7022,7000,1,30]],"+\n'
        '        "\\\"weald_used_real_receipt\\\":true,\\\"weald_qa_override\\\":false,"+\n'
        '        "\\\"proved_q_title\\\":true,')
    original=pinned(ROOT/"qa/mapid_lab/galar_g01s_windows_hop_weald.rb",
                    "04a23b26fab10cf3989face0b94d5b14ba4209ab")
    put('\\\"weald_completed\\\":false}', '\\\"weald_completed\\\":true}')
    return text.encode("utf8")+b"\n"+original+b"\n"+full_native_chase(probe)

def chapter_exe(game,profile,mode,out,token,attempts):
    safe={k:v for k,v in os.environ.items() if not any(w in k.upper() for w in ("TOKEN","SECRET","GITHUB_ENV","GITHUB_OUTPUT"))}
    safe.update(APPDATA=str(profile/"appdata"),LOCALAPPDATA=str(profile/"local"),USERPROFILE=str(profile/"home"),
                HOME=str(profile/"home"),BLUE_GALAR_L_PROFILE=str(profile),BLUE_GALAR_L_NONCE=token,
                BLUE_GALAR_L_MODE=mode,GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")
    for i in range(1,attempts+1):
        log=profile/f"{mode}-{i}.txt"
        executable=prior.regular(game/"Game.exe",game)
        with log.open("xb") as f:
            proc=subprocess.Popen([str(executable)],cwd=game,env=safe,
                                  stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT)
            try:status=proc.wait(timeout=460)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
                status="timeout"
        tail=log.read_text(encoding="utf8",errors="replace")[-3600:]
        error=profile/"error.txt"
        check(not error.is_file(),(error.read_text(encoding="utf8",errors="replace")[-5600:] if error.is_file() else "")+"\n"+tail)
        check(status==0,f"Game.exe {mode} exit {status}, last log:\n{tail}")
        target=profile/out
        if target.is_file():
            check(0<target.stat().st_size<14000,"wrong proof output size")
            evidence=json.loads(target.read_bytes())
            check(evidence["nonce"]==token and evidence["mode"]==mode,"native receipt nonce/mode differs")
            return proc.pid,i,evidence
        check(i<attempts and not list((profile/"saves").iterdir()),f"missing {mode} Game.exe evidence:\n{tail}")

def run(base,art,interior,weald_src,archive,mesa,last,hop_json,forest_json,detached,chapter_root,battle_root,u_json,report):
    runner=prior.runner_guard(report)
    base=base.resolve(strict=True)
    check(base==ROOT/"game" and subprocess.check_output(
        ["git","-C",str(base),"rev-parse","HEAD"],text=True).strip()==prior.BASE_HEAD,"wrong pinned Windows base")
    archive=prior.regular(archive,runner,600_000_000)
    l=json.loads(prior.regular(last,runner,16_000).read_bytes())
    check(l.get("commit")==PREVIOUS and l.get("marker")=="MAPID_GALAR_G01Q_NATIVE_SHARED_TITLE_GALAR_OK" and
          l.get("native_game_exe") is True and l.get("actual_title_and_region_menus") is True and
          l.get("positive_native_start")==[7021,7,7] and l.get("same_save_namespace") is True and
          l.get("saves_created")==0 and l.get("base_restored") is True and l.get("installer") is False,
          "exact G01Q native shared title proof differs")
    sprite=prior.regular(base/"Graphics"/"Characters"/"NPC_SWSH_Leon.png",base,500_000)
    check(subprocess.check_output(["git","-C",str(base),"hash-object",str(sprite)],text=True).strip()==LEON_BLOB,
          "native donor Leon sprite provenance differs")
    mesa=mesa.resolve(strict=True)
    check(mesa.parent==runner and mesa.name=="blue-galar-l-mesa","unverified renderer input")
    layer_backend=prior.windows_backend(archive)
    check(weald_src.resolve(strict=True)==ROOT/"approved_weald_source" and subprocess.check_output(
          ["git","-C",str(weald_src),"rev-parse","HEAD"],text=True).strip()==REVISION,
          "forest source checkout is not the exact native dry proof")
    root_weald=weald_src/"qa/mapid_lab"
    h=json.loads(prior.regular(hop_json,runner,16_000).read_bytes())
    w=json.loads(prior.regular(forest_json,runner,16_000).read_bytes())
    d=json.loads(prior.regular(detached,runner,16_000).read_bytes())
    u=json.loads(prior.regular(u_json,runner,16_000).read_bytes())
    check(u.get("commit")=="3d7a91631dc32fe94895c0c03771562c6a24a74d" and
          u.get("marker")=="MAPID_GALAR_G01U_AUTHORED_CHAPTER_NATIVE_CHASE_OK" and
          u.get("native_game_exe") is True and u.get("native_chase") is True and
          u.get("weald_qa_override") is False and u.get("weald_completed") is False and
          u.get("created_saves")==0 and u.get("base_restored") is True and u.get("chapter_completed") is False,
          "exact native authored chase proof prerequisites disagree")
    check(h.get("commit")==HOP_HEAD and h.get("native_game_exe") is True and
          h.get("marker")=="MAPID_GALAR_G01R_NATIVE_FIRST_HOP_BATTLE_WON" and
          h.get("tested_native_wins")==1 and h.get("tested_native_losses",h.get("native_losses_tested"))==1 and
          h.get("base_restored") is True and h.get("weald_mounted") is False,
          "exact Hop proof prerequisites disagree")
    check(w.get("commit")==REVISION and w.get("native_game_exe") is True and
          w.get("actions")==FOREST_ACTIONS and w.get("detached_map_sha256")==DETACHED_MAP and
          w.get("native_story_activation") is False and w.get("qa_readiness_override") is True and
          w.get("base_data_restored") is True,
          "exact forest dry proof prerequisites disagree")
    check(d.get("map_sha256")==DETACHED_MAP and d.get("dry_cells")==374 and
          d.get("native_game") is False and d.get("events")==d.get("encounters")==0,
          "exact detached Weald staging proof disagrees")
    check("galar_route01_v3_stage" not in sys.modules,"forest Windows adapter already loaded")
    try:
        sys.modules["galar_route01_v3_stage"]=layer_backend.prior
        stage_forest=module_at(root_weald/"galar_weald_v2_stage.py",
                              "0c53410314205b5445f42e290167470ab303d6f9","g01s_pinned_weald_stage")
    finally:
        del sys.modules["galar_route01_v3_stage"]
    mount_forest=module_at(root_weald/"galar_weald_v2_windows.py",
                          "05861248f67541e0c3a0fc4e585872b767ea57a6","g01s_pinned_weald_windows")
    forest_stage=runner/"blue-galar-s-forest"
    stage_forest.stage(art,archive,forest_stage)
    rebuild=json.loads((forest_stage/"receipt.json").read_bytes())
    # Follow the green native dry proof: require the serialized map/tileset,
    # every decoded RGBA layer and exact contacts. PNG DEFLATE bytes can differ
    # across hosts; the verified native mounter separately authenticates the
    # local generated PNG against its own stage digest before Game.exe.
    wrong=[k for k in ("map_sha256","roles_sha256","layer_sha256","contacts") if d[k]!=rebuild[k]]
    check(not wrong,"G01S exact forest map/role/RGBA/contact mismatch: "+",".join(wrong))
    same_png_encoding=d["atlas_sha256"]==rebuild["atlas_sha256"]
    print("G01S forest staging hash parity: map/role/RGBA/contacts=true compressed_png="+
          str(same_png_encoding).lower(),flush=True)
    triple=importlib.import_module("galar_wedgehurst_v1_opening_trio")
    housing=importlib.import_module("galar_g01o_postwick_home")
    stage=runner/"blue-galar-r-staging"
    triple.stage(art,archive,stage)
    wire=json.loads((stage/"three-wire-receipt.json").read_bytes())
    check(wire["maps"]==list(tri.IDS) and wire["events"]==0,"the three-map corridor changed")
    recipe=housing.stage(interior,archive,stage)
    post=json.loads((stage/"fixture-input.json").read_bytes())["masks"][0]
    fixture=json.loads((stage/"fixture-input.json").read_bytes())
    station=fixture["masks"][2]
    check(post[18][9]!=15 and post[17][9]==15 and post[18][9]&8 and
          post[16][42]!=15 and post[15][42]!=15 and not post[16][42]&8 and
          post[16][41]!=15 and not post[16][42]&2 and not post[16][41]&4 and
          station[42][14]!=15 and station[41][14]!=15 and not station[42][14]&8,
          "authored frontage or Leon dry contact cells changed")
    game=runner/"blue-galar-r-candidate"
    profile=runner/"blue-galar-l-profile"
    check(not game.exists() and not profile.exists(),"candidate paths already used")
    for location,label,sha in ((chapter_root,"approved_weald_chapter",CHAPTER_HEAD),
                               (battle_root,"approved_weald_battle",BATTLE_HEAD)):
        check(location.resolve(strict=True)==ROOT/label and subprocess.check_output(
              ["git","-C",str(location),"rev-parse","HEAD"],text=True).strip()==sha,
              "Unexpected approved story source checkout")
    compiled_battle=pinned(battle_root/"scripts/regions/GalarWealdBattleRuntime.rb",
                          "de1ede5b0d056a618903270f48f16c0cf619ea45")
    check(compiled_battle==(chapter_root/"scripts/regions/GalarWealdBattleRuntime.rb").read_bytes(),
          "Chapter and adapter do not share exact battle implementation")
    baseline=prior.snapshot(base)
    shutil.copytree(base,game,ignore=shutil.ignore_patterns(".git"))
    pinned(game/"Plugins/Auto Multi Save/Auto Multi Save.rb",
           "a4ef19231e504157ce39ab3161a416bcb840d719")
    profile.mkdir()
    for n in ("appdata","local","home","saves"):(profile/n).mkdir()
    prior.no_saves(game,profile)
    hooks=game/"Data"/"galar_g01l_proof.rb"
    scripts=game/"Data"/"Scripts.rxdata"
    old_scripts=scripts.read_bytes()
    check(not hooks.exists(),"unexpected native observer already present")
    core=ROOT/"scripts"/"regions"/"GalarApprovedOpening.rb"
    plugin=game/"Plugins"/"ZZZZ Blue Story and Presentation"
    check(core.is_file() and core.stat().st_size<20_000 and plugin.is_dir(),"installed shared plugin/core absent")
    cast_assets={
        "Graphics/Characters/NPC_SWSH_Leon.png":"28c1a7c27da23f9b7ce4a81905e68ec5b6f83401",
        "Graphics/Characters/NPC_SWSH_Mom.png":"c29e4c6823cf412416dbf2c3fa94281bdf575040",
        "Graphics/Characters/Followers/WOOLOO.png":"a84305320f8b42240387b7cb2b1a2a10d86ea58f",
        "Audio/SE/Cries/WOOLOO.ogg":"5f48e70dcbe943877eb3f9fd41f50ac975b17e21",
        "Graphics/Pokemon/Front/ZACIAN.png":"42acd9b63c25041332cd7adf1462230a09099283",
        "Graphics/Pokemon/Front/SKWOVET.png":"f8f783674f5188725fc1c486ca0c406996a296ac",
        "Graphics/Pokemon/Front/ROOKIDEE.png":"3ca94d70feea2469682ebfd028a318956e9edb05",
    }
    for asset,digest in cast_assets.items():
        src=prior.regular(game/asset,game,500_000)
        pinned(src,digest)
    for name in ("TitleKanto.rb","RegionStart.rb","Campaign.rb","Story.rb","Journey.rb"):
        check((plugin/name).read_bytes()==(ROOT/"scripts"/"battle_polish"/name).read_bytes(),
              "prepared shared plugin did not install exact branch source for "+name)
    # No assets written back to GitHub. These PBS files and original,
    # neutral QA sprites exist only in the isolated native candidate.
    asset=importlib.import_module("galar_g01r_hop_standin")
    char,front=asset.render()
    project_pbs=ROOT/"qa"/"mapid_lab"/"galar_g01r_pbs"
    additions={
        plugin/"GalarWealdChapter.rb":chapter_for_native_frames(
            pinned(chapter_root/"scripts/regions/GalarWealdChapter.rb",
              "d737b580fe6b2878330698d64adea75807120361")),
        plugin/"GalarWealdBattleRuntime.rb":battle_adapter_scoped_home(compiled_battle),
        plugin/"GalarWealdNativeRecovery.rb":
            (ROOT/"scripts/regions/GalarWealdNativeRecovery.rb").read_bytes(),
        plugin/"GalarWealdEventBlueprint.rb":blueprint_for_bundled_mkxp(
            pinned(chapter_root/"qa/mapid_lab/galar_weald_v2_event_blueprint.rb",
            "3d7d959d8521fd6b2bd6e79955f0c37fc9ad9640")),
        plugin/"GalarWealdDoor.rb":pinned(weald_src/"scripts/regions/GalarWealdDoor.rb",
            "bbd3a4c1e653aeb87661f25a191126a8b831147e"),
        plugin/"GalarApprovedOpening.rb":core.read_bytes(),
        plugin/"GalarFirstHopBattle.rb":(ROOT/"scripts"/"regions"/"GalarFirstHopBattle.rb").read_bytes(),
        game/"Graphics"/"Characters"/"trainer_BLUE_GALAR_HOP_QA.png":char,
        game/"Graphics"/"Trainers"/"BLUE_GALAR_HOP_QA.png":front,
        **{game/"PBS"/name:(project_pbs/name).read_bytes()
              for name in ("trainer_types_galar_first_hop.txt","trainers_galar_first_hop.txt")}
    }
    for dest,blob in additions.items():
        with dest.open("xb") as f:f.write(blob)
    hooks.write_bytes(Path(prior.__file__).with_suffix(".rb").read_bytes()+b"\n"+
                      assemble_runtime(Path(__file__).with_suffix(".rb")))
    subprocess.run(["ruby","-c",str(hooks)],check=True,timeout=30)
    scripts.write_bytes(prior.inject(old_scripts))
    for f in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
        library=mesa/"x64"/f
        if library.is_file():shutil.copy2(library,game/f)
    check((game/"opengl32.dll").is_file(),"pinned Mesa failed to stage")
    token=secrets.token_hex(12)
    cp,n,compiled=prior.exe(game,profile,"compile","compiled.json",token,2)
    check(compiled.get("no_peer_maps") is True and (game/"Data"/"PluginScripts.rxdata").is_file(),"missing native compilation")
    before=prior.snapshot(game)
    trace=game/"Data"/"blue-radical-ai.log"
    policy=game/"Plugins"/"ZZZZZ Blue Radical AI"/"Policy.rb"
    check(trace not in before and policy.read_bytes()==
          (ROOT/"scripts"/"radical_ai"/"Policy.rb").read_bytes() and
          b"LOG = 'Data/blue-radical-ai.log'" in policy.read_bytes(),
          "unexpected pre-existing battle trace or unverified trace writer")
    controls,files,tri_expected=tri.mount(game,stage,wire)
    forest_controls,forest_files,forest_expected=mount_forest.mount_weald(game,forest_stage,rebuild)
    check(forest_controls.keys()<=controls.keys(),"forest touched a new shared catalog")
    files.update(forest_files)
    tri_expected.update(forest_expected)
    hm_controls,hm_files,hm_expected,home=home_runner.mount_home(game,recipe)
    genuine=[]
    try:
        for attempt in range(1,4):
            # Never retry from the same save or battle state. Every attempt
            # uses a new native process, profile and true title New Game.
            variant=runner/f"blue-galar-r-variant-{attempt}"/"blue-galar-l-profile"
            variant.mkdir(parents=True)
            for dirname in ("appdata","local","home","saves"):(variant/dirname).mkdir()
            prior.no_saves(game,variant)
            try:
                pid,_,r=chapter_exe(game,variant,VARIANTS[0],"hop.json",secrets.token_hex(12),1)
            except Exception:
                for name in ("title-checkpoints.txt","home-checkpoints.txt"):
                    points=variant/name
                    message=points.read_text(encoding="ascii") if points.is_file() else "native probe not entered"
                    flags=[row for row in message.splitlines() if row.startswith((
                        "authentic-native-", "native-Weald-", "native-Wooloo-", "threshold-",
                        "detached-stock-", "restored-stock-", "g01v-native-", "g01v-wild-"))]
                    print("G01U complete chapter checkpoints",name,", ".join(flags),flush=True)
                    print("G01U native tail",name,message[-3500:],flush=True)
                raise
            is_win=r.get("engine_decision")==1
            check(pid!=cp and r.get("engine_decision") in (1,2,5) and
                  r.get("marker")== (MARKER if is_win else NO_WIN) and
                  r.get("first_foe")==["WOOLOO",3] and r.get("second_foe")==["GROOKEY",5] and
                  r.get("player_starter")=="SCORBUNNY" and r.get("trainer_battle_won") is is_win and
                  r.get("reward")== (400 if is_win else 0) and
                  r.get("real_move_acceptances",0)>1 and r.get("real_fight_commands",0)>1 and
                  r.get("created_saves")==0 and r.get("weald_completed") is True and
                  r.get("early_mom_denied") is True and r.get("early_chase_denied") is True and
                  r.get("native_chase") is True and
                  r.get("weald_transfer_pair")==FOREST_ACTIONS and r.get("weald_used_real_receipt") is True and
                  r.get("weald_qa_override") is False and
                  all(r.get(k) is True for k in ("proved_q_title","same_individual",
                         "declined","early_refused","duplicate_refused","returned_without_blackout")),
                  "actual battle/party proof differed")
            witness={k:r[k] for k in ("engine_decision","first_foe","second_foe","reward","money_delta",
                         "real_fight_commands","real_move_acceptances","same_individual","duplicate_refused",
                         "created_saves","weald_completed","returned_without_blackout",
                         "weald_transfer_pair","native_chase","early_mom_denied","early_chase_denied","weald_qa_override")}
            genuine.append(witness)
            print("G01R verified battle fields before scratch cleanup:",json.dumps(witness),flush=True)
            prior.no_saves(game,variant)
            check(not any(p.is_file() and p.name in {"Auto 1.rxdata","Auto 2.rxdata","Auto 3.rxdata"}
                          for root in (game,variant) for p in root.rglob("Auto *.rxdata")),
                  "a stock autosave exists in the candidate")
            points=(variant/"home-checkpoints.txt").read_text(encoding="ascii").splitlines()
            check(points.count("detached-stock-step-autosave-in-disposable-process")==1 and
                  points.count("restored-stock-step-autosave-in-disposable-process")==1 and
                  points.index("detached-stock-step-autosave-in-disposable-process") <
                  points.index("g01v-native-rescue-and-one-five-ball-grant") <
                  points.index("restored-stock-step-autosave-in-disposable-process"),
                  "no disposable-only stock step autosave scope")
            break
        check(genuine and genuine[-1]["engine_decision"] in (1,2,5),
              "actual first Hop not completed before the chase")
        check(not (game/"Data"/"blue-galar-opening-qa-ready.txt").exists() and all(
             k.read_bytes()==v for k,v in {**files,**hm_files,**tri_expected,**hm_expected}.items()),
              "battle permanently changed staged maps or title proof")
        check(all(prior.sha(q)==d for q,d in before.items() if q not in controls and q not in hm_controls),
              "battle changed protected Data or graphic catalogs")
    finally:
        for p in (*files,*hm_files):p.unlink(missing_ok=True)
        for p,data in {**hm_controls,**controls}.items():p.write_bytes(data)
    def assert_same_snapshot(root, expected, label):
        current=prior.snapshot(root)
        keys=expected.keys()|current.keys()
        differences={kind:sorted(p.relative_to(root).as_posix() for p in keys if predicate(p))
                     for kind,predicate in (
                        ("removed",lambda p:p not in current),
                        ("added",lambda p:p not in expected),
                        ("changed",lambda p:p in expected and p in current and expected[p]!=current[p]))}
        check(current==expected,label+" exact unmount snapshot differs: "+json.dumps(differences))
    assert_same_snapshot(base,baseline,"untouched source checkout")
    if trace.exists() or trace.is_symlink():
        verified=prior.regular(trace,game,2_001_000)
        check(verified==trace and trace not in before,"refusing to remove any pre-existing data")
        rows=verified.read_text(encoding="utf-8").splitlines()
        check(rows and all(len(row.split(" | ",2))==3 and re.fullmatch(
              r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} [+-]\d{4}",row.split(" | ",2)[0]) for row in rows),
              "new AI trace does not match the authenticated text writer")
        verified.unlink()
        print(f"Removed only the freshly generated native AI trace ({len(rows)} records)",flush=True)
    assert_same_snapshot(game,before,"temporary candidate")
    for asset,digest in cast_assets.items():pinned(game/asset,digest)
    scripts.write_bytes(old_scripts);hooks.unlink()
    for f in additions:f.unlink()
    public={"schema":"galar-g01v-native-weald-rescue-and-mom-v1","commit":os.environ["GITHUB_SHA"],
            "native_chase_predecessor":49021722171,
            "chapter_contract_run":49019183120,"battle_adapter_contract_run":49018256547,
            "campaign_port_bounded_authored_wooloo_route_wait":True,
            "native_transfer_callback_arrival_attests_initialized_map":True,
            "chapter_completed":True,"wild_battles_native_tested":3,"wild_native_outcomes":["flee"]*3,
            "fog_native_tested":True,"fog_three_real_fight_and_stock_abort":True,
            "fog_run_rejected":True,"fog_registered_no_legendary":True,
            "native_apparition_dex_fence_only":True,
            "leon_rescue_native_tested":True,"mother_gift_native_tested":True,
            "mother_balls_once":5,"blackout_destination_native_tested":False,
            "safe_native_galar_home_preflight":[7021,7,7,2],
            "native_same_species_generic_journey_scaling_preserved":True,
            "hop_predecessor_run":49016151621,"weald_dry_predecessor_run":49015839018,
            "weald_detached_map_sha256":DETACHED_MAP,"exact_four_forest_stage_identities":True,
            "same_compressed_png_as_detached":same_png_encoding,
            "marker":MARKER,"predecessor_run":49009988505,"native_game_exe":True,
            "original_art_authentication":False,"hop_sprite":"original generic temporary QA stand-in",
            "all_pbs_variants_use_native_compiler":True,"tested_native_wins":sum(x["engine_decision"]==1 for x in genuine),
            "native_trials":genuine,"native_losses_tested":sum(x["engine_decision"]==2 for x in genuine),
            "native_draws_tested":sum(x["engine_decision"]==5 for x in genuine),
            "native_loss_prize_parity_with_SwSh_tested":False,
            "native_loss_no_blackout_rule_configured":True,"native_exp_engine":True,"exp_parity_with_SwSh_tested":False,
            "weald_mounted":True,"stock_title":True,"installer":False,"base_restored":True,
            "initial_weald_story_emitter":True,"gifts":True,"scripted_encounters":True,"random_encounters":False,"cold_continue":False,
            "stock_step_autosave_scoped_off_and_restored":True,"native_autosave_write_tested":False,
            **{k:v for k,v in r.items() if k not in ("mode","nonce","marker")}}
    report.write_text(json.dumps(public,indent=2)+"\n",encoding="utf8")
    print(MARKER,"first_skwovet2=escaped rookidee2=escaped second_skwovet3=escaped "
          "fog_native_fight=3 fog_abort=0 leon_native_return=true mom_pokeballs=5 duplicate_denied=true "
          "zero_saves=true actual_blackout_unproven=true installer=false",flush=True)

if __name__=="__main__":
    if len(sys.argv)!=15:
        raise SystemExit("usage: galar_g01v_windows_weald_rescue.py BASE ART HOME WEALD_GEOM RAR MESA Q_JSON R_JSON W_JSON STAGE_JSON CHAPTER BATTLE U_JSON OUT")
    run(*map(Path,sys.argv[1:]))
