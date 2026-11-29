"""Stage native Route 42 Surf geography without a warp substituting for water."""
from __future__ import annotations

import re
from collections import deque
from copy import deepcopy
from dataclasses import dataclass

from build_johto_elm_lab_v1 import table_values
from johto_authored_well import _warp
from johto_ecruteak_approach import CITY, PINNED as CITY_IDS, _named_commands
from johto_morty_gym import PREFIX as GYM_PREFIX, SYMBOL as GYM_SYMBOL
from johto_national_park import Endpoint, _attrs, _floor
from johto_opening import add_event
from server.ruby_marshal import RubyObject, text

ROUTE42 = "JOHTO_ROUTE_42"
PINNED = {CITY: CITY_IDS[CITY], ROUTE42: (127, 648)}
PREFIX = "JH_ECRUTEAK_R42_"
FILE = re.compile(r"PBS/map_connections(?:_[^/]+)?\.txt", re.I)
DIRECTIONS = ((0, 1, 1, 8), (-1, 0, 2, 4), (1, 0, 4, 2), (0, -1, 8, 1))


@dataclass(frozen=True)
class Shore:
    land: tuple[int, int]
    water: tuple[int, int]


def _reject_border(files, a, b):
    for name, blob in files.items():
        if not FILE.fullmatch(name):
            continue
        for line in blob.decode("utf-8-sig").splitlines():
            columns = [x.strip() for x in line.split("#", 1)[0].split(",")]
            if len(columns) == 6 and columns[0].isdecimal() and columns[3].isdecimal():
                if {int(columns[0]), int(columns[3])} == {a, b}:
                    raise ValueError("A borda Ecruteak–Rota 42 existente precisa de revisão, sem sobrescrita")


def _event_positions(room):
    positions = set()
    for evt in _attrs(room)["@events"].values():
        if text(evt.attrs.get("@name")).startswith(PREFIX):
            raise ValueError("A ligação com a Rota 42 já foi montada")
        positions.add((evt.attrs["@x"], evt.attrs["@y"]))
    return positions


def _surface(room, tilesets, water_tags, dry_tags):
    attrs = _attrs(room)
    w, h, tid = attrs["@width"], attrs["@height"], attrs["@tileset_id"]
    if type(tid) is not int or not 0 < tid < len(tilesets) or not 1 <= w * h <= 250_000:
        raise ValueError("Geometria ou tileset de Rota 42 fora do escopo")
    tile = tilesets[tid]
    if not isinstance(tile, RubyObject) or tile.name != "RPG::Tileset":
        raise ValueError("A Rota 42 requer o tileset nativo revisado")
    shape, grid = table_values(attrs["@data"].data, 3)
    if shape != (w, h, 3):
        raise ValueError("A geometria de Rota 42 não corresponde à sua tabela")
    _, passages = table_values(tile.attrs["@passages"].data, 1)
    _, tags = table_values(tile.attrs["@terrain_tags"].data, 1)
    _, priorities = table_values(tile.attrs["@priorities"].data, 1)
    result = {}
    for y in range(h):
        for x in range(w):
            stack = [grid[x + w * (y + h * z)] for z in range(3)]
            if not stack[0]:
                continue
            if any(chip >= min(len(passages), len(tags), len(priorities)) for chip in stack if chip):
                raise ValueError("Há um tile sem metadados físicos de Rota 42")
            nonzero = [chip for chip in stack if chip]
            native_tags = {tags[chip] for chip in nonzero if tags[chip]}
            # A reviewed simple native tile takes precedence from the
            # visible layer. Mixed terrain remains explicitly ambiguous.
            mask = passages[nonzero[-1]] & 15
            if len(native_tags) > 1 or any(priorities[chip] for chip in nonzero):
                # Unknown/overlaid cells are never accepted as Surf water.
                # Treat them conservatively as potential dry shortcuts.
                kind = "unknown"
            else:
                tag = next(iter(native_tags), 0)
                kind = "water" if tag in water_tags else ("dry" if tag in dry_tags else "unknown")
            # Native playerPassable permits reviewed surfable water once
            # actually surfing, even when the walking passage is blocked.
            # The caller must exclude waterfalls/whirlpools/other special
            # surfaces from reviewed_surf_tags.
            result[(x, y)] = kind, (0 if kind == "water" else mask)
    return result


def _graph(surface, start, accept, blocked=frozenset(), exact=True):
    queue, seen = deque((start,)), {start}
    while queue:
        point = queue.popleft()
        kind, mask = surface[point]
        for dx, dy, out, back in DIRECTIONS:
            next_point = point[0] + dx, point[1] + dy
            info = surface.get(next_point)
            if not info or next_point in seen or next_point in blocked or info[0] not in accept:
                continue
            next_kind, next_mask = info
            src_mask = 0 if not exact and kind == "unknown" else mask
            dst_mask = 0 if not exact and next_kind == "unknown" else next_mask
            if src_mask & out or dst_mask & back:
                continue
            seen.add(next_point)
            queue.append(next_point)
    return seen


