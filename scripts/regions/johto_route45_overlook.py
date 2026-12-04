"""J19.4 original short foot spur on reviewed R45, off the existing R45/R46 path.

Cliff Cave has no confirmed standalone map/return in the project v1
catalog. This independent fallback does not alias another cave or open a
second connection. The optional spur uses only reviewed local native tiles
and returns through its sole dry walking mouth.
"""
from __future__ import annotations

import hashlib
import struct
from copy import deepcopy
from dataclasses import dataclass

from build_johto_elm_lab_v1 import table_values
from johto_authored_well import PROTECTED
from johto_blackthorn_approach import CITY, CAVE, PREFIX, R45, R46, SOURCE
from johto_blackthorn_stage_ownership import HASH, KANTO_PUBLISHED, SCOPE
from johto_national_park import _attrs, _floor
from johto_route42_surf import DIRECTIONS, _graph, _surface
from johto_whirl_island_guard import _event, _exact_transfer
from server.ruby_marshal import RubyData
from stage import serialize


@dataclass(frozen=True)
class Review:
    # Coordinates must come from the authorized effective R45 map. This
    # module supplies no default coordinates, new map number, or edit file.
    join: tuple[int, int]
    overlook: tuple[int, int]
    footprint: frozenset[tuple[int, int]]
    reviewed_blocked_chips: frozenset[int]
    reviewed_dry_tags: frozenset[int]


def _event_script(room, index, script_id, coordinates):
    actor = _event(room, PREFIX + f"GO{index}", script_id).attrs
    pages = actor["@pages"]
    if (actor["@x"], actor["@y"]) != tuple(coordinates) or len(pages) != 1:
        raise ValueError("O gatilho anterior não coincide com o piso físico")
    page = pages[0].attrs
    condition = page["@condition"].attrs
    ops = [command.attrs for command in page["@list"]]
    if (page.get("@trigger") != 1
            or any(condition.get(key) for key in (
                "@switch1_valid", "@switch2_valid", "@variable_valid", "@self_switch_valid"))
            or [op.get("@code") for op in ops] != [355, 0]
            or ops[0].get("@parameters") != [f"BlueJohtoBlackthornApproach.enter({index})".encode("ascii")]):
        raise ValueError("Preserve a ida física e as condições nativas anteriores")


def _corridor(approach, stage_rows):
    ids = approach.get("logical_ids", {})
    if (approach.get("ready") is not False or approach.get("preserves_ice_west_and_legacy") is not True
            or approach.get("no_waterfall_or_clair") is not True or
            not {CITY, R45, R46} <= set(ids) or not {R45, R46} <= set(approach.get("side_routes", ()))):
        raise ValueError("Preserve a composição isolada de Blackthorn, R45 e R46")
    wanted = {role: ids[role] for role in (CITY, R45, R46)}
    if (len(set(wanted.values())) != len(wanted)
            or any(type(mid) is not int or not 1 <= mid <= 999 for mid in wanted.values())
            or (CAVE in ids and ids[CAVE] in wanted.values())):
        raise ValueError("Não reutilizar MapIDs de Kanto/Dark Cave ou mapas sem identidade")
    actual = [(row.get("symbol"), (row.get("source_id"), row.get("destination_id")))
              for row in stage_rows if row.get("symbol") in wanted]
    if len(actual) != len(wanted) or dict(actual) != {role: (SOURCE[role], id_) for role, id_ in wanted.items()}:
        raise ValueError("Use as identidades regionais anteriormente aprovadas no estágio")
    plan = approach.get("pending_registration", {})
    rows = plan.get("links", ())
    if plan.get("method") != "BlueJohtoBlackthornApproach.register" or len(rows) not in (4, 5):
        raise ValueError("Faltam as duas ligações físicas anteriores, saídas e condições J16")
    city, route45, route46 = (approach["maps"][wanted[role]] for role in (CITY, R45, R46))
    arrivals, gates = set(), set()
    for index, src, dst, orig, dest in (
            (2, CITY, R45, city, route45), (3, R45, R46, route45, route46)):
        source, actor, trigger, target = rows[index]
        if source != wanted[src] or len(target) != 4 or target[0] != wanted[dst]:
            raise ValueError("Uma ida anterior mudou a identidade regional")
        _event_script(orig, index, actor, trigger)
        native = _event(dest, PREFIX + f"BACK{index}")
        args = native.attrs["@pages"][0].attrs["@list"][0].attrs.get("@parameters", ())
        if len(args) != 6 or args[:2] != [0, wanted[src]]:
            raise ValueError("A saída correspondente não volta ao setor original")
        back_at = _exact_transfer(dest, PREFIX + f"BACK{index}", tuple(args[1:5]))
        arrivals.add(tuple(target[1:3] if index == 2 else args[2:4]))
        gates.add(back_at if index == 2 else tuple(trigger))
    if len(arrivals) != 2 or len(gates) != 2 or arrivals & gates:
        raise ValueError("A entrada, a travessia e as saídas anteriores de R45 precisam continuar distintas")
    return wanted[R45], route45, arrivals, gates


