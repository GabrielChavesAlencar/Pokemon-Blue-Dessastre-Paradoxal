"""Bind the eleven audited opening maps into a non-installable, temporary Windows QA snapshot."""
from __future__ import annotations

import hashlib
from pathlib import Path

from qa.kalos_opening import mixed_donor_compat as compat
from kalos_opening_bundle import (
    EDGES, EVENT_CLASSES, LABELS, event_page, loads, native_map, opening_layouts,
    ports_for, ruby, serialize,
)

PROTECTED = set(range(442, 1000)) | {297, 298, 299}
EXPECTED_COUNT = 677


def qa_aliases(occupied, referenced):
    if len(occupied)!=EXPECTED_COUNT or not all(type(i) is int and 1<=i<=999 for i in occupied|referenced):
        raise ValueError("O conjunto de QA não contém o inventário e as referências esperadas.")
    eligible = set(range(1, 442)) - PROTECTED - occupied - referenced
    if len(eligible)<len(LABELS):
        raise ValueError("Não há onze destinos temporários sem conflito conhecido.")
    return dict(zip(sorted(LABELS), sorted(eligible)[:len(LABELS)], strict=True))


def payload(pure_game, census_raw, attestation_raw, *, referenced):
    proof = compat.audit(pure_game, census_raw, attestation_raw)
    original_raw = compat.read(pure_game,"Data/MapInfos.rxdata")
    original = loads(original_raw)
    names = qa_aliases(set(original), set(referenced))
    roles = compat.strict(compat.read(pure_game,"Data/blue-kanto-install.json"))["maps"]
    native = loads(compat.read(pure_game,"Data/Tilesets.rxdata"))
    sheets = {role:compat.native_role(pure_game,role,roles[role],native)[0] for role in compat.ROLES}
    layouts = opening_layouts()
    if set(layouts)!=set(LABELS):
        raise ValueError("Os onze símbolos autorais mudaram.")
    merged = original.copy()
    next_order = max(row.attrs["@order"] for row in original.values())
    data = {}
    edges = set()
    for sequence,(key,spec) in enumerate(sorted(layouts.items()),start=1):
        world, passable = native_map(spec, sheets[spec["kanto_map_role"]])
        for port in ports_for(key,layouts,passable):
            destination = port["target"]
            eid = port["event"]
            x,y = port["trigger"]
            page=event_page(warp=(names[destination],*port["arrival"]),touch=True)
            cmd=page.attrs["@list"][0]
            cmd.attrs["@parameters"][4]=port["arrival_direction"]
            world.attrs["@events"][eid]=ruby("RPG::Event",id=eid,x=x,y=y,
                                              name=b"Kalos QA passage",pages=[page])
            edges.add((key,destination))
        mid=names[key]
        merged[mid]=ruby("RPG::MapInfo",name=("Kalos QA - "+LABELS[key]).encode("ascii"),
                         parent_id=0,order=next_order+sequence,expanded=False,scroll_x=0,scroll_y=0)
        data[f"Map{mid:03d}.rxdata"]=serialize(world,EVENT_CLASSES)
    expected=set(EDGES)|{(dest,src) for src,dest in EDGES}
    if edges!=expected or len(data)!=11:
        raise ValueError("Topologia temporária não coincide com as 20 ligações previstas.")
    after=serialize(merged)
    parsed=loads(after)
    if set(parsed)!=set(original)|set(names.values()) or any(parsed[i]!=old for i,old in original.items()):
        raise ValueError("Índice regravado perdeu um mapa anterior no ensaio.")
    data["MapInfos.rxdata"]=after
    return data, {
        "status":"WINDOWS_KALOS_11_MAP_OVERLAY_QA_ONLY",
        "base_map_count":proof["mixed_maps"],"added_only":11,"result_count":len(merged),
        "verified_typed_transfers":len(edges),"index_before_sha256":hashlib.sha256(original_raw).hexdigest(),
        "index_after_sha256":hashlib.sha256(after).hexdigest(),"allocations":[],"legacy_rewrites_tested":False,
        "published":False,"ready":False,"can_install":False,
    }


def verify_readback(overlay):
    maps = {int(path[3:6]): loads(raw) for path,raw in overlay.items() if path.startswith("Map") and path!="MapInfos.rxdata"}
    edges=set()
    for source,world in maps.items():
        for ev in world.attrs["@events"].values():
            page,=ev.attrs["@pages"]
            cmds=page.attrs["@list"]
            args=cmds[0].attrs["@parameters"]
            dest=args[1]
            if (page.attrs["@trigger"]!=1 or [c.attrs["@code"] for c in cmds]!=[201,0]
                    or args[0]!=0 or dest not in maps or args[4] not in (2,4,6,8)
                    or not 0<=args[2]<maps[dest].attrs["@width"]
                    or not 0<=args[3]<maps[dest].attrs["@height"]):
                raise ValueError("Porta temporária não preservou transferência direta no Marshal.")
            if (source,dest) in edges:
                raise ValueError("Porta temporária aparece mais de uma vez.")
            edges.add((source,dest))
    if len(maps)!=11 or len(edges)!=20 or not all((b,a) in edges for a,b in edges):
        raise ValueError("Ensaio físico não preservou as vinte ligações recíprocas.")
    return len(edges)


