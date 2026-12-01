"""Compute Johto preview connections from the author's exact PBS member."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

from qa.unified_campaign import johto_author_geometry as geometry
from qa.unified_campaign import johto_author_preview as preview
from qa.unified_campaign import johto_author_source as source

MEMBER = geometry.ROOT + "/PBS v16 - v21/map_connections.txt"
LENGTH = 6743
DIGEST = "f7fa3768fa968b8dd4b284342c29e5ea03e7722ab3cb0f3660f38d57e3bd7170"
EDGE = re.compile(r"(\d{1,3}),(North|South|East|West),(\d{1,5}),(\d{1,3}),(North|South|East|West),(\d{1,5})\Z")
OPPOSITE = {"North":"South","South":"North","East":"West","West":"East"}
JOHTO = frozenset(geometry.MAP_IDS)


def authored_graph(raw):
    if len(raw) != LENGTH or hashlib.sha256(raw).hexdigest() != DIGEST:
        raise source.SourceError("PBS de conexões não corresponde à revisão atual do autor.")
    found, seen = [], set()
    line_count = 0
    for line in raw.decode("utf-8-sig").splitlines():
        content = line.split("#",1)[0].strip()
        if not content:
            continue
        row = EDGE.fullmatch(content)
        if row is None:
            raise source.SourceError("Formato de conexão não auditado.")
        a,side_a,x,b,side_b,y = row.groups()
        a,b,x,y = int(a),int(b),int(x),int(y)
        line_count += 1
        if (a in JOHTO) != (b in JOHTO):
            raise source.SourceError("Ligação externa exige revisão e não será importada.")
        if a not in JOHTO:
            continue
        key=(a,side_a,x,b,side_b,y)
        if a==b or OPPOSITE[side_a]!=side_b or key in seen or (*key[3:],*key[:3]) in seen:
            raise source.SourceError("Conexão de Johto repetida ou incompatível.")
        seen.add(key)
        found.append(dict(zip(("from_id","from_edge","from_offset","to_id","to_edge","to_offset"),key)))
    if line_count!=111 or len(found)!=42:
        raise source.SourceError("Inventário de conexões da revisão mudou.")
    return {"schema":1,"region":"JOHTO","source_archive_sha256":source.SHA256,
            "can_install":False,"connections":found}


def legacy(project):
    sys.path.insert(0, str(project / "scripts" / "regions"))
    try:
        from compile_johto_connections import build, write_preview
        return build, write_preview
    finally:
        sys.path.pop(0)


def prepare_connections(root, *, project=preview.PROJECT, read=geometry.tar_reader, tools=legacy):
    root = source.safe_cache(root)
    game = source.safe_cache(root/"game")
    work = source.safe_cache(root/".blue-work")
    staged = source.safe_cache(work/preview.PREVIEW)
    preview.ensure_base(game)
    archive = source.cached(work/source.CACHE_NAME)
    manifest = preview.compatible_manifest(json.loads((project/"data/regions/johto-source.json").read_text("utf-8"))["maps"])
    graph = authored_graph(read(archive,[MEMBER]))
    build,write = tools(project)
    lines, stats = build(staged,game,graph,manifest,root=root)
    if stats.get("compiled_count")!=42 or stats.get("can_install") is not False or stats.get("tested_in_game") is not False:
        raise source.SourceError("A prévia de conexões não passou nas verificações locais.")
    preview.ensure_base(game)
    output = work/"johto-author-connections-preview.txt"
    write(output,lines,root=root)
    return output,stats


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sandbox",type=Path,required=True)
    args=p.parse_args()
    try:
        output,stats=prepare_connections(args.sandbox)
        print(output, stats)
    except (OSError,ValueError,subprocess.SubprocessError) as error:
        print(f"Conexões não preparadas: {error}",file=sys.stderr)
        return 1
    return 0


if __name__=="__main__":
    raise SystemExit(main())
