"""Original Olivine Center, Mart, café and port; no boarding or map install."""
from __future__ import annotations

import struct
from copy import deepcopy
from dataclasses import dataclass

from build_johto_events import event_page
from johto_authored_well import ART_NAME, PROTECTED, _material, _warp
from johto_ecruteak_approach import _named_commands
from johto_ecruteak_composition import META_HEADER, META_PATTERN
from johto_national_park import Endpoint, _attrs, _floor
from johto_olivine_approach import OLIVINE, PINNED
from johto_olivine_lighthouse import FOYER, LANTERN, PREFIX as LIGHTHOUSE
from johto_olivine_lighthouse_climb import FLOORS
from johto_opening import add_event
from johto_route42_surf import _graph, _surface
from server.ruby_marshal import RubyData, RubyObject, text

CENTER = "JOHTO_OLIVINE_POKEMON_CENTER"
MART = "JOHTO_OLIVINE_MART"
CAFE = "JOHTO_OLIVINE_CAFE"
PORT = "JOHTO_OLIVINE_PORT"
LABELS = {CENTER: "Centro Pokémon de Olivine", MART: "Poké Mart de Olivine",
          CAFE: "Café do Cais de Olivine", PORT: "Porto de Olivine"}
META = "PBS/map_metadata_johto_olivine_services.txt"
PREFIX = "JH_J12_OLIVINE_SERVICES_"
MART_ITEMS = ("POKEBALL", "GREATBALL", "SUPERPOTION", "ANTIDOTE", "AWAKENING", "REPEL")
CAFE_ITEMS = ("FRESHWATER", "SODAPOP", "LEMONADE")
LAYOUTS = {
    CENTER: (
        "#################",
        "#...............#",
        "#....##N##...P..#",
        "#...............#",
        "#..##.......##..#",
        "#...............#",
        "#.......I.......#",
        "#.......X.......#",
        "#################",
    ),
    MART: (
        "#################",
        "#...............#",
        "#.C.............#",
        "#....##...##....#",
        "#....##...##....#",
        "#.............B.#",
        "#.......I.......#",
        "#.......X.......#",
        "#################",
    ),
    CAFE: (
        "#################",
        "#....##C##......#",
        "#...............#",
        "#.##.........##.#",
        "#.##...S.....##.#",
        "#...............#",
        "#.......I.......#",
        "#.......X.......#",
        "#################",
    ),
    PORT: (
        "#################",
        "########G########",
        "#.......D.......#",
        "#...............#",
        "#.##.........##.#",
        "#....B..........#",
        "#..............C#",
        "#.......I.......#",
        "#.......X.......#",
        "#################",
    ),
}
ROOM_EVENTS = {
    CENTER: (("N", "NURSE", "heal", "nurse"), ("P", "PC", "pc", "pc")),
    MART: (("C", "CLERK", "mart", "clerk"), ("B", "BOARD", "mart_board", "board")),
    CAFE: (("C", "COOK", "cafe", "cook"), ("S", "SAILOR", "sailor", "sailor")),
    PORT: (("C", "CLERK", "port_clerk", "clerk"), ("B", "BOARD", "port_board", "board"),
           ("D", "DOCK", "port_dock", "sailor"), ("G", "BLOCKED", "port_dock", "barrier")),
}
SPRITES = {spec[3] for rows in ROOM_EVENTS.values() for spec in rows}


@dataclass(frozen=True)
class Material:
    template: RubyObject
    tileset: RubyObject
    floor: int
    wall: int


def _point(key, mark):
    found = [(x, y) for y, row in enumerate(LAYOUTS[key]) for x, c in enumerate(row) if c == mark]
    if len(found) != 1:
        raise ValueError("Marco de serviço inexistente ou repetido: " + mark)
    return found[0]


