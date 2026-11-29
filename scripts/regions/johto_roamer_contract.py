"""Seal explicit, already reviewed native Raikou/Entei bindings (source only)."""
from __future__ import annotations

SPECIES = ("RAIKOU", "ENTEI")
RESET_BUG = "essentials_255_inverted_reset"
CONTRACT_SOURCE = "JohtoRoamersBindings.rb"


def _literal(graph):
    return "{" + ",".join(f"{src}=>[{','.join(map(str, group))}]"
                          for src, group in sorted(graph.items())) + "}"


def build(*, approved: dict[str, dict], native_rows: list,
          approved_switches: frozenset[int], reviewed_johto_routes: frozenset[int],
          local_engine_reset_evidence: str | None = None) -> dict:
    """Return Ruby source for an explicitly reviewed native settings export.

    No slot, MapID, switch, adjacency, spawn level, or engine bug is inferred.
    Each entry must already exist in its stable native slot. The caller
    supplies the exact settings export and ownership review; neither this
    function nor the generated preparation call activates either roamer.
    """
    if set(approved) != set(SPECIES):
        raise ValueError("Somente Raikou e Entei fazem parte dos roamers da Torre Queimada")
    if local_engine_reset_evidence not in (None, RESET_BUG):
        raise ValueError("A correção de reset precisa da variante #255 explicitamente revisada")
    if not isinstance(native_rows, list):
        raise ValueError("Forneça o registro nativo ordenado sem reordenar slots")
    if any(type(mid) is not int or not 1 <= mid <= 999 for mid in reviewed_johto_routes):
        raise ValueError("Use somente MapIDs revisados de Johto no registro")
    result = []
    seen_slots, seen_switches = set(), set()
    for creature in SPECIES:
        item = approved[creature]
        if not isinstance(item, dict) or set(item) != {"slot", "switch", "level", "areas"}:
            raise ValueError("Cada feral precisa de binding completo de slot, switch, nível e rotas")
        slot, switch, level, areas = (item[x] for x in ("slot", "switch", "level", "areas"))
        if (type(slot) is not int or not 0 <= slot < len(native_rows) or slot in seen_slots
                or type(switch) is not int or switch <= 0 or switch not in approved_switches
                or switch in seen_switches or type(level) is not int or not 1 <= level <= 100):
            raise ValueError("Slot, switch ou nível não confirmado: " + creature)
        if (not isinstance(areas, dict) or len(areas) < 2 or not set(areas) <= reviewed_johto_routes
                or any(type(src) is not int or not isinstance(route, (list, tuple)) or not route
                       or len(route) != len(set(route)) or src in route
                       or any(type(dst) is not int or dst not in areas for dst in route)
                       for src, route in areas.items())):
            raise ValueError("Rotas precisam de uma malha local e fechada, já revisada")
        native = native_rows[slot]
        if (not isinstance(native, (list, tuple)) or len(native) < 6
                or tuple(native[:4]) != (creature, level, switch, 1)
                or not isinstance(native[5], dict)
                or any(not isinstance(route, (list, tuple)) for route in native[5].values())
                or {src: tuple(path) for src, path in native[5].items()} !=
                   {src: tuple(path) for src, path in areas.items()}):
            raise ValueError("A assinatura exata do slot não corresponde ao jogo: " + creature)
        # In particular, refuse the stock/native Entei row unless ownership
        # and its region-specific adjacency have been individually resolved.
        if any(i != slot and isinstance(row, (list, tuple)) and len(row) >= 3 and
               (row[0] == creature or row[2] == switch) for i, row in enumerate(native_rows)):
            raise ValueError("Espécie ou switch já pertence a outro slot nativo: " + creature)
        seen_slots.add(slot)
        seen_switches.add(switch)
        fields = f"slot: {slot}, switch: {switch}, level: {level}, areas: {_literal(areas)}"
        result.append(f"  {creature}: {{{fields}}}")
    mode = 'nil' if local_engine_reset_evidence is None else ':' + RESET_BUG
    source = ("# Reviewed bindings only; no game switch is touched while loading this file.\n"
              "BlueJohtoRoamers.prepare({\n" + ",\n".join(result) + f"\n}}, {mode})\n")
    return {"runtime_sources": ("JohtoRoamers.rb", CONTRACT_SOURCE),
            "generated": {CONTRACT_SOURCE: source.encode("utf-8")}}
