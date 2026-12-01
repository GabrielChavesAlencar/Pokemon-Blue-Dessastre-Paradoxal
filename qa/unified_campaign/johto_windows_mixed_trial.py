"""Non-bootable Johto overlay trial on the exact 600-map Windows QA census."""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile

from qa.unified_campaign import johto_author_geometry as geometry
from qa.unified_campaign import johto_author_new_bark as opening
from qa.unified_campaign import johto_author_preview as preview
from qa.unified_campaign import johto_author_source as donor_source
from qa.unified_campaign import johto_native_overlay as native_overlay
from qa.unified_campaign import johto_mapping as mapping
from qa.unified_campaign import johto_pbs_mapping as pbs_mapping
from qa.unified_campaign import preflight, windows_reference_scan
from qa.unified_campaign.windows_event_script_triage import Triage
from server.ruby_marshal import RubyObject, loads, text

ROOT = preview.PROJECT
CENSUS_SHA = "89d43c6770ab25e4ec96631fdf07ec94d80eefab29e828b0e72233a0c39cf481"
SHARED_INDEX_SHA = "59470f01e92e70a975b961084850aeac7e2e7d3699ba5bb0c6bf158b183f7bcf"
CENSUS_RUN = "46569589869"
CENSUS_REVISION = "6a06f5190893ad0777d544d34990cfc7c14acca7"
CANDIDATES = frozenset(range(622, 700))
KANTO_OVERLAP = frozenset(range(604,622))
HOENN_PROTECTED = frozenset(range(700,1000))
HOENN_PROOF = "Data/blue-hoenn-install.json"
HOENN_MARKERS = ("Data/blue-hoenn-ready.txt", "Data/blue-hoenn-start.txt")
JOHTO_METADATA = "PBS/map_metadata_johto_mixed_qa.txt"
MAP_COUNT, KANTO_COUNT, HOENN_COUNT, DONOR_COUNT = 600, 182, 211, 77
READ = native_overlay.read
REQUIRE = opening.require
INFOS, TILES, CONNECTIONS = native_overlay.INFOS,native_overlay.TILES,native_overlay.CONNECTIONS
PROTECTED_PBS = re.compile(r"(?:map_metadata|encounters)(?:_[A-Za-z0-9_-]+)?\.txt\Z")
SCRATCH_PREFIX = "blue-johto-windows-mixed-trial-"
RECEIPT = "blue-johto-windows-mixed-trial-receipt.json"
CLEAN_DONOR = "blue-johto-mixed-clean-donor"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def evidence_digest(table):
    return sha(json.dumps(sorted(table.items()),ensure_ascii=True,separators=(",",":")).encode("ascii"))


def read_census(path):
    path = preflight.checked_path(path,kind="file",maximum=preflight.MAX_JSON)
    REQUIRE(preflight.digest(path)==CENSUS_SHA, "Artefato do censo não é o #"+CENSUS_RUN+" fixado.")
    body=preflight.strict_json(path)
    REQUIRE(preflight.digest(path)==CENSUS_SHA, "Censo foi alterado durante a leitura.")
    ids=body["indexed"]; kanto=body["kanto_owned_ids"]
    REQUIRE(body["status"]=="WINDOWS_INSTALLED_MAP_CENSUS_NOT_ALLOCATION_APPROVAL" and
            body["index_sha256"]==SHARED_INDEX_SHA and body["revision"]==CENSUS_REVISION and
            len(ids)==len(set(ids))==MAP_COUNT and ids==body["physical"] and
            len(kanto)==len(set(kanto))==KANTO_COUNT and KANTO_OVERLAP<=set(kanto) and
            body["receipt_evidence"]["Kanto"]=={"state":"all_maps_hash_match",
                                               "declared":KANTO_COUNT,"hash_matched":KANTO_COUNT}
            and body["receipt_evidence"]["Johto"]=={"state":"absent"}
            and body["reference_review_complete"] is False and not body["allocations"]
            and body["can_install"] is False and body["safe_to_merge"] is False,
            "Censo não corresponde ao contrato parcial fixado.")
    return body


