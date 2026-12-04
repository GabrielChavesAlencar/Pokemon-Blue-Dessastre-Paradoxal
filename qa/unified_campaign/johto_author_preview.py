"""Run the existing Johto geometry generator on an exact disposable Decades baseline."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import stat
import sys
import tempfile
from pathlib import Path

from qa.unified_campaign import johto_author_geometry as geometry
from qa.unified_campaign import johto_author_source as source

PROJECT = Path(__file__).resolve().parents[2]
BASE_REV = "ff6091b23603b3298ad72a7584b02a51e1d01c0e"
BASE_HASHES = {
    "MapInfos.rxdata": "cfc4878d93b9ad81d3c4ba574de51d433a09757e36685e1c26cf125439380343",
    "Tilesets.rxdata": "a5f590c673f011be5854db206b4d54dfd08d541ee2cebed064bacd9537be7be8",
}
BASE_MAP_COUNT = 207
BASE_MAP_LIST_SHA = "cb6cb32496dbb36923901cdcdb8f88a52c10bdb776451ffebfc3f6a85dce34f1"
BASE_MAP_PATTERN = re.compile(r"Map[0-9]+\.rxdata\Z", re.IGNORECASE)
UNSELECTED = tuple([*range(1,79),153])
PREVIEW = "johto-author-preview-v1"
RECEIPT = PREVIEW + "-receipt.json"


def checked_file(path, dig, size=None, *, max_size=2_000_000):
    source.safe_cache(path.parent)
    info = path.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or
        getattr(info, "st_file_attributes", 0) & 0x400 or not 0 < info.st_size <= max_size or
        size is not None and info.st_size != size):
        raise source.SourceError("Entrada isolada não corresponde ao inventário.")
    with path.open("rb") as handle:
        actual = hashlib.file_digest(handle, "sha256").hexdigest()
    if dig is not None and actual != dig:
        raise source.SourceError("SHA-256 do mapa, gráfico ou base Decades mudou.")
    return actual


def ensure_base(game):
    data = source.safe_cache(game / "Data")
    for name,dig in BASE_HASHES.items():
        checked_file(data / name, dig)
    maps = sorted((p for p in data.iterdir() if BASE_MAP_PATTERN.fullmatch(p.name)),key=lambda p:p.name)
    if len(maps)!=BASE_MAP_COUNT:
        raise source.SourceError("Inventário físico da base Decades não corresponde à revisão.")
    rows = "".join(f"{p.name} {checked_file(p,None)}\n" for p in maps)
    if hashlib.sha256(rows.encode("ascii")).hexdigest()!=BASE_MAP_LIST_SHA:
        raise source.SourceError("Arquivos de mapas da base Decades diferem da revisão oficial.")
    return BASE_MAP_LIST_SHA


def compatible_manifest(symbols):
    if not isinstance(symbols,dict) or set(symbols) != {str(i) for i in geometry.MAP_IDS}:
        raise source.SourceError("Chaves simbólicas de Johto não correspondem à revisão pública.")
    return {
        "schema": 1, "region": "JOHTO", "import_enabled": False, "mapping_verified": True,
        "maps": symbols,
        "source": {
            "name": "Remastered Kanto and Johto Overworld and Caves Map Pack",
            "author": "AenaonDogsky / AenaonDusky",
            "url": "https://www.eeveeexpo.com/resources/828/",
            "archive_sha256": source.SHA256, "accepted_missing_mapinfo_ids": list(UNSELECTED),
            "distribution_approved": False,
        },
    }


def legacy_tools(project):
    sys.path.insert(0, str(project / "scripts" / "regions"))
    try:
        from audit_johto import audit
        from plan_johto import plan
        from stage_johto import stage
        return audit, plan, stage
    finally:
        sys.path.pop(0)


def prepare_preview(root, *, project=PROJECT, build=legacy_tools, compact_paths=False):
    """Read an isolated baseline and write a non-playable preview, never game/."""
    root = source.safe_cache(root)
    if root == project.resolve():
        raise source.SourceError("Use uma cópia descartável separada do projeto.")
    game = source.safe_cache(root / "game")
    work = source.safe_cache(root / ".blue-work")
    donor = source.safe_cache(work / geometry.REVISION)
    archive = source.cached(work / source.CACHE_NAME)
    target = work / PREVIEW
    receipt = work / RECEIPT
    if target.exists() or target.is_symlink() or receipt.exists() or receipt.is_symlink():
        raise source.SourceError("A saída da prévia já existe; nenhuma substituição foi feita.")
    for rel, (count, dig) in geometry.reviewed().items():
        checked_file(donor / rel, dig, count)
    ensure_base(game)
    nominal = json.loads((project/"data/regions/johto-source.json").read_text("utf-8"))
    manifest = compatible_manifest(nominal["maps"])
    audit, plan, stage = build(project)
    with tempfile.TemporaryDirectory(prefix="r-" if compact_paths else ".johto-author-review-", dir=work) as folder:
        tmp = Path(folder)
        manifest_path = tmp / "manifest.json"
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        report = audit(donor, manifest_path, game, archive)
        if set(report.get("missing_map_files", [])) != set(UNSELECTED):
            raise source.SourceError("A revisão pública tem MapInfos fora da seleção auditada.")
        preview_plan = plan(manifest, report)
        if preview_plan.get("status") != "READY_FOR_GEOMETRY_PREVIEW":
            raise source.SourceError("O gerador recusou a revisão ou a base de referência.")
        for name,value in [("audit",report),("plan",preview_plan)]:
            (tmp / (name+".json")).write_text(json.dumps(value), encoding="utf-8")
        result = stage(root=root, source=donor, game=game, output=tmp/"preview",
                       manifest_path=manifest_path, audit_path=tmp/"audit.json",
                       plan_path=tmp/"plan.json", archive=archive,
                       **({"compact_paths": True} if compact_paths else {}))
        if (result.get("status")!="GEOMETRY_PREVIEW_ONLY" or len(result.get("maps", []))!=len(geometry.MAP_IDS)
             or result.get("can_install") is not False or result.get("not_playable") is not True):
            raise source.SourceError("Saída inesperada do gerador; prévia não publicada.")
        ensure_base(game)
        # All historical preview IDs remain sandbox-only; they are not a
        # claim against Kanto's or another installed region's reserved maps.
        (tmp/"receipt.json").write_text(json.dumps({
            "schema":1,"source_revision":geometry.REVISION,"decades_commit":BASE_REV,
            "native_index_hashes":BASE_HASHES,"native_maps_sha256":BASE_MAP_LIST_SHA,
            "sandbox_preview_ids_only":True,
            "native_gameplay_verified":False,"can_install":False,
        },indent=2), encoding="utf-8")
        target.mkdir()
        try:
            for item in (tmp/"preview").iterdir():
                item.rename(target/item.name)
            with receipt.open("x",encoding="utf-8") as handle:
                handle.write((tmp/"receipt.json").read_text("utf-8"))
        except BaseException:
            shutil.rmtree(target)
            raise
    return target


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sandbox", required=True, type=Path)
    args=parser.parse_args()
    try:
        print(prepare_preview(args.sandbox))
    except (OSError, ValueError) as error:
        print("Prévia não gerada: "+str(error),file=sys.stderr)
        return 1
    return 0


if __name__=="__main__":
    raise SystemExit(main())
