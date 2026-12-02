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
from qa.unified_campaign import johto_ilex_cut as ilex
from qa.unified_campaign import johto_ilex_route34 as route34
from qa.unified_campaign import johto_ilex_cut_tree as cut_tree
from server.ruby_marshal import loads, text

REF="refs/heads/feature/johto-azalea-approach-qa"
WORKFLOW=".github/workflows/johto-azalea-approach.yml"
REPO="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
ORIGIN="https://github.com/HazyCrazy/Pokemon-Decades.git"
RECEIPT="blue-johto-azalea-approach-receipt.json"
CORE="Data/blue-johto-regional-core.rb"
HARNESS="Data/blue-johto-azalea-approach.rb"
ILEX_HARNESS="Data/blue-johto-ilex-cut.rb"
ROUTE34_HARNESS="Data/blue-johto-ilex-route34.rb"
CUTTREE_HARNESS="Data/blue-johto-ilex-cut-tree.rb"
MAIN_SHA256="6f9407566ec68b2101ebae1372d7ad1733057a26669ad52756774ae834deea2e"
PLUGIN_CACHE="Data/PluginScripts.rxdata"
PLUGIN_CACHE_BLOB="b3d777e59e766b6008cc1944873b39ca82fc5c27"
SCRIPTS="Data/Scripts.rxdata"
PHASE="Data/blue-johto-azalea-phase.txt"
DATASETS={"map_connections.dat","map_metadata.dat"}
LOCAL_PBS_CONNECTIONS="PBS/map_connections_johto_azalea_qa.txt"
LOCAL_PBS_METADATA="PBS/map_metadata_johto_azalea_qa.txt"
TWO_CONNECTION_PROBE=('  load "Data/blue-johto-r39-olivine-story.rb"\n',"JohtoR39OlivineStoryCheck")
THREE_CONNECTION_PROBE=('  load "Data/blue-johto-cianwood-return.rb"\n',"JohtoCianwoodReturnCheck")
MAP_NAMES=("Route 33 Regional QA","Azalea Exterior Regional QA",
           "Ilex Forest Regional QA","Ilex Gatehouse Regional QA",
           "Route 34 Regional QA","Ilex North Gatehouse Regional QA")
OUTDOORS=(True,True,True,False,True,False)
PHASES={"MAIN_ENTERED","PLUGINS_LOADING","PLUGINS_READY","CONNECTIONS_COMPILING",
        "CONNECTIONS_READY","METADATA_COMPILING","METADATA_READY","REGIONAL_COMPILED",
        "NATIVE_INITIALIZING","NATIVE_WALK","NATIVE_RETURNED",
        "ROCKET_TYPES_COMPILING","ROCKET_TEAMS_COMPILING","ROCKET_TEAMS_READY",
        "CUTTREE_REAL_HM_REWARD","CUTTREE_SOLID_DENIED_WITHOUT_CUT","CUTTREE_STOCK_HM_TEACH",
        "CUTTREE_STOCK_HIDDEN_MOVE","CUTTREE_WALK_THROUGH_NATIVE_ERASED_TILE"}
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
    expected={R33:"JOHTO_ROUTE_33",AZALEA:"JOHTO_AZALEA_TOWN",ilex.ILEX:"JOHTO_ILEX_FOREST"}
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
    qa=select_pair(o.native_claims(game,orig_info),nominals,count=6)
    payload={o.TILES:tile_raw}
    info=dict(orig_info)
    stages=[]; map_hashes=[]
    for donor_id, dispos in zip(expected,qa[:3],strict=True):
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
    legs=geometry_legs(*stages[:2],seam)
    payload.update(ilex.mount(payload,info,qa[:4],tools,author_rows))
    route=[x for x in m["maps"] if x["source_id"]==route34.R34]
    REQUIRE(len(route)==1 and route[0]["symbol"]=="JOHTO_ROUTE_34" and route[0]["events_imported"]==0,
            "Rota 34 não está na prévia pinada de geometria.")
    orig_route=route[0]["destination_id"]
    info[qa[4]]=deepcopy(infos[orig_route])
    info[qa[4]].attrs["@parent_id"]=0
    route_raw=o.read(stage,f"Data/Map{orig_route:03d}.rxdata")
    payload[f"Data/Map{qa[4]:03d}.rxdata"]=route_raw
    map_hashes.append(o.sha(route_raw))
    payload.update(route34.mount(payload,info,qa,tools))
    payload.update(cut_tree.mount(payload,qa,tools))
    REQUIRE(len(info)==len(orig_info)+6,"Índice efêmero não contém exatamente seis mapas.")
    payload[o.INFOS]=serialize(info)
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
    spawn=[qa[3],*ilex.G_EAST_LAND]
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
    return ("JOHTO_ILEX_TREE_CONFIG_V1\n"+token+"\n"+",".join(map(str,ids))+"\n").encode("ascii")