def _verified_detached_copies(approach, stage_rows):
    """Consume, but never bypass, the preceding J16 detached ownership proof."""
    ids = approach["logical_ids"]
    roles = (CITY, R45, R46, *((CAVE,) if CAVE in ids else ()))
    values = [ids[role] for role in roles]
    if (any(type(mid) is not int or not 1 <= mid <= 999 or mid in KANTO_PUBLISHED for mid in values)
            or len(set(values)) != len(values) or ids[CITY] in PROTECTED):
        raise ValueError("O mirante não pode tomar a identidade de Kanto ou Blackthorn")
    expected = {role: ids[role] for role in roles if ids[role] in PROTECTED}
    plan = approach["pending_registration"]
    token = plan.get("isolated_review")
    if not expected:
        if token is not None or plan.get("needs_reviewed_isolated_root"):
            raise ValueError("Prova isolada incompatível com o corredor atual")
        return []
    if (type(token) is not dict or set(token) != {"scope", "copies"} or token["scope"] != SCOPE
            or plan.get("needs_reviewed_isolated_root") is not True
            or type(token["copies"]) is not list or len(token["copies"]) != len(expected)):
        raise ValueError("Exige a prova isolada anterior de posse física")
    seen = set()
    for row in token["copies"]:
        if (type(row) is not list or len(row) != 3 or type(row[0]) is not str
                or row[0] not in expected or row[0] in seen or type(row[1]) is not int
                or row[1] != expected[row[0]] or type(row[2]) is not str or not HASH.fullmatch(row[2])):
            raise ValueError("Prova isolada de mapa ambígua")
        role, mid, digest = row
        seen.add(role)
        evidence = [r for r in stage_rows if r.get("symbol") == role
                    or r.get("source_id") == SOURCE[role] or r.get("destination_id") == mid]
        maps = approach["maps"]
        if (len(evidence) != 1 or tuple(evidence[0].get(k) for k in ("symbol", "source_id", "destination_id"))
                != (role, SOURCE[role], mid) or mid not in maps
                or hashlib.sha256(serialize(maps[mid])).hexdigest() != digest):
            raise ValueError("Os bytes ou a identidade física da cópia J16 mudaram")
    return token["copies"]