def _shore(surface, shore, occupied):
    if not isinstance(shore, Shore) or not all(isinstance(p, tuple) and len(p) == 2 and
                  all(type(n) is int for n in p) for p in (shore.land, shore.water)):
        raise ValueError("As margens precisam indicar terra e água revisadas")
    if shore.land in occupied or shore.water in occupied:
        raise ValueError("A margem ou o ponto de entrada na água está ocupado")
    land, water = surface.get(shore.land), surface.get(shore.water)
    if not land or land[0] != "dry" or not water or water[0] != "water":
        raise ValueError("A margem precisa conectar piso seco a água que o motor permite surfar")
    dx, dy = shore.water[0] - shore.land[0], shore.water[1] - shore.land[1]
    for x, y, enter, exit in DIRECTIONS:
        if (dx, dy) == (x, y) and not ((land[1] & enter) or (water[1] & exit)):
            return
    raise ValueError("A margem exige entrada e saída adjacentes e passáveis nas duas direções")


def build(*, source_rows: list[dict], gym_overlay: dict, route42, native_tilesets: list,
          city_endpoint: Endpoint, route_endpoint: Endpoint, near: Shore, far: Shore,
          reviewed_surf_tags: frozenset[int], reviewed_dry_tags: frozenset[int],
          assembled_connection_pbs: dict[str, bytes]) -> dict:
    """The only emitted warps join city to the near dry bank, never cross water.

    The integrator supplies verified native freely-surfable TerrainTag definitions and
    exterior points. Surf launch/jump/dismount remain native.
    """
    actual = {}
    for row in source_rows:
        key = row.get("symbol")
        if key in PINNED:
            if key in actual:
                raise ValueError("Identidade de Rota 42 ou Ecruteak duplicada")
            actual[key] = row.get("source_id"), row.get("destination_id")
    if actual != PINNED:
        raise ValueError("Rota 42 precisa usar a identidade fixa do arquivo revisado")
    city_id, route_id = PINNED[CITY][1], PINNED[ROUTE42][1]
    _reject_border(assembled_connection_pbs, city_id, route_id)
    ids, maps = gym_overlay.get("logical_ids", {}), gym_overlay.get("maps", {})
    gym = ids.get(GYM_SYMBOL)
    if ids.get(CITY) != city_id or city_id not in maps or type(gym) is not int or gym not in maps:
        raise ValueError("Preserve o Ginásio de Ecruteak ao acrescentar a Rota 42")
    city = maps[city_id]
    entrances = _named_commands(city, GYM_PREFIX + "ENTER", 201)
    if len(entrances) != 1 or entrances[0][:2] != [0, gym]:
        raise ValueError("A ligação do Ginásio foi alterada")
    if (not reviewed_surf_tags or not reviewed_dry_tags or 0 in reviewed_surf_tags
            or reviewed_surf_tags & reviewed_dry_tags
            or any(type(x) is not int or x < 0 for x in reviewed_dry_tags | reviewed_surf_tags)):
        raise ValueError("Forneça classificações nativas disjuntas de piso seco e de água surfável")
    occupied = _event_positions(route42)
    for room, endpoint in ((city, city_endpoint), (route42, route_endpoint)):
        if not isinstance(endpoint, Endpoint) or endpoint.facing not in (2, 4, 6, 8):
            raise ValueError("O retorno precisa de extremos externos revisados")
        used = _event_positions(room)
        for point in (endpoint.trigger, endpoint.landing):
            _floor(room, native_tilesets, point)
            if point in used:
                raise ValueError("O retorno colide com evento ou forma um ciclo")
            used.add(point)

    surface = _surface(route42, native_tilesets, reviewed_surf_tags, reviewed_dry_tags)
    for mark in (near, far):
        _shore(surface, mark, occupied | {route_endpoint.trigger, route_endpoint.landing})
    if len({near.land, near.water, far.land, far.water}) != 4:
        raise ValueError("Use duas margens distintas da travessia")
    shore_side = _graph(surface, near.land, {"dry"}, occupied)
    if any(point not in shore_side for point in (route_endpoint.trigger, route_endpoint.landing)):
        raise ValueError("Porta e retorno precisam ficar no lado seco perto de Ecruteak")
    if far.land in _graph(surface, near.land, {"dry", "unknown"}, exact=False):
        raise ValueError("Existe um possível desvio a pé pela Rota 42; reveja a margem, sem inventar bloqueio")
    if far.water not in _graph(surface, near.water, {"water"}, occupied):
        raise ValueError("O caminho entre margens não foi reconhecido como água surfável contínua")

    city_copy, route_copy = deepcopy(city), deepcopy(route42)
    add_event(city_copy, PREFIX + "ENTER", city_endpoint.trigger,
              _warp(route_id, route_endpoint.landing, route_endpoint.facing))
    add_event(route_copy, PREFIX + "RETURN", route_endpoint.trigger,
              _warp(city_id, city_endpoint.landing, city_endpoint.facing))
    return {"maps": {city_id: city_copy, route_id: route_copy},
            "logical_ids": {CITY: city_id, ROUTE42: route_id},
            "required_runtime": ("JohtoDanceTheater.rb", "RegionalPolicy.rb"),
            "requires_explicit_future_scope_registration": True,
            "native_surf_crossing": {"near": near, "far": far, "map_id": route_id}}
