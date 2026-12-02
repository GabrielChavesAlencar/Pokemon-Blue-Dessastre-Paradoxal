"""Independent native trial: authored R34 southern apron to Goldenrod, no story fixture."""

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

from qa.unified_campaign import johto_azalea_approach_ci as a
from server.ruby_marshal import loads, text

R34, GOLDENROD = 113, 83
SOURCE_ROW = dict(from_id=R34, from_edge="North", from_offset=0,
                  to_id=GOLDENROD, to_edge="South", to_offset=0)
SPEC = (
    (R34, "JOHTO_ROUTE_34", "Route 34 Regional QA", (64, 58),
     "b4ab785db2eb65ade4c090be9c3407b20a31ffcf822c7502455e3eb93dae6858",
     "f1cb0c89e57b701cc721244121ccf0b71758aab9602e8d0f6d1c71f08890c1f6"),
    (GOLDENROD, "JOHTO_GOLDENROD_CITY", "Goldenrod City Regional QA", (64, 47),
     "163c863b34055721edde92804759dba9cb29951ed168a9b4684e0d783322fe27",
     "16fedf85dc5e57459473858b40d6c0c13807425a42f61dd16f563ef37d97d779"),
)
APRON, ROUTE_EDGE, CITY_EDGE, LANDMARK = (34,28), (31,0), (31,46), (31,39)
LEGS = [35,7,7,35]
STEPS = sum(LEGS) + 2
HARNESS = "Data/blue-johto-r34-goldenrod.rb"
RUBY = "qa/unified_campaign/JohtoR34GoldenrodCheck.rb"
MODULE = "JohtoR34GoldenrodCheck"
SCHEMA = 11
STATUS = "WINDOWS_REGIONAL_JOHTO_R34_GOLDENROD_PASSED_NOT_RELEASE_APPROVED"
SCOPE = {"day_care_or_city_story_tested":False}
PRIOR = {"r34_apron":{"run":46653668757,"commit":"8c1bf10f74d457acd8010a2a93ea744c2260bba8"},
         "ilex_tree":{"run":46656922134,"commit":"bf66efeb521a6144c19d8636b772715929144574"}}
PHASES = ("R34_APRON_INTACT", "R34_WALK_NORTH", "R34_ENTER_GOLDENROD", "GOLDENROD_SOUTH_WAYPOINT",
          "GOLDENROD_RETURN_R34")
a_REQUIRE = a.REQUIRE


def audit(grids, rows):
    relevant = [row for row in rows if {row["from_id"],row["to_id"]} == {R34,GOLDENROD}]
    a_REQUIRE(relevant == [SOURCE_ROW], "A conexão original R34/Goldenrod não é única ou mudou.")
    r, c = (grids[i] for i in (R34,GOLDENROD))
    a_REQUIRE((r.shape,c.shape) == (SPEC[0][3],SPEC[1][3]) and
              tuple(a.g.tile_stack(gr,pt) for gr,pt in
               ((r,APRON),(r,ROUTE_EDGE),(c,CITY_EDGE),(c,LANDMARK))) == ((116,),(116,),(396,),(977,)),
              "Dimensões, pátio, borda ou rua de Goldenrod fora da revisão.")
    reach = a.g.walk(r, APRON, (a.route34.R_APRON,))
    dry_edges = [x[0] for x,y in a.g.edge_pairs(grids,SOURCE_ROW)
                 if x in reach and a.g.allows(r,x,8) and a.g.allows(c,y,1)]
    a_REQUIRE(dry_edges == [30,31,32,33] and
              (ROUTE_EDGE,CITY_EDGE) in a.g.edge_pairs(grids,SOURCE_ROW),
              "Borda de estrada seca R34/Goldenrod fora da revisão.")
    legs = [reach.get(ROUTE_EDGE), a.g.walk(c,CITY_EDGE).get(LANDMARK),
            a.g.walk(c,LANDMARK).get(CITY_EDGE), a.g.walk(r,ROUTE_EDGE,(a.route34.R_APRON,)).get(APRON)]
    a_REQUIRE(legs == LEGS,"Trechos secos R34/Goldenrod não correspondem.")
    return dry_edges