def this_windows_ci():
    e=os.environ
    REQUIRE(os.name=="nt" and e.get("GITHUB_ACTIONS")=="true"
            and e.get("RUNNER_ENVIRONMENT")=="github-hosted" and e.get("RUNNER_OS")=="Windows"
            and e.get("RUNNER_ARCH")=="X64" and e.get("GITHUB_WORKSPACE")
            and Path(e["GITHUB_WORKSPACE"]).resolve()==ROOT and e.get("RUNNER_TEMP"),
            "Ensaio só no runner Windows x64 hospedado; nenhum PC ou jogo compartilhado real.")
    return preflight.checked_path(Path(e["RUNNER_TEMP"]),kind="directory")


def hoenn_claims(game, path_by_id, hashes):
    proof=preflight.strict_json(game/HOENN_PROOF)
    REQUIRE(proof.get("schema")==2 and proof.get("region")=="HOENN" and
            proof.get("status")=="INTEGRATED_FILES_READY_FOR_NATIVE_QA" and
            isinstance(proof.get("maps"),dict) and isinstance(proof.get("installed_sha256"),dict),
            "Recibo de Hoenn ausente, incompleto ou incompatível.")
    ids=list(proof["maps"].values())
    REQUIRE(all(type(i) is int for i in ids) and len(ids)==len(set(ids))==HOENN_COUNT
            and set(ids)==(path_by_id.keys() & HOENN_PROTECTED),
            "A faixa de Hoenn não corresponde aos 211 mapas da receita fixada.")
    for mid in ids:
        name=preflight.map_path(mid)
        REQUIRE(proof["installed_sha256"].get(name)==hashes[mid],"Hoenn tem mapa divergente: "+name)
    for name in HOENN_MARKERS:
        REQUIRE(bool(READ(game,name)),"Marcador de Hoenn incompleto: "+name)
    return set(ids)


def attest_base(game, census, *, ref_scan=windows_reference_scan.collect, triager=Triage):
    infos, paths, index_digest=preflight.checked_inventory(game)
    REQUIRE(index_digest==SHARED_INDEX_SHA and sorted(infos)==sorted(paths)==census["indexed"]
            and len(infos)==MAP_COUNT, "MapInfos/arquivos não são da instalação Windows de 600 mapas.")
    for rel in (preflight.JOHTO_RECEIPT,preflight.JOHTO_MARKER,"Data/blue-johto-install.json",
                "Kanto pilot.json","Hoenn pilot.json","Johto pilot.json","Sinnoh pilot.json"):
        REQUIRE(not preflight.present(game/rel),"Alvo já contém Johto ou um perfil piloto.")
    hashes={mid:preflight.digest(path) for mid,path in paths.items()}
    kc,km,kproof=preflight.kanto_claims(game,infos,paths)
    REQUIRE(kc==km==set(census["kanto_owned_ids"]) and kproof["hash_matched"]==KANTO_COUNT
            and KANTO_OVERLAP<=km, "Recibos Kanto não protegem os 182 mapas incluindo 604–621.")
    hoenn=hoenn_claims(game,paths,hashes)
    REQUIRE(not (hoenn & km),"Mapa compartilhado entre recibos Kanto e Hoenn.")
    triage=triager()
    refs=ref_scan(game,inspect_commands=triage.page)
    script=triage.report()
    REQUIRE(refs["index_sha256"]==index_digest and refs["indexed"]==refs["physical"]==MAP_COUNT
            and refs["reference_counts"]==census["reference_counts"]
            and refs["missing_targets"]==census["missing_reference_targets"]
            and refs["reference_review_complete"] is False and script["review_complete"] is False,
            "Referências divergem do censo ou perderam o estado de revisão parcial.")
    old=census["event_script_triage"]
    REQUIRE(script["event_scripts"]==old["event_scripts"] and script["unique_scripts"]==old["unique_scripts"]
            and script["evaluation"] is False and not script["unread"],
            "O corpus de scripts mudou ou a triagem está incompleta para este ensaio.")
    blocks=set(refs["typed_targets"])
    for group in (script,old):
        for kind in ("recognized_literal_targets","loose_decimal_leads_622_699"):
            blocks.update(int(i) for i in group[kind])
    unknown={k:v["count"] for k,v in refs["unresolved_refs"].items()}
    REQUIRE(unknown.get("runtime_scripts_plugins_unverified") and unknown.get("save_policy_unverified"),
            "A triagem não pode desmarcar riscos dinâmicos/saves.")
    return infos, paths, hashes, km, hoenn, blocks, unknown


