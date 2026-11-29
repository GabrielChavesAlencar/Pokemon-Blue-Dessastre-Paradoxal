"""Original Pokéathlon reception attached only at reviewed National Park points."""
from __future__ import annotations

import struct
from copy import deepcopy

from build_johto_events import event_page
from johto_authored_well import ART_NAME, PROTECTED, _material, _warp
from johto_ecruteak_approach import _named_commands
from johto_national_park import Endpoint, PARK, PINNED as PARK_BINDINGS, ROUTE35, _attrs, _floor
from johto_opening import add_event
from server.ruby_marshal import RubyData, RubyObject, text

SYMBOL = "JOHTO_POKEATHLON_RECEPTION_AUTHORED"
PREFIX = "JH_POKEATHLON_"
LAYOUT = (
    "###################",
    "#.................#",
    "#..##.........##..#",
    "#.................#",
    "#....##C##........#",
    "#.................#",
    "#...S.........T...#",
    "#.................#",
    "#..##.........##..#",
    "#.................#",
    "#........I........#",
    "#........X........#",
    "###################",
)


def _point(token):
    return next((x, y) for y, row in enumerate(LAYOUT) for x, value in enumerate(row) if value == token)


def build(*, template, tileset, floor: int, wall: int, park,
          stage_row: dict, world_tilesets: list, park_endpoint: Endpoint,
          reserved_binding: dict[str, int], occupied_ids: frozenset[int],
          clerk_sprite: str, board_sprite: str, installed_character_names: frozenset[str]) -> dict:
    """Provide complete room and linking Park copy, without writing either.

    The integration caller provides native approved material and coordinates.
    Registration is a practice service only and cannot create contest points.
    """
    source, park_id = PARK_BINDINGS[PARK]
    if (stage_row.get("symbol"), stage_row.get("source_id"), stage_row.get("destination_id")) != (PARK, source, park_id):
        raise ValueError("O corredor precisa da identidade histórica do Parque Nacional")
    if set(reserved_binding) != {SYMBOL}:
        raise ValueError("O vestíbulo do Pokéathlon precisa de uma reserva amarrada ao símbolo")
    mid = reserved_binding[SYMBOL]
    if type(mid) is not int or not 1 <= mid <= 999 or mid in occupied_ids or mid in PROTECTED:
        raise ValueError("O vestíbulo precisa de um ID aprovado e desocupado")
    if park_id not in occupied_ids:
        raise ValueError("O Parque deve existir antes de ligar sua recepção opcional")
    if not isinstance(park_endpoint, Endpoint) or park_endpoint.facing not in (2, 4, 6, 8):
        raise ValueError("Forneça um exterior revisado com direção nativa válida")
    prior = _named_commands(park, f"JH_J10_{park_id}_TO_{PARK_BINDINGS[ROUTE35][1]}", 201)
    if len(prior) != 1 or not isinstance(prior[0], list) or prior[0][:2] != [0, PARK_BINDINGS[ROUTE35][1]]:
        raise ValueError("Mantenha o retorno do Parque à Rota 35 ao montar o Pokéathlon")

    occupied = set()
    for evt in _attrs(park)["@events"].values():
        if text(evt.attrs.get("@name")).startswith(PREFIX):
            raise ValueError("A recepção já existe; o abrigo opcional não será sobrescrito")
        occupied.add((evt.attrs["@x"], evt.attrs["@y"]))
    for point in (park_endpoint.trigger, park_endpoint.landing):
        _floor(park, world_tilesets, point)
        if point in occupied:
            raise ValueError("Entrada e retorno não podem tocar outro evento ou formar um ciclo")
        occupied.add(point)
    for sprite in (clerk_sprite, board_sprite):
        if not isinstance(sprite, str) or ART_NAME.fullmatch(sprite) is None or sprite not in installed_character_names:
            raise ValueError("A recepção requer sprite nativo de atendente e quadro")
    _material(template, tileset, floor, wall)

    width, height = len(LAYOUT[0]), len(LAYOUT)
    if any(len(row) != width for row in LAYOUT):
        raise ValueError("Planta da recepção não corresponde às dimensões")
    cells = [wall if char == "#" else floor for row in LAYOUT for char in row]
    cells += [0] * (width * height * 2)
    grid = struct.pack("<5I", 3, width, height, 3, len(cells)) + struct.pack(f"<{len(cells)}H", *cells)
    room = deepcopy(template)
    room.attrs.update({"@width": width, "@height": height, "@data": RubyData("Table", grid),
                       "@events": {}, "@encounter_list": [], "@encounter_step": 30,
                       "@autoplay_bgm": False, "@autoplay_bgs": False})
    for key in ("@bgm", "@bgs"):
        audio = room.attrs.get(key)
        if isinstance(audio, RubyObject) and audio.name == "RPG::AudioFile":
            audio.attrs["@name"] = b""
    add_event(room, "JH_POKEATHLON_RECEPTION", _point("C"), event_page(
        script=f"BlueJohtoPokeathlonDesk.service({mid})", sprite=clerk_sprite))
    add_event(room, "JH_POKEATHLON_NOTICE", _point("S"), event_page(
        script=f"BlueJohtoPokeathlonDesk.rules({mid})"))
    add_event(room, "JH_POKEATHLON_TRAINING_BOARD", _point("T"), event_page(
        script=f"BlueJohtoPokeathlonDesk.card({mid})", sprite=board_sprite))
    add_event(room, "JH_POKEATHLON_RETURN", _point("X"), _warp(
        park_id, park_endpoint.landing, park_endpoint.facing))
    outside = deepcopy(park)
    add_event(outside, "JH_POKEATHLON_ENTER", park_endpoint.trigger, _warp(mid, _point("I"), 8))
    return {"maps": {park_id: outside, mid: room},
            "logical_ids": {PARK: park_id, SYMBOL: mid},
            "labels": {mid: "Recepção do Pokéathlon"},
            "runtime": ("JohtoGoldenrod.rb", "JohtoPokeathlonDesk.rb")}
