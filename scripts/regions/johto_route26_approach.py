"""J18 Route 26, staffed rest house and anteroom without Victory Road outlet."""
from __future__ import annotations

import struct
from copy import deepcopy

from build_johto_events import event_page
from johto_authored_well import ART_NAME, PROTECTED, _material, _warp
from johto_ecruteak_composition import META_HEADER, META_PATTERN
from johto_jasmine_residence import _map_event
from johto_national_park import Endpoint, _floor
from johto_olivine_services import Material
from johto_opening import add_event
from johto_route44_ice_mouth import _ensure_geometry, _reject_native_shortcuts
from johto_tohjo_falls import FALLS, FOYER, PREFIX as TOHJO, UPPER_RETURN
from server.ruby_marshal import RubyData, RubyObject
from build_johto_elm_lab_v1 import table_values

ROUTE26 = "JOHTO_ROUTE_26"
REST = "JOHTO_ROUTE_26_REST_HOUSE"
GATE = "JOHTO_VICTORY_ROAD_ENTRANCE"
PREFIX = "JH_J18_ROUTE26_"
META = "PBS/map_metadata_johto_route26_approach.txt"
TOP = Endpoint((7, 2), (8, 2), 6)
LAYOUT = {
    REST: (
        "#############",
        "#...........#",
        "#.....H.....#",
        "#.##.....##.#",
        "#...........#",
        "#.....I.....#",
        "#.....X.....#",
        "#############",
    ),
    GATE: (
        "###############",
        "#.###########.#",
        "#.....N.......#",
        "#...#.....#...#",
        "#.............#",
        "#......I......#",
        "#......X......#",
        "###############",
    ),
}


def _point(role, mark):
    result = [(x, y) for y, row in enumerate(LAYOUT[role]) for x, v in enumerate(row) if v == mark]
    if len(result) != 1:
        raise ValueError("Marco autoral ausente ou duplicado")
    return result[0]


def _room(role, mat, dry_tags):
    if not isinstance(mat, Material):
        raise ValueError("Cada interior exige materiais autorizados")
    _material(mat.template, mat.tileset, mat.floor, mat.wall)
    _, terrain = table_values(mat.tileset.attrs["@terrain_tags"].data, 1)
    if mat.floor >= len(terrain) or terrain[mat.floor] not in dry_tags:
        raise ValueError("A recepção e a casa só usam piso seco reconhecido")
    layout = LAYOUT[role]
    w, h = len(layout[0]), len(layout)
    if any(len(row) != w for row in layout):
        raise ValueError("Planta inconsistente")
    values = [mat.wall if ch == "#" else mat.floor for row in layout for ch in row] + [0] * (w * h * 2)
    raw = struct.pack("<5I", 3, w, h, 3, len(values)) + struct.pack(f"<{len(values)}H", *values)
    room = deepcopy(mat.template)
    room.attrs.update({"@width": w, "@height": h, "@data": RubyData("Table", raw),
                       "@events": {}, "@encounter_list": [], "@encounter_step": 30,
                       "@autoplay_bgm": False, "@autoplay_bgs": False})
    for field in ("@bgm", "@bgs"):
        audio = room.attrs.get(field)
        if isinstance(audio, RubyObject) and audio.name == "RPG::AudioFile":
            audio.attrs["@name"] = b""
    return room


