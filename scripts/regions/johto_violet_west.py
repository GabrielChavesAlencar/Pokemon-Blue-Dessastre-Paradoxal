"""Replace only the reviewed Violet edge with a guarded Route 36 doorway."""
from __future__ import annotations

import re
from collections import deque
from copy import deepcopy

from build_johto_elm_lab_v1 import table_values
from build_johto_events import event_page
from johto_authored_well import _warp
from johto_ecruteak_approach import _named_commands, _prior_route36
from johto_national_park import Endpoint, _attrs, _floor
from johto_opening import add_event
from johto_sudowoodo_corridor import MAP_CONNECTION, PARK, PINNED as SOUTH, ROUTE36
from johto_visual import VIOLET_WEST_CONNECTION
from server.ruby_marshal import RubyObject, text

VIOLET = "JOHTO_VIOLET_CITY"
PINNED = {VIOLET: (81, 602), ROUTE36: SOUTH[ROUTE36]}
PREFIX = "JH_V36_"


def _stage_border(*, assembled: dict[str, bytes], approved_owned_path: str | None) -> dict[str, bytes]:
    a, b = PINNED[VIOLET][1], PINNED[ROUTE36][1]
    found = []
    for name, blob in assembled.items():
        if not MAP_CONNECTION.fullmatch(name):
            continue
        # Leave original BOM/line endings untouched in the returned file.
        for index, raw in enumerate(blob.splitlines(keepends=True)):
            clean = raw.strip().removeprefix(b"\xef\xbb\xbf").split(b"#", 1)[0].strip()
            split = tuple(col.strip() for col in clean.split(b","))
            if len(split) == 6 and split[0].isdigit() and split[3].isdigit():
                if {int(split[0]), int(split[3])} == {a, b}:
                    found.append((name, index, raw, split))
    if not found:
        return {}
    known = tuple(x.encode("ascii") for x in VIOLET_WEST_CONNECTION.split(","))
    if len(found) != 1 or found[0][0] != approved_owned_path or found[0][3] != known:
        raise ValueError("Violet–Rota 36 já tem borda não reconhecida/duplicada; nada foi substituído")
    name, index, raw, _ = found[0]
    keep = assembled[name].splitlines(keepends=True)
    # Preserve blank separators and comments from the exact owned row.
    eol = b"\r\n" if raw.endswith(b"\r\n") else b"\n" if raw.endswith(b"\n") else b""
    leading_bom = b"\xef\xbb\xbf" if raw.startswith(b"\xef\xbb\xbf") else b""
    inline = raw.rstrip(b"\r\n").partition(b"#")[2]
    keep[index] = leading_bom + (b"#" + inline if inline else b"") + eol
    return {name: b"".join(keep)}


def _event_points(room) -> dict[str, tuple[int, int]]:
    names = {}
    for evt in _attrs(room)["@events"].values():
        name = text(evt.attrs.get("@name"))
        if name.startswith(PREFIX):
            raise ValueError("A ligação de Violet já está montada; preserve os eventos existentes")
        point = evt.attrs["@x"], evt.attrs["@y"]
        # Non-unique legacy event names can exist, so always track distinct
        # coordinates while allowing exact authored unique named anchors.
        if name in names:
            if name.startswith("JH_S36_"):
                raise ValueError("Evento autoral de Rota 36 duplicado")
            name = f"{name}/{evt.attrs['@id']}"
        names[name] = point
    return names


