"""Original Slowpoke Well rooms; no donor maps, allocation, or live writes.

An integration caller must supply two already approved destinations and a
reviewed, walkable Azalea landing, plus one legal native cave tileset and
existing trainer sprites. This builder only returns in-memory map objects
and the exterior event page; it doesn't install any of those objects.
"""
from __future__ import annotations

import re
import struct
from copy import deepcopy
from dataclasses import dataclass

from build_johto_elm_lab_v1 import table_values
from build_johto_events import event_page
from johto_opening import add_event
from server.ruby_marshal import RubyData, RubyObject

FOYER = "JOHTO_SLOWPOKE_WELL_AUTHORED_FOYER"
DEPTHS = "JOHTO_SLOWPOKE_WELL_AUTHORED_DEPTHS"
# Known Kanto-owned collisions. This intentionally excludes the existing
# Johto preview IDs too; these are new logical maps, not replacements.
PROTECTED = frozenset(range(600, 700))
ART_NAME = re.compile(r"[A-Za-z0-9_ .()-]{1,90}")

LAYOUTS = {
    FOYER: (
        "#################",
        "#.......#.......#",
        "#.......S.......#",
        "#......#U#......#",
        "#......#.#......#",
        "#.......G.......#",
        "#..###.....###..#",
        "#...............#",
        "#....##...##....#",
        "#...............#",
        "#.......I.......#",
        "#.......X.......#",
        "#################",
    ),
    DEPTHS: (
        "#################",
        "#....#.....#....#",
        "#....#..Q..#....#",
        "#....#.....#....#",
        "#.......G.......#",
        "#..####...####..#",
        "#...............#",
        "#....##...##....#",
        "#...............#",
        "#...............#",
        "#.......I.......#",
        "#.......X.......#",
        "#################",
    ),
}


@dataclass(frozen=True)
class TownLanding:
    map_id: int
    x: int
    y: int
    direction: int = 2


def _point(key: str, mark: str) -> tuple[int, int]:
    matches = [(x, y) for y, row in enumerate(LAYOUTS[key])
               for x, cell in enumerate(row) if cell == mark]
    if len(matches) != 1:
        raise ValueError(f"Marcador físico de Slowpoke Well inválido: {key}/{mark}")
    return matches[0]


def _material(template, tileset, floor: int, wall: int) -> None:
    if (not isinstance(template, RubyObject) or template.name != "RPG::Map"
            or not isinstance(tileset, RubyObject) or tileset.name != "RPG::Tileset"
            or type(template.attrs.get("@tileset_id")) is not int
            or template.attrs["@tileset_id"] != tileset.attrs.get("@id")):
        raise ValueError("Sala Slowpoke Well precisa de um tileset nativo correspondente")
    _, passages = table_values(tileset.attrs["@passages"].data, 1)
    _, priorities = table_values(tileset.attrs["@priorities"].data, 1)
    # Use full atlas indices, not an autotile which could carry different
    # shape-specific passage metadata. Walls must block every direction.
    if (type(floor) is not int or type(wall) is not int or floor == wall
            or not all(384 <= n < min(len(passages), len(priorities), 32768) for n in (floor, wall))
            or passages[floor] & 15 or passages[wall] & 15 != 15 or priorities[floor] != 0):
        raise ValueError("Piso/parede Slowpoke Well não têm passagem e prioridade esperadas")


def _map(template, key: str, floor: int, wall: int):
    layout = LAYOUTS[key]
    width, height = len(layout[0]), len(layout)
    if any(len(row) != width for row in layout):
        raise ValueError(f"Planta Slowpoke Well inconsistente: {key}")
    cells = [wall if char == "#" else floor for row in layout for char in row]
    cells += [0] * (width * height * 2)
    data = struct.pack("<5I", 3, width, height, 3, len(cells))
    data += struct.pack(f"<{len(cells)}H", *cells)
    result = deepcopy(template)
    result.attrs.update({"@width": width, "@height": height,
                         "@data": RubyData("Table", data), "@events": {},
                         "@encounter_list": [], "@encounter_step": 30,
                         "@autoplay_bgm": False, "@autoplay_bgs": False})
    for key in ("@bgm", "@bgs"):
        value = result.attrs.get(key)
        if isinstance(value, RubyObject) and value.name == "RPG::AudioFile":
            value.attrs["@name"] = b""
    return result


