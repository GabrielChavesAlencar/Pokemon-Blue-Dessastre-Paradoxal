"""Finish the playable H12 corridor using the installed Hoenn tilesets."""
import struct

from hoenn_h09 import route115_door
from hoenn_h11 import installed_event, named, normalize_doors, original_script, retire
from hoenn_h12_lilycove import map_path
from pilot_hoenn import EVENT_CLASSES, append_event, event_page, open_tile, ruby, serialize, table_values
from server.ruby_marshal import RubyData, loads

FIELD = "pyre_magma_corridor"
MAP_INFOS = "Data/MapInfos.rxdata"
METADATA = "PBS/map_metadata_hoenn_pilot.txt"
ITEMS = "PBS/items_hoenn_h12.txt"
ENCOUNTERS = "PBS/encounters_hoenn_h12.txt"
TRAINERS = "PBS/trainers_hoenn_h12.txt"
SAFARI, ROUTE123 = 140, 142
ADDITIONS = {SAFARI: b"Recepcao da Safari Zone", ROUTE123: b"Route 123"}
EXISTING = (134, 139, 141, *range(182, 190), *range(206, 214))
ITEM_DATA = b"""[MAGMAEMBLEM]
Name = Emblema Magma
NamePlural = Emblemas Magma
Pocket = 8
Price = 0
Flags = KeyItem
Description = A senha para a passagem secreta de Jagged Pass.
"""
TRAINER_DATA = b"""[LASS,Dalia,142]
Pokemon = ROSELIA,32
Pokemon = SWELLOW,32
[YOUNGSTER,Renato,142]
Pokemon = AZUMARILL,32
Pokemon = KECLEON,33
"""

# The new trail winds between grass patches toward the southern landing.
TRAIL = (
    "################################",
    "################################",
    "##############gggg##############",
    "#####gggggg...gggg........######",
    "#####gggggg...............######",
    "#####.............##.......#####",
    "##.........###....##.........###",
    "##.........###.....#.........###",
    "#..........###.................#",
    "...............................#",
    "##............##...............#",
    "##............##....ggggg......#",
    "####................ggggg......#",
    "####..gggggg..............ggg...",
    "####..gggggg......###.....ggg.##",
    "#####.............###.........##",
    "######............##############",
    "################################",
)
SAFARI_ROOM = (
    "####################",
    "####################",
    "##................##",
    "##.......##.......##",
    "##.......##.......##",
    "##................##",
    "##................##",
    "##................##",
    "##................##",
    "##................##",
    "##................##",
    "#########..#########",
    "####################",
)

PYRE_TRANSFERS = (
    (206, (2, 9), 212, (11, 42), (11, 43)),
    (206, (10, 3), 207, (4, 3), (4, 4)),
    (207, (4, 3), 206, (10, 3), (10, 4)),
    (207, (12, 3), 208, (12, 3), (12, 4)),
    (208, (4, 3), 209, (4, 7), (4, 8)),
    (208, (12, 3), 207, (12, 3), (12, 4)),
    (209, (4, 7), 208, (4, 3), (4, 4)),
    (209, (12, 3), 210, (12, 7), (12, 8)),
    (210, (4, 3), 211, (4, 3), (4, 4)),
    (210, (12, 7), 209, (12, 3), (12, 4)),
    (211, (4, 3), 210, (4, 3), (4, 4)),
    (213, (22, 35), 212, (20, 10), (20, 11)),
)
MAGMA_TRANSFERS = (
    (182, (15, 39), 180, (16, 19), (16, 20)),
    (182, (30, 39), 183, (12, 6), (12, 7)),
    (182, (25, 26), 185, (16, 6), (16, 7)),
    (183, (21, 38), 186, (29, 6), (29, 7)),
    (184, (11, 27), 183, (15, 27), (15, 28)),
    (184, (37, 9), 182, (36, 7), (36, 8)),
    (185, (16, 19), 188, (16, 6), (16, 7)),
    (185, (16, 6), 182, (25, 26), (25, 27)),
    (186, (13, 25), 189, (51, 9), (51, 10)),
    (187, (17, 19), 186, (27, 12), (27, 13)),
)
TABLETS = (
    (206, (12, 8), "FIRST"),
    (207, (5, 5), "SECOND"),
    (208, (11, 9), "THIRD"),
    (209, (12, 11), "FOURTH"),
    (210, (12, 10), "FIFTH"),
    (211, (12, 8), "SIXTH"),
)