def _room(key, mat):
    if not isinstance(mat, Material):
        raise ValueError("A sala exige revisão de materiais próprios")
    _material(mat.template, mat.tileset, mat.floor, mat.wall)
    layout = LAYOUTS[key]
    width, height = len(layout[0]), len(layout)
    if any(len(row) != width for row in layout):
        raise ValueError("A planta original de Olivine está fora das dimensões")
    cells = [mat.wall if ch == "#" else mat.floor for row in layout for ch in row]
    cells += [0] * (width * height * 2)
    table = struct.pack("<5I", 3, width, height, 3, len(cells)) + struct.pack(f"<{len(cells)}H", *cells)
    room = deepcopy(mat.template)
    room.attrs.update({"@width": width, "@height": height, "@data": RubyData("Table", table),
                       "@events": {}, "@encounter_list": [], "@encounter_step": 30,
                       "@autoplay_bgm": False, "@autoplay_bgs": False})
    for prop in ("@bgm", "@bgs"):
        sound = room.attrs.get(prop)
        if isinstance(sound, RubyObject) and sound.name == "RPG::AudioFile":
            sound.attrs["@name"] = b""
    return room


def _existing_town_paths(overlay):
    city_id = PINNED[OLIVINE][1]
    roles, maps = overlay["logical_ids"], overlay["maps"]
    requirements = {FOYER, LANTERN, *FLOORS.values()}
    slots = {roles.get(key) for key in requirements}
    if (overlay.get("ready") is not False or roles.get(OLIVINE) != city_id or len(slots) != len(requirements)
            or not slots <= set(maps) or city_id not in maps):
        raise ValueError("Use o plano não instalado dos seis andares do Farol de Olivine")
    city = maps[city_id]
    front = _named_commands(city, LIGHTHOUSE + "ENTER", 201)
    exit_warp = _named_commands(maps[roles[FOYER]], LIGHTHOUSE + "EXIT", 201)
    if len(front) != 1 or front[0][:2] != [0, roles[FOYER]]:
        raise ValueError("A porta histórica já montada do Farol precisa permanecer")
    if (len(exit_warp) != 1 or len(exit_warp[0]) < 5 or exit_warp[0][:2] != [0, city_id]
            or not all(type(n) is int for n in exit_warp[0][2:4])):
        raise ValueError("O retorno do Farol a Olivine precisa permanecer")
    return city, city_id, slots, tuple(exit_warp[0][2:4])


def _city_walk(city, tilesets, endpoints, north, coast, lighthouse_return, preserve, dry_tags):
    if not dry_tags or any(type(tag) is not int or tag < 0 for tag in dry_tags):
        raise ValueError("Use a classificação nativa revisada de terreno caminhável")
    attrs = _attrs(city)
    blocked = set()
    for evt in attrs["@events"].values():
        data = evt.attrs
        if text(data["@name"]).startswith(PREFIX):
            raise ValueError("Um serviço de Olivine já foi montado")
        blocked.add((data["@x"], data["@y"]))
    anchors = (north, coast, lighthouse_return, *preserve)
    triggers, landings = set(), set()
    for door in endpoints.values():
        if not isinstance(door, Endpoint) or door.facing not in (2, 4, 6, 8):
            raise ValueError("Cada serviço exige porta e retorno revisados")
        _floor(city, tilesets, door.trigger)
        _floor(city, tilesets, door.landing)
        triggers.add(door.trigger)
        landings.add(door.landing)
    for anchor in anchors:
        _floor(city, tilesets, anchor)
    if (len(set(anchors)) != len(anchors) or len(triggers) != len(endpoints) or len(landings) != len(endpoints)
            or triggers & landings or (triggers | landings) & set(anchors)
            or blocked & (set(anchors) | triggers | landings) or north[1] != 0):
        raise ValueError("As portas não podem substituir eventos, retornos ou caminhos de Olivine")
    surface = _surface(city, tilesets, frozenset(), dry_tags)
    if any(surface.get(point, ("unknown",))[0] != "dry"
           for point in set(anchors) | triggers | landings):
        raise ValueError("Todos os pontos de serviço precisam estar em terra seca")
    # These pass-through axes must stay connected even with all four new
    # touch transfers removed from the walking graph.
    if not (set(anchors) | landings) <= _graph(surface, north, {"dry"}, blocked | triggers):
        raise ValueError("As novas portas interromperiam a Rota 39, o Farol ou a costa")
    for trigger in triggers:
        if trigger not in _graph(surface, north, {"dry"}, blocked | (triggers - {trigger})):
            raise ValueError("Um serviço não é acessível sem entrar em outro")


