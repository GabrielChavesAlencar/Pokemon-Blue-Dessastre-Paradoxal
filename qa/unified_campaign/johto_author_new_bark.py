"""Stage New Bark's authored interiors, doors and existing R29 gate in isolation.

No executable game, event scripts, saves, installed MapIDs or release output.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile

from qa.unified_campaign import johto_author_connections as connections
from qa.unified_campaign import johto_author_geometry as geometry
from qa.unified_campaign import johto_author_preview as preview
from qa.unified_campaign import johto_author_r29_gate as gate
from qa.unified_campaign import johto_author_source as source
from server.ruby_marshal import loads, text

OUTPUT = "johto-author-opening-preview"
# These are geometry templates only. All native cells and events are replaced
# inside the three NEW rooms by the existing authored blueprint builders.
ROOMS = {
    "JOHTO_NEW_BARK_PLAYER_HOME_2F": (84, "Abandoned Cabin",
        "cd8f99436db0fa1328e0b3176fac6e5791031e29bece8ca2dadadb8c1ea2ac64"),
    "JOHTO_NEW_BARK_PLAYER_HOME_1F": (79, "Cherryhill Center",
        "84e9316fb24465a87834d69a0b2aecdbe264b17bfda95a1bae2131048f63a19d"),
    "JOHTO_NEW_BARK_ELM_LAB": (32, "International Airport",
        "1ca3054c074ca5e7be410734fdac2797dc9782b95a977907a179eef678e77270"),
}
ASSETS = {
    "Graphics/Tilesets/Inside.png": "cee6ae0ac8a852a0092a6f4107c92e406ff9a2001679739c7fe2210d1906c333",
    "Graphics/Characters/Object_Ball.png": "f2e1f57cb9422d37d777d2924e0d54f1cbb95247378036f7416e87b189252220",
    "Graphics/Autotiles/water2.png": "7f7e68392fe9aaaab445e7b38aff0bf34faebe6c0768a642e301b574d4017fbe",
    "Graphics/Autotiles/Waterfall2.png": "d945ada6447dd1a44534d766ff64841805d706b32909444d2d700bdb3e0cb3c9",
    "Graphics/Autotiles/Tall Grass.png": "a3612574ea8ae29491a67ef726283ab6f19673ffdbc074e018c61a02d44c4654",
}
require = gate.require


def room_slots(occupied, count):
    """Scratch-only and transient. Never use this allocation in production."""
    choices = [n for n in range(999, 899, -1) if n not in occupied]
    require(len(choices) >= count, "Sem espaço temporário livre para a prévia.")
    return choices[:count]


def check_base(game):
    preview.ensure_base(game)
    for rel, digest in ASSETS.items():
        p = game/rel
        require(p.is_file(), f"Falta ativo do commit Decades fixado: {rel}.")
        preview.checked_file(p, digest)
        with p.open("rb") as stream:
            require(stream.read(8) == b"\x89PNG\r\n\x1a\n", "Ativo de Decades não é PNG.")


def tools(project):
    sys.path.insert(0, str(project/"scripts"/"regions"))
    try:
        import build_johto_bedroom_v1 as bedroom
        import build_johto_home1f_v1 as home
        import build_johto_elm_lab_v1 as lab
        import build_johto_warps_v1 as doors
        from build_johto_interiors import build as shells, parse_layouts
        from verify_johto import inspect
        return (shells, parse_layouts, (bedroom.build, home.build, lab.build), doors.build, inspect)
    finally:
        # Some legacy builders import helpers lazily inside build(); the
        # scoped directory remains present for the duration of prepare().
        sys.path.pop(0)


def build_layouts(root, base, project, parse_layouts):
    game = root/"game"; staged = base/"Data"
    native = game/"Data"
    infos = loads((native/"MapInfos.rxdata").read_bytes())
    existing = loads((staged/"MapInfos.rxdata").read_bytes())
    tile_baseline = loads((native/"Tilesets.rxdata").read_bytes())
    layouts = parse_layouts(project/"data/regions/johto-interior-templates.json")
    ids = room_slots(set(infos)|set(existing), len(ROOMS))
    for row, mid in zip(layouts["interiors"], ids, strict=True):
        native_id, name, digest = ROOMS[row["symbol"]]
        file = native/f"Map{native_id:03d}.rxdata"
        preview.checked_file(file, digest)
        m = loads(file.read_bytes())
        native_tid = m.attrs["@tileset_id"]
        require(text(infos[native_id].attrs["@name"]) == name and
                text(tile_baseline[native_tid].attrs["@tileset_name"]) == "Inside",
                "Modelo nativo não corresponde à revisão.")
        row.update(native_map_id=native_id, native_map_sha256=digest,
                   destination_id=mid, native_template_reviewed=True, room_geometry_reviewed=True)
    return layouts


def canonical_pbs(root, project, read=geometry.tar_reader):
    work = root/".blue-work"
    archive = source.cached(work/source.CACHE_NAME)
    graph = connections.authored_graph(read(archive, [connections.MEMBER]))
    nominal = json.loads((project/"data/regions/johto-source.json").read_text("utf-8"))
    manifest = preview.compatible_manifest(nominal["maps"])
    compile_connections, _ = connections.legacy(project)
    pbs, info = compile_connections(work/preview.PREVIEW, root/"game", graph, manifest, root=root)
    require(info["compiled_count"] == 42 and info["can_install"] is False,
            "Conexões oficiais não passaram na verificação.")
    return pbs


def audit_all_transfers(path, ids, targets):
    planned = {(row["source"], (row["x"],row["y"])) :
               (row["target"],(row["arrival_x"],row["arrival_y"])) for row in targets}
    found_slots = set()
    inverse = {n:s for s,n in ids.items()}
    require(len(inverse)==len(ids) and len(planned)==8, "Inventário de transfers incompleto.")
    for symbol, mid in ids.items():
        m = loads((path/f"Map{mid:03d}.rxdata").read_bytes())
        for e in m.attrs["@events"].values():
            a = e.attrs; pages = a["@pages"]
            slot = (symbol, (a["@x"], a["@y"]))
            require(len(pages)==1 and slot not in found_slots and slot in planned,
                    "Evento inesperado ou duplicado na abertura.")
            page = pages[0].attrs
            op = [c.attrs for c in page["@list"]]
            require(page["@trigger"]==1 and page["@through"] is True and
                    page["@graphic"].attrs["@character_name"]==b"" and
                    [x["@code"] for x in op]==[201,0],
                    "A abertura só aceita transferências RMXP estáticas.")
            args = op[0]["@parameters"]
            dest = (inverse.get(args[1]),tuple(args[2:4]))
            require(args[0]==0 and dest==planned[slot] and dest not in planned,
                    "Destino inconstante ou laço automático de warp.")
            found_slots.add(slot)
    require(found_slots==planned.keys(),"Conjunto de oito transfers não passou na auditoria.")
    return len(found_slots)


def combine(layout_stage, final, base, gate_files, gate_report, warp_plan):
    meta = json.loads((final/"johto-stage.json").read_text("utf-8"))
    ids = {row["symbol"]:row["destination_id"] for row in meta["maps"]}
    gate_names = {f"Map{ids[row['map']]:03d}.rxdata":row for row in gate_report["warps"]}
    require(set(gate_names)==set(gate_files) and len(gate_names)==2, "Posto R29 não corresponde à prévia.")
    native = final/"Data"
    replaced = set(warp_plan["warped_map_sha256"])
    new_targets = []
    for name, row in gate_names.items():
        require(str(ids[row["map"]]) not in replaced, "Um warp de New Bark conflita com R29.")
        require((native/name).read_bytes()==(base/"Data"/name).read_bytes() and
                hashlib.sha256(gate_files[name]).hexdigest()==row["sha256"],
                "Mapa do posto alterado antes da composição.")
        (native/name).write_bytes(gate_files[name])
        new_targets.append({
            "source":row["map"], "x":row["on_player_touch"][0], "y":row["on_player_touch"][1],
            "target":row["destination"], "arrival_x":row["arrival"][0], "arrival_y":row["arrival"][1],
        })
    # All 74 sourced map geometries and field events outside the six-map overlay
    # must be direct unchanged bytes from the initial audited preview.
    changed = {int(n) for n in replaced}|{ids[x["map"]] for x in gate_report["warps"]}|{ids[s] for s in ROOMS}
    for sid in set(ids.values())-changed:
        name = f"Map{sid:03d}.rxdata"
        require((native/name).read_bytes()==(base/"Data"/name).read_bytes(),
                "Mapa fora da abertura foi alterado.")
    # The exterior's terrain remains identical: only its approved warp fields
    # can have changed since the final no-event geometry stage.
    for row in meta["maps"]:
        mid, symbol = row["destination_id"],row["symbol"]
        if mid not in changed:
            continue
        name = f"Map{mid:03d}.rxdata"
        before = loads((layout_stage/"Data"/name).read_bytes())
        after = loads((native/name).read_bytes())
        require({**before.attrs,"@events":{}}=={**after.attrs,"@events":{}},
                "As transições modificaram tiles, áudio ou outro atributo do mapa.")
        if symbol in (m["map"] for m in gate_report["warps"]):
            row["blue_authored_warps"] = 1
    total = audit_all_transfers(native, ids, warp_plan["warps"]+new_targets)
    meta.update(status="BLUE_OPENING_PREVIEW_ONLY_NOT_PLAYABLE", new_bark_warps=6, r29_gate_warps=2,
                sandbox_preview_ids_only=True, tested_in_game=False)
    (final/"johto-stage.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2)+"\n",encoding="utf-8")
    (final/"LEIA-ME.txt").write_text(
        "JOHTO OPENING REVIEW ONLY. Never install in game/; IDs are disposable.\n"
        "Eight authored touch transfers, no story/NPC events or engine validation.\n", encoding="utf-8")
    return total


def prepare(root, *, project=preview.PROJECT, read=geometry.tar_reader, compact_paths=False):
    root = source.safe_cache(root)
    require(root!=project.resolve(),"Use uma cópia descartável, nunca a instalação.")
    game = source.safe_cache(root/"game")
    work = source.safe_cache(root/".blue-work")
    base = source.safe_cache(work/preview.PREVIEW)
    out = work/OUTPUT
    require(not out.exists() and not out.is_symlink(), "Saída existente; não sobrescrever.")
    check_base(game)
    gate_files, gate_report = gate.build(root, project=project, read=read)
    prior = work/gate.OUTPUT
    if prior.exists() or prior.is_symlink():
        source.safe_cache(prior/"Data")
        for name, raw in gate_files.items():
            p = prior/"Data"/name
            preview.checked_file(p, hashlib.sha256(raw).hexdigest(), len(raw))
    sys.path.insert(0,str(project/"scripts"/"regions"))
    try:
        shells, parse_layouts, builders, doors, inspect = tools(project)
        require(inspect(base,game,root=root)["maps"]==74,"Prévia original incompleta.")
        with tempfile.TemporaryDirectory(prefix="o-" if compact_paths else ".johto-opening-",dir=work) as wd:
            temp = Path(wd)
            pbs = temp/"connections.txt"
            pbs.write_text(canonical_pbs(root,project,read),encoding="utf-8")
            stage = temp/"shells"
            shells(base, game, stage, build_layouts(root,base,project,parse_layouts),root=root)
            geometry_proofs = {}
            for index, build in enumerate(builders):
                target = temp/f"room{index}"
                proof = build(root=root,preview=stage,output=target)
                geometry_proofs[proof["symbol"]] = {k:proof[k] for k in ("size","static_reachable_tiles")}
                stage = target
            require(inspect(stage,game,root=root)["maps"]==77,"Prévia geométrica de 77 mapas incompleta.")
            final = temp/"final"
            warp_plan = doors(root=root,preview=stage,output=final,
                              spec_path=project/"data/regions/johto-stage07-warps.json",connections_path=pbs)
            total = combine(stage,final,base,gate_files,gate_report,warp_plan)
            check_base(game)
            report = {
                "schema":1, "region":"JOHTO", "status":"AUTHORED_OPENING_STRUCTURAL_PREVIEW_NOT_PLAYABLE",
                "source_archive_sha256":source.SHA256,"decades_commit":preview.BASE_REV,
                "source_pbs_connections":42, "already_staged_maps":74,
                "new_interior_maps":geometry_proofs, "geometry_map_count":77,
                "new_bark_warps":6,"r29_gate_warps_preserved":2,"total_authored_warps":total,
                "no_story_or_foreign_events":True, "sandbox_preview_ids_only":True,
                "tested_in_game":False, "can_install":False,
            }
            (final/"opening-receipt.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",
                                                      encoding="utf-8")
            out.mkdir()
            try:
                for p in final.iterdir():
                    p.rename(out/p.name)
            except BaseException:
                shutil.rmtree(out)
                raise
    finally:
        sys.path.pop(0)
    return out, report


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--sandbox", type=Path, required=True)
    args = cli.parse_args()
    try:
        path, report = prepare(args.sandbox)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        print("Abertura de Johto não gerada: "+str(error),file=sys.stderr)
        return 1
    print(path, report["status"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
