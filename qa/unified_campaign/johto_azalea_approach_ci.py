"""Four-map regional Slowpoke Well proposal; never invokes a Blue/Windows installer."""
from __future__ import annotations

from copy import deepcopy
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import zlib

from qa.unified_campaign import johto_author_connections as c
from qa.unified_campaign import johto_author_geometry as geometry
from qa.unified_campaign import johto_author_preview as preview
from qa.unified_campaign import johto_author_source as source
from qa.unified_campaign import johto_author_new_bark as opening
from qa.unified_campaign import johto_native_overlay as o
from qa.unified_campaign import johto_native_ci as ci
from qa.unified_campaign import johto_route32_south_audit as g
from qa.unified_campaign import johto_slowpoke_well_trial as well
from qa.unified_campaign import johto_well_story_gate as story
from qa.unified_campaign import johto_well_rocket as rocket
from qa.unified_campaign import johto_well_proton as proton
from server.ruby_marshal import loads, text

REF="refs/heads/feature/johto-azalea-approach-qa"
WORKFLOW=".github/workflows/johto-azalea-approach.yml"
REPO="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
ORIGIN="https://github.com/HazyCrazy/Pokemon-Decades.git"
RECEIPT="blue-johto-azalea-approach-receipt.json"
CORE="Data/blue-johto-regional-core.rb"
HARNESS="Data/blue-johto-azalea-approach.rb"
PROTON_HARNESS="Data/blue-johto-well-proton.rb"
MAIN_SHA256="6f9407566ec68b2101ebae1372d7ad1733057a26669ad52756774ae834deea2e"
PLUGIN_CACHE="Data/PluginScripts.rxdata"
PLUGIN_CACHE_BLOB="b3d777e59e766b6008cc1944873b39ca82fc5c27"
SCRIPTS="Data/Scripts.rxdata"
PHASE="Data/blue-johto-azalea-phase.txt"
DATASETS={"map_connections.dat","map_metadata.dat",rocket.COMPILED_TYPES,rocket.COMPILED_TRAINERS}
LOCAL_PBS_CONNECTIONS="PBS/map_connections_johto_azalea_qa.txt"
LOCAL_PBS_METADATA="PBS/map_metadata_johto_azalea_qa.txt"
MAP_NAMES=("Route 33 Regional QA","Azalea Exterior Regional QA",
           "Slowpoke Well Entrance Regional QA","Slowpoke Well B1F Regional QA")
OUTDOORS=(True,True,False,False)
PHASES={"MAIN_ENTERED","PLUGINS_LOADING","PLUGINS_READY","CONNECTIONS_COMPILING",
        "CONNECTIONS_READY","METADATA_COMPILING","METADATA_READY","REGIONAL_COMPILED",
        "NATIVE_INITIALIZING","NATIVE_WALK","NATIVE_RETURNED",
        "ROCKET_TYPES_COMPILING","ROCKET_TEAMS_COMPILING","ROCKET_TEAMS_READY",
        "PROTON_BLOCKS_WITH_NO_GRUNT_WINS","PROTON_REAL_GRUNT0_WIN","PROTON_BLOCKS_WITH_ONE_GRUNT_WIN",
        "PROTON_REAL_GRUNT1_WIN","PROTON_NATIVE_EXECUTIVE_WIN","PROTON_CLEAR_REENTRY"}
R33,AZALEA=(109,82)
W_SW,EDGE_R,EDGE_A,WELL=(12,31),(0,35),(57,27),(49,20)
LEGS=[16,15,15,16]
REQUIRE=o.REQUIRE


def require_regional_environment():
    env=os.environ
    runner=ci.only_ci()
    REQUIRE(env.get("GITHUB_EVENT_NAME")=="push" and env.get("GITHUB_REF")==REF and
            env.get("GITHUB_REPOSITORY")==REPO and
            env.get("GITHUB_WORKFLOW_REF")==f"{REPO}/{WORKFLOW}@{REF}",
            "Ensaio Azalea só roda no push da branch Johto aprovada e workflow exclusivo.")
    return runner


