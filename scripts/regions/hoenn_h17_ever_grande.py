"""Restore the existing southern Ever Grande doors and healing counter."""

import struct

from hoenn_h11 import installed_event
from hoenn_h14_dive import Terrain, event_anchors, map_file
from pilot_hoenn import EVENT_CLASSES, append_event, command, event_page, serialize, table_values
from server.ruby_marshal import RubyData, loads


FIELD = "ever_grande_south"
B1F_FIELD = "victory_road_b1f"
SOUTH, CENTER, ROAD = 91, 92, 250
DOORS = (
    (CENTER, (9, 10), (27, 9), "HN17_EverGrandeCenterExit"),
    (ROAD, (21, 44), (18, 2), "HN17_VictoryRoadSouthExit"),
)


def ever_grande_paths(mapping):
    return {map_file(mapping[key]) for key in (CENTER, ROAD)}


def ever_grande_overlay(read, mapping, *, apply=False):
    worlds = {key: loads(read(map_file(mapping[key]))) for key in (SOUTH, CENTER, ROAD)}
    tilesets = loads(read("Data/Tilesets.rxdata"))
    outside = Terrain(worlds[SOUTH], tilesets)
    for key, point, arrival, name in DOORS:
        world = worlds[key]
        terrain = Terrain(world, tilesets)
        if (not terrain.floor(*point) or not outside.floor(*arrival) or
                arrival in event_anchors(worlds[SOUTH]) or
                (apply and point in event_anchors(world))):
            raise ValueError(f"A porta sul de Ever Grande perdeu o piso livre: {name}.")
        page = event_page(script=f"BlueHoennPilot.stage10_transfer({key},{SOUTH},{arrival[0]},{arrival[1]})",
                          touch=True)
        installed_event(world, name, point, page, apply)
    center = worlds[CENTER]
    terrain = Terrain(center, tilesets)
    for at in ((9, 9), (9, 4)):
        if not terrain.floor(*at) or ((apply or at == (9, 9)) and at in event_anchors(center)):
            raise ValueError("O Centro de Ever Grande perdeu a chegada ou o balcão.")
    installed_event(center, "HN17_EverGrandeNurse", (9, 4),
                    event_page(script="BlueHoennPilot.heal", sprite="NPC_DPP_PokeCenter_Nurse"), apply)
    if apply:
        return {map_file(mapping[key]): serialize(worlds[key], EVENT_CLASSES) for key in (CENTER, ROAD)}
    return {}


def b1f_paths(mapping):
    return {map_file(mapping[251])}


def b1f_overlay(read, mapping, *, apply=False):
    path, = b1f_paths(mapping)
    world = loads(read(path))
    terrain = Terrain(world, loads(read("Data/Tilesets.rxdata")))
    events = event_anchors(world)
    boulder = events.get((14, 15))
    if boulder is None or boulder.attrs["@name"] != b"HN_QA4_strength_251_14_15":
        raise ValueError("A pedra de Strength do B1F perdeu sua posição.")
    if any(not terrain.floor(*pt) or pt in events for pt in ((13, 15), (14, 14), (15, 15), (35, 31))):
        raise ValueError("O nicho de Strength ou a chegada da escada do B1F ficou obstruída.")
    for row, tile in ((13, 461), (14, 469)):
        if any(next(terrain.stack(x, row), None) != tile for x in range(28, 34)):
            raise ValueError("O tablado existente do B1F diverge da geometria verificada.")
    data = world.attrs["@data"].data
    (width, height, layers), cells = table_values(data, 3)
    slots = [13 + width * (14 + height * z) for z in range(layers)]
    original = (409, 450 if apply else 0, 0)
    if tuple(cells[index] for index in slots) != original or (13, 14) in events:
        raise ValueError("A casa de apoio para empurrar a pedra do B1F diverge da base.")
    if not apply:
        return {}
    # Remove one wall-edge tile over the existing floor. The alcove lets the
    # player stand to the left and push the boulder into the existing pocket.
    updated = bytearray(data)
    struct.pack_into("<H", updated, 20 + 2 * slots[1], 0)
    world.attrs["@data"] = RubyData("Table", bytes(updated))
    return {path: serialize(world, EVENT_CLASSES)}


B2F_FIELD = "victory_road_b2f"
B2F_RAMPS = (
    # One access through the east ledge and one off the western deck.
    ((49, 25), 1, (441, 477, 0)),
    ((21, 25), 2, (409, 0, 469)),
)


