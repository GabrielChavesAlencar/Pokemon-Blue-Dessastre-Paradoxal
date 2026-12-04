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


EXPECTED_METHODS = {629: (("Land", 21), ("LandNight", 21)),
                    631: (("Cave", 7),), 632: (("Cave", 7),), 633: (("Cave", 7),)}
SPECIES_SYMBOL = re.compile(r"[A-Z][A-Za-z0-9_]*")


def _scoped_identity(stage_rows):
    wanted_sources = {source for source, _symbol in SOURCE_MAPS.values()}
    wanted_symbols = {symbol for _source, symbol in SOURCE_MAPS.values()}
    if type(stage_rows) is not list or any(type(row) is not dict for row in stage_rows):
        raise ValueError("Identidade de terreno Johto precisa de linhas verificadas")
    seen = {}
    for row in stage_rows:
        mid, source, symbol = (row.get(k) for k in ("destination_id", "source_id", "symbol"))
        if (type(mid) is not int or mid not in SOURCE_MAPS) and (
                type(source) is not int or source not in wanted_sources) and (
                type(symbol) is not str or symbol not in wanted_symbols):
            continue
        if (type(mid) is not int or mid not in SOURCE_MAPS or type(source) is not int
                or type(symbol) is not str or (source, symbol) != SOURCE_MAPS[mid] or mid in seen):
            raise ValueError("Identidade de encontro Johto duplicada, cruzada ou ambígua")
        seen[mid] = (source, symbol)
    if seen != SOURCE_MAPS:
        raise ValueError("IDs legados não correspondem à Rota 32 e Union Cave; nenhum PBS novo aplicado")


def _check_table(mid, tables):
    if type(tables) is not tuple or len(tables) != len(EXPECTED_METHODS[mid]):
        raise ValueError(f"Métodos de encontros Johto inesperados: {mid}")
    for row, expected in zip(tables, EXPECTED_METHODS[mid], strict=True):
        if type(row) is not tuple or len(row) != 3:
            raise ValueError(f"Método de encontro Johto malformado: {mid}")
        method, chance, slots = row
        if (type(method) is not str or type(chance) is not int or (method, chance) != expected
                or type(slots) is not tuple or not slots):
            raise ValueError(f"Método ou chance de encontro não pertence ao escopo Johto: {mid}")
        species, total = set(), 0
        for slot in slots:
            if type(slot) is not tuple or len(slot) != 4:
                raise ValueError(f"Espécie de encontro malformada: {mid} {method}")
            weight, key, low, high = slot
            if (any(type(n) is not int for n in (weight, low, high))
                    or not 1 <= weight <= 100 or not 1 <= low <= high <= 100
                    or type(key) is not str or not SPECIES_SYMBOL.fullmatch(key)
                    or key.casefold() in species):
                raise ValueError(f"Espécie, nível ou peso inválido/duplicado: {mid} {method}")
            species.add(key.casefold())
            total += weight
        if total != 100:
            raise ValueError(f"Pesos de encontro Johto não somam 100: {mid} {method}")


def build(stage_rows: list[dict], overlay: dict[str, bytes], native: dict[str, bytes], pbs_headers) -> bytes:
    if set(TABLES) != set(SOURCE_MAPS) or set(TABLES) != set(EXPECTED_METHODS):
        raise ValueError("O catálogo Johto não corresponde aos quatro mapas aprovados")
    _scoped_identity(stage_rows)
    for mid, tables in TABLES.items():
        _check_table(mid, tables)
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
        for method, frequency, rows in tables:
            lines.append(f"{method},{frequency}")
            lines.extend(f"    {weight},{species},{low},{high}" for weight, species, low, high in rows)
    return ("\n".join(lines) + "\n").encode("utf-8")