def _overlook_data(room, tilesets, review, arrivals, gates):
    data = _attrs(room)
    width, height = data["@width"], data["@height"]
    _floor(room, tilesets, review.join)
    surface = _surface(room, tilesets, frozenset(), review.reviewed_dry_tags)
    tile = tilesets[data["@tileset_id"]].attrs
    size, old = table_values(data["@data"].data, 3)
    if size != (width, height, 3):
        raise ValueError("A planta nativa diverge da tabela de camadas")
    _, passages = table_values(tile["@passages"].data, 1)
    _, priorities = table_values(tile["@priorities"].data, 1)
    _, tags = table_values(tile["@terrain_tags"].data, 1)

    def stack(x, y):
        return tuple(old[x + width * (y + height * z)] for z in range(3))

    def simple(chip):
        return 0 < chip < min(len(passages), len(priorities), len(tags)) and priorities[chip] == 0

    def solid(point):
        x, y = point
        if not (0 <= x < width and 0 <= y < height):
            return False
        chip, mid, upper = stack(x, y)
        return (simple(chip) and chip in review.reviewed_blocked_chips
                and not mid and not upper and (passages[chip] & 15) == 15
                and tags[chip] in (review.reviewed_dry_tags | {0}))

    fx, fy = review.join
    floor, mid, upper = stack(fx, fy)
    if (not simple(floor) or mid or upper or passages[floor] & 15
            or tags[floor] not in review.reviewed_dry_tags or floor in review.reviewed_blocked_chips):
        raise ValueError("Reaproveite somente o tile simples de chão seco já usado na própria R45")
    used = {(a.attrs["@x"], a.attrs["@y"]) for a in data["@events"].values()}
    if (review.join in used or any(surface.get(p, ("unknown",))[0] != "dry" or p in used for p in arrivals)
            or any(surface.get(p, ("unknown",))[0] != "dry" for p in gates)):
        raise ValueError("Preserve as chegadas e portas anteriores com geometria seca")
    if not any(review.join in _graph(surface, a, {"dry"}, used) for a in arrivals):
        raise ValueError("O único ponto do mirante precisa pertencer à rota física já acessada")
    for point in review.footprint:
        x, y = point
        if not (0 < x < width - 1 and 0 < y < height - 1) or not solid(point):
            raise ValueError("O novo trecho só pode ocupar um recorte interior de rocha simples e revisada")
    halo = {(x + dx, y + dy) for x, y in review.footprint for dx, dy, _, _ in DIRECTIONS}
    if (review.footprint | halo) & (used | arrivals):
        raise ValueError("O trecho não pode tocar outra saída, chegada ou evento existente")
    if review.join not in halo or any(not solid(p) for p in halo - review.footprint - {review.join}):
        raise ValueError("Somente uma boca: todo resto deve ser rocha nativa, não terreno desconhecido")
    new_table = bytearray(data["@data"].data)
    for x, y in review.footprint:
        struct.pack_into("<H", new_table, 20 + 2 * (x + width * y), floor)
    out = deepcopy(room)
    _attrs(out)["@data"] = RubyData("Table", bytes(new_table))
    carved = _surface(out, tilesets, frozenset(), review.reviewed_dry_tags)
    visited = _graph(carved, review.join, {"dry"}, used | (set(carved) - review.footprint - {review.join}))
    if visited != {review.join} | review.footprint or review.overlook not in visited:
        raise ValueError("O mirante e cada célula do ramal exigem ida e volta real a pé")
    return out


def build(*, blackthorn_approach: dict, stage_rows: list[dict], native_tilesets: list,
          review: Review | None) -> dict:
    sealed = {"status": "SEALED_PENDING_ROUTE45_SPUR_GEOMETRY", "maps": {}, "files": {}, "ready": False}
    if review is None:
        return sealed
    if (not isinstance(review, Review) or not isinstance(review.footprint, frozenset)
            or not 3 <= len(review.footprint) <= 16 or review.join in review.footprint
            or any(not isinstance(p, tuple) or len(p) != 2 or any(type(n) is not int for n in p)
                   for p in (review.join, review.overlook, *review.footprint))
            or review.overlook not in review.footprint
            or abs(review.join[0] - review.overlook[0]) + abs(review.join[1] - review.overlook[1]) < 3
            or not review.reviewed_dry_tags or review.reviewed_dry_tags & {6, 7, 8, 9, 12}
            or not review.reviewed_blocked_chips
            or any(type(n) is not int or n <= 0 for n in review.reviewed_blocked_chips)
            or any(type(n) is not int or n < 0 for n in review.reviewed_dry_tags)):
        raise ValueError("Um pequeno mirante exige desenho real, chão e rochas nativas aprovadas")
    mid, room, arrivals, gates = _corridor(blackthorn_approach, stage_rows)
    copies = _verified_detached_copies(blackthorn_approach, stage_rows)
    revised = _overlook_data(room, native_tilesets, review, arrivals, gates)
    result = {"status": "SOURCE_ONLY_ROUTE45_SPUR_NOT_INSTALLED", "ready": False, "files": {},
              "maps": {mid: revised}, "no_warps_events_or_other_routes_added": True}
    if copies:
        registration = deepcopy(blackthorn_approach["pending_registration"])
        registration["isolated_review"]["copies"] = [
            [role, old_mid, hashlib.sha256(serialize(revised)).hexdigest() if old_mid == mid else digest]
            for role, old_mid, digest in copies
        ]
        # The caller still must stage all these copies under an independently
        # reviewed detached root. Do not register this as a live game map.
        result["pending_registration"] = registration
    return result
