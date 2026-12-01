"""Diagnose Windows Kanto/Johto MapID overlap, without writing or reserving IDs.

Run from a project checkout against an explicit disposable game copy:
    python -B scripts/windows/unified_campaign_preflight.py --game C:/path/game
No result authorizes a remap or certifies native gameplay.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import stat
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.regions.audit import inventory
from scripts.regions.k04_corridor import published_destinations as rock_destinations
from scripts.regions.k05_contract import published_destinations as lavender_destinations
from scripts.regions.sinnoh_map_id_guard import JOHTO_SHARED_PREVIEW_IDS
from server.ruby_marshal import RubyObject, text

KANTO_RECEIPT = "Data/blue-kanto-install.json"
KANTO_MARKER = "Data/blue-kanto-ready.txt"
JOHTO_RECEIPT = "Data/blue-johto-main-preview.json"
JOHTO_MARKER = "Data/blue-johto-preview-ready.txt"
JOHTO_SOURCE_SHA = "74e727875803f70b3c0598b6b88fe5d79717df849ba1b888fae0583c09202a49"
JOHTO_READY_LINE = "BLUE_JOHTO_PRIVATE_PREVIEW_V1,100,674,6,7,600,10,26,600,10,25"
SHA256 = re.compile(r"[0-9a-f]{64}\Z")
MAPLIKE = re.compile(r"Map[0-9].*\.rxdata\Z", re.I)
VALID_KANTO_COUNTS = frozenset({142, 145, 151, 152, 156, 160, 165, 178, 182})
MAX_JSON = 2_000_000
MAX_MAP = 16_000_000


def map_path(mid):
    return f"Data/Map{mid:03d}.rxdata"


def checked_path(path, *, kind, maximum=None):
    """Reject symlinks/reparse points before resolving or opening a path."""
    path = Path(path).absolute()
    if ".." in path.parts:
        raise ValueError("Caminho com '..' recusado")
    for part in (*reversed(path.parents), path):
        info = part.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise ValueError("Link simbólico ou junção recusado")
        if part != path and not stat.S_ISDIR(info.st_mode):
            raise ValueError("Ancestral da entrada não é diretório")
    if kind == "directory" and not stat.S_ISDIR(info.st_mode):
        raise ValueError("Diretório de entrada inválido")
    if kind == "file" and (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or
                            maximum is not None and not 0 < info.st_size <= maximum):
        raise ValueError("Arquivo de entrada inválido ou fora dos limites")
    return path


def present(path):
    try:
        path.lstat()
    except FileNotFoundError:
        return False
    return True


def digest(path):
    path = checked_path(path, kind="file", maximum=MAX_MAP)
    signature = path.stat()
    with path.open("rb") as expected:
        hashed = hashlib.file_digest(expected, "sha256").hexdigest()
    after = path.stat()
    if (signature.st_size, signature.st_mtime_ns, signature.st_ino) != (
        after.st_size, after.st_mtime_ns, after.st_ino
    ):
        raise ValueError("Arquivo mudou durante o diagnóstico")
    return hashed


def strict_json(path):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("Recibo contém chaves duplicadas")
            result[key] = value
        return result

    path = checked_path(path, kind="file", maximum=MAX_JSON)
    record = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=pairs)
    if not isinstance(record, dict):
        raise ValueError("Recibo não é objeto JSON")
    return record


def checked_inventory(game):
    data = checked_path(game / "Data", kind="directory")
    index = checked_path(data / "MapInfos.rxdata", kind="file", maximum=MAX_MAP)
    baseline = digest(index)
    for path in data.iterdir():
        if MAPLIKE.fullmatch(path.name):
            checked_path(path, kind="file", maximum=MAX_MAP)
    infos, files = inventory(game)
    if not isinstance(infos, dict) or not infos or any(
        type(mid) is not int or not 1 <= mid <= 999 or
        not isinstance(info, RubyObject) or info.name != "RPG::MapInfo"
        for mid, info in infos.items()
    ):
        raise ValueError("MapInfos não contém somente entradas RPG::MapInfo válidas (1–999)")
    for mid, path in files.items():
        if not 1 <= mid <= 999 or path.name != f"Map{mid:03d}.rxdata":
            raise ValueError("Nome de mapa não canônico ou ID fora de 1–999")
        checked_path(path, kind="file", maximum=MAX_MAP)
    if digest(index) != baseline:
        raise ValueError("MapInfos mudou durante o diagnóstico")
    return infos, files, baseline


def kanto_claims(game, nodes, physical):
    receipt, marker = game / KANTO_RECEIPT, game / KANTO_MARKER
    if not present(receipt) and not present(marker):
        return set(), set(), {"state": "absent"}
    record = strict_json(receipt)
    mapping = record.get("maps")
    if (type(record.get("schema")) is not int or record["schema"] != 1 or
        record.get("source") != "Essentials FRLG 21.1" or not isinstance(mapping, dict) or
        len(mapping) not in VALID_KANTO_COUNTS or "7" not in mapping or
        any(re.fullmatch(r"[1-9][0-9]*", src) is None or
            type(mid) is not int or not 1 <= mid <= 999 for src, mid in mapping.items()) or
        len(set(mapping.values())) != len(mapping)):
        raise ValueError("Recibo de Kanto incompatível com o catálogo publicado")
    contracts = {}
    if len(mapping) >= 165:
        contracts.update(rock_destinations())
    if len(mapping) >= 178:
        contracts.update(lavender_destinations())
    if len(mapping) == 182:
        contracts.update({"125": 276, "126": 277, "127": 278, "128": 279})
    if any(mapping.get(src) != mid for src, mid in contracts.items()):
        raise ValueError("Recibo de Kanto diverge dos MapIDs publicados")
    line = checked_path(marker, kind="file", maximum=128).read_text("ascii").strip()
    if line != f"BLUE_KANTO_READY_V1,{len(mapping)},{mapping['7']}":
        raise ValueError("Marcador instalado de Kanto incompatível com o recibo")
    hashes = record.get("installed_sha256", {})
    if not isinstance(hashes, dict):
        raise ValueError("Inventário de hashes de Kanto inválido")
    declared = set(mapping.values())
    matches = set()
    for mid in sorted(declared & nodes.keys() & physical.keys()):
        expected = hashes.get(map_path(mid))
        if isinstance(expected, str) and SHA256.fullmatch(expected) and digest(physical[mid]) == expected:
            matches.add(mid)
    state = "all_maps_hash_match" if matches == declared else "partial_or_drifted"
    return declared, matches, {"state": state, "declared": len(declared), "hash_matched": len(matches)}


def johto_claims(game, nodes, physical, receipt_arg=None):
    canonical, marker = game / JOHTO_RECEIPT, game / JOHTO_MARKER
    if receipt_arg is not None and Path(receipt_arg).absolute() != canonical:
        raise ValueError("Informe apenas o recibo canônico de Johto dessa cópia")
    if not present(canonical) and not present(marker) and receipt_arg is None:
        return set(), set(), {"state": "absent"}
    record = strict_json(canonical)
    ids = sorted(JOHTO_SHARED_PREVIEW_IDS)
    entries = record.get("map_ids")
    if (type(record.get("schema")) is not int or record["schema"] != 1 or
        record.get("region") != "JOHTO" or record.get("status") != "EXPERIMENTAL_PRIVATE_UNVERIFIED" or
        record.get("source_bundle_sha256") != JOHTO_SOURCE_SHA or
        record.get("native_gameplay_verified") is not False or
        not isinstance(entries, list) or any(type(mid) is not int for mid in entries) or entries != ids or
        record.get("start") != [674, 6, 7] or record.get("town") != [600, 10, 26, 2] or
        record.get("npc") != [600, 10, 25, 2]):
        raise ValueError("Recibo privado de Johto incompatível com a prévia OFFLINE12")
    line = checked_path(marker, kind="file", maximum=128).read_text("ascii").strip()
    if line != JOHTO_READY_LINE:
        raise ValueError("Marcador Johto incompatível com o recibo privado")
    hashes = record.get("file_hashes")
    # Never follow arbitrary receipt keys. Only indexed, physical canonical
    # maps enter per-slot ownership evidence. Other filenames are not opened.
    if not isinstance(hashes, dict) or any(
        not isinstance(hashes.get(map_path(mid)), str) or
        not SHA256.fullmatch(hashes[map_path(mid)]) for mid in ids
    ):
        raise ValueError("Recibo de Johto não contém os 100 hashes canônicos de mapas")
    declared = set(ids)
    matches = set()
    for mid in sorted(declared & nodes.keys() & physical.keys()):
        name = text(nodes[mid].attrs.get("@name"))
        if name.startswith("[Johto preview] ") and digest(physical[mid]) == hashes[map_path(mid)]:
            matches.add(mid)
    state = "all_maps_hash_match" if matches == declared else "partial_or_drifted"
    return declared, matches, {"state": state, "declared": len(declared), "hash_matched": len(matches)}


def classify(indexed, physical, declared, receipts, matches):
    """Pure claim comparison; separate declared scope from receipt evidence.

    Each argument is a collection of integer IDs; declared/receipts/matches
    are mappings keyed by region. Missing IDs are not called safe or free.
    """
    indexed, physical = set(indexed), set(physical)
    declared = {key: set(ids) for key, ids in declared.items()}
    receipts = {key: set(ids) for key, ids in receipts.items()}
    matches = {key: set(ids) for key, ids in matches.items()}
    regions = set(declared) | set(receipts) | set(matches)
    all_ids = indexed | physical
    for collection in (declared, receipts, matches):
        all_ids.update(*(collection.values()))
    if any(type(mid) is not int or not 1 <= mid <= 999 for mid in all_ids):
        raise ValueError("MapID inválido no inventário de reivindicações")
    if any(not ids <= receipts.get(key, set()) & indexed & physical for key, ids in matches.items()):
        raise ValueError("Evidência de titularidade sem recibo, índice ou arquivo")
    rows = []
    for mid in sorted(all_ids):
        scope = sorted(key for key in regions if mid in declared.get(key, ()))
        receipt = sorted(key for key in regions if mid in receipts.get(key, ()))
        evidence = sorted(key for key in regions if mid in matches.get(key, ()))
        if mid in indexed and mid in physical:
            state = "indexed_and_physical"
        elif mid in indexed:
            state = "index_only"
        elif mid in physical:
            state = "file_only"
        else:
            state = "absent_not_assessed"
        if len(evidence) > 1:
            ownership = "conflicting_receipt_evidence"
        elif evidence:
            ownership = "receipt_hash_match"
        else:
            ownership = "unknown"
        rows.append({"id": mid, "inventory": state, "declared_by": scope,
                     "claimed_by_receipt": receipt, "receipt_hash_matched": evidence,
                     "ownership": ownership})
    return rows


def scan(game, *, johto_receipt=None):
    game = checked_path(game, kind="directory")
    checked_path(game / "Game.exe", kind="file")  # Identify the target; never launch or hash it.
    for region in ("Kanto", "Johto", "Hoenn", "Sinnoh"):
        if present(game / f"{region} pilot.json"):
            raise ValueError("Perfis regionais isolados não são a campanha compartilhada")
    nodes, physical, index_hash = checked_inventory(game)
    receipts, matches, reports, errors = {}, {}, {}, {}
    for region, loader in (("Kanto", kanto_claims), ("Johto", johto_claims)):
        try:
            extra = {"receipt_arg": johto_receipt} if region == "Johto" else {}
            receipts[region], matches[region], reports[region] = loader(game, nodes, physical, **extra)
        except FileNotFoundError:
            errors[region] = "Recibo ou marcador ausente"
        except (ValueError, OSError, TypeError, AttributeError, RecursionError) as exc:
            errors[region] = str(exc) if isinstance(exc, ValueError) and not isinstance(
                exc, (json.JSONDecodeError, UnicodeError)) else "Não foi possível verificar o recibo"
    # Rescan the directory and native index after hashing to detect concurrent
    # inventory changes. This remains a point-in-time audit, not a write lock.
    _, current_files, current_hash = checked_inventory(game)
    if current_hash != index_hash or physical.keys() != current_files.keys():
        raise ValueError("Inventário nativo mudou durante o diagnóstico")
    kanto_scope = set(rock_destinations().values()) | set(lavender_destinations().values())
    planned = {"Kanto": kanto_scope, "Johto": JOHTO_SHARED_PREVIEW_IDS}
    intersections = sorted(kanto_scope & JOHTO_SHARED_PREVIEW_IDS)
    rows = classify(nodes, physical, planned, receipts, matches)
    summaries = {name: [row["id"] for row in rows if row["inventory"] == name]
                 for name in ("index_only", "file_only")}
    missing = sorted(region for region in planned if reports.get(region, {}).get("state") == "absent")
    reasons = []
    if errors:
        reasons.append("INVALID_RECEIPT")
    if missing or any(r.get("state") == "partial_or_drifted" for r in reports.values()):
        reasons.append("INCOMPLETE_OWNERSHIP_EVIDENCE")
    if any(summaries.values()):
        reasons.append("ORPHAN_MAPIDS")
    if any(row["ownership"] == "conflicting_receipt_evidence" for row in rows):
        reasons.append("AMBIGUOUS_RECEIPT_OWNERSHIP")
    if intersections:
        reasons.append("DECLARED_KANTO_JOHTO_OVERLAP")
    reasons.append("NO_APPROVED_REMAP")
    return {"schema": 1, "status": "BLOCKED_READ_ONLY", "blocking_reasons": reasons,
            "writes": 0, "allocations": [], "playable_verified": False,
            "game_opened": False, "safe_to_merge": False,
            "inventory": {"index_sha256": index_hash, "indexed": len(nodes),
                          "physical": len(physical), **summaries},
            "declared_overlap": intersections, "receipt_evidence": reports,
            "receipt_errors": errors, "missing_receipts": missing, "maps": rows}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game", type=Path, required=True, help="Cópia descartável do jogo Windows")
    parser.add_argument("--johto-receipt", type=Path,
                        help="Recibo canônico dessa cópia, se quiser exigir que exista")
    args = parser.parse_args(argv)
    try:
        result = scan(args.game, johto_receipt=args.johto_receipt)
    except (OSError, ValueError, TypeError, AttributeError, RecursionError):
        # Paths and unexpected file contents are not embedded in the report.
        result = {"schema": 1, "status": "BLOCKED_INVALID_INVENTORY",
                  "blocking_reasons": ["INVALID_INVENTORY_OR_TARGET"],
                  "writes": 0, "allocations": [], "playable_verified": False,
                  "game_opened": False, "safe_to_merge": False}
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