def ephemeral_map_plan(old, occupied, observables):
    REQUIRE(len(old)==len(set(old))==DONOR_COUNT, "Doador deve conter os 77 mapas únicos.")
    available=sorted(CANDIDATES-set(occupied)-set(observables))
    REQUIRE(len(available)>=DONOR_COUNT,"Faltam 77 slots até para o ensaio não executável.")
    # Deterministic, internal/scratch only; neither caller's install nor registry gets these.
    return mapping.RemapPlan(zip(sorted(old),available[:DONOR_COUNT]))


def assets_for_overlay(opening_dir, existing_dir, donor_game, *, project=ROOT):
    reviewed=geometry.reviewed()
    opened=0
    sys.path.insert(0,str(project/"scripts"/"regions"))
    try:
        from build_johto_elm_lab_v1 import lab_tileset_png
    finally:
        sys.path.pop(0)
    official_assets=opening.ASSETS
    inside_name="Graphics/Tilesets/Inside.png"
    ball_name="Graphics/Characters/Object_Ball.png"
    inside,ball=(READ(donor_game,path) for path in (inside_name,ball_name))
    REQUIRE(sha(inside)==official_assets[inside_name] and sha(ball)==official_assets[ball_name],
            "Os gráficos do lab não correspondem ao Decades fixado.")
    elm=lab_tileset_png(inside,ball)
    result={}
    for p in (opening_dir/"Graphics").rglob("*"):
        if p.is_dir() and not p.is_symlink():
            continue
        rel=p.relative_to(opening_dir).as_posix()
        REQUIRE(native_overlay.PNG.fullmatch(rel) and rel not in result,
                "Ativo Johto de proveniência ou destino inválido: "+rel)
        blob=READ(opening_dir,rel,limit=2_000_000)
        REQUIRE(blob.startswith(b"\x89PNG\r\n\x1a\n"),"Ativo Johto não é PNG: "+rel)
        REQUIRE(not preflight.present(existing_dir/rel), "O gráfico Johto colide com o mundo: "+rel)
        if rel=="Graphics/Tilesets/BLUE_JOHTO_ELM_INSIDE.png":
            REQUIRE(blob==elm,"Tileset do laboratório diverge da geração revisada.")
        else:
            decoded=rel.replace("BLUE_JOHTO_PREVIEW_","",1)
            REQUIRE(decoded in reviewed and reviewed[decoded]==[len(blob),sha(blob)],
                    "Gráfico não corresponde ao arquivo do autor fixado: "+rel)
            opened+=1
        result[rel]=blob
    REQUIRE(len(result)==len({name.casefold() for name in result})==15 and opened==14,
            "Inventário gráfico Johto diferente.")
    return result


def rebase_tiles(donor_tiles, native_tiles, prefix_len):
    """Append only donor additions; never copy a Decades tile over shared Hoenn/Kanto."""
    REQUIRE(isinstance(donor_tiles,list) and isinstance(native_tiles,list)
            and 0<prefix_len<len(donor_tiles) and prefix_len<=len(native_tiles),
            "Tilesets do doador ou do mundo não são compatíveis.")
    shared=list(native_tiles)
    remap={}
    for old in range(prefix_len,len(donor_tiles)):
        definition=copy.deepcopy(donor_tiles[old])
        attrs=mapping.attributes(definition,"RPG::Tileset",f"Tileset/{old}")
        REQUIRE(attrs.get("@id")==old,"Tileset Johto fora de identidade.")
        remap[old]=len(shared)
        attrs["@id"]=len(shared)
        shared.append(definition)
    return shared,remap