def proof(raw,token,scenario):
    REQUIRE(len(raw)<2000 and raw.endswith(b"\n"),"Recibo Ilex/CutTree inválido.")
    lines=raw.decode("ascii").splitlines()
    REQUIRE(len(lines)==9 and lines[:2]==["JOHTO_ILEX_TREE_RESULT_V1",token] and
            all(re.fullmatch(r"(?:0|[1-9][0-9]{0,4})(?:,(?:0|[1-9][0-9]{0,4}))*",x) for x in lines[2:]),
            "Formato do recibo Ilex/CutTree inválido.")
    start,bag,denied,used,beyond,finish,audit=[list(map(int,x.split(","))) for x in lines[2:]]
    _,_,f,_,_,_=scenario["ids"]
    REQUIRE(start==scenario["spawn"] and bag==[0,1] and denied==[f,27,57,0,0,0] and
            used==[f,27,57,1,1,1] and beyond==[f,27,55] and finish==[f,27,57] and
            audit==[126,1,161,0],
            "Motor não comprovou árvore bloqueada, Cut stock, travessia de ida/volta ou saves.")
    return {"hm01_quantity_before_after":[0,1],"hm01_awarded_by_native_bag":True,
            "native_teaching_via_hm01":True,"tree_rejected_before_move_learned":True,
            "cut_tree_event_erased_via_stock_hidden_move":True,"native_cut_count_delta":1,
            "physical_steps_over_former_tree_both_directions":4,"reachable_north_gate_steps_from_beyond":161,
            "native_walk_callbacks":126,"stock_native_badges_unchanged":True,"synthetic_autosaves":0}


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


def regional_connection_allowed(count,native_script):
    return type(count) is int and (count in (0,1) or
                                   (count==2 and native_script==TWO_CONNECTION_PROBE) or
                                   (count==3 and native_script==THREE_CONNECTION_PROBE))


