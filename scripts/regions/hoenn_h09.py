"""Install the Fallarbor and Mt. Chimney chapter onto the shared Hoenn maps."""

from __future__ import annotations

import struct

from hoenn_qa_phase3 import assemble_encounters, parse_reference_encounters
from pilot_hoenn import EVENT_CLASSES, PNG, append_event, command, event_page, open_tile, ruby, serialize
from server.ruby_marshal import RubyData, RubyObject, loads

FALLARBOR_FIELD = "fallarbor_chimney"
TRAINERS = "PBS/trainers_hoenn_pilot.txt"
ITEMS = "PBS/items_hoenn_fallarbor.txt"
ENCOUNTERS = "PBS/encounters_hoenn_pilot.txt"
MAP_METADATA = "PBS/map_metadata_hoenn_pilot.txt"
MAP_INFOS = "Data/MapInfos.rxdata"
TILESETS = "Data/Tilesets.rxdata"
ROUTE115 = 129
ROUTE115_TILESET = 51
ROUTE115_NEW_ART = "Graphics/Autotiles/RSE_Water Rock Large2.png"
ROUTE115_INSTALLED_ART = "Graphics/Autotiles/BLUE_HOENN_RSE_Water Rock Large2.png"
ROUTE115_FALLS_DOOR = "HN7_Future_METEOR_ROUTE115"
ROUTE115_RETURN = "HN9_MeteorFallsReturn"
ITEM_DATA = b"""[METEORITE_RSE]
Name = Meteorito de Cozmo
NamePlural = Meteoritos de Cozmo
Pocket = 8
Price = 0
Flags = KeyItem
Description = A amostra recolhida da maquina de Mt. Chimney.
#-------------------------------
[HOENN_GOGGLES]
Name = Go-Goggles
NamePlural = Go-Goggles
Pocket = 8
Price = 0
Flags = KeyItem
Description = Protegem os olhos da areia no deserto da Rota 111.
"""

WINSTRATE = (
    ("YOUNGSTER", "Ivo", (("TAILLOW", 17), ("ZIGZAGOON", 18))),
    ("LASS", "Helena", (("ROSELIA", 19),)),
    ("HIKER", "Bento", (("GEODUDE", 17), ("MACHOP", 19))),
    ("LASS", "Cora", (("MAWILE", 20),)),
)

ACTORS = (
    (56, "HN9_CozmoLab", (7, 5), "cozmo_lab", "trainer_SCIENTIST"),
    (58, "HN9_Goggles", (6, 16), "lavaridge_goggles", "trainer_HIKER"),
    (117, "HN9_DesertSign", (8, 65), "route111_desert_sign", ""),
    (118, "HN9_Winstrate", (5, 5), "winstrate_challenge", "trainer_HIKER"),
    (120, "HN9_Rest", (8, 7), "route111_rest", "trainer_LASS"),
    (128, "HN9_Lanette", (9, 8), "lanette_pc", "NPC_B2W2_Scientist_Woman"),
    (191, "HN9_MeteorMagma", (33, 20), "meteor_falls_ambush", "trainer_YOUNGSTER"),
    (191, "HN9_MeteorAqua", (35, 21), "meteor_falls_ambush", "NPC_ORAS_Aqua_Grunt_Man"),
)
COZMO = "HN7_MeteorFalls_Ambush"
COZMO_POINT = (34, 20)
GUARD = b"BlueHoennPilot.jagged_pass_open?"
DENIED = b"BlueHoennPilot.jagged_pass_closed"
DOORS = (
    (121, "HN_DOOR_91_B", (6, 46), (180, 14, 42)),
    (178, "HN_DOOR_90_A", (21, 42), (180, 13, 7)),
    (180, "HN_DOOR_90_B", (13, 6), (178, 21, 43)),
)
DOOR_STYLES = ([201], [250, 223, 106, 201, 223])
MAPS = frozenset(key for key, *_ in (*ACTORS, *DOORS))


def map_file(mapping, key):
    return f"Data/Map{mapping[key]:03}.rxdata"


def installed_paths(mapping):
    return {TRAINERS, ITEMS, *(map_file(mapping, key) for key in MAPS)}


