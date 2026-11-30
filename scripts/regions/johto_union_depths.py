"""J19.2 optional Union Cave depth route over reviewed native maps only.

Fact references: Johto v1 inventory (R32/R33, 1F/B1F/B2F), project HGSS
reference §§2.2/7.1, and pret/pokeheartgold 1bb969ba758933a0bc319bbf4017ea0a2ffda588
include/constants/maps.h (separate floors). No cartography/data imported.
"""
from __future__ import annotations

import re
from copy import deepcopy
from dataclasses import dataclass

from build_johto_events import event_page
from johto_authored_well import _warp
from johto_jasmine_residence import _map_event
from johto_national_park import Endpoint, _attrs, _floor
from johto_olivine_approach import CONNECTION
from johto_opening import add_event
from johto_radio_occupation import _transfer
from johto_route42_surf import DIRECTIONS, Shore, _graph, _shore, _surface
from server.ruby_marshal import text

NATIVE = {
    "JOHTO_ROUTE_32": (108, 629),
    "JOHTO_ROUTE_33": (109, 630),
    "JOHTO_UNION_CAVE": (110, 631),
    "JOHTO_UNION_CAVE_B1F": (111, 632),
    "JOHTO_UNION_CAVE_B2F": (112, 633),
}
BORDER = ((629, 631), (631, 629), (630, 631), (631, 630))
LOWER = {632, 633}
NAME = re.compile(r"[A-Za-z0-9_. ()-]{1,100}")
PREFIX = "JH_J19_UNION_DEPTHS_"


@dataclass(frozen=True)
class NativeDoor:
    name: str
    eid: int
    trigger: tuple[int, int]
    arrival: tuple[int, int, int]


@dataclass(frozen=True)
class Geometry:
    stairs_1f: Endpoint
    stairs_b1_near: Endpoint
    stairs_b1_far: Endpoint
    stairs_b2: Endpoint
    near: Shore
    far: Shore
    b1_retreat: tuple[int, int]
    upper_rejoin: tuple[int, int]
    upper_rejoin_facing: int
    anchors_1f: tuple[tuple[int, int], ...]
    anchors_b2: tuple[tuple[int, int], ...]
    dry_tags: frozenset[int]
    surf_tags: frozenset[int]


def _check_common(maps, doors):
    if set(doors) != set(BORDER):
        raise ValueError("A passagem comum precisa das quatro portas físicas e certificadas")
    for (source, target), witness in doors.items():
        if (not isinstance(witness, NativeDoor) or not isinstance(witness.name, str) or not NAME.fullmatch(witness.name)
                or type(witness.eid) is not int or witness.eid <= 0):
            raise ValueError("Identifique o evento existente sem presumir posição")
        trigger, goal = _transfer(maps[source], witness.name, target)
        ev = _map_event(maps[source], witness.name).attrs
        if ev["@id"] != witness.eid or (trigger, goal) != (witness.trigger, witness.arrival):
            raise ValueError("A porta nativa efetiva diverge da prova revisada")
    if (doors[(631, 629)].eid == doors[(631, 630)].eid or
            doors[(629, 631)].arrival[:2] == doors[(630, 631)].arrival[:2]):
        raise ValueError("As duas bocas da caverna são distintas")