def regional_main(raw, compile_only, token, *, metadata_count=len(MAP_NAMES), native_script=None, compile_extra="", connection_count=1):
    REQUIRE(o.sha(raw)==MAIN_SHA256 and re.fullmatch(r"[a-f0-9]{24}",token),
            "Main Decades ou token de fase diverge da revisão regional.")
    REQUIRE(regional_connection_allowed(connection_count,native_script),
            "Lote regional de conexões não é permitido nesta prova.")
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
        connections=f'''  original_connections = load_data("Data/map_connections.dat")
  File.binwrite("{PHASE}", "CONNECTIONS_COMPILING")
  Compiler.send(:compile_connections, "{LOCAL_PBS_CONNECTIONS}")
  local_connections = load_data("Data/map_connections.dat")
  raise "Invalid regional connection batch" unless original_connections.is_a?(Array) &&
                                                   local_connections.is_a?(Array) &&
                                                   local_connections.length == {connection_count}
  save_data(original_connections + local_connections, "Data/map_connections.dat")
  File.binwrite("{PHASE}", "CONNECTIONS_READY")
''' if connection_count else ""
        body=connections+f'''  original_metadata = load_data("Data/map_metadata.dat")
  File.binwrite("{PHASE}", "METADATA_COMPILING")
  Compiler.send(:compile_map_metadata, "{LOCAL_PBS_METADATA}")
  local_metadata = load_data("Data/map_metadata.dat")
  raise "Invalid regional metadata batch" unless original_metadata.is_a?(Hash) &&
                                                 local_metadata.is_a?(Hash) &&
                                                 local_metadata.length == {metadata_count} &&
                                                 (local_metadata.keys & original_metadata.keys).empty?
  save_data(original_metadata.merge(local_metadata), "Data/map_metadata.dat")
  File.binwrite("{PHASE}", "METADATA_READY")
{compile_extra}  File.binwrite("{ci.COMPILED}", "{token}")
  File.binwrite("{PHASE}", "REGIONAL_COMPILED")
'''
    else:
        before_game, run_probe = native_script or (f'''  load "{HARNESS}"
  load "{rocket.PROBE}"
  load "{ILEX_HARNESS}"
  load "{ROUTE34_HARNESS}"
  load "{CUTTREE_HARNESS}"
''', "JohtoIlexCutTreeCheck")
        body=f'''  File.binwrite("{PHASE}", "NATIVE_INITIALIZING")
  load "{CORE}"
{before_game}  JohtoOpeningNativeCheck.isolate_save_directory
  Game.initialize
  raise "Language selector not supported by the headless fixture" if Settings::LANGUAGES.size > 1
  Game.set_up_system
  File.binwrite("{PHASE}", "NATIVE_WALK")
  {run_probe}.run("{ci.CONFIG}", "{ci.RESULT}")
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


def patch_regional_runtime(stock, compile_only, token, **options):
    from scripts.official_rules.prepare_restore import Marshal, RubyString, dump
    decoder=Marshal(stock)
    rows=decoder.read()
    main=[r for r in rows if isinstance(r,list) and len(r)==3 and r[1]==b"Main"]
    REQUIRE(decoder.i==len(stock) and len(main)==1,"Main RMXP ausente ou ambíguo.")
    source_body=zlib.decompress(main[0][2])
    main[0][2]=RubyString(zlib.compress(regional_main(source_body,compile_only,token,**options)))
    return b"\x04\x08"+dump(rows)


def diagnostic(target,log,extra_phases=()):
    content=o.read(target,PHASE,optional=True,limit=128) or b""
    label=content.decode("ascii",errors="replace")
    marker=label if label in PHASES or label in extra_phases else "NO_RUBY_CHECKPOINT"
    return f"JOHTO_AZALEA_GAME_PHASE={marker}"+ci.diagnostic(target,log)


def run_regional_engine(target,profile,token,*,compile_only,timeout,extra_phases=(),**options):
    scripts=target/SCRIPTS
    original=o.read(target,SCRIPTS)
    patch=patch_regional_runtime(original,compile_only,token,**options)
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
            raise ValueError(f"Game.exe regional falhou ({finished.returncode}). "+diagnostic(target,log,extra_phases))
    except subprocess.TimeoutExpired as failure:
        raise ValueError(f"Game.exe regional excedeu {timeout}s. "+diagnostic(target,log,extra_phases)) from failure
    finally:
        ci.atomic(scripts,original)


def compiler_changes(before,after,extra_files=(),*,connection_count=1,native_script=None):
    REQUIRE(regional_connection_allowed(connection_count,native_script),"Lote regional de conexões inválido.")
    changed={k for k in before.keys() | after.keys() if before.get(k)!=after.get(k)}
    datasets=DATASETS if connection_count else DATASETS-{"map_connections.dat"}
    required=datasets|{Path(ci.COMPILED).name,Path(PHASE).name}|set(extra_files)
    REQUIRE(changed==required and all(n in after for n in required),
            "Compilador regional não recriou exatamente as tabelas previstas ou tocou outros dados: "+", ".join(sorted(changed)))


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
        regional_story=story.checked_story(ci.ROOT,ci.run_git)
        goldenrod=ilex.source_contract(game,ci.ROOT,ci.run_git,preview.BASE_REV)
        cut_tree.verify_tree_art(game,ci.run_git,preview.BASE_REV)
        ci.pin_autosave_plugin(o.read(game,ci.AUTOSAVE_PLUGIN,limit=64_000))
        preview.ensure_base(game)
        geometry.prepare(work)
        stage=preview.prepare_preview(tmp)
        archive=source.cached(work/source.CACHE_NAME)
        raw=c.authored_graph(geometry.tar_reader(archive,[c.MEMBER]))
        author=raw["connections"]
        payload,old,scenario=build_payload(game,stage,author,opening.gate.tools(ci.ROOT))
        before=ci.digest_files(game)
        shutil.copytree(game,target,ignore=shutil.ignore_patterns(
            ".git",".blue-backups","saves","Game.rxdata","Game_*.rxdata","Save*.rxdata","Auto *.rxdata"))
        o.apply_to_copy(game,target,payload,old)
        for rel,blob in regional_pbs(scenario["ids"]).items():
            with (target/rel).open("xb") as f:
                f.write(blob)
        ci.configure(graphics,target,profile,token)
        for rel,blob in {**regional_story,ilex.GOLDENROD_TARGET:goldenrod,
                         ilex.BIRD_TARGET:o.read(game,ilex.BIRD_SOURCE,limit=64_000),ci.CONFIG:config(token,scenario["ids"]),
                         CORE:o.read(ci.ROOT,"qa/unified_campaign/JohtoOpeningNativeCheck.rb",limit=48_000),
                         HARNESS:o.read(ci.ROOT,"qa/unified_campaign/JohtoAzaleaApproachNativeCheck.rb",limit=24_000),
                         rocket.PROBE:o.read(ci.ROOT,"qa/unified_campaign/JohtoWellRocket0Check.rb",limit=24_000),
                         ILEX_HARNESS:o.read(ci.ROOT,"qa/unified_campaign/JohtoIlexCutCheck.rb",limit=24_000),
                         ROUTE34_HARNESS:o.read(ci.ROOT,"qa/unified_campaign/JohtoIlexRoute34Check.rb",limit=24_000),
                         CUTTREE_HARNESS:o.read(ci.ROOT,"qa/unified_campaign/JohtoIlexCutTreeCheck.rb",limit=24_000)}.items():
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
        print("JOHTO_AZALEA_QA_PHASE: prove_native_cuttree_and_walk_through_ilex_bottleneck",flush=True)
        run_regional_engine(target,profile,token,compile_only=False,timeout=175)
        REQUIRE(o.read(target,PHASE,optional=True)==b"NATIVE_RETURNED","Execução regional incompleta.")
        witnessed=proof(o.read(target,ci.RESULT,limit=2000),token,scenario)
        REQUIRE(ci.digest_files(game)==before and
                all(o.read(target,rel)==blob for rel,blob in payload.items()) and
                not (ci.ROOT/"game").exists() and not (ci.ROOT/".blue-work").exists(),
                "Origem, checkout ou a geometria testada mudaram.")
        result={"schema":10,"status":"WINDOWS_REGIONAL_JOHTO_ILEX_NATIVE_CUT_TREE_PASSED_NOT_RELEASE_APPROVED",
                "github_commit":checkout,"github_run_id":os.environ["GITHUB_RUN_ID"],
                "github_run_attempt":os.environ["GITHUB_RUN_ATTEMPT"],"decades_commit":preview.BASE_REV,
                "decades_game_exe_git_blob":exe,"pinned_decades_plugin_cache_git_blob":PLUGIN_CACHE_BLOB,
                "author_geometry_sha256":source.SHA256,"regional_compile_only":sorted(DATASETS),
                "compiled_connection_sha256":o.sha(raw),"source_maps_sha256":scenario["map_sha256"],
                "staged_maps_sha256":scenario["staged_map_sha256"],
                "source_topology_references":{ilex.HGSS_URL+path:sha for path,sha in route34.HGSS.items()},
                **witnessed,"blue_or_windows_installer_run":False,"shared_world_run":False,
                "authored_source_files_changed":False,"authored_terrain_changed":False,"new_qa_gatehouse_rooms":2,
                "farfetchd_dynamic_chase_tested":False,"production_ids":False,
                "synthetic_prior_hive_previously_proven":True,"synthetic_prior_rival_not_previously_verified":True,
                "rival_battle_tested":False,"cut_obstacle_traversed":True,"cut_tree_source_match_is_proposed_not_canonical":True,
                "cut_tree_native_sprite_blob":cut_tree.ASSET_BLOB,"route34_gates_preserved_from_v9":True,
                "route34_traversal_retested":False,"shared_cut_badge_policy_modified":False,
                "woodcutter_uses_generic_placeholder":True,"native_asset_and_item_blobs":ilex.STOCK,
                "story_runtime_blobs":{**{path:sha for path,(sha,_) in story.SOURCES.items()},
                                      ilex.GOLDENROD:ilex.GOLDENROD_BLOB},
                "existing_saves_accessed":False,"manual_save_written":False,"published":False}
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