def mount(game, stage, rows, serialize, *, specs=SPEC, check_geometry=audit, entry=APRON):
    meta = json.loads(a.o.read(stage,"johto-stage.json",limit=500_000))
    a_REQUIRE(meta["status"]=="GEOMETRY_PREVIEW_ONLY" and meta["can_install"] is False and
              meta["source_archive_sha256"]==a.source.SHA256, "Prévia auditada mudou.")
    orig_info = loads(a.o.read(game,a.o.INFOS))
    infos = loads(a.o.read(stage,a.o.INFOS))
    tiles_raw = a.o.read(stage,a.o.TILES)
    tiles = loads(tiles_raw)
    stock = loads(a.o.read(game,a.o.TILES))
    a_REQUIRE(all(infos[n]==orig for n,orig in orig_info.items()) and
              len(tiles)>len(stock) and tiles[:len(stock)]==stock, "A prévia alterou a base original.")
    ids = a.select_pair(a.o.native_claims(game,orig_info),{row["destination_id"] for row in meta["maps"]},count=len(specs))
    out_info = dict(orig_info)
    payload = {a.o.TILES:tiles_raw}
    grids = {}
    for slot,(src,symbol,name,shape,terrain_hash,blob_hash) in zip(ids,specs,strict=True):
        sel = [row for row in meta["maps"] if row["source_id"]==src]
        a_REQUIRE(len(sel)==1 and sel[0]["symbol"]==symbol and sel[0]["events_imported"]==0,
                  "Geometria da rota ou cidade não corresponde ao doador.")
        old = sel[0]["destination_id"]
        blob = a.o.read(stage,f"Data/Map{old:03d}.rxdata")
        native = loads(blob)
        attrs = native.attrs
        a_REQUIRE(a.o.sha(blob)==blob_hash and a.o.sha(attrs["@data"].data)==terrain_hash and
                  attrs["@events"]=={} and attrs["@encounter_list"]==[] and
                  not attrs["@autoplay_bgm"] and not attrs["@autoplay_bgs"] and
                  attrs["@tileset_id"]==sel[0]["tileset_id"], "Mapa regional não é a geometria pinada intacta.")
        row = deepcopy(infos[old])
        row.attrs["@parent_id"] = 0
        out_info[slot] = row
        payload[f"Data/Map{slot:03d}.rxdata"] = blob
        grids[src] = a.g.Ground(native,tiles)
    widths = check_geometry(grids,rows)
    payload[a.o.INFOS] = serialize(out_info)
    a_REQUIRE(loads(payload[a.o.INFOS]) == out_info, "Índice efêmero perdeu dados.")
    art=set()
    for path in (stage/"Graphics").rglob("*.png"):
        rel=path.relative_to(stage).as_posix()
        a_REQUIRE(a.o.PNG.fullmatch(rel) and rel.casefold() not in art,"Gráfico inesperado.")
        art.add(rel.casefold())
        data=a.o.read(stage,rel,limit=2_000_000)
        a_REQUIRE(data.startswith(b"\x89PNG\r\n\x1a\n"),"Gráfico da prévia inválido.")
        payload[rel]=data
    a_REQUIRE(len(art)==14,"Inventário de gráficos da geometria mudou.")
    system=loads(a.o.read(game,a.o.SYSTEM))
    system.attrs.update(dict(zip(("@start_map_id","@start_x","@start_y"),(ids[0],*entry),strict=True)))
    payload[a.o.SYSTEM]=serialize(system,a.o.NATIVE_SYSTEM_CLASSES)
    a_REQUIRE(loads(payload[a.o.SYSTEM])==system,"System efêmero incompatível.")
    for rel in (a.o.CONNECTIONS,a.o.METADATA):
        payload[rel] = a.o.read(game,rel,optional=True) or b""
    fixed={a.o.INFOS,a.o.TILES,a.o.SYSTEM,a.o.CONNECTIONS,a.o.METADATA}
    preimages={}
    for rel in payload:
        blob=a.o.read(game,rel,optional=True)
        a_REQUIRE(blob is None or rel in fixed,"Mapa ou gráfico regional sobrescreveria a base.")
        preimages[rel]=a.o.sha(blob) if blob is not None else None
    return payload,preimages,ids,widths


