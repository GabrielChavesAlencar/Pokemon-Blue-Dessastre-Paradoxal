"""Own Blue encounter content for existing Route 32 and Union Cave maps.

Species choices follow JOHTO_DETONADO_HEARTGOLD_SOULSILVER_REFERENCIA_ORGANIZADA;
rates and level bands are original Blue defaults, not copied HGSS tables.
The shared Blue engine retains its normal dynamic scaling. No layouts,
binary game assets, or external source files are included.
"""
from __future__ import annotations

import re

DESTINATION = "PBS/encounters_johto_azalea_corridor.txt"
SOURCE_MAPS = {
    629: (108, "JOHTO_ROUTE_32"),
    631: (110, "JOHTO_UNION_CAVE"),
    632: (111, "JOHTO_UNION_CAVE_B1F"),
    633: (112, "JOHTO_UNION_CAVE_B2F"),
}

# Per species: weight, species, minimum level and maximum level.
# Habitat-specific methods remain independent; base land still supplies
# mornings/days and night adds Wooper without changing the base table.
TABLES = {
    629: (
        ("Land", 21, ((35, "MAREEP", 6, 8), (40, "HOPPIP", 6, 8), (25, "EKANS", 6, 8))),
        ("LandNight", 21, ((40, "WOOPER", 6, 8), (35, "MAREEP", 6, 8), (25, "EKANS", 6, 8))),
    ),
    631: (
        ("Cave", 7, ((35, "ZUBAT", 6, 8), (30, "GEODUDE", 6, 8),
                     (25, "SANDSHREW", 6, 8), (10, "ONIX", 7, 9))),
    ),
    632: (
        ("Cave", 7, ((30, "ZUBAT", 8, 10), (35, "GEODUDE", 8, 10),
                     (25, "SANDSHREW", 8, 10), (10, "ONIX", 9, 11))),
    ),
    633: (
        ("Cave", 7, ((25, "ZUBAT", 10, 12), (35, "GEODUDE", 10, 12),
                     (25, "SANDSHREW", 10, 12), (15, "ONIX", 11, 13))),
    ),
}

PBS_ENCOUNTERS = re.compile(r"PBS/encounters(?:_.*)?\.txt", re.I)


def build(stage_rows: list[dict], overlay: dict[str, bytes], native: dict[str, bytes], pbs_headers) -> bytes:
    identity = {row.get("destination_id"): (row.get("source_id"), row.get("symbol"))
                for row in stage_rows}
    if set(TABLES) != set(SOURCE_MAPS) or any(identity.get(mid) != identity_key
                                              for mid, identity_key in SOURCE_MAPS.items()):
        raise ValueError("IDs legados não correspondem à Rota 32 e Union Cave; nenhum PBS novo aplicado")
    for group in (native, overlay):
        for name, blob in group.items():
            if not PBS_ENCOUNTERS.fullmatch(name):
                continue
            if name.casefold() == DESTINATION.casefold():
                raise ValueError("Arquivo PBS do corredor de Azalea já existe")
            overlaps = pbs_headers(blob, "encounters") & set(TABLES)
            if overlaps:
                raise ValueError(f"Encontros de Johto já registrados em {name}: {sorted(overlaps)}")
    lines = ["# Encontros autorais Blue; tabelas limitadas à Rota 32 e Union Cave."]
    for mid, tables in TABLES.items():
        lines.append(f"[{mid}]")
        methods = set()
        for method, frequency, rows in tables:
            if (method in methods or not 1 <= frequency <= 100
                    or sum(x[0] for x in rows) != 100
                    or any(not (0 < weight <= 100 and 1 <= lo <= hi <= 100)
                           for weight, _, lo, hi in rows)):
                raise ValueError(f"Tabela de encontros Blue inválida: {mid} {method}")
            methods.add(method)
            lines.append(f"{method},{frequency}")
            lines.extend(f"    {weight},{species},{low},{high}" for weight, species, low, high in rows)
    return ("\n".join(lines) + "\n").encode("utf-8")
