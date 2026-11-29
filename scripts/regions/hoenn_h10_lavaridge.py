"""Lavaridge services and a reversible steam puzzle on the installed maps."""

from __future__ import annotations

from collections import deque
import struct

from hoenn_stage7 import GYM_STEAM_PAIRS_STAGE7
from pilot_hoenn import EVENT_CLASSES, append_event, event_page, open_tile, serialize, table_values
from server.ruby_marshal import RubyData, loads


MAPS = (58, 59, 61, 62, 63)
GYM = 63
GYM_ENTRY = (15, 24)
GYM_LEADER = (15, 15)
# Author missing routes using the existing layout. The last basement vent
# connects the isolated leader approach, while each landing offers a way back.
EXTRA_STEAM = (
    ((7, 15), (32, 15)),
    ((7, 12), (32, 12)),
    ((10, 12), (35, 12)),
    ((12, 12), (38, 12)),
    ((16, 12), (39, 19)),
)
STEAM_PAIRS = GYM_STEAM_PAIRS_STAGE7 + EXTRA_STEAM
VENT_TILE = 601
SPRING_DOORS = (
    (58, "HN10_SpaDoorTown", (9, 3), 59, (4, 4)),
    (59, "HN10_SpaDoorCenter", (4, 3), 58, (9, 2)),
)
SERVICES = (
    (58, "HN10_WynautEgg", (4, 7), "lavaridge_egg", "NPC_COLO_Fun_Old_Lady"),
    (58, "HN10_HotSpring", (5, 4), "lavaridge_spring", "NPC_HGSS_Elder"),
    (61, "HN10_LavaridgeHouse", (4, 5), "lavaridge_house", "NPC_HGSS_Elder"),
    (62, "HN10_HerbShop", (7, 7), "lavaridge_herb_shop", "NPC_DPP_PokeMart_Woman"),
    (62, "HN10_Charcoal", (9, 7), "lavaridge_charcoal", "NPC_HGSS_Elder"),
    (63, "HN10_SteamGuide", (17, 22), "lavaridge_steam_guide", "NPC_DPP_PokeMart_Man"),
)


def _map_file(mapping, key):
    return f"Data/Map{mapping[key]:03d}.rxdata"


def paths(mapping):
    return {_map_file(mapping, key) for key in MAPS}


def _event(world, name, point):
    by_name = [row.attrs for row in world.attrs["@events"].values()
               if row.attrs["@name"] == name.encode("ascii")]
    if len(by_name) != 1 or (by_name[0]["@x"], by_name[0]["@y"]) != point:
        raise ValueError(f"Lavaridge perdeu o evento {name} em {point}.")
    return by_name[0]


def _page(world, name, point):
    pages = _event(world, name, point)["@pages"]
    if len(pages) != 1:
        raise ValueError(f"Evento {name} de Lavaridge deve ter exatamente uma página.")
    return pages[0].attrs


def _steam_events():
    for number, (top, bottom) in enumerate(STEAM_PAIRS, 1):
        yield f"HN7_SteamFall_{number}", top, bottom, True
        yield f"HN7_SteamLaunch_{number}", bottom, top, False


def _steam_script(target, falling):
    return f"BlueHoennPilot.lavaridge_steam({target[0]},{target[1]},{'true' if falling else 'false'})"


def _steam_tiles(world):
    (width, height, _), cells = table_values(world.attrs["@data"].data, 3)
    return width, height, cells


def _mark_basement_vents(world):
    width, _, _ = _steam_tiles(world)
    layer = bytearray(world.attrs["@data"].data)
    for _, (x, y) in EXTRA_STEAM:
        # Put the existing in-game vent marker on the floor layer. The
        # launch event can stay invisible, so action-on-tile still works.
        struct.pack_into("<H", layer, 20 + 2 * (x + y * width), VENT_TILE)
    world.attrs["@data"] = RubyData("Table", bytes(layer))


def _neighbors(point):
    x, y = point
    return ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))


def _visited(start, edges):
    visited = {start}
    pending = deque([start])
    while pending:
        for dest in edges[pending.popleft()] - visited:
            visited.add(dest)
            pending.append(dest)
    return visited