def exact_author_seam(rows):
    matches=[row for row in rows if {row["from_id"],row["to_id"]}=={R33,AZALEA}]
    expected=dict(from_id=R33,from_edge="West",from_offset=8,to_id=AZALEA,to_edge="East",to_offset=0)
    REQUIRE(matches==[expected],"A borda oeste original R33/Azalea mudou ou foi duplicada.")
    return expected


def geometry_legs(routes, towns, seam):
    REQUIRE(routes.shape==(60,62) and towns.shape==(58,54),
            "Dimensões originais R33/Azalea mudaram.")
    REQUIRE((g.tile_stack(routes,W_SW),g.tile_stack(routes,EDGE_R),
             g.tile_stack(towns,EDGE_A),g.tile_stack(towns,WELL))==
            ((396,),(116,),(116,),(2625,398)) and
            tuple(g.tile_stack(towns,(x,19))[0] for x in (48,49,50))==(2616,2617,2618) and
            tuple(g.tile_stack(towns,(x,20))[0] for x in (48,49,50))==(2624,2625,2626),
            "As soleiras ou a escada exterior do Slowpoke Well não são as auditadas.")
    REQUIRE((EDGE_R,EDGE_A) in g.edge_pairs({R33:routes,AZALEA:towns},seam) and
            all(g.allows(gr,p,mask) for gr,p,mask in ((routes,EDGE_R,2),(towns,EDGE_A,4))),
            "Faixa inferior selecionada não é uma costura seca bidirecional.")
    legs=[g.walk(gr,a).get(b) for gr,a,b in (
        (routes,W_SW,EDGE_R),(towns,EDGE_A,WELL),(towns,WELL,EDGE_A),(routes,EDGE_R,W_SW))]
    REQUIRE(legs==LEGS,"Caminhada seca de ida e volta difere da origem.")
    return legs


def compiled_seam(rows,ids):
    a,b=ids[:2]
    REQUIRE(isinstance(rows,list) and all(isinstance(r,list) and len(r)==6 for r in rows),
            "Conexões compiladas não são nativas.")
    actual=[(r[0],text(r[1]),r[2],r[3],text(r[4]),r[5])
            for r in rows if {r[0],r[3]} & set(ids)]
    REQUIRE(actual==[(a,"W",8,b,"E",0)],"Borda compilada divergente, extra ou externa.")


def select_pair(observed, nominals, count=2):
    free=[n for n in range(800,1000) if n not in observed and n not in nominals]
    REQUIRE(len(free)>=count,"Sem slots efêmeros sem colisão.")
    return free[:count]