def append_connections(native, donor):
    for data in (native,donor):
        REQUIRE(isinstance(data,bytes) and b"\0" not in data and
                b"\r" not in data.replace(b"\r\n",b""),"Arquivo PBS inválido.")
        data.decode("utf-8-sig")
    new=b"\r\n" if b"\r\n" in native else b"\n"
    prefix=native+(new if native and not native.endswith(b"\n") else b"")
    return prefix+b"# Johto mixed-world QA only"+new+new.join(donor.splitlines())+new


def prepare_payload(game, donor_game, staged, source_connections, base_infos, plan, *, project=ROOT):
    ids=native_overlay.validate_stage(donor_game,staged)
    REQUIRE(set(ids.values())==set(plan.old_to_target),"Plano não cobre a abertura revisada.")
    classes, _, _, _, serialize, _=opening.gate.tools(project)
    donor_index=loads(READ(staged,INFOS))
    pure_index={mid:donor_index[mid] for mid in ids.values()}
    maps={mid:loads(READ(staged,preflight.map_path(mid))) for mid in ids.values()}
    translated, indexes, pbs=mapping.rewrite_staging(maps,pure_index,source_connections,plan)
    REQUIRE(not indexes.keys() & base_infos.keys(), "Índice de Johto toma posse de mapa existente.")
    if any(m.attrs.get("@autoplay_bgm") or m.attrs.get("@autoplay_bgs") for m in maps.values()):
        raise ValueError("Fonte inclui áudio não autorizado.")
    old_tiles=loads(READ(game,TILES))
    donor_tiles=loads(READ(staged,TILES))
    official=loads(READ(donor_game,TILES))
    REQUIRE(donor_tiles[:len(official)]==official,"A prévia não preservou as definições nativas do doador.")
    tiles, tile_map=rebase_tiles(donor_tiles,old_tiles,len(official))
    order=max([0]+[v.attrs.get("@order",0) for v in base_infos.values()])
    for offset,mid in enumerate(sorted(indexes,key=lambda i:indexes[i].attrs["@order"]),1):
        indexes[mid].attrs["@order"]=order+offset
    payload={INFOS:serialize({**base_infos,**indexes}),TILES:serialize(tiles)}
    images=assets_for_overlay(staged,game,donor_game,project=project)
    for old in tile_map:
        tile=donor_tiles[old].attrs
        for folder,names in (("Tilesets",[tile["@tileset_name"]]),
                             ("Autotiles",tile["@autotile_names"])):
            for name in (text(v) for v in names if v):
                REQUIRE(re.fullmatch(r"[A-Za-z0-9 ()_-]+",name),"Nome de gráfico inesperado.")
                rel=f"Graphics/{folder}/{name}.png"
                if rel not in images:
                    REQUIRE(rel in opening.ASSETS and sha(READ(game,rel))==opening.ASSETS[rel],
                            "Dependência nativa da abertura não corresponde ao commit Decades: "+rel)
    payload.update(images)
    new_pairs=set()
    active=set()
    arrivals=set()
    n_warps=0
    for dest,world in translated.items():
        attrs=mapping.attributes(world,"RPG::Map",str(dest))
        REQUIRE(attrs["@tileset_id"] in tile_map and not attrs.get("@encounter_list"),
                "Mapa novo não tem tileset isolado ou contém encontros não auditados.")
        attrs["@tileset_id"]=tile_map[attrs["@tileset_id"]]
        for entry in attrs["@events"].values():
            page,=entry.attrs["@pages"]
            ops=page.attrs["@list"]
            REQUIRE(page.attrs["@trigger"]==1 and page.attrs["@through"] is True
                    and page.attrs["@graphic"].attrs["@character_name"]==b""
                    and [x.attrs["@code"] for x in ops]==[201,0],
                    "Ensaio admite apenas os oito warps de contato.")
            x,y=entry.attrs["@x"],entry.attrs["@y"]
            target,xx,yy=ops[0].attrs["@parameters"][1:4]
            w=translated[target].attrs
            REQUIRE(0<=x<attrs["@width"] and 0<=y<attrs["@height"] and
                    0<=xx<w["@width"] and 0<=yy<w["@height"],
                    "Warp pode chegar fora da geometria.")
            active.add((dest,x,y))
            new_pairs.add((dest,target))
            arrivals.add((target,xx,yy))
            n_warps+=1
        payload[preflight.map_path(dest)]=serialize(world,classes)
    n_edges=sum(1 for line in pbs.splitlines() if line.partition(b"#")[0].strip())
    journey=[*zip(native_overlay.JOURNEY,native_overlay.JOURNEY[1:]),
             (native_overlay.ROUTE,native_overlay.CITY),(native_overlay.CITY,native_overlay.ROUTE)]
    edges_expected={(plan.old_to_target[ids[a]],plan.old_to_target[ids[b]]) for a,b in journey}
    REQUIRE(n_warps==len(active)==8 and n_edges==42 and new_pairs==edges_expected
            and not active & arrivals,"Inventário de 8 warps e 42 bordas mudou ou contém laço.")
    payload[CONNECTIONS]=append_connections(READ(game,CONNECTIONS),pbs)
    # Don't modify the protected files for Kanto or Hoenn. No encounters are added.
    names={native_overlay.BED:"New Bark - Bedroom",native_overlay.HOME:"New Bark - Home",
           native_overlay.TOWN:"New Bark Town",native_overlay.LAB:"Elm Lab",
           native_overlay.ROUTE:"Route 29",native_overlay.CITY:"Cherrygrove City"}
    raw_meta="".join(f"[{ids[symbol]:03d}]\nName = {name}\n" for symbol,name in names.items())
    payload[JOHTO_METADATA]=pbs_mapping.rewrite_metadata(
        raw_meta.encode("utf-8"),plan,expected_ids=[ids[symbol] for symbol in names])
    return payload, {"tilesets_added":len(tile_map),"graphics_added":len(images),
                     "map_connections_added":n_edges,"player_touch_warps":n_warps}