def route115_paths(mapping):
    return {map_file(mapping, ROUTE115), MAP_INFOS, MAP_METADATA, ENCOUNTERS,
            TILESETS, ROUTE115_INSTALLED_ART}


def named_event(world, name):
    matches = [event.attrs for event in world.attrs["@events"].values() if event.attrs["@name"] == name.encode("ascii")]
    if len(matches) != 1:
        raise ValueError(f"Evento de Fallarbor ausente ou duplicado: {name}.")
    return matches[0]


def page_at(world, name, at):
    event = named_event(world, name)
    if (event["@x"], event["@y"]) != at or len(event["@pages"]) != 1:
        raise ValueError(f"Posição ou páginas de Fallarbor divergentes: {name}.")
    return event["@pages"][0].attrs


def trainer_overlay(raw, *, apply=False):
    extra = []
    normalized = raw.replace(b"\r\n", b"\n")
    for trainer_type, name, team in WINSTRATE:
        header = f"[{trainer_type},{name},118]".encode("ascii")
        lines = [header, b"LoseText = Obrigado pela batalha!"]
        lines.extend(f"Pokemon = {species},{level}".encode("ascii") for species, level in team)
        lines.append(b"#-------------------------------")
        block = b"\n".join(lines)
        if apply and header in normalized:
            raise ValueError(f"Treinador Winstrate já cadastrado: {name}.")
        if not apply and (normalized.count(header) != 1 or block not in normalized):
            raise ValueError(f"Equipe Winstrate inválida: {name}.")
        extra.append(block)
    return raw.rstrip(b"\r\n") + b"\n" + b"\n".join(extra) + b"\n" if apply else raw


def scripted_actor(world, name, at, handler, sprite):
    page = page_at(world, name, at)
    commands = [cmd.attrs for cmd in page["@list"]]
    if (page["@trigger"] != 0 or page["@through"] or page["@graphic"].attrs["@character_name"] != sprite.encode("ascii")
            or [(cmd["@code"], cmd["@parameters"]) for cmd in commands] != [
                (355, [f"BlueHoennPilot.{handler}".encode("ascii")]), (0, [])]):
        raise ValueError(f"Interação de Fallarbor inválida: {name}.")


def gate_page(world, name, at, mapping, dest, *, apply=False):
    page = page_at(world, name, at)
    native = (mapping[dest[0]], *dest[1:])
    ops = page["@list"]
    transfers = [cmd for cmd in ops if cmd.attrs["@code"] == 201]
    if page["@trigger"] != 1 or len(transfers) != 1 or transfers[0].attrs["@parameters"][:4] != [0, *native]:
        raise ValueError(f"Travessia de Jagged Pass divergente: {name}.")
    if apply:
        transfer_body = ops[:-1]
        if [cmd.attrs["@code"] for cmd in transfer_body] not in DOOR_STYLES or ops[-1].attrs["@code"] != 0:
            raise ValueError(f"Porta original de Jagged Pass já modificada: {name}.")
        fallback = command(355, DENIED)
        for cmd in [*transfer_body, fallback]:
            cmd.attrs["@indent"] = 1
        page["@list"] = [command(111, 12, GUARD), *transfer_body,
                         command(411), fallback, command(412), command(0)]
        return
    codes = [cmd.attrs["@code"] for cmd in ops]
    transfer_codes = codes[1:-4]
    if (codes[:1] != [111] or transfer_codes not in DOOR_STYLES or codes[-4:] != [411, 355, 412, 0]
            or ops[0].attrs["@parameters"] != [12, GUARD] or ops[-3].attrs["@parameters"] != [DENIED]
            or [cmd.attrs["@indent"] for cmd in ops] != [0, *([1] * len(transfer_codes)), 0, 1, 0, 0]):
        raise ValueError(f"Controle de Jagged Pass inválido: {name}.")