def paths(mapping):
    return {MAP_INFOS, METADATA, ITEMS, ENCOUNTERS, TRAINERS,
            *(map_path(mapping, key) for key in (*EXISTING, *ADDITIONS))}


def build_map(plan, tileset, palette):
    width, height = len(plan[0]), len(plan)
    if any(len(row) != width for row in plan):
        raise ValueError("Mapa H12 com linhas de larguras diferentes.")
    ground = [palette[symbol] for row in plan for symbol in row]
    cells = ground + [0] * (2 * len(ground))
    table = struct.pack("<5I", 3, width, height, 3, len(cells)) + struct.pack(f"<{len(cells)}H", *cells)
    audio = ruby("RPG::AudioFile", name=b"", volume=100, pitch=100)
    return ruby("RPG::Map", width=width, height=height, tileset_id=tileset, events={},
                data=RubyData("Table", table), bgm=audio, bgs=audio, autoplay_bgm=False,
                autoplay_bgs=False, encounter_list=[], encounter_step=30)


def transfer_script(source, target, point):
    x, y = point
    return f"BlueHoennPilot.stage9_transfer({source},{target},{x},{y})"


def transfer(world, source, point, target, before, after, apply):
    x, y = point
    original_script(world, f"HN9_SourceWarp_{source}_{x}_{y}", transfer_script(source, target, before),
                    transfer_script(source, target, after), apply)


def shift(world, name, before, after, apply):
    event = named(world, name)
    if (event["@x"], event["@y"]) != (before if apply else after):
        raise ValueError(f"Evento de Mt. Pyre/Magma fora do local esperado: {name}.")
    event["@x"], event["@y"] = after
    return event


def clear_path(world, points, tile, apply):
    data = world.attrs["@data"]
    (width, height, _), values = table_values(data.data, 3)
    updated = bytearray(data.data)
    for x, y in points:
        for layer, value in enumerate((tile, 0, 0)):
            index = x + width * (y + height * layer)
            if apply:
                struct.pack_into("<H", updated, 20 + 2 * index, value)
            elif values[index] != value:
                raise ValueError("A passagem de Hoenn perdeu o piso preparado.")
    if apply:
        world.attrs["@data"] = RubyData("Table", bytes(updated))