def build_payload(game,stage,author_rows,tools):
    _,_,_,_,serialize,_=tools
    seam=exact_author_seam(author_rows)
    m=json.loads(o.read(stage,"johto-stage.json",limit=500_000))
    expected={R33:"JOHTO_ROUTE_33",AZALEA:"JOHTO_AZALEA_TOWN",
              well.CHAMBER:"JOHTO_SLOWPOKE_WELL",well.B1F:"JOHTO_SLOWPOKE_WELL_1BF"}
    sel={x["source_id"]:x for x in m["maps"] if x["source_id"] in expected}
    REQUIRE(m["status"]=="GEOMETRY_PREVIEW_ONLY" and m["can_install"] is False and
            m["source_archive_sha256"]==source.SHA256 and sel.keys()==expected.keys() and
            all(sel[id]["symbol"]==name and sel[id]["events_imported"]==0 for id,name in expected.items()),
            "Prévia autorizada não contém o par regional intacto.")
    orig_info=loads(o.read(game,o.INFOS))
    infos=loads(o.read(stage,o.INFOS))
    original_tiles=loads(o.read(game,o.TILES))
    tile_raw=o.read(stage,o.TILES)
    tiles=loads(tile_raw)
    REQUIRE(all(infos[n]==old for n,old in orig_info.items()) and
            tiles[:len(original_tiles)]==original_tiles and len(tiles)>len(original_tiles),
            "A prévia alterou índice de mapa/tiles nativo.")
    nominals={row["destination_id"] for row in m["maps"]}
    qa=select_pair(o.native_claims(game,orig_info),nominals,count=len(expected))
    payload={o.TILES:tile_raw}
    info=dict(orig_info)
    stages=[]; map_hashes=[]
    for donor_id, dispos in zip(expected,qa,strict=True):
        old=sel[donor_id]["destination_id"]
        row=deepcopy(infos[old])
        row.attrs["@parent_id"]=0
        REQUIRE(dispos not in info,"ID efêmero colide no índice nativo.")
        info[dispos]=row
        blob=o.read(stage,f"Data/Map{old:03d}.rxdata")
        world=loads(blob)
        REQUIRE(world.attrs["@events"]=={} and world.attrs["@encounter_list"]==[] and
                not world.attrs["@autoplay_bgm"] and not world.attrs["@autoplay_bgs"] and
                world.attrs["@tileset_id"]==sel[donor_id]["tileset_id"],
                "A prévia contém mais do que a geometria original permitida.")
        stages.append(g.Ground(world,tiles))
        map_hashes.append(o.sha(blob))
        payload[f"Data/Map{dispos:03d}.rxdata"]=blob
    REQUIRE(len(info)==len(orig_info)+4,"Índice efêmero não contém exatamente quatro mapas.")
    payload[o.INFOS]=serialize(info)
    legs=geometry_legs(*stages[:2],seam)
    changes=well.mount(payload,qa,tools,author_rows)
    payload.update(changes)
    payload.update(story.stage_on_town(payload,qa,tools))
    payload.update(rocket.stage_rockets(payload,qa,tools))
    payload.update(proton.stage_proton(payload,qa,tools))
    # Keep the original compact art required by the appended tiles definitions.
    art=set()
    for f in (stage/"Graphics").rglob("*.png"):
        rel=f.relative_to(stage).as_posix()
        REQUIRE(o.PNG.fullmatch(rel) and rel.casefold() not in art,"Gráfico inesperado.")
        art.add(rel.casefold())
        blob=o.read(stage,rel,limit=2_000_000)
        REQUIRE(blob.startswith(b"\x89PNG\r\n\x1a\n"),"Gráfico da prévia inválido.")
        payload[rel]=blob
    REQUIRE(len(art)==14,"Inventário de gráficos da geometria mudou.")
    system=loads(o.read(game,o.SYSTEM))
    spawn=[qa[1],*story.STANCE]
    expect={**system.attrs,**dict(zip(("@start_map_id","@start_x","@start_y"),spawn))}
    system.attrs.update(expect)
    payload[o.SYSTEM]=serialize(system,o.NATIVE_SYSTEM_CLASSES)
    REQUIRE(loads(payload[o.SYSTEM]).attrs==expect,"System efêmero incompatível.")
    # Satisfy the standard sandbox overlay guard using the original PBS bytes.
    # The regional compiler consumes only two separate, freshly authored inputs.
    for rel in (o.METADATA,o.CONNECTIONS):
        old=o.read(game,rel,optional=True) or b""
        old.decode("utf-8-sig")
        payload[rel]=old
    preimage={}
    fixed={o.INFOS,o.TILES,o.SYSTEM,o.CONNECTIONS,o.METADATA}
    for rel in payload:
        blob=o.read(game,rel,optional=True)
        REQUIRE(blob is None or rel in fixed,"Mapa ou gráfico regional sobrescreveria a base.")
        preimage[rel]=o.sha(blob) if blob is not None else None
    return payload,preimage,{"ids":qa,"spawn":spawn,"former_approach_steps":legs,"map_sha256":map_hashes,
                          "staged_map_sha256":[o.sha(payload[f"Data/Map{mid:03d}.rxdata"]) for mid in qa]}


def regional_pbs(ids):
    r,a=ids[:2]
    return {LOCAL_PBS_CONNECTIONS:f"{r},West,8,{a},East,0\n".encode("ascii"),
            LOCAL_PBS_METADATA:"".join(
                f"[{n:03d}]\nName = {name}\nOutdoor = {str(outdoor).lower()}\n"
                for n,name,outdoor in zip(ids,MAP_NAMES,OUTDOORS,strict=True)).encode("ascii")}


def config(token,ids):
    REQUIRE(re.fullmatch(r"[a-f0-9]{24}",token),"Token Azalea inválido.")
    return ("JOHTO_WELL_PROTON_CONFIG_V1\n"+token+"\n"+",".join(map(str,ids))+"\n").encode("ascii")