def build(*, city_row: dict, lighthouse_overlay: dict, native_tilesets: list,
          room_specs: dict[str, Material], exterior_doors: dict[str, Endpoint],
          north_landing: tuple[int, int], coast_access: tuple[int, int],
          preserve_points: tuple[tuple[int, int], ...], reviewed_dry_tags: frozenset[int],
          effective_pbs: dict[str, bytes], reserved_bindings: dict[str, int],
          occupied_ids: frozenset[int], sprites: dict[str, str],
          approved_character_names: frozenset[str], registered_items: frozenset[str]) -> dict:
    """Add only four functional rooms; never reuse the colliding Marina ID.

    The native walk north to Route 39, coast to Route 40, and lighthouse
    approaches are existing reviewed dry anchors. This builder never embeds
    an externally guessed door position or starts the S.S. Aqua quest.
    """
    native, mapped = PINNED[OLIVINE]
    if (city_row.get("symbol"), city_row.get("source_id"), city_row.get("destination_id")) != (
            OLIVINE, native, mapped) or mapped not in occupied_ids:
        raise ValueError("Os serviços só se ligam à identidade física existente de Olivine")
    if any(set(value) != set(LABELS) for value in (room_specs, exterior_doors, reserved_bindings)):
        raise ValueError("Escolha somente Centro, Mart, Café e Porto para montagem")
    city, city_id, lighthouse_ids, return_point = _existing_town_paths(lighthouse_overlay)
    mids = set(reserved_bindings.values())
    if (len(mids) != len(LABELS) or mids & (occupied_ids | lighthouse_ids | PROTECTED)
            or any(type(mid) is not int or not 1 <= mid <= 999 for mid in mids)):
        raise ValueError("Os quatro interiores exigem IDs autorizados, distintos e fora da faixa legada")
    if set(sprites) != SPRITES or any(not isinstance(name, str) or ART_NAME.fullmatch(name) is None
                                    or name not in approved_character_names for name in sprites.values()):
        raise ValueError("Use apenas os sprites nativos autorizados dos serviços")
    if not set(MART_ITEMS + CAFE_ITEMS) <= registered_items:
        raise ValueError("Itens reais de estoque não registrados")
    if len({path.casefold() for path in effective_pbs}) != len(effective_pbs):
        raise ValueError("Há nomes de arquivo PBS iguais")
    for path, blob in effective_pbs.items():
        if path.casefold() == META.casefold():
            raise ValueError("Os serviços já possuem PBS próprio")
        if META_PATTERN.fullmatch(path):
            for line in blob.decode("utf-8-sig").splitlines():
                match = META_HEADER.fullmatch(line)
                if match and int(match[1]) in mids:
                    raise ValueError("Uma reserva do serviço já possui metadado")
    _city_walk(city, native_tilesets, exterior_doors, north_landing, coast_access, return_point,
               preserve_points, reviewed_dry_tags)
    city = deepcopy(city)
    result = {city_id: city}
    labels = {}
    for key, mid in reserved_bindings.items():
        inside = _room(key, room_specs[key])
        for marker, name, method, art in ROOM_EVENTS[key]:
            add_event(inside, PREFIX + name, _point(key, marker), event_page(
                script=f"BlueJohtoOlivineServices.{method}({mid})", sprite=sprites[art]))
        endpoint = exterior_doors[key]
        add_event(city, PREFIX + key.removeprefix("JOHTO_"), endpoint.trigger, _warp(mid, _point(key, "I"), 8))
        add_event(inside, PREFIX + "EXIT", _point(key, "X"),
                  _warp(city_id, endpoint.landing, endpoint.facing))
        result[mid] = inside
        labels[mid] = LABELS[key]
    metadata = "".join(f"[{mid:03d}]\nName = {label}\nSnapEdges = true\nBicycle = false\n\n"
                       for mid, label in sorted(labels.items()))
    return {"maps": result, "logical_ids": {OLIVINE: city_id, **reserved_bindings},
            "labels": labels, "room_parent_ids": {mid: city_id for mid in mids},
            "files": {META: metadata.encode("utf-8")}, "runtime": ("JohtoPilot.rb", "JohtoOlivineServices.rb"),
            "kept_lighthouse_maps": frozenset(lighthouse_ids), "boarding_enabled": False, "ready": False}
