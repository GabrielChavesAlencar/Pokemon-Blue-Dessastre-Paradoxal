"""Route 34 Day Care: original symbolic interior, never mounted by this builder."""
from __future__ import annotations

import struct
from copy import deepcopy

from build_johto_events import event_page
from johto_authored_well import ART_NAME, PROTECTED, TownLanding, _material, _warp
from johto_opening import add_event
from johto_route34 import ROUTE34_LEGACY_ID, ROUTE34_SOURCE_ID, ROUTE34_SYMBOL, _bound_rooms
from server.ruby_marshal import RubyData, RubyObject

SYMBOL = "JOHTO_ROUTE34_DAY_CARE_AUTHORED"
LAYOUT = (
    "###############",
    "#.............#",
    "#..##.....##..#",
    "#.............#",
    "#....##C##....#",
    "#.............#",
    "#...S.........#",
    "#.............#",
    "#......I......#",
    "#......X......#",
    "###############",
)


def _position(token):
    return next((x, y) for y, row in enumerate(LAYOUT) for x, cell in enumerate(row) if cell == token)


def build(*, template, tileset, floor: int, wall: int, stage_row: dict, route34,
          ilex: dict, reserved_binding: dict[str, int], occupied_ids: frozenset[int],
          route34_return: TownLanding, clerk_sprite: str,
          installed_character_names: frozenset[str]) -> dict:
    """Return the room and unplaced exterior entrance for approved packaging."""
    if set(reserved_binding) != {SYMBOL}:
        raise ValueError("A Creche precisa de uma reserva vinculada ao seu símbolo")
    mid = reserved_binding[SYMBOL]
    if type(mid) is not int or not 1 <= mid <= 999 or mid in occupied_ids or mid in PROTECTED:
        raise ValueError("A Creche precisa de um ID aprovado e desocupado")
    if (stage_row.get("symbol"), stage_row.get("source_id"), stage_row.get("destination_id")) != (
            ROUTE34_SYMBOL, ROUTE34_SOURCE_ID, ROUTE34_LEGACY_ID):
        raise ValueError("Forneça o mapa de Rota 34 que corresponde à identidade fixada")
    _bound_rooms(ilex, route34)
    outside = route34.attrs
    if (not isinstance(route34_return, TownLanding)
            or route34_return.map_id != ROUTE34_LEGACY_ID
            or route34_return.map_id not in occupied_ids
            or type(route34_return.x) is not int or type(route34_return.y) is not int
            or not 0 <= route34_return.x < outside["@width"]
            or not 0 <= route34_return.y < outside["@height"]
            or route34_return.direction not in (2, 4, 6, 8)):
        raise ValueError("A direção e o ponto externo de retorno precisam ser revisados")
    if (not isinstance(clerk_sprite, str) or ART_NAME.fullmatch(clerk_sprite) is None
            or clerk_sprite not in installed_character_names):
        raise ValueError("Use um sprite de atendente nativo já aprovado")
    _material(template, tileset, floor, wall)

    width, height = len(LAYOUT[0]), len(LAYOUT)
    cells = [wall if tile == "#" else floor for row in LAYOUT for tile in row]
    cells += [0] * (width * height * 2)
    grid = struct.pack("<5I", 3, width, height, 3, len(cells)) + struct.pack(f"<{len(cells)}H", *cells)
    room = deepcopy(template)
    room.attrs.update({"@width": width, "@height": height, "@data": RubyData("Table", grid),
                       "@events": {}, "@encounter_list": [], "@encounter_step": 30,
                       "@autoplay_bgm": False, "@autoplay_bgs": False})
    for field in ("@bgm", "@bgs"):
        audio = room.attrs.get(field)
        if isinstance(audio, RubyObject) and audio.name == "RPG::AudioFile":
            audio.attrs["@name"] = b""
    add_event(room, "JH_ROUTE34_DAY_CARE_CLERK", _position("C"), event_page(
        script=f"BlueJohtoDayCare.service({mid})", sprite=clerk_sprite))
    add_event(room, "JH_ROUTE34_DAY_CARE_SIGN", _position("S"), event_page(
        script=f"BlueJohtoDayCare.explain({mid})"))
    add_event(room, "JH_ROUTE34_DAY_CARE_EXIT", _position("X"), _warp(
        ROUTE34_LEGACY_ID, (route34_return.x, route34_return.y), route34_return.direction))
    return {
        "maps": {mid: room}, "logical_ids": {SYMBOL: mid}, "labels": {mid: "Creche Pokémon de Johto"},
        "route34_entrance_page": _warp(mid, _position("I"), 8),
        "route34_entrance_event_name": "JH_ROUTE34_DAY_CARE_ENTER",
        "runtime": ("JohtoDayCare.rb",),
    }