def proof(raw,token,scenario):
    REQUIRE(len(raw)<2000 and raw.endswith(b"\n"),"Recibo Proton inválido.")
    lines=raw.decode("ascii").splitlines()
    REQUIRE(len(lines)==11 and lines[:2]==["JOHTO_WELL_PROTON_RESULT_V1",token] and
            all(re.fullmatch(r"(?:0|[1-9][0-9]{0,4})(?:,(?:0|[1-9][0-9]{0,4}))*",x) for x in lines[2:]),
            "Formato do recibo Proton inválido.")
    _,a,_,b=scenario["ids"]
    spawn,zero,first,one,second,won,again,finish,steps=[
        list(map(int,x.split(","))) for x in lines[2:]]
    REQUIRE(spawn==scenario["spawn"] and zero==[b,27,11,0,0,0] and
            len(first)==9 and first[:5]==[b,34,28,0,1] and 1<=first[5]<=24 and first[6:]==[1,0,0] and
            one==[b,27,11,1,1,0] and len(second)==10 and second[:5]==[b,34,19,1,1] and
            1<=second[5]<=24 and second[6:]==[2,0,0,0] and
            len(won)==10 and won[:5]==[b,27,11,2,1] and 1<=won[5]<=24 and
            won[6:]==[2,0,0,1] and again==[b,27,11,3,1,0] and
            finish==[a,49,21] and len(steps)==1 and 240<=steps[0]<300,
            "Motor não comprovou os dois bloqueios, as três vitórias e a missão ainda limpa após retorno.")
    return {"grunt_identity_source_hgss_ids":[101,12],"grunts_registered":2,"grunts_battled":[0,1],
            "proton_source_hgss_id":proton.PROTON_HGSS_ID,"proton_native_roster":[["ZUBAT",8],["KOFFING",12]],
            "proton_action_denied_with_grunt_wins":[0,1],"genuine_battle_decisions":[1,1,1],
            "battle_choices":[first[5],second[5],won[5]],"prior_grunt_wins_seeded":False,
            "mission_cleared_by_proton_victory_only":True,"clear_retained_after_physical_reentry":True,
            "proton_duplicate_denied_without_rebattle":True,"stock_autosave_counter":steps[0]}


def safe_clone(where,game):
    git=shutil.which("git")
    REQUIRE(git and not game.exists(),"Git ausente ou pasta base já existe.")
    for argv in ([git,"init",str(game)],
                 [git,"-C",str(game),"fetch","--depth","1",ORIGIN,preview.BASE_REV],
                 [git,"-C",str(game),"checkout","--detach",preview.BASE_REV]):
        subprocess.run(argv,cwd=where,timeout=300,stdin=subprocess.DEVNULL,check=True)


def verify_cache(base):
    pinned=ci.run_git(base,"rev-parse",f"{preview.BASE_REV}:{PLUGIN_CACHE}")
    physical=ci.run_git(base,"hash-object","--no-filters",PLUGIN_CACHE)
    REQUIRE(pinned==physical==PLUGIN_CACHE_BLOB,
            "Cache de plugins nativos não corresponde ao blob oficial pinado.")