def active_shared_paths(game):
    for directory, predicate in (("PBS",lambda n:PROTECTED_PBS.fullmatch(n)),
            ("Graphics/Tilesets",lambda n:n.casefold().endswith(".png")),
            ("Graphics/Autotiles",lambda n:n.casefold().endswith(".png"))):
        parent=preflight.checked_path(game/directory,kind="directory")
        items=[p for p in parent.iterdir() if predicate(p.name)]
        REQUIRE(len(items)==len({p.name.casefold() for p in items}),
                "Colisão de capitalização nos arquivos nativos: "+directory)
        for p in sorted(items):
            yield directory+"/"+p.name


def protected_paths(game):
    return (INFOS,TILES,CONNECTIONS,preflight.KANTO_RECEIPT,preflight.KANTO_MARKER,
            HOENN_PROOF,*HOENN_MARKERS,*active_shared_paths(game))


def base_layers(game, names):
    return {rel:sha(READ(game,rel,limit=64_000_000)) for rel in names}


def write_tree(game, out, base_infos, paths, hashes, payload, protected, staged_additions):
    REQUIRE(not preflight.present(out) and out.name=="structural-world" and
            out.parent.name.startswith(SCRATCH_PREFIX),
            "Somente uma pasta nova de ensaio estrutural pode receber mapas.")
    REQUIRE(set(payload).isdisjoint({preflight.map_path(i) for i in paths}),
            "Sobreposição de mapa nativo no payload.")
    by_case={rel.casefold() for rel in protected}
    REQUIRE(not ({rel.casefold() for rel in payload if rel not in {INFOS,TILES,CONNECTIONS}} & by_case),
            "Colisão (inclusive capitalização) com metadados ou gráficos nativos.")
    out.mkdir()
    def add(rel, data):
        path=out/rel
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open("xb") as f:
            f.write(data)
    for mid in sorted(paths):
        rel=preflight.map_path(mid)
        raw=READ(game,rel)
        REQUIRE(sha(raw)==hashes[mid],"Mapa nativo mudou após auditoria: "+rel)
        add(rel,raw)
    # Copy only native map-related PBS and atlases. No saves, Game.exe, Scripts,
    # System, region flags or compiled data enter this otherwise unbootable tree.
    protected_copies=set(active_shared_paths(game))
    for rel in sorted(protected_copies):
        raw=READ(game,rel,limit=64_000_000)
        REQUIRE(sha(raw)==protected[rel],"PBS/gráfico nativo mudou após auditoria: "+rel)
        add(rel,raw)
    raw_native=READ(game,CONNECTIONS)
    REQUIRE(payload[CONNECTIONS].startswith(raw_native),"A parte nativa de conexões foi substituída.")
    for rel,raw in sorted(payload.items()):
        REQUIRE(rel in {INFOS,TILES,CONNECTIONS,JOHTO_METADATA}
                or re.fullmatch(r"Data/Map6\d{2}\.rxdata",rel)
                or native_overlay.PNG.fullmatch(rel),"Payload inclui arquivo fora do recorte estrutural.")
        add(rel,raw)
    infos,built,after_index=preflight.checked_inventory(out)
    REQUIRE(built.keys()==infos.keys()==(paths.keys()|staged_additions)
            and all(infos.get(k)==r for k,r in base_infos.items()),
            "O resultado não preserva o índice nativo ou 77 adições.")
    staged_before={i:preflight.digest(built[i]) for i in paths}
    source_after={i:preflight.digest(paths[i]) for i in paths}
    REQUIRE(hashes==staged_before==source_after,"Os 600 mapas originais não são idênticos antes/depois.")
    result_tiles=loads(READ(out,TILES)); base_tiles=loads(READ(game,TILES))
    REQUIRE(result_tiles[:len(base_tiles)]==base_tiles,"Prefixo Tilesets de Kanto/Hoenn mudou.")
    REQUIRE(base_layers(game,protected)==protected and
            base_layers(out,protected_copies)=={n:protected[n] for n in protected_copies},
            "Os arquivos auxiliares protegidos da receita mudaram.")
    all_expected={preflight.map_path(k) for k in paths}|set(payload)|protected_copies
    actual={p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file()}
    REQUIRE(actual==all_expected,"O resultado contém arquivos fora da prova estrutural.")
    return after_index,{k:preflight.digest(built[k]) for k in staged_additions}