def _southern_reachable(room, tilesets, start, goal, blocked) -> None:
    attrs = _attrs(room)
    width, height, tid = attrs["@width"], attrs["@height"], attrs["@tileset_id"]
    tile = tilesets[tid]
    if not isinstance(tile, RubyObject) or tile.name != "RPG::Tileset":
        raise ValueError("Tileset da Rota 36 incompatível")
    shape, data = table_values(attrs["@data"].data, 3)
    if shape != (width, height, 3) or width * height > 250_000:
        raise ValueError("Geometria Rota 36 excede o escopo aprovado")
    _, passages = table_values(tile.attrs["@passages"].data, 1)
    _, priorities = table_values(tile.attrs["@priorities"].data, 1)

    def walkable(point):
        x, y = point
        if not (0 <= x < width and 0 <= y < height) or point in blocked:
            return False
        indexes = [data[x + width * (y + height * z)] for z in range(3)]
        base = indexes[0]
        return bool(base and base < len(priorities) and priorities[base] == 0 and
                    all(chip < len(passages) and not (passages[chip] & 15)
                        for chip in indexes if chip))

    open_set = deque((start,))
    seen = {start}
    while open_set:
        here = open_set.popleft()
        if here == goal:
            return
        x, y = here
        for nxt in ((x-1, y), (x+1, y), (x, y-1), (x, y+1)):
            if nxt not in seen and walkable(nxt):
                seen.add(nxt)
                open_set.append(nxt)
    raise ValueError("A chegada de Violet não demonstrou caminho ao lado sul sem cruzar Sudowoodo")


def build(*, stage_rows: list[dict], violet, southern_corridor: dict, tilesets: list,
          violet_endpoint: Endpoint, route_endpoint: Endpoint,
          assembled_connection_pbs: dict[str, bytes],
          approved_owned_connection_path: str | None = None) -> dict:
    """Stage a bidirectional connection only after the lot10 gate is present.

    Output never writes the maps or PBS. Supply the exact same assembled
    stage that will mount the two reviewed exterior endpoints.
    """
    bindings = {}
    for row in stage_rows:
        key = row.get("symbol")
        if key in PINNED:
            if key in bindings:
                raise ValueError("Identidade histórica Violet/Rota 36 duplicada")
            bindings[key] = (row.get("source_id"), row.get("destination_id"))
    if bindings != PINNED:
        raise ValueError("O atalho exige as duas identidades históricas de Violet e Rota 36")
    _prior_route36(southern_corridor)
    a, b = PINNED[VIOLET][1], PINNED[ROUTE36][1]
    park = SOUTH[PARK][1]
    route = deepcopy(southern_corridor["maps"][b])
    city = deepcopy(violet)
    route_points = _event_points(route)
    city_points = _event_points(city)
    runtime_return = _named_commands(route, f"JH_S36_{b}_TO_{park}", 201)
    goal = route_points.get(f"JH_S36_{b}_TO_{park}")
    if (len(runtime_return) != 1 or len(runtime_return[0]) < 5 or runtime_return[0][:2] != [0, park]
            or goal is None or "JH_S36_SUDOWOODO" not in route_points):
        raise ValueError("A Rota 36 precisa manter a rota antiga de retorno e o objeto Sudowoodo")

    for room, points, end in ((city, city_points, violet_endpoint),
                              (route, route_points, route_endpoint)):
        if not isinstance(end, Endpoint) or end.facing not in (2, 4, 6, 8):
            raise ValueError("Direção revisada da chegada inválida")
        used = set(points.values())
        for point in (end.trigger, end.landing):
            _floor(room, tilesets, point)
            if point in used:
                raise ValueError("O novo link usaria outro evento ou faria o jogador voltar em ciclo")
            used.add(point)
    _southern_reachable(route, tilesets, route_endpoint.landing, goal,
                        set(route_points.values()) - {goal} | {route_endpoint.trigger})

    x, y = route_endpoint.landing
    add_event(city, "JH_V36_TO_ROUTE36", violet_endpoint.trigger, event_page(
        script=f"BlueJohtoVioletWest.forward({a},{b},{x},{y},{route_endpoint.facing})",
        touch=True))
    add_event(route, "JH_V36_RETURN_VIOLET", route_endpoint.trigger,
              _warp(a, violet_endpoint.landing, violet_endpoint.facing))
    return {"maps": {a: city, b: route},
            "logical_ids": {VIOLET: a, ROUTE36: b},
            "updated_connections": _stage_border(
                assembled=assembled_connection_pbs, approved_owned_path=approved_owned_connection_path),
            "runtime": ("JohtoViolet.rb", "JohtoGoldenrod.rb", "JohtoVioletWest.rb")}