def _verify_gym(world, tileset):
    width, height, cells = _steam_tiles(world)
    falls = dict(STEAM_PAIRS)
    launches = {bottom: top for top, bottom in STEAM_PAIRS}
    vents = set(falls) | set(launches)
    walls = {(e.attrs["@x"], e.attrs["@y"]) for e in world.attrs["@events"].values()} - vents
    walkable = {(x, y) for x in range(width) for y in range(height)
                if (x, y) not in walls and open_tile(world, tileset, x, y)}
    if GYM_ENTRY not in walkable or not vents <= walkable:
        raise ValueError("Ginásio de Lavaridge com piso bloqueado na entrada ou em uma saída de vapor.")
    for _, (x, y) in EXTRA_STEAM:
        if cells[x + width * y] != VENT_TILE:
            raise ValueError(f"Saída de vapor sem marca no piso em {(x,y)}.")

    forward = {p: {falls.get(dest, dest) for dest in _neighbors(p) if dest in walkable}
               for p in walkable}
    for bottom, top in launches.items():
        forward[bottom].add(top)
    reverse = {p: set() for p in walkable}
    for start, targets in forward.items():
        for target in targets:
            reverse[target].add(start)
    outbound = _visited(GYM_ENTRY, forward)
    back = _visited(GYM_ENTRY, reverse)
    if not vents <= outbound & back or not set(_neighbors(GYM_LEADER)) & outbound & back:
        raise ValueError("O circuito de vapor de Lavaridge perdeu a ida ou volta de uma sala.")


def verify(read, mapping):
    worlds = {key: loads(read(_map_file(mapping, key))) for key in MAPS}
    tilesets = loads(read("Data/Tilesets.rxdata"))
    for key, name, point, handler, sprite in SERVICES:
        page = _page(worlds[key], name, point)
        wanted = f"BlueHoennPilot.{handler}".encode("ascii")
        if (page["@trigger"] != 0 or page["@graphic"].attrs["@character_name"] != sprite.encode("ascii")
                or page["@list"][0].attrs["@parameters"] != [wanted]):
            raise ValueError(f"Serviço de Lavaridge desconectado: {name}.")
    for key, name, point, other, landing in SPRING_DOORS:
        page = _page(worlds[key], name, point)
        transfers = [c.attrs["@parameters"][:4] for c in page["@list"] if c.attrs["@code"] == 201]
        target = worlds[other]
        if (page["@trigger"] != 1 or transfers != [[0, mapping[other], *landing]]
                or not open_tile(target, tilesets[target.attrs["@tileset_id"]], *landing)):
            raise ValueError(f"Porta da fonte termal sem retorno: {name}.")
    gym = worlds[GYM]
    for name, point, target, falling in _steam_events():
        page = _page(gym, name, point)
        if (page["@trigger"] != int(falling) or not page["@through"]
                or page["@list"][0].attrs["@parameters"] != [_steam_script(target, falling).encode("ascii")]):
            raise ValueError(f"Rota de vapor incorreta: {name}.")
    _verify_gym(gym, tilesets[gym.attrs["@tileset_id"]])


def overlay(read, mapping):
    worlds = {key: loads(read(_map_file(mapping, key))) for key in MAPS}
    tilesets = loads(read("Data/Tilesets.rxdata"))
    for key, name, (x, y), handler, sprite in SERVICES:
        world = worlds[key]
        tileset = tilesets[world.attrs["@tileset_id"]]
        if not any(open_tile(world, tileset, *p) for p in _neighbors((x, y))):
            raise ValueError(f"O serviço {name} de Lavaridge está sem acesso.")
        append_event(world, name, x, y, event_page(script=f"BlueHoennPilot.{handler}", sprite=sprite))
    for key, name, (x, y), other, landing in SPRING_DOORS:
        append_event(worlds[key], name, x, y, event_page(warp=(mapping[other], *landing), touch=True))
    gym = worlds[GYM]
    _mark_basement_vents(gym)
    old_vents = {e.attrs["@name"] for e in gym.attrs["@events"].values()}
    for name, point, target, falling in _steam_events():
        page = event_page(script=_steam_script(target, falling), touch=falling)
        page.attrs["@through"] = True
        if name.encode("ascii") in old_vents:
            _event(gym, name, point)["@pages"] = [page]
        else:
            append_event(gym, name, *point, page)
    output = {_map_file(mapping, key): serialize(world, EVENT_CLASSES) for key, world in worlds.items()}
    verify(lambda path: output[path] if path in output else read(path), mapping)
    return output
