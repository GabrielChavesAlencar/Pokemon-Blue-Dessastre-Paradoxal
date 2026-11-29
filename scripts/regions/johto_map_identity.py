"""Johto preview-v1 identity receipt, separate from global MapID ownership.

The contemporary preview uses a fixed one-to-one layout. This records the
logical/physical relationship so migration tooling need not infer identity
from a filename. It does not allocate or approve a different layout.
"""
from __future__ import annotations

import re

FORMAT = "blue-johto-map-identity-v1"
LAYOUT = "legacy_preview_v1_identity"
KEY = re.compile(r"JOHTO_[A-Z0-9_]{1,80}")


def synthetic_key(mid: int) -> str:
    return f"JOHTO_PREVIEW_MAP_{mid:03d}"


def make_preview_identity(
    input_rows: list[dict], archived_ids: frozenset[int], preview_ids: frozenset[int],
) -> dict:
    by_id = {row["destination_id"]: row for row in input_rows}
    if len(by_id) != len(input_rows) or set(by_id) != archived_ids:
        raise ValueError("Identidade do pacote não corresponde aos mapas históricos")
    bindings = []
    for mid in sorted(preview_ids):
        source = by_id.get(mid)
        row = {"legacy_id": mid, "physical_id": mid,
               "key": source.get("symbol") if source is not None else synthetic_key(mid),
               "source_id": source.get("source_id") if source is not None else None,
               "origin": "offline12" if source is not None else "preview_authored"}
        bindings.append(row)
    identity = {"format": FORMAT, "layout": LAYOUT, "bindings": bindings}
    check_preview_identity(identity, archived_ids, preview_ids)
    return identity


def check_preview_identity(
    identity: object, archived_ids: frozenset[int], preview_ids: frozenset[int],
) -> PositionMap:
    """Read an explicit identity; reject partial, reassigned and ambiguous rows."""
    if not isinstance(identity, dict) or identity.get("format") != FORMAT or identity.get("layout") != LAYOUT:
        raise ValueError("Formato de identidade Johto desconhecido")
    rows = identity.get("bindings")
    if not isinstance(rows, list) or len(rows) != len(preview_ids):
        raise ValueError("Lista de identidade de Johto incompleta")
    seen_ids, seen_keys = set(), set()
    legacy_to_physical = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Entrada de identidade Johto inválida")
        legacy, physical = row.get("legacy_id"), row.get("physical_id")
        key, origin, source = row.get("key"), row.get("origin"), row.get("source_id")
        if (type(legacy) is not int or type(physical) is not int or legacy != physical
                or legacy not in preview_ids or legacy in seen_ids or not 1 <= physical <= 999
                or not isinstance(key, str) or KEY.fullmatch(key) is None or key in seen_keys):
            raise ValueError("Identidade Johto desconhecida, duplicada ou realocada")
        if legacy in archived_ids:
            if origin != "offline12" or (source is not None and (type(source) is not int or source < 0)):
                raise ValueError("Origem OFFLINE12 divergente na identidade Johto")
        elif origin != "preview_authored" or source is not None or key != synthetic_key(legacy):
            raise ValueError("Origem editorial divergente na identidade Johto")
        seen_ids.add(legacy)
        seen_keys.add(key)
        legacy_to_physical[legacy] = physical
    if seen_ids != preview_ids:
        raise ValueError("Identidade Johto não cobre a prévia")
    return legacy_to_physical


PositionMap = dict[int, int]


def receipt_identity(
    report: dict, archived_ids: frozenset[int], preview_ids: frozenset[int],
) -> PositionMap:
    """Read new receipts or retain implicit 1:1 semantics for untouched v1."""
    if "map_identity" in report:
        return check_preview_identity(report["map_identity"], archived_ids, preview_ids)
    if report.get("map_ids") != sorted(preview_ids):
        raise ValueError("Recibo anterior não contém os IDs legados de Johto")
    return {mid: mid for mid in sorted(preview_ids)}
