"""Verify exact existing-map reuse for the detached J16 Blackthorn composer.

These are read-only inputs from a separately approved copy review, not a
receipt generator, installer, allocation, or claim on the live registry.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass

from johto_national_park import _attrs
from johto_olivine_approach import SOURCE as ARCHIVE
from server.ruby_marshal import RubyObject, loads
from stage import serialize


SCOPE = "DETACHED_JOHTO_BLACKTHORN_MAP_COPIES_ONLY"
REPORT = "johto-stage.json"
MAP_INFOS = "Data/MapInfos.rxdata"
TILESETS = "Data/Tilesets.rxdata"
KANTO_PUBLISHED = frozenset(range(609, 622))
MAP_FILE = re.compile(r"Data/Map([0-9]{3})\.rxdata")
HASH = re.compile(r"[0-9a-f]{64}")


@dataclass(frozen=True)
class ReviewedOwnership:
    destination: str
    # SHA dictionaries from an independent review, never generated here.
    # The live dictionary is the COMPLETE physical native MapNNN snapshot
    # plus its MapInfos and Tilesets, not a subset of maps we plan to edit.
    stage_hashes: dict[str, str]
    live_hashes: dict[str, str]
    declared_stage_ids: dict[str, int]
    stage_files: dict[str, bytes]
    live_files: dict[str, bytes]


def _strict_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Declaração JSON com chave duplicada")
        result[key] = value
    return result


def _verified(label, files, hashes):
    if (not isinstance(files, dict) or not isinstance(hashes, dict) or set(files) != set(hashes)
            or any(type(path) is not str for path in files)
            or len({path.casefold() for path in files}) != len(files)):
        raise ValueError("Cópia ou inventário ambíguo: " + label)
    for path, blob in files.items():
        expected = hashes[path]
        if (type(blob) is not bytes or not isinstance(expected, str) or not HASH.fullmatch(expected)
                or hashlib.sha256(blob).hexdigest() != expected):
            raise ValueError("Hash não corresponde à cópia aprovada: " + label + "/" + path)


def _index(blob):
    result = loads(blob)
    if not isinstance(result, dict) or any(
            type(mid) is not int or not 1 <= mid <= 999
            or not isinstance(row, RubyObject) or row.name != "RPG::MapInfo"
            for mid, row in result.items()):
        raise ValueError("Índice nativo MapInfos efetivo não comprovado")
    return result


def _physical(files):
    ids = set()
    for name in files:
        if name in (MAP_INFOS, TILESETS):
            continue
        match = MAP_FILE.fullmatch(name)
        if match is None or match[1] == "000":
            raise ValueError("Inventário alvo precisa incluir exclusivamente arquivos nativos canônicos")
        ids.add(int(match[1]))
    return ids


def verify(*, review: ReviewedOwnership, bindings: dict[str, int], source_roles: dict[str, int],
           stage_rows: list[dict], effective_maps: dict[int, object], native_tilesets: list) -> None:
    if (not isinstance(review, ReviewedOwnership) or review.destination != SCOPE
            or review.declared_stage_ids != bindings or not bindings
            or not set(bindings) <= set(source_roles) or len(set(bindings.values())) != len(bindings)
            or any(type(mid) is not int or not 1 <= mid <= 999 or mid in KANTO_PUBLISHED
                   for mid in bindings.values())):
        raise ValueError("Só reúse a identidade existente na cópia isolada; Kanto 609–621 permanece intocável")
    paths = {role: f"Data/Map{mid:03}.rxdata" for role, mid in bindings.items()}
    _verified("estágio", review.stage_files, review.stage_hashes)
    _verified("inventário alvo", review.live_files, review.live_hashes)
    if set(review.stage_files) != {REPORT, MAP_INFOS, TILESETS, *paths.values()}:
        raise ValueError("O recorte autenticado deve conter só os mapas selecionados e seus metadados")
    if not {MAP_INFOS, TILESETS} <= set(review.live_files):
        raise ValueError("Faltam índice e tileset do inventário real de destino")
    stage_index = _index(review.stage_files[MAP_INFOS])
    occupied = set(_index(review.live_files[MAP_INFOS])) | _physical(review.live_files)
    if (set(bindings.values()) & occupied or not set(bindings.values()) <= set(stage_index)
            or not set(bindings.values()) <= set(effective_maps)):
        raise ValueError("ID ocupado no índice/arquivo do destino ou ausente na cópia revisada")

    report = json.loads(review.stage_files[REPORT].decode("utf-8"), object_pairs_hook=_strict_object)
    if not isinstance(report, dict) or (report.get("schema"), report.get("region"), report.get("status"),
            report.get("not_playable"), report.get("can_install"), report.get("source_archive_sha256")) != (
            1, "JOHTO", "GEOMETRY_PREVIEW_ONLY", True, False, ARCHIVE):
        raise ValueError("Exige relatório de geometria Johto v1 real, isolado e não instalável")
    original = report.get("maps")
    if not isinstance(original, list) or not all(isinstance(row, dict) for row in original):
        raise ValueError("Relatório de origem do estágio não contém as linhas físicas")
    if not isinstance(stage_rows, list) or not all(isinstance(row, dict) for row in stage_rows):
        raise ValueError("A visão atual do estágio precisa de linhas verificáveis")
    tilesets = loads(review.stage_files[TILESETS])
    if not isinstance(tilesets, list) or not isinstance(native_tilesets, list):
        raise ValueError("Tileset proprietário do mapa não comprovado")
    for role, mid in bindings.items():
        raw = loads(review.stage_files[paths[role]])
        current = effective_maps[mid]
        tid = _attrs(raw)["@tileset_id"]
        identity = (role, source_roles[role], mid, tid)
        for is_original, rows in ((True, original), (False, stage_rows)):
            matches = [row for row in rows if row.get("symbol") == role
                       or row.get("source_id") == source_roles[role] or row.get("destination_id") == mid]
            if (len(matches) != 1 or tuple(matches[0].get(key) for key in (
                    "symbol", "source_id", "destination_id", "tileset_id")) != identity
                    or (is_original and matches[0].get("events_imported") != 0)):
                raise ValueError("Símbolo, origem, destino e tileset não são próprios e únicos: " + role)
        if (type(tid) is not int or not 0 < tid < min(len(tilesets), len(native_tilesets))
                or not isinstance(tilesets[tid], RubyObject) or tilesets[tid].name != "RPG::Tileset"
                or serialize(tilesets[tid]) != serialize(native_tilesets[tid])
                or serialize(raw) != serialize(current)):
            raise ValueError("Bytes efetivos divergem da geometria/tileset aprovados: " + role)