def regional_main(raw, compile_only, token):
    REQUIRE(o.sha(raw)==MAIN_SHA256 and re.fullmatch(r"[a-f0-9]{24}",token),
            "Main Decades ou token de fase diverge da revisão regional.")
    # Never enable DEBUG: PluginManager then consumes the checked-in cache,
    # not an accidentally recompiled tree, and no native debug scene can hang.
    # Only exception presentation is overridden in this disposable process.
    prefix=f'''begin
  $DEBUG = false
  File.binwrite("{PHASE}", "MAIN_ENTERED")
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module JohtoAzaleaNoModalPluginErrors
    def error(message)
      raise RuntimeError, message
    end
    def pluginErrorMsg(name, script)
      underlying = $!
      raise underlying if underlying
      raise RuntimeError, "Plugin failed: #{{name}} / #{{script}}"
    end
  end
  PluginManager.singleton_class.prepend(JohtoAzaleaNoModalPluginErrors)
  File.binwrite("{PHASE}", "PLUGINS_LOADING")
  PluginManager.runPlugins
  File.binwrite("{PHASE}", "PLUGINS_READY")
'''
    if compile_only:
        body=f'''  original_connections = load_data("Data/map_connections.dat")
  original_metadata = load_data("Data/map_metadata.dat")
  File.binwrite("{PHASE}", "CONNECTIONS_COMPILING")
  Compiler.send(:compile_connections, "{LOCAL_PBS_CONNECTIONS}")
  local_connections = load_data("Data/map_connections.dat")
  raise "Invalid regional connection batch" unless original_connections.is_a?(Array) &&
                                                   local_connections.is_a?(Array) &&
                                                   local_connections.length == 1
  save_data(original_connections + local_connections, "Data/map_connections.dat")
  File.binwrite("{PHASE}", "CONNECTIONS_READY")
  File.binwrite("{PHASE}", "METADATA_COMPILING")
  Compiler.send(:compile_map_metadata, "{LOCAL_PBS_METADATA}")
  local_metadata = load_data("Data/map_metadata.dat")
  raise "Invalid regional metadata batch" unless original_metadata.is_a?(Hash) &&
                                                 local_metadata.is_a?(Hash) &&
                                                 local_metadata.length == {len(MAP_NAMES)} &&
                                                 (local_metadata.keys & original_metadata.keys).empty?
  save_data(original_metadata.merge(local_metadata), "Data/map_metadata.dat")
  File.binwrite("{PHASE}", "METADATA_READY")
{rocket.compile_native_into_existing(proton=True)}  File.binwrite("{ci.COMPILED}", "{token}")
  File.binwrite("{PHASE}", "REGIONAL_COMPILED")
'''
    else:
        body=f'''  File.binwrite("{PHASE}", "NATIVE_INITIALIZING")
  load "{CORE}"
  load "{HARNESS}"
  load "{rocket.PROBE}"
  load "{PROTON_HARNESS}"
  JohtoOpeningNativeCheck.isolate_save_directory
  Game.initialize
  raise "Language selector not supported by the headless fixture" if Settings::LANGUAGES.size > 1
  Game.set_up_system
  File.binwrite("{PHASE}", "NATIVE_WALK")
  JohtoWellProtonCheck.run("{ci.CONFIG}", "{ci.RESULT}")
  File.binwrite("{PHASE}", "NATIVE_RETURNED")
'''
    suffix=f'''rescue Exception => error
  # Essentials wraps event errors and stores the useful message separately.
  # Bound chain depth and each field so the diagnostic reader keeps the root.
  current = error
  seen = []
  fields = []
  4.times do |depth|
    break if current.nil? || seen.include?(current.object_id)
    seen << current.object_id
    message = if defined?(EventScriptError) && current.is_a?(EventScriptError)
      current.event_message
    else
      current.message
    end
    title = message.to_s.encode("UTF-8", invalid: :replace, undef: :replace)
    title = title.lines.first(4).map(&:strip).join(" | ")
    name = current.class.to_s.encode("UTF-8", invalid: :replace, undef: :replace).byteslice(0,70).scrub
    fields << "cause[#{{depth}}] #{{name}}: " + title.byteslice(0,265).scrub
    Array(current.backtrace).first(2).each do |frame|
      fields << frame.to_s.encode("UTF-8", invalid: :replace, undef: :replace).byteslice(0,125).scrub
    end
    current = current.cause
  end
  report = fields.join("\n")
  File.binwrite("{ci.ERROR}", report)
  warn report
  exit! 1
end
exit
'''
    return (prefix+body+suffix).encode("utf-8")


def patch_regional_runtime(stock, compile_only, token):
    from scripts.official_rules.prepare_restore import Marshal, RubyString, dump
    decoder=Marshal(stock)
    rows=decoder.read()
    main=[r for r in rows if isinstance(r,list) and len(r)==3 and r[1]==b"Main"]
    REQUIRE(decoder.i==len(stock) and len(main)==1,"Main RMXP ausente ou ambíguo.")
    source_body=zlib.decompress(main[0][2])
    main[0][2]=RubyString(zlib.compress(regional_main(source_body,compile_only,token)))
    return b"\x04\x08"+dump(rows)