def _reject_parallel_depths(pbs, maps):
    if len({p.casefold() for p in pbs}) != len(pbs):
        raise ValueError("PBS efetivo ambíguo")
    for path, data in pbs.items():
        if not CONNECTION.fullmatch(path):
            continue
        for row in data.decode("utf-8-sig").splitlines():
            line = row.partition("#")[0].strip()
            if not line:
                continue
            cells = [s.strip() for s in line.split(",")]
            if len(cells) != 6 or not cells[0].isdecimal() or not cells[3].isdecimal():
                raise ValueError("Uma borda nativa é ambígua")
            if {int(cells[0]), int(cells[3])} & LOWER:
                raise ValueError("Uma borda efetiva dos subsolos exige revisão; não remover seus dados")
    for current, room in maps.items():
        for event in _attrs(room)["@events"].values():
            values = event.attrs
            if current in (631, *LOWER) and text(values.get("@name")).startswith(PREFIX):
                raise ValueError("Entradas autorais duplicadas")
            for page in values["@pages"]:
                for command in page.attrs["@list"]:
                    if command.attrs.get("@code") != 201:
                        continue
                    args = command.attrs.get("@parameters", ())
                    ordinary = len(args) == 6 and args[0] == 0 and type(args[1]) is int
                    if ordinary and args[1] in LOWER or current in LOWER or current == 631 and not ordinary:
                        raise ValueError("Transferência existente dos subsolos exige revisão; não sobrescrever")


def _dry(room, surface, tilesets, open_, pads, occupied):
    positions = (*open_, *pads)
    for p in positions:
        _floor(room, tilesets, p)
        if surface.get(p, ("unknown",))[0] != "dry":
            raise ValueError("Escadas e caminhos de volta exigem piso seco")
    if len(set(positions)) != len(positions) or set(open_) & occupied:
        raise ValueError("Pousos ou portas entram em conflito com eventos anteriores")
    seen = _graph(surface, open_[0], {"dry"}, occupied | set(pads))
    if not set(open_) <= seen:
        raise ValueError("A ida e volta anterior deve permanecer conectada a pé")
    for x, y in pads:
        if not any((x - dx, y - dy) in seen and
                   not surface[(x - dx, y - dy)][1] & out and not surface[(x, y)][1] & back
                   for dx, dy, out, back in DIRECTIONS):
            raise ValueError("Uma escada ou saída perdeu acesso de terra")
    return seen


