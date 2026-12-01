"""Two-map regional Azalea approach; never invokes a Blue/Windows installer."""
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

from qa.unified_campaign import johto_author_connections as c
from qa.unified_campaign import johto_author_geometry as geometry
from qa.unified_campaign import johto_author_preview as preview
from qa.unified_campaign import johto_author_source as source
from qa.unified_campaign import johto_author_new_bark as opening
from qa.unified_campaign import johto_native_overlay as o
from qa.unified_campaign import johto_native_ci as ci
from qa.unified_campaign import johto_route32_south_audit as g
from server.ruby_marshal import loads, text

REF="refs/heads/feature/johto-azalea-approach-qa"
WORKFLOW=".github/workflows/johto-azalea-approach.yml"
REPO="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
ORIGIN="https://github.com/HazyCrazy/Pokemon-Decades.git"
RECEIPT="blue-johto-azalea-approach-receipt.json"
CORE="Data/blue-johto-regional-core.rb"
HARNESS="Data/blue-johto-azalea-approach.rb"
BRIDGE=f'''load "{CORE}"
load "{HARNESS}"
module JohtoOpeningNativeCheck
  def self.run(config_file, result_file)
    JohtoAzaleaApproachNativeCheck.run(config_file, result_file)
  end
end
'''.encode("ascii")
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
    a,b=ids
    REQUIRE(isinstance(rows,list) and all(isinstance(r,list) and len(r)==6 for r in rows),
            "Conexões compiladas não são nativas.")
    actual=[(r[0],text(r[1]),r[2],r[3],text(r[4]),r[5])
            for r in rows if {r[0],r[3]} & {a,b}]
    REQUIRE(actual==[(a,"W",8,b,"E",0)],"Borda compilada divergente, extra ou externa.")


def select_pair(observed, nominals):
    free=[n for n in range(800,1000) if n not in observed and n not in nominals]
    REQUIRE(len(free)>=2,"Sem par efêmero sem colisão.")
    return free[:2]


def build_payload(game,stage,author_rows,tools):
    _,_,_,_,serialize,_=tools
    seam=exact_author_seam(author_rows)
    m=json.loads(o.read(stage,"johto-stage.json",limit=500_000))
    expected={R33:"JOHTO_ROUTE_33",AZALEA:"JOHTO_AZALEA_TOWN"}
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
    qa=select_pair(o.native_claims(game,orig_info),nominals)
    payload={o.TILES:tile_raw}
    info=dict(orig_info)
    stages=[]; map_hashes=[]
    for donor_id, dispos in zip((R33,AZALEA),qa,strict=True):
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
    REQUIRE(len(info)==len(orig_info)+2,"Índice efêmero contém mais do que dois mapas.")
    payload[o.INFOS]=serialize(info)
    legs=geometry_legs(*stages,seam)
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
    spawn=[qa[0],*W_SW]
    expect={**system.attrs,**dict(zip(("@start_map_id","@start_x","@start_y"),spawn))}
    system.attrs.update(expect)
    payload[o.SYSTEM]=serialize(system,o.NATIVE_SYSTEM_CLASSES)
    REQUIRE(loads(payload[o.SYSTEM]).attrs==expect,"System efêmero incompatível.")
    def append(rel, extra):
        old=o.read(game,rel,optional=True) or b""
        old.decode("utf-8-sig")
        return old+(b"\n" if old and not old.endswith(b"\n") else b"")+extra.encode("ascii")
    names=("Route 33 Regional QA","Azalea Exterior Regional QA")
    payload[o.METADATA]=append(o.METADATA,
        "".join(f"\n[{mid:03d}]\nName = {name}\nOutdoor = true\n" for mid,name in zip(qa,names,strict=True)))
    payload[o.CONNECTIONS]=append(o.CONNECTIONS,f"\n# Johto regional QA only\n{qa[0]},West,8,{qa[1]},East,0\n")
    preimage={}
    fixed={o.INFOS,o.TILES,o.SYSTEM,o.CONNECTIONS,o.METADATA}
    for rel in payload:
        blob=o.read(game,rel,optional=True)
        REQUIRE(blob is None or rel in fixed,"Mapa ou gráfico regional sobrescreveria a base.")
        preimage[rel]=o.sha(blob) if blob is not None else None
    return payload,preimage,{"ids":qa,"spawn":spawn,"steps":legs,"map_sha256":map_hashes}


def config(token,ids):
    REQUIRE(re.fullmatch(r"[a-f0-9]{24}",token),"Token Azalea inválido.")
    return ("JOHTO_AZALEA_APPROACH_CONFIG_V1\n"+token+"\n"+",".join(map(str,ids))+"\n").encode("ascii")