def diagnostic(target,log):
    content=o.read(target,PHASE,optional=True,limit=128) or b""
    label=content.decode("ascii",errors="replace")
    marker=label if label in PHASES else "NO_RUBY_CHECKPOINT"
    return f"JOHTO_AZALEA_GAME_PHASE={marker}"+ci.diagnostic(target,log)


def run_regional_engine(target,profile,token,*,compile_only,timeout):
    scripts=target/SCRIPTS
    original=o.read(target,SCRIPTS)
    patch=patch_regional_runtime(original,compile_only,token)
    log=profile/("azalea-compile.log" if compile_only else "azalea-walk.log")
    for rel in (ci.ERROR,PHASE):
        if o.read(target,rel,optional=True) is not None:
            (target/rel).unlink()
    app=profile/"appdata"
    local=profile/"localappdata"
    app.mkdir(exist_ok=True); local.mkdir(exist_ok=True)
    env={k:v for k,v in os.environ.items() if "TOKEN" not in k.upper() and "SECRET" not in k.upper()}
    env.update(APPDATA=str(app),LOCALAPPDATA=str(local),USERPROFILE=str(profile),
               BLUE_JOHTO_QA_PROFILE=str(profile),GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")
    ci.atomic(scripts,patch)
    try:
        with log.open("xb") as out:
            finished=subprocess.run([str(target/"Game.exe")],cwd=target,env=env,timeout=timeout,
                                    stdout=out,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,check=False)
        if finished.returncode:
            raise ValueError(f"Game.exe regional falhou ({finished.returncode}). "+diagnostic(target,log))
    except subprocess.TimeoutExpired as failure:
        raise ValueError(f"Game.exe regional excedeu {timeout}s. "+diagnostic(target,log)) from failure
    finally:
        ci.atomic(scripts,original)


def compiler_changes(before,after):
    changed={k for k in before.keys() | after.keys() if before.get(k)!=after.get(k)}
    required=DATASETS|{Path(ci.COMPILED).name,Path(PHASE).name}
    REQUIRE(changed==required and all(n in after for n in required),
            "Compilador regional não recriou exatamente as duas tabelas ou tocou outros dados: "+", ".join(sorted(changed)))


def preserve_native_tables(original_rows,compiled_rows,original_meta,compiled_meta,ids):
    compiled_seam(compiled_rows,ids)
    REQUIRE(isinstance(original_rows,list) and compiled_rows[:-1]==original_rows,
            "Compilação alterou as conexões anteriores da base.")
    REQUIRE(isinstance(original_meta,dict) and isinstance(compiled_meta,dict) and
            set(compiled_meta)-set(original_meta)==set(ids) and
            all(compiled_meta.get(k)==v for k,v in original_meta.items()),
            "Compilação alterou outros metadados da base.")
    REQUIRE(all(text(compiled_meta[n].attrs["@real_name"])==name and
                compiled_meta[n].attrs["@outdoor_map"] is outdoor
                for n,name,outdoor in zip(ids,MAP_NAMES,OUTDOORS,strict=True)),
            "Metadados das duas áreas regionais divergentes.")


def run():
    runner=require_regional_environment()
    checkout=ci.run_git(ci.ROOT,"rev-parse","HEAD")
    REQUIRE(re.fullmatch(r"[0-9a-f]{40}",checkout) and
            checkout==os.environ.get("BLUE_JOHTO_CI_REVISION")==os.environ.get("GITHUB_SHA") and
            all(not p.exists() and not p.is_symlink() for p in (ci.ROOT/"game",ci.ROOT/".blue-work")),
            "Checkout/revisão de QA inválido.")
    receipt=runner/RECEIPT
    REQUIRE(not receipt.exists() and not receipt.is_symlink(),"Recibo de saída já existe.")
    graphics=source.safe_cache(runner/ci.MESA)
    token=secrets.token_hex(12)
    with tempfile.TemporaryDirectory(prefix="blue-johto-native-",dir=runner) as folder:
        tmp=Path(folder); game=tmp/"game"; work=tmp/".blue-work"
        target=tmp/"native-game"; profile=tmp/ci.PROFILE
        work.mkdir(); profile.mkdir()
        print("JOHTO_AZALEA_QA_PHASE: pinned_decades_source_without_blue_install",flush=True)
        safe_clone(tmp,game)
        exe=ci.verify_engine(game)
        verify_cache(game)
        story.verify_kurt_sprite(game,ci.run_git,preview.BASE_REV)
        regional_story=story.checked_story(ci.ROOT,ci.run_git)
        rocket_types=rocket.exact_native_sources(game,ci.run_git,preview.BASE_REV,proton=True)
        proton.verify_art(game,ci.run_git,preview.BASE_REV)
        ci.pin_autosave_plugin(o.read(game,ci.AUTOSAVE_PLUGIN,limit=64_000))
        preview.ensure_base(game)
        extracted=geometry.prepare(work)
        stage=preview.prepare_preview(tmp)
        archive=source.cached(work/source.CACHE_NAME)
        raw=c.authored_graph(geometry.tar_reader(archive,[c.MEMBER]))
        author=raw["connections"]
        REQUIRE(all(o.sha(o.read(extracted,f"Data/Map{n:03d}.rxdata"))==fingerprint
                    for n,fingerprint in well.SOURCE_WELL_ARCHIVE_MAP_SHA.items()),
                "Arquivos originais de entrada/B1F fora da revisão auditada.")
        payload,old,scenario=build_payload(game,stage,author,opening.gate.tools(ci.ROOT))
        before=ci.digest_files(game)
        shutil.copytree(game,target,ignore=shutil.ignore_patterns(
            ".git",".blue-backups","saves","Game.rxdata","Game_*.rxdata","Save*.rxdata","Auto *.rxdata"))
        o.apply_to_copy(game,target,payload,old)
        for rel,blob in {**regional_pbs(scenario["ids"]),rocket.TYPES:rocket_types,
                             rocket.TRAINERS:rocket.trainers_pbs(proton=True),
                             rocket.QA_BATTLE_ART:o.read(game,rocket.BATTLE_ART),
                             proton.TARGET_BATTLE:o.read(game,proton.BATTLE_PLACEHOLDER),
                             rocket.READY:rocket.READY_VALUE.encode("ascii")}.items():
            with (target/rel).open("xb") as f:
                f.write(blob)
        ci.configure(graphics,target,profile,token)
        for rel,blob in {**regional_story,ci.CONFIG:config(token,scenario["ids"]),
                         CORE:o.read(ci.ROOT,"qa/unified_campaign/JohtoOpeningNativeCheck.rb",limit=48_000),
                         HARNESS:o.read(ci.ROOT,"qa/unified_campaign/JohtoAzaleaApproachNativeCheck.rb",limit=24_000),
                         rocket.PROBE:o.read(ci.ROOT,"qa/unified_campaign/JohtoWellRocket0Check.rb",limit=24_000),
                         PROTON_HARNESS:o.read(ci.ROOT,"qa/unified_campaign/JohtoWellProtonCheck.rb",limit=24_000)}.items():
            with (target/rel).open("xb") as f:
                f.write(blob)
        # No Blue install, launcher, release or editor script is invoked.
        print("JOHTO_AZALEA_QA_PHASE: compile_disposable_pinned_decades",flush=True)
        before_compile=ci.digest_files(target/"Data")
        run_regional_engine(target,profile,token,compile_only=True,timeout=100)
        REQUIRE(o.read(target,ci.COMPILED,optional=True)==token.encode("ascii") and
                o.read(target,PHASE,optional=True)==b"REGIONAL_COMPILED",
                "Compilação que não gerou recibo regional "+diagnostic(target,profile/"azalea-compile.log"))
        compiler_changes(before_compile,ci.digest_files(target/"Data"))
        raw=o.read(target,"Data/map_connections.dat")
        preserve_native_tables(loads(o.read(game,"Data/map_connections.dat")),loads(raw),
                               loads(o.read(game,"Data/map_metadata.dat")),
                               loads(o.read(target,"Data/map_metadata.dat")),scenario["ids"])
        for rel, blob in payload.items():
            if rel.startswith("Data/") and o.read(target,rel,optional=True)!=blob:
                ci.atomic(target/rel,blob)
        print("JOHTO_AZALEA_QA_PHASE: prove_proton_guards_three_real_battles_and_mission_clear",flush=True)
        run_regional_engine(target,profile,token,compile_only=False,timeout=300)
        REQUIRE(o.read(target,PHASE,optional=True)==b"NATIVE_RETURNED","Execução regional incompleta.")
        witnessed=proof(o.read(target,ci.RESULT,limit=2000),token,scenario)
        REQUIRE(ci.digest_files(game)==before and
                all(o.read(target,rel)==blob for rel,blob in payload.items()) and
                not (ci.ROOT/"game").exists() and not (ci.ROOT/".blue-work").exists(),
                "Origem, checkout ou a geometria testada mudaram.")
        result={"schema":6,"status":"WINDOWS_REGIONAL_JOHTO_SLOWPOKE_PROTON_PASSED_NOT_RELEASE_APPROVED",
                "github_commit":checkout,"github_run_id":os.environ["GITHUB_RUN_ID"],
                "github_run_attempt":os.environ["GITHUB_RUN_ATTEMPT"],"decades_commit":preview.BASE_REV,
                "decades_game_exe_git_blob":exe,"pinned_decades_plugin_cache_git_blob":PLUGIN_CACHE_BLOB,
                "author_geometry_sha256":source.SHA256,"regional_compile_only":sorted(DATASETS),
                "compiled_connection_sha256":o.sha(raw),"source_maps_sha256":scenario["map_sha256"],
                "staged_maps_sha256":scenario["staged_map_sha256"],
                "source_topology_references":{well.ZONE_URL+path:sha for path,sha in well.ZONE_BLOBS.items()},
                **witnessed,"blue_or_windows_installer_run":False,"shared_world_run":False,
                "authored_source_files_changed":False,"terrain_changed":False,"new_qa_transfer_events":4,"new_qa_story_actors":4,
                "production_ids":False,"union_cave_retested":False,"slowpoke_well_b1f_entered":True,
                "story_callback_called":True,"story_flags_seeded":False,"story_guard_v3_reused":True,
                "synthetic_zephyr_prerequisite_only":True,"falkner_battle_replayed":False,
                "guard_binding_is_proposed_qa_only":True,"kurt_fixture_at_proposed_exterior_facade":True,
                "kurt_hgss_source":{story.HGSS_KURT_URL:story.HGSS_KURT_BLOB},
                "kurt_native_sprite_blob":story.SPRITE_BLOB,
                "story_runtime_blobs":{path:sha for path,(sha,_) in story.SOURCES.items()},
                "b2f_entered":False,"rocket_battles_tested":True,"loss_and_blackout_retested":False,
                "grunt1_battle_tested":True,"proton_battle_tested":True,"mission_cleared_in_disposable_qa":True,
                "proton_battle_portrait_is_generic_qa_placeholder":True,
                "proton_field_sprite_native_blob":proton.FIELD_BLOB,"proton_battle_portrait_blob":proton.BATTLE_BLOB,
                "proton_hgss_script":{proton.SOURCE_SCRIPT:proton.SOURCE_BLOB},
                "hgss_cutscenes_or_third_grunt_reproduced":False,
                "rocket_primary_source_blobs":rocket.HGSS,"rocket_native_art_blobs":rocket.ART,
                "native_base_battle_audio":True,"optional_blue_music_hook_loaded":False,
                "compiled_native_trainers_sha256":{name:o.sha(o.read(target,"Data/"+name))
                    for name in (rocket.COMPILED_TRAINERS,rocket.COMPILED_TYPES)},
                "existing_saves_accessed":False,"saves_created":False,"published":False}
        with receipt.open("x",encoding="utf-8") as f:
            json.dump(result,f,indent=2); f.write("\n")
        print(result["status"],flush=True)


def main():
    try:
        run()
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto regional Azalea não completou: "+str(e),file=sys.stderr)
        return 1
    return 0


if __name__=="__main__":
    raise SystemExit(main())
