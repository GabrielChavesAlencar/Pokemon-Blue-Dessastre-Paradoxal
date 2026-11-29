"""Stage the existing Route 37–Ecruteak border after the authored R36 gate."""
from __future__ import annotations

import re
from copy import deepcopy

from build_johto_events import event_page
from johto_authored_well import ART_NAME, _warp
from johto_national_park import Endpoint, _attrs, _floor
from johto_opening import add_event
from johto_sudowoodo_corridor import ROUTE36, ROUTE37, PINNED as SOUTHERN
from server.ruby_marshal import text

CITY = "JOHTO_ECRUTEAK_CITY"
PINNED = {ROUTE37: SOUTHERN[ROUTE37], CITY: (84, 605)}
PREFIX = "JH_EC37_"
MAP_CONNECTION = re.compile(r"PBS/map_connections(?:_[^/]+)?\.txt", re.I)


def _named_commands(room, name, code):
    matching = [evt for evt in _attrs(room)["@events"].values()
                if text(evt.attrs.get("@name")) == name]
    if len(matching) != 1:
        raise ValueError("Ligação anterior de Sudowoodo ausente ou duplicada: " + name)
    return [op.attrs.get("@parameters") for page in matching[0].attrs["@pages"]
            for op in page.attrs["@list"] if op.attrs.get("@code") == code]


def _prior_route36(south: dict):
    ids, maps = south.get("logical_ids", {}), south.get("maps", {})
    a, b = SOUTHERN[ROUTE36][1], SOUTHERN[ROUTE37][1]
    if any(ids.get(key) != expected or expected not in maps for key, expected in ((ROUTE36, a), (ROUTE37, b))):
        raise ValueError("Forneça a montagem autoral de Sudowoodo para preservar o acesso ao sul")
    outbound = _named_commands(maps[a], f"JH_S36_{a}_TO_{b}", 355)
    inbound = _named_commands(maps[b], f"JH_S36_{b}_TO_{a}", 201)
    if (len(outbound) != 1 or len(outbound[0]) != 1
            or not re.fullmatch(rf"BlueJohtoRoute36\.forward\({a},{b},\d+,\d+,[2468],true\)",
                                text(outbound[0][0]))
            or len(inbound) != 1 or len(inbound[0]) < 5 or inbound[0][:2] != [0, a]):
        raise ValueError("O caminho ao sul precisa manter Sudowoodo e seu retorno sem bloqueio")
    return maps[b]


def _guard_existing_edge(source: int, dest: int, files: dict[str, bytes]):
    for name, data in files.items():
        if not MAP_CONNECTION.fullmatch(name):
            continue
        for line in data.decode("utf-8-sig").splitlines():
            parts = [part.strip() for part in line.split("#", 1)[0].split(",")]
            if len(parts) == 6 and parts[0].isdecimal() and parts[3].isdecimal():
                if {int(parts[0]), int(parts[3])} == {source, dest}:
                    raise ValueError("Uma borda nativa Rota 37–Ecruteak já existe; revise em vez de sobrepor: " + name)


def _existing_points(room):
    points = set()
    for event in _attrs(room)["@events"].values():
        if text(event.attrs.get("@name")).startswith(PREFIX):
            raise ValueError("Este corredor de Ecruteak já foi montado")
        points.add((event.attrs["@x"], event.attrs["@y"]))
    return points


def build(*, stage_rows: list[dict], city, southern_corridor: dict, tilesets: list,
          route_endpoint: Endpoint, city_endpoint: Endpoint, guide_at: tuple[int, int],
          guide_sprite: str, installed_character_names: frozenset[str],
          assembled_connection_pbs: dict[str, bytes]) -> dict:
    """Provide actual map/event objects only; all exterior points are reviewed inputs."""
    found = {}
    for row in stage_rows:
        key = row.get("symbol")
        if key in PINNED:
            if key in found:
                raise ValueError("Identidade duplicada: " + key)
            found[key] = row.get("source_id"), row.get("destination_id")
    if found != PINNED:
        raise ValueError("As identidades nativas da Rota 37 e de Ecruteak não correspondem")
    route_id, city_id = PINNED[ROUTE37][1], PINNED[CITY][1]
    _guard_existing_edge(route_id, city_id, assembled_connection_pbs)
    if (not isinstance(guide_sprite, str) or ART_NAME.fullmatch(guide_sprite) is None
            or guide_sprite not in installed_character_names):
        raise ValueError("O guia de Ecruteak precisa de um sprite existente e aprovado")
    route, ecruteak = deepcopy(_prior_route36(southern_corridor)), deepcopy(city)

    for room, endpoint, extra in ((route, route_endpoint, ()),
                                  (ecruteak, city_endpoint, (guide_at,))):
        if not isinstance(endpoint, Endpoint) or endpoint.facing not in (2, 4, 6, 8):
            raise ValueError("Extremo de rota inválido")
        occupied = _existing_points(room)
        for point in (endpoint.trigger, endpoint.landing, *extra):
            _floor(room, tilesets, point)
            if point in occupied:
                raise ValueError("Ponto duplicado ou já usado por evento: " + str(point))
            occupied.add(point)
    cx, cy = city_endpoint.landing
    add_event(route, "JH_EC37_TO_ECRUTEAK", route_endpoint.trigger, event_page(
        script=f"BlueJohtoEcruteakArrival.forward({route_id},{city_id},{cx},{cy},{city_endpoint.facing})",
        touch=True))
    add_event(ecruteak, "JH_EC37_RETURN_SOUTH", city_endpoint.trigger,
              _warp(route_id, route_endpoint.landing, route_endpoint.facing))
    add_event(ecruteak, "JH_EC37_DOWSING_GUIDE", guide_at, event_page(
        script=f"BlueJohtoEcruteakArrival.guide({city_id})", sprite=guide_sprite))
    return {"maps": {route_id: route, city_id: ecruteak},
            "logical_ids": {ROUTE37: route_id, CITY: city_id},
            "runtime": ("JohtoEcruteak.rb", "JohtoEcruteakArrival.rb"),
            "expected_item_alternatives": ("DOWSINGMACHINE", "ITEMFINDER")}