def proof(raw,token,scenario):
    REQUIRE(len(raw)<400 and raw.endswith(b"\n"),"Recibo Azalea inválido.")
    lines=raw.decode("ascii").splitlines()
    REQUIRE(len(lines)==9 and lines[:2]==["JOHTO_AZALEA_APPROACH_RESULT_V1",token] and
            all(re.fullmatch(r"(?:0|[1-9][0-9]{0,4})(?:,(?:0|[1-9][0-9]{0,4}))*",s) for s in lines[2:]),
            "Formato do recibo Azalea inválido.")
    r,a=scenario["ids"]
    start,left,well,right,finish,legs,ticks=[list(map(int,x.split(","))) for x in lines[2:]]
    REQUIRE(start==finish==scenario["spawn"] and left==[r,*EDGE_R,4,a,*EDGE_A] and
            right==[a,*EDGE_A,6,r,*EDGE_R] and well==[a,*WELL] and
            legs==scenario["steps"]==LEGS and ticks==[64],
            "Motor não comprovou borda inferior, a escada exterior e a rota seca de volta.")
    return {"real_directional_border_crossings":2,"slowpoke_well_exterior_apron":[49,20],
            "route33_west_approach":[12,31],"azalea_round_trip_dry_walk_steps":legs,
            "total_native_step_callbacks":64}


def safe_clone(where,game):
    git=shutil.which("git")
    REQUIRE(git and not game.exists(),"Git ausente ou pasta base já existe.")
    for argv in ([git,"init",str(game)],
                 [git,"-C",str(game),"fetch","--depth","1",ORIGIN,preview.BASE_REV],
                 [git,"-C",str(game),"checkout","--detach",preview.BASE_REV]):
        subprocess.run(argv,cwd=where,timeout=300,stdin=subprocess.DEVNULL,check=True)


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
        ci.pin_autosave_plugin(o.read(game,ci.AUTOSAVE_PLUGIN,limit=64_000))
        preview.ensure_base(game)
        geometry.prepare(work)
        stage=preview.prepare_preview(tmp)
        archive=source.cached(work/source.CACHE_NAME)
        author=c.authored_graph(geometry.tar_reader(archive,[c.MEMBER]))["connections"]
        payload,old,scenario=build_payload(game,stage,author,opening.gate.tools(ci.ROOT))
        before=ci.digest_files(game)
        shutil.copytree(game,target,ignore=shutil.ignore_patterns(
            ".git",".blue-backups","saves","Game.rxdata","Game_*.rxdata","Save*.rxdata","Auto *.rxdata"))
        o.apply_to_copy(game,target,payload,old)
        ci.configure(graphics,target,profile,token)
        for rel,blob in {ci.PROBE:BRIDGE,ci.CONFIG:config(token,scenario["ids"]),
                         CORE:o.read(ci.ROOT,"qa/unified_campaign/JohtoOpeningNativeCheck.rb",limit=48_000),
                         HARNESS:o.read(ci.ROOT,"qa/unified_campaign/JohtoAzaleaApproachNativeCheck.rb",limit=12_000)}.items():
            with (target/rel).open("xb") as f:
                f.write(blob)
        # No Blue install, launcher, release or editor script is invoked.
        print("JOHTO_AZALEA_QA_PHASE: compile_disposable_pinned_decades",flush=True)
        ci.run_engine(target,profile,token,compile_only=True,timeout=360)
        REQUIRE(o.read(target,ci.COMPILED,optional=True)==token.encode("ascii"),
                "Compilação que não gerou recibo regional "+ci.diagnostic(target,profile/"compile.log"))
        raw=o.read(target,"Data/map_connections.dat")
        compiled_seam(loads(raw),scenario["ids"])
        for rel, blob in payload.items():
            if rel.startswith("Data/") and o.read(target,rel,optional=True)!=blob:
                ci.atomic(target/rel,blob)
        print("JOHTO_AZALEA_QA_PHASE: walk_to_slowpoke_well_exterior_and_return",flush=True)
        ci.run_engine(target,profile,token,compile_only=False,timeout=100)
        witnessed=proof(o.read(target,ci.RESULT,limit=400),token,scenario)
        REQUIRE(ci.digest_files(game)==before and
                all(o.read(target,rel)==blob for rel,blob in payload.items() if rel.startswith("Data/")) and
                not (ci.ROOT/"game").exists() and not (ci.ROOT/".blue-work").exists(),
                "Origem, checkout ou a geometria testada mudaram.")
        result={"schema":1,"status":"WINDOWS_REGIONAL_JOHTO_AZALEA_APPROACH_PASSED_NOT_RELEASE_APPROVED",
                "github_commit":checkout,"github_run_id":os.environ["GITHUB_RUN_ID"],
                "github_run_attempt":os.environ["GITHUB_RUN_ATTEMPT"],"decades_commit":preview.BASE_REV,
                "decades_game_exe_git_blob":exe,"author_geometry_sha256":source.SHA256,
                "compiled_connection_sha256":o.sha(raw),"source_maps_sha256":scenario["map_sha256"],
                **witnessed,"blue_or_windows_installer_run":False,"shared_world_run":False,
                "authored_maps_changed":False,"new_events":0,"production_ids":False,
                "union_cave_retested":False,"slowpoke_well_entered":False,"story_or_battles_tested":False,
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