def build(*, source_rows: list[dict], maps: dict[int, object], effective_pbs: dict[str, bytes],
          native_tilesets: list, common: dict[tuple[int, int], NativeDoor], review: Geometry | None) -> dict:
    sealed = {"status": "SEALED_PENDING_UNION_CAVE_REVIEW", "maps": {}, "files": {}, "ready": False}
    if review is None:
        return sealed
    if not isinstance(review, Geometry):
        raise ValueError("A geometria profunda deve ser revisada")
    roles = [(row.get("symbol"), (row.get("source_id"), row.get("destination_id")))
             for row in source_rows if row.get("symbol") in NATIVE]
    if len(roles) != len(NATIVE) or dict(roles) != NATIVE or not set(range(629, 634)) <= set(maps):
        raise ValueError("Apenas os cinco mapas históricos já reconhecidos; nenhum MapID novo")
    _check_common(maps, common)
    _reject_parallel_depths(effective_pbs, maps)
    dry_tags, water_tags = review.dry_tags, review.surf_tags
    if (not dry_tags or not water_tags or not water_tags <= {6, 7}
            or dry_tags & {6, 7, 8, 9, 12} or any(type(n) is not int or n < 0 for n in dry_tags | water_tags)):
        raise ValueError("Revisar separadamente terreno Surf simples e piso seco")
    a, b, c, d = review.stairs_1f, review.stairs_b1_near, review.stairs_b1_far, review.stairs_b2
    if any(not isinstance(e, Endpoint) or e.facing not in (2, 4, 6, 8) for e in (a, b, c, d)) or (
            review.upper_rejoin_facing not in (2, 4, 6, 8) or not review.anchors_1f or not review.anchors_b2):
        raise ValueError("Use escadas, patamares e direções de ida e volta verificadas")
    if not isinstance(review.near, Shore) or not isinstance(review.far, Shore):
        raise ValueError("Informe as duas margens naturais no subsolo")
    occupied, surface = {}, {}
    for mid in range(629, 634):
        occupied[mid] = {(e.attrs["@x"], e.attrs["@y"]) for e in _attrs(maps[mid])["@events"].values()}
        surface[mid] = _surface(maps[mid], native_tilesets, water_tags, dry_tags)
    for outside in (629, 630):
        landing = common[631, outside].arrival[:2]
        door = common[outside, 631].trigger
        _dry(maps[outside], surface[outside], native_tilesets, (landing,), (door,), occupied[outside])
    used = {mid: set(occupied[mid]) for mid in (631, 632, 633)}
    claims = {631: {a.trigger, a.landing, review.upper_rejoin},
              632: {b.trigger, b.landing, c.trigger, c.landing, review.b1_retreat},
              633: {d.trigger, d.landing}}
    if any(len(claims[mid]) != count or claims[mid] & used[mid] for mid, count in ((631, 3), (632, 5), (633, 2))):
        raise ValueError("Não mover ou sobrepor eventos/patamares já existentes")
    one = tuple(common[mid, 631].arrival[:2] for mid in (629, 630))
    old_out = tuple(common[631, mid].trigger for mid in (629, 630))
    _dry(maps[631], surface[631], native_tilesets, (*one, review.upper_rejoin, a.landing, *review.anchors_1f),
         (*old_out, a.trigger), used[631])
    _dry(maps[633], surface[633], native_tilesets, (d.landing, *review.anchors_b2), (d.trigger,), used[633])
    for shore in (review.near, review.far):
        _shore(surface[632], shore, used[632] | claims[632])
    if len({review.near.land, review.near.water, review.far.land, review.far.water}) != 4:
        raise ValueError("Margens distintas precisam de quatro pontos físicos")
    near = _dry(maps[632], surface[632], native_tilesets, (b.landing, review.near.land), (b.trigger,),
                used[632] | {c.trigger, review.b1_retreat})
    far = _dry(maps[632], surface[632], native_tilesets, (c.landing, review.far.land), (c.trigger, review.b1_retreat),
               used[632] | {b.trigger})
    water = _graph(surface[632], review.near.water, {"water"}, used[632])
    if review.far.water not in water:
        raise ValueError("A água precisa ligar as duas margens")
    conservative = {p: q for p, q in surface[632].items() if not (q[0] == "unknown" and q[1] == 15)}
    if (near & far or far & _graph(conservative, review.near.land, {"dry", "unknown"}, set(), exact=False)
            or near & _graph(conservative, review.far.land, {"dry", "unknown"}, set(), exact=False)):
        raise ValueError("O setor profundo tem atalho seco ou incerto, não monte até revisar")
    result = {mid: deepcopy(maps[mid]) for mid in (631, 632, 633)}
    gates = []
    for i, (where, here, dest, other) in enumerate(((631, a, 632, b), (632, c, 633, d))):
        evt = add_event(result[where], PREFIX + f"DOWN{i}", here.trigger,
                        event_page(script=f"BlueJohtoUnionDepths.down({i})", touch=True))
        gates.append([where, evt.attrs["@id"], list(here.trigger), [dest, *other.landing, other.facing]])
        add_event(result[dest], PREFIX + f"UP{i}", other.trigger, _warp(where, here.landing, here.facing))
    add_event(result[632], PREFIX + "FREE_RETREAT", review.b1_retreat,
              _warp(631, review.upper_rejoin, review.upper_rejoin_facing))
    arrivals = []
    for old in (629, 630):
        entry = common[old, 631]
        arrivals.append([old, entry.eid, entry.name, list(entry.trigger), list(entry.arrival)])
    return {"status": "SOURCE_ONLY_UNION_DEPTHS_NOT_INSTALLED", "maps": result, "files": {},
            "runtime": ("JohtoUnionDepths.rb",), "ready": False,
            "pending_registration": {"method": "BlueJohtoUnionDepths.register",
                                     "common": arrivals, "stairs": gates,
                                     "shores": [[list(s.land), list(s.water)] for s in (review.near, review.far)]},
            "preserves_common_terminals": True, "no_new_spawns_loot_or_dark_cave": True}