def verify_fallarbor(read, mapping):
    worlds = {key: loads(read(map_file(mapping, key))) for key in MAPS}
    for key, name, at, handler, sprite in ACTORS:
        scripted_actor(worlds[key], name, at, handler, sprite)
    scripted_actor(worlds[191], COZMO, COZMO_POINT, "meteor_falls_ambush", "trainer_SCIENTIST")
    for key, name, at, dest in DOORS:
        gate_page(worlds[key], name, at, mapping, dest)
    trainer_overlay(read(TRAINERS))
    if read(ITEMS) != ITEM_DATA:
        raise ValueError("Itens de história de Fallarbor divergentes.")
    if ROUTE115 in mapping:
        verify_route115(read, mapping, worlds[191])


def check_route115_door(world, name, point, target):
    page = page_at(world, name, point)
    if page["@trigger"] != 1 or page["@list"] != route115_door(target).attrs["@list"]:
        raise ValueError(f"Porta da Rota 115 sem retorno auditado: {name}.")


def route115_door(target):
    page = event_page(warp=target, touch=True)
    # Use the complete Essentials door sequence before PBS compilation.
    sound = ruby("RPG::AudioFile", name=b"Exit Door", volume=80, pitch=100)
    black = RubyData("Tone", struct.pack("<4d", -255, -255, -255, 0))
    clear = RubyData("Tone", struct.pack("<4d", 0, 0, 0, 0))
    page.attrs["@list"] = [
        command(250, sound), command(223, black, 6), command(106, 8),
        command(201, 0, *target, 2, 1), command(223, clear, 6), command(0),
    ]
    return page


def verify_route115(read, mapping, falls):
    map_id = mapping[ROUTE115]
    world = loads(read(map_file(mapping, ROUTE115)))
    if len(world.attrs["@events"]) != 1:
        raise ValueError("A Rota 115 ganhou eventos fora da passagem auditada.")
    check_route115_door(falls, ROUTE115_FALLS_DOOR, (13, 43), (map_id, 27, 38))
    check_route115_door(world, ROUTE115_RETURN, (27, 37), (mapping[191], 13, 42))
    tiles = loads(read(TILESETS))
    if (not open_tile(falls, tiles[falls.attrs["@tileset_id"]], 13, 42)
            or not open_tile(world, tiles[world.attrs["@tileset_id"]], 27, 38)):
        raise ValueError("A porta da Rota 115 perdeu a célula de chegada.")
    if tiles[world.attrs["@tileset_id"]].attrs["@tileset_name"] != b"BLUE_HOENN_RSE_Outside":
        raise ValueError("Tileset da Rota 115 não auditado.")
    for name in (MAP_METADATA, ENCOUNTERS):
        if read(name).splitlines().count(f"[{map_id}]".encode("ascii")) != 1:
            raise ValueError(f"Mapa da Rota 115 sem seção exclusiva: {name}.")


