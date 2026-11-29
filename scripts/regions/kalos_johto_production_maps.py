"""Logical ownership and ordered map index composition for Kalos and Johto.

No allocation, installation, runtime activation or save editing. Consumers
supply a reviewed registry, independently prepared MapInfos snapshots, and
physical file names from the exact channel. The legacy Johto preview remains a
different format: its positional IDs do not give it ownership of a live map.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import re
from typing import Iterable, Mapping, Sequence

from server.ruby_marshal import RubyObject, loads

CHANNELS = frozenset({"windows", "android_by_source"})
REGIONS = frozenset({"KALOS", "JOHTO"})
KANTO_PROTECTED = frozenset(range(609, 622))
KEY = re.compile(r"[A-Z][A-Z0-9_]{0,79}")
SHA256 = re.compile(r"[0-9a-f]{64}")
MAP_FILE = re.compile(r"Map([0-9]+)\.rxdata", re.IGNORECASE)


def digest(raw: bytes) -> str:
    return sha256(raw).hexdigest()


def valid_map_id(value: object) -> bool:
    return type(value) is int and 1 <= value <= 999


def index(data: bytes) -> dict[int, RubyObject]:
    rows = loads(data)
    if not isinstance(rows, dict) or any(
        not valid_map_id(mid) or not isinstance(row, RubyObject) or row.name != "RPG::MapInfo"
        for mid, row in rows.items()
    ):
        raise ValueError("Índice de mapas RMXP inválido ou não suportado")
    return rows


def physical_ids(names: Iterable[str]) -> set[int]:
    seen: set[int] = set()
    for name in names:
        if not isinstance(name, str) or "/" in name or "\\" in name:
            raise ValueError("Informe apenas nomes diretos da pasta Data")
        if match := MAP_FILE.fullmatch(name):
            mid = int(match[1])
            if not valid_map_id(mid) or mid in seen:
                raise ValueError(f"Nome físico ambíguo ou fora do limite RMXP: {name}")
            seen.add(mid)
    return seen


@dataclass(frozen=True)
class Binding:
    key: str
    physical_id: int
    legacy_preview_id: int | None = None


@dataclass(frozen=True)
class Claim:
    region: str
    expected_base_sha256: str
    source_revision: str
    new_game_key: str
    bindings: tuple[Binding, ...]

    def __post_init__(self) -> None:
        if (self.region not in REGIONS or not isinstance(self.expected_base_sha256, str)
                or SHA256.fullmatch(self.expected_base_sha256) is None
                or not isinstance(self.source_revision, str)
                or re.fullmatch(r"[0-9a-f]{40}", self.source_revision) is None
                or not isinstance(self.new_game_key, str)
                or not isinstance(self.bindings, tuple) or not self.bindings):
            raise ValueError("Reserva sem revisão, base, ponto inicial ou vínculos")
        keys: set[str] = set()
        destinations: set[int] = set()
        legacy_ids: set[int] = set()
        for row in self.bindings:
            if not isinstance(row, Binding):
                raise ValueError("Vínculo de mapa inválido")
            key, mid, legacy = row.key, row.physical_id, row.legacy_preview_id
            if (not isinstance(key, str) or KEY.fullmatch(key) is None or key in keys
                    or not valid_map_id(mid) or mid in destinations or mid in KANTO_PROTECTED):
                raise ValueError(f"Destino de mapa duplicado, protegido ou inválido: {key}")
            if legacy is not None:
                if self.region != "JOHTO" or type(legacy) is not int or not 600 <= legacy <= 699 or legacy in legacy_ids:
                    raise ValueError(f"Identidade da prévia legada inválida: {key}")
                legacy_ids.add(legacy)
            keys.add(key)
            destinations.add(mid)
        if self.new_game_key not in keys:
            raise ValueError("Ponto inicial fora dos mapas da região")

    @classmethod
    def from_registry(cls, raw: Mapping[str, object], *, region: str) -> Claim:
        """Check the shape of a trusted export; never treat a label as authorization."""
        if (region not in REGIONS or raw.get("schema") != 1 or raw.get("region") != region
                or raw.get("status") != "CENTRAL_REGISTRY_RESERVED"):
            raise ValueError("Reserva central incompatível com a região")
        rows = raw.get("bindings")
        if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
            raise ValueError("Vínculos de mapa inválidos")
        return cls(region, raw.get("base_mapinfos_sha256"), raw.get("source_revision"),
                   raw.get("new_game_key"), tuple(Binding(row.get("key"), row.get("physical_id"),
                   row.get("legacy_preview_id")) for row in rows))

    def runtime_bindings(self) -> dict[str, int]:
        return {binding.key: binding.physical_id for binding in self.bindings}

    def kalos_opening_reservations(self, *, keys: Iterable[str]) -> dict:
        """Adapt approved production keys to the existing Kalos source builder."""
        bindings = self.runtime_bindings()
        if self.region != "KALOS" or set(bindings) != set(keys) or self.new_game_key != "QUARTO":
            raise ValueError("Reserva não corresponde ao corredor inicial de Kalos")
        return {"schema": 1, "region": "KALOS", "status": "CENTRAL_REGISTRY_RESERVED",
                "base_mapinfos_sha256": self.expected_base_sha256, "map_ids": bindings}

    def legacy_remap(self, *, verified_preview_keys: Mapping[int, str]) -> dict[int, int]:
        """Resolve only legacy saves already proven to belong to the private preview.

        An old number is insufficient provenance, especially for 609–621.
        This does not mutate saves, delete old slots or transport a player.
        """
        if self.region != "JOHTO":
            raise ValueError("Somente Johto possui um leitor de prévia legada")
        remap: dict[int, int] = {}
        for binding in self.bindings:
            old = binding.legacy_preview_id
            if old is None:
                continue
            if verified_preview_keys.get(old) != binding.key:
                raise ValueError(f"Sem identidade Johto comprovada no mapa legado {old}")
            remap[old] = binding.physical_id
        return remap


@dataclass(frozen=True)
class IndexAddition:
    claim: Claim
    result_index: bytes
    produced_map_files: Mapping[int, bytes]
    new_game_xy: tuple[int, int]


def compose(channel: str, base_index: bytes, data_names: Iterable[str],
            sequence: Sequence[IndexAddition]) -> dict:
    """Produce a source receipt containing the *actual* ordered shared index chain.

    Each addition must use the exact bytes left by the previous one and add
    only its declared, physically new maps. Independent Windows and Android
    builds may have different base hashes, but must share logical bindings.
    """
    if channel not in CHANNELS or not sequence:
        raise ValueError("Canal de publicação desconhecido ou sequência vazia")
    prior_raw = base_index
    prior_index = index(base_index)
    physical = physical_ids(data_names)
    seen_regions: set[str] = set()
    region_rows: dict[str, dict] = {}
    chain: list[dict[str, str]] = []
    for item in sequence:
        claim = item.claim
        if claim.region in seen_regions or digest(prior_raw) != claim.expected_base_sha256:
            raise ValueError(f"Base do mapa mudou ou região repetida: {claim.region}")
        bindings = claim.runtime_bindings()
        reserved = set(bindings.values())
        if reserved & (set(prior_index) | physical | KANTO_PROTECTED):
            raise ValueError(f"Destino físico ou indexado já ocupado: {claim.region}")
        result = index(item.result_index)
        if (set(result) - set(prior_index) != reserved
                or any(result.get(mid) != old for mid, old in prior_index.items())
                or set(item.produced_map_files) != reserved):
            raise ValueError(f"Snapshot mudou mapas estrangeiros ou omitiu mapa declarado: {claim.region}")
        map_hashes: dict[str, str] = {}
        for mid, raw in item.produced_map_files.items():
            if type(mid) is not int:
                raise ValueError("Chave física deve ser um MapID inteiro")
            value = loads(raw)
            if not isinstance(value, RubyObject) or value.name != "RPG::Map":
                raise ValueError(f"Arquivo não contém um mapa nativo: {mid}")
            map_hashes[f"Data/Map{mid:03d}.rxdata"] = digest(raw)
        x, y = item.new_game_xy
        spawn = loads(item.produced_map_files[bindings[claim.new_game_key]])
        width, height = spawn.attrs.get("@width"), spawn.attrs.get("@height")
        if any(type(n) is not int for n in (x, y, width, height)) or not (0 <= x < width and 0 <= y < height):
            raise ValueError(f"Ponto inicial fora do mapa: {claim.region}")
        region_rows[claim.region] = {
            "revision": claim.source_revision, "maps": bindings,
            "new_game": [bindings[claim.new_game_key], x, y],
            "map_file_hashes": map_hashes,
        }
        chain.append({"region": claim.region, "base_sha256": digest(prior_raw),
                      "result_sha256": digest(item.result_index)})
        seen_regions.add(claim.region)
        physical.update(reserved)
        prior_raw, prior_index = item.result_index, result
    return {"schema": 1, "channel": channel, "status": "SOURCE_COMPOSITION_ONLY",
            "regions": region_rows, "index_chain": chain, "ready": False}


def publication_bindings(windows: Mapping, android: Mapping) -> dict[str, dict[str, int]]:
    """Give packaging consumers one matching map mapping, not a release approval."""
    if (windows.get("schema") != 1 or android.get("schema") != 1
            or windows.get("channel") != "windows" or android.get("channel") != "android_by_source"
            or any(row.get("status") != "SOURCE_COMPOSITION_ONLY" for row in (windows, android))):
        raise ValueError("Recibos de composição Windows/Android inválidos")
    a, b = windows.get("regions"), android.get("regions")
    if not isinstance(a, dict) or not isinstance(b, dict) or not a or set(a) != set(b) or not set(a) <= REGIONS:
        raise ValueError("As duas plataformas precisam conter as mesmas regiões")
    shared = {}
    occupied: set[int] = set()
    for region, left in a.items():
        right = b[region]
        if not isinstance(left, dict) or not isinstance(right, dict):
            raise ValueError(f"Formato de região incompatível: {region}")
        maps = left.get("maps")
        spawn = left.get("new_game")
        revision = left.get("revision")
        if (not isinstance(maps, dict) or not maps or not isinstance(revision, str)
                or re.fullmatch(r"[0-9a-f]{40}", revision) is None
                or any(not isinstance(key, str) or KEY.fullmatch(key) is None or not valid_map_id(mid)
                       for key, mid in maps.items())
                or len(set(maps.values())) != len(maps) or set(maps.values()) & (occupied | KANTO_PROTECTED)
                or not isinstance(spawn, list) or len(spawn) != 3
                or any(type(n) is not int or n < 0 for n in spawn) or spawn[0] not in maps.values()
                or any(left.get(key) != right.get(key) for key in ("revision", "maps", "new_game"))):
            raise ValueError(f"Windows e Android divergem na identidade de {region}")
        occupied.update(maps.values())
        shared[region] = dict(maps)
    return shared