def require_session(game, runner):
    REQUIRE(runner==this_windows_ci() and game==ROOT/"game",
            "O ensaio não aceita uma instalação ou pasta fornecida externamente.")


def capture_clean(game, runner):
    """Run before region_profiles.py shared, reusing its already-fetched Decades."""
    require_session(game,runner)
    preview.ensure_base(game)
    output=runner/CLEAN_DONOR
    REQUIRE(not preflight.present(output),"Doador Decades da sessão já existe.")
    output.mkdir()
    try:
        donor=output/"game"
        (output/".blue-work").mkdir()
        for rel in (INFOS,TILES,*opening.ASSETS):
            path=donor/rel
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(READ(game,rel))
        _, physical, _=preflight.checked_inventory(game)
        for mid in sorted(physical):
            (donor/preflight.map_path(mid)).write_bytes(READ(game,preflight.map_path(mid)))
        opening.check_base(donor)
    except BaseException:
        shutil.rmtree(output)
        raise
    return output


def trial(game, runner, census_file, *, after_proof=None):
    require_session(game,runner)
    REQUIRE(census_file.is_relative_to(runner),"Censo fora do runner.")
    census=read_census(census_file)
    base_infos,paths,hashes,kanto,hoenn,observables,unknown=attest_base(game,census)
    protected=base_layers(game,protected_paths(game))
    donor=preflight.checked_path(runner/CLEAN_DONOR,kind="directory")
    geometry.prepare(donor/".blue-work")
    preview.prepare_preview(donor)
    stage,_=opening.prepare(donor)
    ids=native_overlay.validate_stage(donor/"game",stage)
    plan=ephemeral_map_plan(list(ids.values()),paths,observables)
    with tempfile.TemporaryDirectory(prefix=SCRATCH_PREFIX,dir=runner) as tmp:
        original_edges=opening.canonical_pbs(donor,ROOT).encode("utf-8")
        payload,details=prepare_payload(game,donor/"game",stage,original_edges,base_infos,plan)
        structural=Path(tmp)/"structural-world"
        after,new_hashes=write_tree(game,structural,base_infos,paths,hashes,
                                    payload,protected,set(plan.old_to_target.values()))
        record = {
            "schema":1,"status":"WINDOWS_SHARED_MIXED_STRUCTURAL_TRIAL_NOT_INSTALLABLE",
            "census_run":CENSUS_RUN,"census_revision":CENSUS_REVISION,"census_sha256":CENSUS_SHA,
            "index_before_sha256":SHARED_INDEX_SHA,"index_after_sha256":after,
            "johto_archive_sha256":donor_source.SHA256,"decades_commit":preview.BASE_REV,
            "shared_auxiliary_before_after_sha256":evidence_digest(protected),
            "johto_graphics_sha256":evidence_digest(
                {name:sha(raw) for name,raw in payload.items() if name.startswith("Graphics/")}),
            "snapshot_maps":MAP_COUNT,"snapshot_preserved_sha256":evidence_digest(hashes),
            "kanto_maps_receipt_verified":len(kanto),"kanto_604_621_preserved":len(KANTO_OVERLAP),
            "kanto_preserved_sha256":evidence_digest({k:hashes[k] for k in kanto}),
            "hoenn_maps_receipt_verified":len(hoenn),
            "hoenn_preserved_sha256":evidence_digest({k:hashes[k] for k in hoenn}),
            "hoenn_700_999_protected":True,"johto_added":len(new_hashes),
            "johto_candidate_payload_sha256":evidence_digest(new_hashes),
            "result_map_count":MAP_COUNT+len(new_hashes),"tenant_assets_untouched":True,
            "tested_in_game":False,"native_playability_certified":False,
            "engine_booted":False,"saves_read_or_written":False,"published":False,
            "reference_review_complete":False,"unresolved_reference_counts":unknown,
            "can_install":False,"safe_to_merge":False,"allocations":[],
            "scratch_tree_discarded":True,**details,
        }
        if after_proof is not None:
            after_proof(structural,record,payload,hashes,kanto,hoenn,
                        plan.old_to_target[ids[native_overlay.BED]])
        return record


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--capture-clean",action="store_true")
    mode.add_argument("--trial",type=Path,help="Censo 46569589869 JSON, dentro de RUNNER_TEMP")
    args=parser.parse_args(argv)
    try:
        runner=this_windows_ci()
        game=preflight.checked_path(ROOT/"game",kind="directory")
        if args.capture_clean:
            capture_clean(game,runner)
            print("JOHTO_MIXED_TRIAL: doador oficial capturado, sem aplicação.")
            return 0
        census=preflight.checked_path(args.trial,kind="file",maximum=preflight.MAX_JSON)
        REQUIRE(census.is_relative_to(runner),"Censo precisa estar na pasta temporária do runner.")
        result=runner/RECEIPT
        REQUIRE(not preflight.present(result),"Recibo anterior existe.")
        record=trial(game,runner,census)
        with result.open("x",encoding="utf-8") as stream:
            json.dump(record,stream,indent=2); stream.write("\n")
    except (OSError,ValueError,KeyError,TypeError,RecursionError) as error:
        parser.exit(2,"Ensaio estrutural bloqueado: "+str(error)+"\n")
    print("JOHTO_MIXED_TRIAL: 600 preservados, 77 mapas só na estrutura descartável, não instalável.")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