def build(*, tohjo: dict, route_binding: dict[str, int], route_source_row: dict, effective_maps: dict[int, object],
          effective_pbs: dict[str, bytes], native_tilesets: list, dry_tags: frozenset[int],
          route_walk: tuple, route_ends: dict[str, Endpoint],
          materials: dict[str, Material], known_reservations: dict[str, int], approved_reservations: dict[str, int],
          sprites: dict[str, str], approved_sprites: frozenset[str]) -> dict:
    if (tohjo.get("ready") is not False or tohjo.get("leaves_new_bark_route26_and_guardian_unchanged") is not True
            or tohjo["pending_registration"]["method"] != "BlueJohtoTohjoFalls.register"):
        raise ValueError("Use somente o topo de Tohjo autoral com ida e volta já preservadas")
    if set(route_binding) != {ROUTE26}:
        raise ValueError("O vínculo revisado da Rota 26 deve ser explícito")
    route = route_binding[ROUTE26]
    if (type(route) is not int or not 1 <= route <= 999 or route in PROTECTED or route not in effective_maps
            or (route_source_row.get("symbol"), route_source_row.get("source_id"),
                route_source_row.get("destination_id")) != (ROUTE26, 98, route)):
        raise ValueError("Use a identidade da Rota 26 do inventário, fora do espaço protegido")
    if (set(known_reservations) != {REST, GATE} or known_reservations != approved_reservations
            or set(materials) != {REST, GATE} or set(route_ends) != {ROUTE26, REST, GATE}):
        raise ValueError("Exige o repouso e a recepção previamente reservados, e três pontos revisados na rota")
    falls, foyer = (tohjo["logical_ids"][role] for role in (FALLS, FOYER))
    mids = [known_reservations[role] for role in (REST, GATE)]
    maps = {**effective_maps, **tohjo["maps"]}
    if (route in tohjo["maps"] or len(set(mids)) != 2 or any(
            type(mid) is not int or not 1 <= mid <= 999 or mid in PROTECTED or mid in maps for mid in mids)):
        raise ValueError("Não atribua MapIDs, não reutilize mapa, não toque nas identidades antigas")
    if (not route_walk or not dry_tags or set(dry_tags) & {6, 7, 8, 9, 12}
            or any(type(tag) is not int or tag < 0 for tag in dry_tags)):
        raise ValueError("As rotas de volta precisam permanecer em terra seca")
    if set(sprites) != {"healer", "guard"} or any(
            not isinstance(s, str) or not ART_NAME.fullmatch(s) or s not in approved_sprites for s in sprites.values()):
        raise ValueError("Use arte nativa autorizada de repouso e recepção")
    previous = _map_event(maps[falls], TOHJO + "UPPER_RETURN").attrs
    commands = previous["@pages"][0].attrs["@list"]
    if ((previous["@x"], previous["@y"]) != UPPER_RETURN or commands[0].attrs.get("@code") != 201
            or commands[0].attrs["@parameters"][:2] != [0, foyer]):
        raise ValueError("Não remova o recuo anterior no alto da cachoeira")
    _floor(maps[falls], native_tilesets, UPPER_RETURN)
    _ensure_geometry(maps[falls], native_tilesets, dry_tags, (), (TOP,))
    _ensure_geometry(maps[route], native_tilesets, dry_tags, route_walk,
                     tuple(route_ends[role] for role in (ROUTE26, REST, GATE)))
    # The v1 R27→R26 border is documentary evidence, not a guarded entry.
    # Preserve old inputs and reject if it or another active shortcut would bypass Tohjo.
    _reject_native_shortcuts(effective_pbs, maps, {route, *mids}, {route, falls})
    for name, data in effective_pbs.items():
        if name.casefold() == META.casefold():
            raise ValueError("A montagem já contém metadado desta recepção")
        if META_PATTERN.fullmatch(name):
            for row in data.decode("utf-8-sig").splitlines():
                h = META_HEADER.fullmatch(row)
                if h and int(h[1]) in mids:
                    raise ValueError("Metadado anterior em ID reservado")
    linked = {mid: deepcopy(maps[mid]) for mid in (falls, route)}
    linked.update({mid: _room(role, materials[role], dry_tags) for role, mid in zip((REST, GATE), mids)})
    edges = ((falls, TOP, route, route_ends[ROUTE26].landing, route_ends[ROUTE26].facing),
             (route, route_ends[REST], mids[0], _point(REST, "I"), 8),
             (route, route_ends[GATE], mids[1], _point(GATE, "I"), 8))
    specs = []
    for i, (origin, start, goal, arrival, direction) in enumerate(edges):
        e = add_event(linked[origin], PREFIX + f"GO{i}", start.trigger,
                      event_page(script=f"BlueJohtoRoute26Approach.enter({i})", touch=True))
        specs.append([origin, e.attrs["@id"], list(start.trigger), [goal, *arrival, direction]])
        return_at = route_ends[ROUTE26].trigger if i == 0 else _point((REST, GATE)[i - 1], "X")
        add_event(linked[goal], PREFIX + f"RETURN{i}", return_at, _warp(origin, start.landing, start.facing))
    healer = add_event(linked[mids[0]], PREFIX + "HEALER", _point(REST, "H"),
                       event_page(script="BlueJohtoRoute26Approach.rest", sprite=sprites["healer"]))
    guard = add_event(linked[mids[1]], PREFIX + "GUARD", _point(GATE, "N"),
                      event_page(script="BlueJohtoRoute26Approach.information", sprite=sprites["guard"]))
    labels = ("Rota 26 - Casa de Repouso", "Recepção da Victory Road de Johto")
    meta = "".join(f"[{mid:03d}]\nName = {label}\nSnapEdges = true\nBicycle = false\n\n"
                   for mid, label in zip(mids, labels)).encode("utf-8")
    return {"maps": linked, "files": {META: meta}, "logical_ids": {FALLS: falls, ROUTE26: route,
                                                                  REST: mids[0], GATE: mids[1]},
            "room_parent_ids": {mid: route for mid in mids}, "runtime": ("JohtoRoute26Approach.rb",),
            "pending_registration": {"method": "BlueJohtoRoute26Approach.register", "links": specs,
                                     "healer": healer.attrs["@id"], "guard": guard.attrs["@id"]},
            "beyond_gate_still_sealed": True, "preserves_tohjo_exits": True, "ready": False}