def b2f_paths(mapping):
    return {map_file(mapping[252])}


def b2f_overlay(read, mapping, *, apply=False):
    path, = b2f_paths(mapping)
    world = loads(read(path))
    terrain = Terrain(world, loads(read("Data/Tilesets.rxdata")))
    events = event_anchors(world)
    if any(pt in events or not terrain.floor(*pt) for pt in
           ((49, 24), (49, 26), (21, 26), (13, 31), (26, 18), (50, 8))):
        raise ValueError("Uma chegada ou margem necessária do B2F ficou obstruída.")
    data = world.attrs["@data"].data
    (width, height, layers), cells = table_values(data, 3)
    updated = bytearray(data)
    for (x, y), layer, original in B2F_RAMPS:
        slots = [x + width * (y + height * z) for z in range(layers)]
        expected = list(original)
        if not apply:
            expected[layer] = 429
        if [cells[index] for index in slots] != expected or (x, y) in events:
            raise ValueError(f"A rampa de Victory Road em {x},{y} diverge do terreno verificado.")
        if apply:
            struct.pack_into("<H", updated, 20 + 2 * slots[layer], 429)
    if not apply:
        return {}
    world.attrs["@data"] = RubyData("Table", bytes(updated))
    return {path: serialize(world, EVENT_CLASSES)}

FIELD_MOVES = "victory_road_field_moves"
DARK_FLOORS = (251, 252)
B2F_ROCK = (40, 18)
B2F_ROCK_NAME = "HN17_B2FEastBankRock"
# The two rock ledges cover uninterrupted native water in the lower layer.
B2F_CHANNEL = ((29, 18, 160), (30, 18, 144))


def b2f_field_overlay(read, mapping, *, apply=False):
    path, = b2f_paths(mapping)
    world = loads(read(path))
    terrain = Terrain(world, loads(read("Data/Tilesets.rxdata")))
    events = event_anchors(world)
    if not all(terrain.floor(*point) for point in (B2F_ROCK, (41, 18), (27, 18))):
        raise ValueError("As margens de Surf do B2F perderam o piso.")
    if not all(terrain.tag(*point) == 7 for point in ((28, 18), (31, 18), (39, 18))):
        raise ValueError("As margens do B2F não dão mais acesso à água.")
    data = world.attrs["@data"].data
    updated = bytearray(data)
    for x, y, top in B2F_CHANNEL:
        start = x + y * terrain.width
        layer = terrain.width * terrain.height
        cells = tuple(terrain.cells[start + z * layer] for z in range(terrain.layers))
        if cells != (48, top if apply else 0, 0) or (x, y) in events:
            raise ValueError("O canal do B2F diverge da água auditada.")
        if apply:
            struct.pack_into("<H", updated, 20 + 2 * (start + layer), 0)
    if apply:
        page = event_page(script="nil", sprite="Object_RockSmash")
        event_id = append_event(world, B2F_ROCK_NAME, *B2F_ROCK, page)
        page.attrs["@list"][0] = command(355, f"BlueHoennPilot.rock_smash_obstacle({event_id})".encode("ascii"))
        clear = event_page(script="nil", touch=True)
        clear.attrs["@condition"].attrs["@self_switch_valid"] = True
        clear.attrs["@list"] = [command(0)]
        world.attrs["@events"][event_id].attrs["@pages"].append(clear)
        world.attrs["@data"] = RubyData("Table", bytes(updated))
        return {path: serialize(world, EVENT_CLASSES)}

    rock = events.get(B2F_ROCK)
    if not rock or rock.attrs["@name"] != B2F_ROCK_NAME.encode("ascii") or len(rock.attrs["@pages"]) != 2:
        raise ValueError("A pedra de Rock Smash da margem do B2F está ausente.")
    intact, clear = (page.attrs for page in rock.attrs["@pages"])
    handler = f'BlueHoennPilot.rock_smash_obstacle({rock.attrs["@id"]})'.encode("ascii")
    if (intact["@through"] or intact["@trigger"] != 0 or
            intact["@graphic"].attrs["@character_name"] != b"Object_RockSmash" or
            intact["@list"][0].attrs["@parameters"] != [handler] or
            not clear["@through"] or not clear["@condition"].attrs["@self_switch_valid"] or
            clear["@condition"].attrs["@self_switch_ch"] != b"A"):
        raise ValueError("O evento de Rock Smash do B2F está inválido.")
    return {}