def regional_pbs(ids):
    r, c = ids
    return {a.LOCAL_PBS_CONNECTIONS:f"{r},North,0,{c},South,0\n".encode("ascii"),
            a.LOCAL_PBS_METADATA:"".join(f"[{slot:03d}]\nName = {spec[2]}\nOutdoor = true\n"
              for slot,spec in zip(ids,SPEC,strict=True)).encode("ascii")}


def preserve_tables(old, new, om, nm, ids):
    r,c=ids
    a_REQUIRE(isinstance(old,list) and isinstance(new,list) and len(new)==len(old)+1 and new[:-1]==old and
              all(isinstance(row,list) and len(row)==6 and not ({row[0],row[3]} & set(ids)) for row in old) and
              isinstance(new[-1],list) and len(new[-1])==6 and
              [new[-1][0],text(new[-1][1]),new[-1][2],new[-1][3],text(new[-1][4]),new[-1][5]]
                ==[r,"N",0,c,"S",0], "Conexão PBS real está errada, duplicada, extra ou externa.")
    a_REQUIRE(isinstance(om,dict) and isinstance(nm,dict) and set(nm)-set(om)==set(ids) and
              all(nm.get(k)==v for k,v in om.items()) and
              all(text(nm[n].attrs["@real_name"])==spec[2] and nm[n].attrs["@outdoor_map"] is True
                  for n,spec in zip(ids,SPEC,strict=True)), "Metadados anteriores ou novos mapas divergentes.")


def config(token,ids):
    a_REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token regional inválido.")
    return ("JOHTO_R34_GOLDENROD_CONFIG_V1\n"+token+"\n"+",".join(map(str,ids))+"\n").encode("ascii")


def proof(raw,token,ids):
    a_REQUIRE(len(raw)<1000 and raw.endswith(b"\n"),"Recibo regional inválido.")
    lines=raw.decode("ascii").splitlines()
    a_REQUIRE(len(lines)==9 and lines[:2]==["JOHTO_R34_GOLDENROD_RESULT_V1",token] and
              all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",x) for x in lines[2:]),
              "Wire de prova inválido.")
    r,c=ids
    expect=[[r,*APRON],LEGS,[r,*ROUTE_EDGE,8,c,*CITY_EDGE],[c,*LANDMARK],
            [c,*CITY_EDGE,2,r,*ROUTE_EDGE],[r,*APRON],[STEPS,STEPS,0,0]]
    a_REQUIRE([list(map(int,row.split(","))) for row in lines[2:]]==expect,
              "O motor não comprovou a ida/volta pela borda original, as pisadas ou isolamento.")
    return {"physical_walk_legs":LEGS,"native_map_factory_border_crossings":2,
            "native_walk_callbacks":STEPS,"native_walk_stat_delta":STEPS,
            "goldenrod_south_road_waypoint":list(LANDMARK),"synthetic_autosaves":0,
            "new_warps":0,"synthetic_prior_story_flags":0,"goldenrod_accessed_on_foot":True}


def read_runtime_harness(variant):
    rel=variant.RUBY
    # The staged blackout probe needs extra bounded scene/target diagnostics.
    # This exact path has 13,837 pinned bytes (also fits Windows CRLF); no
    # other scenario, native runtime, asset or archive receives a larger cap.
    limits={"qa/unified_campaign/JohtoGoldenrodBlackoutCheck.rb":16_000,
            "qa/unified_campaign/JohtoR36SudowoodoNativeCheck.rb":15_000}
    limit=limits.get(rel,12_000)
    return a.o.read(a.ci.ROOT,rel,limit=limit)