def add_route115(read, read_source, mapping, falls):
    map_id = mapping[ROUTE115]
    infos = loads(read(MAP_INFOS))
    if map_id in infos:
        raise ValueError("MapID da Rota 115 ocupado.")
    world = loads(read_source("Data/Map129.rxdata"))
    if not isinstance(world, RubyObject) or world.name != "RPG::Map" or world.attrs["@tileset_id"] != ROUTE115_TILESET:
        raise ValueError("A geometria da Rota 115 diverge da fonte fixada.")
    private_tiles = loads(read_source(TILESETS))
    route_tiles = private_tiles[ROUTE115_TILESET]
    if route_tiles.attrs["@tileset_name"] != b"RSE_Outside":
        raise ValueError("Tileset da Rota 115 diverge da fonte fixada.")
    for field in ("@panorama_name", "@fog_name", "@battleback_name"):
        route_tiles.attrs[field] = b""
    route_tiles.attrs["@tileset_name"] = b"BLUE_HOENN_RSE_Outside"
    route_tiles.attrs["@autotile_names"] = [
        b"BLUE_HOENN_" + name if name else b"" for name in route_tiles.attrs["@autotile_names"]
    ]
    tiles = loads(read(TILESETS))
    audio = ruby("RPG::AudioFile", name=b"", volume=100, pitch=100)
    world.attrs.update({"@events": {}, "@tileset_id": len(tiles), "@encounter_list": [],
                        "@encounter_step": 30, "@autoplay_bgm": False, "@autoplay_bgs": False,
                        "@bgm": audio, "@bgs": audio})
    tiles.append(route_tiles)
    entrance = named_event(falls, ROUTE115_FALLS_DOOR)
    if (entrance["@x"], entrance["@y"]) != (13, 43):
        raise ValueError("A saída original de Meteor Falls foi movida.")
    entrance["@pages"] = [route115_door((map_id, 27, 38))]
    append_event(world, ROUTE115_RETURN, 27, 37, route115_door((mapping[191], 13, 42)))
    order = max(info.attrs.get("@order", 0) for info in infos.values()) + 1
    infos[map_id] = ruby("RPG::MapInfo", name=b"Rota 115", parent_id=0, order=order,
                        expanded=False, scroll_x=0, scroll_y=0)
    profiles, _ = parse_reference_encounters(read_source("PBS/encounters.txt").decode("utf-8-sig"), {ROUTE115})
    if profiles.keys() != {ROUTE115} or not {"Land", "Water", "OldRod", "GoodRod", "SuperRod"} <= profiles[ROUTE115].keys():
        raise ValueError("Encontros da Rota 115 ausentes na fonte fixada.")
    blocks, _ = assemble_encounters(profiles, {ROUTE115: map_id}, {}, {})
    art = read_source(ROUTE115_NEW_ART)
    if not art.startswith(PNG):
        raise ValueError("Autotile inválido na origem da Rota 115.")
    return {
        map_file(mapping, ROUTE115): serialize(world, EVENT_CLASSES),
        MAP_INFOS: serialize(infos), TILESETS: serialize(tiles),
        MAP_METADATA: read(MAP_METADATA).rstrip(b"\r\n") + f"\n[{map_id}]\nName = Rota 115\nOutdoor = true\nSnapEdges = true\n".encode("ascii"),
        ENCOUNTERS: read(ENCOUNTERS).rstrip(b"\r\n") + b"\n" + blocks,
        ROUTE115_INSTALLED_ART: art,
    }


def fallarbor_overlay(read, mapping, read_source):
    worlds = {key: loads(read(map_file(mapping, key))) for key in MAPS}
    tiles = loads(read(TILESETS))

    def actor_page(key, at, handler, sprite):
        world = worlds[key]
        tileset = tiles[world.attrs["@tileset_id"]]
        x, y = at
        if not open_tile(world, tileset, x, y) or not any(
            open_tile(world, tileset, x + dx, y + dy) for dx, dy in ((0, 1), (0, -1), (-1, 0), (1, 0))
        ):
            raise ValueError(f"NPC de Fallarbor sem piso auditado: {key} {at}.")
        return event_page(script=f"BlueHoennPilot.{handler}", sprite=sprite)

    for key, name, at, handler, sprite in ACTORS:
        world = worlds[key]
        if any((e.attrs["@x"], e.attrs["@y"]) == at for e in world.attrs["@events"].values()):
            raise ValueError(f"Posição de NPC de Fallarbor ocupada: {key} {at}.")
        append_event(world, name, *at, actor_page(key, at, handler, sprite))
    cozmo = named_event(worlds[191], COZMO)
    if (cozmo["@x"], cozmo["@y"]) != (21, 21):
        raise ValueError("A cena original de Meteor Falls já foi alterada.")
    cozmo["@x"], cozmo["@y"] = COZMO_POINT
    cozmo["@pages"] = [actor_page(191, COZMO_POINT, "meteor_falls_ambush", "trainer_SCIENTIST")]
    for key, name, at, dest in DOORS:
        gate_page(worlds[key], name, at, mapping, dest, apply=True)
    output = add_route115(read, read_source, mapping, worlds[191])
    output.update({map_file(mapping, key): serialize(world, EVENT_CLASSES) for key, world in worlds.items()})
    output.update({TRAINERS: trainer_overlay(read(TRAINERS), apply=True), ITEMS: ITEM_DATA})
    verify_fallarbor(lambda rel: output[rel] if rel in output else read(rel), mapping)
    return output
