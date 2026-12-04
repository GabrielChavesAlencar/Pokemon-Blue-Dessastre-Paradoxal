"""Johto J16/J19 typed identities from the reviewed MapID Lab author ledger.

Source-only. Reads the pinned JSON, never opens/edits game files, and cannot
directly feed a legacy <=999 builder or grant runtime access.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import hashlib
import json
from pathlib import Path
import re

LEDGER_SHA256 = "d485fd0965d0d016882d40af522de167bd28a6e9c4976861440409ea788ca1a4"
LEDGER_COMMIT = "5e2618daf3cdaf729ef1b6666cb4ee3d01c15fdf"
AUTHOR_SHA256 = "0ec75515960c8ce8a5b415afb6698ceb3ad141448f0196f8659c3bcf6e436db2"
ARCHIVE_INVENTORY_RUN = 46874283069
JOHTO_MAPID_RANGE = range(1000, 2000)
AUTHOR_KEY_EXCEPTIONS = {83: "johto:goldenrod", 113: "johto:route_34"}
SHA256 = re.compile(r"[a-f0-9]{64}")
# Identity of the authorized source asset, never a new map assignment.
SOURCE_ROLES = (
    ("JOHTO_ROUTE_31", 106, "Route 31"),
    ("JOHTO_DARK_CAVE_WEST", 107, "Dark Cave West"),
    ("JOHTO_ROUTE_44", 133, "Route 44"),
    ("JOHTO_ICE_PATH", 134, "Ice Path"),
    ("JOHTO_ICE_PATH_B1F", 135, "Ice Path B1F"),
    ("JOHTO_ICE_PATH_B2F", 136, "Ice Path B2F"),
    ("JOHTO_ICE_PATH_B3F", 137, "Ice Path B3F"),
    ("JOHTO_BLACKTHORN_CITY", 88, "Blackthorn City"),
    ("JOHTO_ROUTE_45", 138, "Route 45"),
    ("JOHTO_DARK_CAVE_EAST", 139, "Dark Cave East"),
    ("JOHTO_ROUTE_46", 140, "Route 46"),
)


@dataclass(frozen=True)
class JohtoMapBinding:
    role: str
    source_id: int
    stable_key: str
    map_id: int
    source_sha256: str
    source_tileset: int

    @property
    def map_file(self) -> str:
        return f"Data/Map{self.map_id:03d}.rxdata"


def _unique_object(pairs):
    data = {}
    for key, val in pairs:
        if key in data:
            raise ValueError("Chave repetida no registro MapID de Johto")
        data[key] = val
    return data


def _project(payload: object) -> tuple[JohtoMapBinding, ...]:
    if (type(payload) is not dict or set(payload) != {
            "schema", "inventory_run", "author_sha256", "maps", "legacy_aliases"}
            or payload["schema"] != "blue-mapid-johto-author-candidate-v1"
            or type(payload["inventory_run"]) is not int or payload["inventory_run"] != ARCHIVE_INVENTORY_RUN
            or payload["author_sha256"] != AUTHOR_SHA256 or payload["legacy_aliases"] != []
            or type(payload["maps"]) is not list or len(payload["maps"]) != 74):
        raise ValueError("Exige o inventário Johto autoral aprovado, sem aliases legados")

    source, keys, ids = {}, set(), set()
    for row in payload["maps"]:
        if type(row) is not dict or set(row) != {"source_id", "id", "key", "title", "sha256", "tileset"}:
            raise ValueError("Linha de registro MapID de Johto não tipada")
        old, new, key, tileset = (row[n] for n in ("source_id", "id", "key", "tileset"))
        digest = row["sha256"]
        if (type(old) is not int or not 1 <= old <= 999
                or type(new) is not int or new not in JOHTO_MAPID_RANGE
                or type(key) is not str or key != AUTHOR_KEY_EXCEPTIONS.get(old, f"johto:author:map_{old:03d}")
                or type(tileset) is not int or tileset <= 0 or type(row["title"]) is not str
                or not row["title"].strip() or type(digest) is not str or not SHA256.fullmatch(digest)):
            raise ValueError("Mapa fora de Johto ou sem identidade física de origem validável")
        if old in source or key in keys or new in ids:
            raise ValueError("Identidade, source ID ou MapID de Johto em colisão")
        source[old] = row
        keys.add(key)
        ids.add(new)

    output = []
    for role, old, title in SOURCE_ROLES:
        row = source.get(old)
        if row is None or row["title"] != title:
            raise ValueError(f"A fonte não identifica exatamente {role}")
        output.append(JohtoMapBinding(role, old, row["key"], row["id"], row["sha256"], row["tileset"]))
    return tuple(output)


def bindings_from_reviewed_ledger(raw: bytes) -> tuple[JohtoMapBinding, ...]:
    if type(raw) is not bytes or len(raw) > 64 * 1024 or hashlib.sha256(raw).hexdigest() != LEDGER_SHA256:
        raise ValueError("Bytes do registro MapID diferem da revisão Johto aprovada")
    return _project(json.loads(raw, object_pairs_hook=_unique_object))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", required=True, type=Path)
    args = parser.parse_args()
    try:
        with args.candidate.open("rb") as f:
            raw = f.read(64 * 1024 + 1)
        result = bindings_from_reviewed_ledger(raw)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")
    print(json.dumps({
        "status": "JOHTO_J16_J19_MAPID_IDENTITIES_ONLY",
        "ledger_commit": LEDGER_COMMIT,
        "ledger_sha256": LEDGER_SHA256,
        "bindings": [asdict(row) | {"map_file": row.map_file} for row in result],
        "can_install": False,
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