def process(read, mapping, apply):
    worlds = {key: loads(read(map_path(mapping, key))) for key in EXISTING}
    for world in worlds.values():
        normalize_doors(world, apply)
    for source, point, target, before, after in (*PYRE_TRANSFERS, *MAGMA_TRANSFERS):
        transfer(worlds[source], source, point, target, before, after, apply)
        destination = worlds[target] if target in worlds else loads(read(map_path(mapping, target)))
        if any((event.attrs["@x"], event.attrs["@y"]) == after
               for event in destination.attrs["@events"].values()):
            raise ValueError(f"O retorno do mapa {source} coincide com um evento em {target}.")
    original_script(worlds[189], "HN9_SourceWarp_189_51_9",
                    transfer_script(189, 184, (37, 8)), transfer_script(189, 186, (13, 26)), apply)
    clear_path(worlds[182], ((25, 28),), 1177, apply)
    clear_path(worlds[182], ((x, 38) for x in range(18, 28)), 755, apply)
    clear_path(worlds[186], ((12, 15), (12, 16)), 1177, apply)
    clear_path(worlds[141], ((19, 37),), 385, apply)
    shift(worlds[189], "HN9_Boss_Maxie", (21, 23), (35, 20), apply)
    shift(worlds[189], "HN9_Story_Groudon", (21, 19), (41, 24), apply)
    retire(named(worlds[213], "HN9_Boss_Archie"), apply)
    retire(named(worlds[213], "HN9_Story_PyreOrb"), apply)
    retire(named(worlds[189], "HN9_Story_Groudon"), apply)
    for key, point, tag in TABLETS:
        installed_event(worlds[key], f"HN12_Memorial_{tag}", point,
                        event_page(script=f"BlueHoennPilot.pyre_memorial(:{tag})"), apply)

    gate = named(worlds[139], "HN8_Future_SAFARI_ZONE" if apply else "HN12_SafariEntrance")
    gate_page = route115_door((mapping[SAFARI], 9, 10))
    clear_path(worlds[139], ((37, 5),), 385, apply)
    if apply:
        gate["@name"] = b"HN12_SafariEntrance"
        gate["@pages"] = [gate_page]
    elif gate["@pages"] != [gate_page]:
        raise ValueError("A porta da recepção da Safari Zone diverge.")
    for source, name, point, target in (
        (134, "Route123West", (79, 11), (mapping[ROUTE123], 1, 9)),
        (141, "Route123Pier", (19, 39), (mapping[ROUTE123], 30, 13)),
    ):
        installed_event(worlds[source], f"HN12_{name}", point, route115_door(target), apply)

    route = build_map(TRAIL, worlds[134].attrs["@tileset_id"], {"#": 1049, ".": 385, "g": 421})
    lobby = build_map(SAFARI_ROOM, worlds[206].attrs["@tileset_id"], {"#": 782, ".": 504})
    for world, name, point, target in (
        (route, "WestExit", (0, 9), (mapping[134], 78, 11)),
        (route, "EastExit", (31, 13), (mapping[141], 19, 38)),
        (lobby, "SafariExit", (9, 11), (mapping[139], 37, 6)),
    ):
        append_event(world, f"HN12_{name}", *point, route115_door(target))
    for (x, y), kind, name in (((12, 4), "LASS", "Dalia"), ((24, 11), "YOUNGSTER", "Renato")):
        append_event(route, f"HN12_Trainer_{name}", x, y, event_page(
            script=f'BlueHoennPilot.battle_stage3(:{kind},"{name}",142)', sprite=f"trainer_{kind}"))
    reward = event_page(script="nil", sprite="Object_Ball")
    event_id = append_event(route, "HN12_OrchardBerry", 8, 14, reward)
    original_script(route, "HN12_OrchardBerry", "nil",
                    f'BlueHoennPilot.pickup(:SITRUSBERRY,"ROUTE123_SITRUS",{event_id})', True)
    retire(named(route, "HN12_OrchardBerry"), True)
    append_event(lobby, "HN12_SafariDesk", 9, 6, event_page(
        script="BlueHoennPilot.safari_reception", sprite="NPC_DPP_PokeMart_Man"))

    worlds.update({SAFARI: lobby, ROUTE123: route})
    infos = loads(read(MAP_INFOS))
    metadata = read(METADATA)
    new_metadata = b""
    for key, title in ADDITIONS.items():
        dest = mapping[key]
        header = f"[{dest}]\n".encode("ascii")
        section = header + b"Name = " + title + b"\n"
        if key == ROUTE123:
            section += b"Outdoor = true\n"
        if apply:
            if dest in infos or header in metadata:
                raise ValueError("MapID da Rota 123 ou da recepção do Safari já ocupado.")
            infos[dest] = ruby("RPG::MapInfo", name=title, parent_id=0,
                              order=max(info.attrs.get("@order", 0) for info in infos.values()) + 1,
                              expanded=False, scroll_x=0, scroll_y=0)
        elif dest not in infos or infos[dest].attrs["@name"] != title or section not in metadata:
            raise ValueError("Registro de mapa de H12 divergente.")
        new_metadata += section
    encounters = f"[{mapping[ROUTE123]:03}]\nLand,21\n    45,ODDISH,27,30\n    35,POOCHYENA,27,30\n    20,KECLEON,28,30\n"
    pbs = {ITEMS: ITEM_DATA, ENCOUNTERS: encounters.encode("ascii"), TRAINERS: TRAINER_DATA}
    if not apply:
        if any(loads(read(map_path(mapping, key))) != worlds[key] for key in ADDITIONS):
            raise ValueError("A planta instalada do corredor H12 diverge.")
        if any(read(rel) != data for rel, data in pbs.items()):
            raise ValueError("O PBS dos serviços de H12 diverge.")
        return

    tilesets = loads(read("Data/Tilesets.rxdata"))
    for key, points in (
        (134, ((79, 11), (78, 11))), (141, ((19, 37), (19, 38), (19, 39))),
        (SAFARI, ((9, 6), (9, 10), (9, 11))),
        (ROUTE123, ((0, 9), (1, 9), (12, 4), (8, 14), (24, 11), (30, 13), (31, 13))),
    ):
        world = worlds[key]
        if any(not open_tile(world, tilesets[world.attrs["@tileset_id"]], *point) for point in points):
            raise ValueError(f"Piso fora da passagem em H12: {key}.")
    return {MAP_INFOS: serialize(infos), METADATA: metadata.rstrip(b"\r\n") + b"\n" + new_metadata, **pbs,
            **{map_path(mapping, key): serialize(world, EVENT_CLASSES) for key, world in worlds.items()}}


def overlay(read, mapping):
    return process(read, mapping, True)


def verify(read, mapping):
    process(read, mapping, False)