def _warp(map_id: int, position: tuple[int, int], direction: int):
    page = event_page(warp=(map_id, *position), touch=True)
    page.attrs["@list"][0].attrs["@parameters"][4] = direction
    return page


def build(*, template, tileset, floor: int, wall: int,
          ids: dict[str, int], already_reserved_ids: frozenset[int],
          occupied_map_ids: frozenset[int], azalea_return: TownLanding,
          grunt_sprite: str, proton_sprite: str,
          installed_character_names: frozenset[str]) -> dict:
    """Build the two distinct floors and a town-entrance page, never writing.

    An upper-level integration owns the reservation/occupancy proofs and
    must mount BOTH rooms and the town entrance in one transaction. The
    return point is a checked input, not a guessed Azalea coordinate.
    """
    if set(ids) != {FOYER, DEPTHS}:
        raise ValueError("Exatamente as duas reservas lógicas de Slowpoke Well são necessárias")
    destinations = set(ids.values())
    if (len(destinations) != 2
            or any(type(mid) is not int or not 1 <= mid <= 999 for mid in destinations)
            or destinations & PROTECTED or destinations & occupied_map_ids
            or not destinations <= already_reserved_ids):
        raise ValueError("Slowpoke Well precisa de reservas próprias e ainda desocupadas")
    if (not isinstance(azalea_return, TownLanding)
            or type(azalea_return.map_id) is not int
            or azalea_return.map_id not in occupied_map_ids or azalea_return.map_id in destinations
            or not all(type(n) is int and 0 <= n <= 999 for n in (azalea_return.x, azalea_return.y))
            or azalea_return.direction not in (2, 4, 6, 8)):
        raise ValueError("Retorno de Slowpoke Well precisa estar no mapa de Azalea já instalado")
    for sprite in (grunt_sprite, proton_sprite):
        if not isinstance(sprite, str) or not ART_NAME.fullmatch(sprite) or sprite not in installed_character_names:
            raise ValueError("Um sprite já instalado é obrigatório para cada treinador do poço")

    _material(template, tileset, floor, wall)
    foyer, depths = (_map(template, key, floor, wall) for key in (FOYER, DEPTHS))
    foyer_id, depths_id = ids[FOYER], ids[DEPTHS]
    start, lower_start = _point(FOYER, "I"), _point(DEPTHS, "I")
    lower_exit = _point(DEPTHS, "X")
    # Both arrival points lead onto floor, never directly onto bounce warps.
    add_event(foyer, "JH_WELL_AZALEA_EXIT", _point(FOYER, "X"), _warp(
        azalea_return.map_id, (azalea_return.x, azalea_return.y), azalea_return.direction))
    add_event(foyer, "JH_WELL_ROCKET_0", _point(FOYER, "G"),
              event_page(script="BlueJohtoAzalea.rocket_grunt(0)", sprite=grunt_sprite))
    add_event(foyer, "JH_WELL_DOWN", _point(FOYER, "S"), event_page(
        script=f"BlueJohtoAzalea.descend_authored_well({foyer_id},{depths_id},{lower_start[0]},{lower_start[1]},8)",
        touch=True))
    # Returning never requires a quest flag or a successful battle.
    add_event(depths, "JH_WELL_UP", lower_exit, _warp(foyer_id, _point(FOYER, "U"), 2))
    add_event(depths, "JH_WELL_ROCKET_1", _point(DEPTHS, "G"),
              event_page(script="BlueJohtoAzalea.rocket_grunt(1)", sprite=grunt_sprite))
    add_event(depths, "JH_WELL_PROTON", _point(DEPTHS, "Q"),
              event_page(script="BlueJohtoAzalea.rocket_executive", sprite=proton_sprite))
    entrance = event_page(
        script=f"BlueJohtoAzalea.enter_authored_well({azalea_return.map_id},{foyer_id},{start[0]},{start[1]},8)",
        touch=True)
    return {"maps": {foyer_id: foyer, depths_id: depths}, "entrance_page": entrance,
            "logical_ids": {FOYER: foyer_id, DEPTHS: depths_id},
            "labels": {foyer_id: "Poço dos Slowpoke", depths_id: "Poço dos Slowpoke — fundo"}}