def detached_inventory(game, target, raw_census, raw_attestation, *, referenced, keep_for_native=False):
    """Write only in a disposable sibling; emit counts, not aliases."""
    import os
    import re
    from shutil import rmtree

    runner=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    game=game.resolve(strict=True)
    if (os.name!="nt" or os.getenv("GITHUB_ACTIONS")!="true" or os.getenv("RUNNER_ENVIRONMENT")!="github-hosted"
            or game.name!="mixed-native-game" or not game.is_relative_to(runner)
            or compat.checked(runner,game.relative_to(runner))!=game
            or target!=game.parent/"kalos-map-inventory-only" or target.exists() or target.is_symlink()):
        raise ValueError("A camada física Kalos só pode ser criada no ensaio descartável do Windows.")
    files,report=payload(game,raw_census,raw_attestation,referenced=referenced)
    report["verified_typed_transfers"]=verify_readback(files)
    resolution=re.compile(r"Map[0-9]{3}[.]rxdata\Z")
    earlier={path.name:compat.sha(compat.read(game,f"Data/{path.name}"))
             for path in (game/"Data").iterdir() if resolution.fullmatch(path.name)}
    if len(earlier)!=EXPECTED_COUNT or earlier.keys() & files.keys():
        raise ValueError("Aliases temporários em conflito com o inventário protegido.")
    tiles=compat.read(game,"Data/Tilesets.rxdata")
    target.mkdir()
    complete=False
    try:
        staged=target/"Data"
        staged.mkdir()
        for leaf,digest in sorted(earlier.items()):
            raw=compat.read(game,f"Data/{leaf}")
            if compat.sha(raw)!=digest:
                raise ValueError("A origem mudou durante o ensaio.")
            with (staged/leaf).open("xb") as out:
                out.write(raw)
        for leaf,raw in sorted({**files,"Tilesets.rxdata":tiles}.items()):
            with (staged/leaf).open("xb") as out:
                out.write(raw)
        verify_readback({leaf:compat.read(target,f"Data/{leaf}") for leaf in files})
        if any(compat.sha(compat.read(target,f"Data/{leaf}"))!=h for leaf,h in earlier.items()):
            raise ValueError("O ensaio escreveu sobre um mapa existente.")
        report["original_677_map_files_preserved"]=True
        complete=True
    finally:
        if not (keep_for_native and complete):
            rmtree(target)
    return report


def main():
    import argparse
    import json
    import os

    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game",required=True,type=Path)
    parser.add_argument("--census",required=True,type=Path)
    parser.add_argument("--structural-proof",required=True,type=Path)
    parser.add_argument("--observed-references",required=True,type=Path)
    parser.add_argument("--keep-for-native",action="store_true")
    args=parser.parse_args()
    try:
        runner=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
        files = [p.resolve(strict=True) for p in (args.census,args.structural_proof,args.observed_references)]
        prior, structural, ref_data=[compat.read(runner,p.relative_to(runner),128*1024) for p in files]
        refere=compat.strict(ref_data)
        if (refere.get("status")!="WINDOWS_QA_PARTIAL_TYPED_AND_LEXICAL_REFERENCES"
            or refere.get("review_complete") is not False or refere.get("source_map_count")!=EXPECTED_COUNT
            or refere.get("index_sha256")!=compat.INDEX_SHA or referee_count(refere)<1):
            raise ValueError("A prova de referências não corresponde a esta cópia.")
        report=detached_inventory(args.game,args.game.parent/"kalos-map-inventory-only",prior,structural,
                                  referenced=refere["known_targets"],keep_for_native=args.keep_for_native)
        print(json.dumps({**report,"reference_review_complete":False},sort_keys=True),flush=True)
    except (ValueError,OSError,KeyError,TypeError,AttributeError,IndexError) as exc:
        parser.exit(2,"Camada física Kalos de QA bloqueada: "+str(exc)+"\n")


def referee_count(refere):
    things=refere.get("known_targets",[])
    if (not isinstance(things,list) or len(set(things))!=len(things)
        or not all(type(i) is int and 1<=i<=999 for i in things)):
        raise ValueError("Referências de QA não canônicas.")
    return len(things)


if __name__=="__main__":
    main()