def run(variant=None):
    # Each stage supplies only its local payload/config/proof. Keep the same
    # exact-clone, changed-files, compiler and runner safety checks.
    variant = variant or sys.modules[__name__]
    runner=a.require_regional_environment()
    checkout=a.ci.run_git(a.ci.ROOT,"rev-parse","HEAD")
    a_REQUIRE(re.fullmatch(r"[0-9a-f]{40}",checkout) and
              checkout==os.environ.get("BLUE_JOHTO_CI_REVISION")==os.environ.get("GITHUB_SHA") and
              all(not p.exists() and not p.is_symlink() for p in (a.ci.ROOT/"game",a.ci.ROOT/".blue-work")),
              "Checkout/revisão de QA inválido.")
    receipt=runner/a.RECEIPT
    a_REQUIRE(not receipt.exists() and not receipt.is_symlink(),"Recibo de saída já existe.")
    graphics=a.source.safe_cache(runner/a.ci.MESA)
    token=secrets.token_hex(12)
    with tempfile.TemporaryDirectory(prefix="blue-johto-native-",dir=runner) as folder:
        tmp=Path(folder); game=tmp/"game"; work=tmp/".blue-work"; target=tmp/"native-game"; profile=tmp/a.ci.PROFILE
        work.mkdir(); profile.mkdir()
        print("JOHTO_R34_GOLDENROD: pinned_decades_source_without_blue_install",flush=True)
        a.safe_clone(tmp,game)
        exe=a.ci.verify_engine(game)
        a.verify_cache(game)
        a.ci.pin_autosave_plugin(a.o.read(game,a.ci.AUTOSAVE_PLUGIN,limit=64_000))
        a.preview.ensure_base(game)
        a.geometry.prepare(work)
        stage=a.preview.prepare_preview(tmp)
        archive=a.source.cached(work/a.source.CACHE_NAME)
        rows=a.c.authored_graph(a.geometry.tar_reader(archive,[a.c.MEMBER]))["connections"]
        payload,preimages,ids,widths=variant.mount(game,stage,rows,a.opening.gate.tools(a.ci.ROOT)[4])
        before=a.ci.digest_files(game)
        shutil.copytree(game,target,ignore=shutil.ignore_patterns(
            ".git",".blue-backups","saves","Game.rxdata","Game_*.rxdata","Save*.rxdata","Auto *.rxdata"))
        a.o.apply_to_copy(game,target,payload,preimages)
        a.ci.configure(graphics,target,profile,token)
        files={**variant.regional_pbs(ids),a.ci.CONFIG:variant.config(token,ids),
               a.CORE:a.o.read(a.ci.ROOT,"qa/unified_campaign/JohtoOpeningNativeCheck.rb",limit=48_000),
               variant.HARNESS:read_runtime_harness(variant),
               **(variant.additional_files(game) if variant is not sys.modules[__name__] else {})}
        for rel,blob in files.items():
            with (target/rel).open("xb") as f:
                f.write(blob)
        count=getattr(variant,"CONNECTION_COUNT",1)
        options={"connection_count":count,"metadata_count":len(ids),"native_script":(f'  load "{variant.HARNESS}"\n',variant.MODULE),
                 "extra_phases":variant.PHASES}
        compile_datasets=getattr(variant,"EXTRA_DATASETS",())
        compile_markers=getattr(variant,"EXTRA_MARKERS",())
        if compile_datasets:
            options["compile_extra"]=variant.compile_stage()
        print(f"JOHTO_R34_QA: compile_{count}_authored_connections_and_{len(ids)}_regional_metadata_rows",flush=True)
        before_compile=a.ci.digest_files(target/"Data")
        a.run_regional_engine(target,profile,token,compile_only=True,timeout=100,**options)
        a_REQUIRE(a.o.read(target,a.ci.COMPILED,optional=True)==token.encode("ascii") and
                  a.o.read(target,a.PHASE,optional=True)==b"REGIONAL_COMPILED",
                  "Compilação sem recibo regional "+a.diagnostic(target,profile/"azalea-compile.log"))
        a.compiler_changes(before_compile,a.ci.digest_files(target/"Data"),(*compile_datasets,*compile_markers),
                           connection_count=count,native_script=options["native_script"])
        compiled_hashes={rel:a.o.sha(a.o.read(target,"Data/"+rel)) for rel in compile_datasets}
        data=a.o.read(target,"Data/map_connections.dat")
        variant.preserve_tables(loads(a.o.read(game,"Data/map_connections.dat")),loads(data),
                        loads(a.o.read(game,"Data/map_metadata.dat")),
                        loads(a.o.read(target,"Data/map_metadata.dat")),ids)
        if count==0:
            a_REQUIRE(data==a.o.read(game,"Data/map_connections.dat"), "Tabela global de conexões mudou em QA apenas de portas.")
        for rel, blob in payload.items():
            if rel.startswith("Data/") and a.o.read(target,rel,optional=True)!=blob:
                a.ci.atomic(target/rel,blob)
        print(f"JOHTO_R34_QA: native_transit_{variant.MODULE}",flush=True)
        a.run_regional_engine(target,profile,token,compile_only=False,timeout=130,**options)
        a_REQUIRE(a.o.read(target,a.PHASE,optional=True)==b"NATIVE_RETURNED","Ensaio regional incompleto.")
        witnessed=variant.proof(a.o.read(target,a.ci.RESULT,limit=2000),token,ids)
        a_REQUIRE(a.ci.digest_files(game)==before and all(a.o.read(target,rel)==blob for rel,blob in payload.items())
                  and all(a.o.sha(a.o.read(target,"Data/"+rel))==digest for rel,digest in compiled_hashes.items())
                  and not (a.ci.ROOT/"game").exists() and not (a.ci.ROOT/".blue-work").exists(),
                  "Origem, checkout ou geometria testada mudaram.")
        result={"schema":variant.SCHEMA,"status":variant.STATUS,
                "github_commit":checkout,"github_run_id":os.environ["GITHUB_RUN_ID"],
                "github_run_attempt":os.environ["GITHUB_RUN_ATTEMPT"],"decades_commit":a.preview.BASE_REV,
                "decades_game_exe_git_blob":exe,"pinned_decades_plugin_cache_git_blob":a.PLUGIN_CACHE_BLOB,
                "author_geometry_sha256":a.source.SHA256,
                "regional_compile_only":sorted((a.DATASETS if count else a.DATASETS-{"map_connections.dat"})|set(compile_datasets)),
                "compiled_stage_dataset_sha256":compiled_hashes,
                "compiled_connection_sha256":a.o.sha(data),"authored_connection":getattr(variant,"SOURCE_ROW",SOURCE_ROW),
                "authored_approach_reachable_dry_border_x":widths,
                "unmodified_preview_map_and_terrain_hashes":{spec[1]:{"map":spec[-1],"terrain":spec[-2]}
                   for spec in getattr(variant,"SPEC",SPEC)},
                "staged_map_sha256":[a.o.sha(payload[f"Data/Map{id:03d}.rxdata"]) for id in ids],
                "prior_receipts_context_only":variant.PRIOR,**witnessed,"prior_ilex_not_replayed":True,
                "route34_started_on_previously_verified_apron":True,
                "entire_route_or_city_validated":False,"blue_or_windows_installer_run":False,"shared_world_run":False,
                "authored_source_files_changed":False,"authored_terrain_changed":False,"production_ids":False,
                "existing_saves_accessed":False,"manual_save_written":False,"published":False,
                **variant.SCOPE}
        with receipt.open("x",encoding="utf-8") as f:
            json.dump(result,f,indent=2); f.write("\n")
        print(result["status"],flush=True)


if __name__ == "__main__":
    try:
        run()
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto regional R34/Goldenrod não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
