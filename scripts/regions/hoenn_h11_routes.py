"""Finish the Route 120/121 corridor and build the Scorched Slab chamber."""
import re
import struct

from hoenn_h09 import route115_door
from hoenn_h11 import METADATA, bridge_events, gone_page, installed_event, named, normalize_doors
from pilot_hoenn import EVENT_CLASSES, append_event, command, event_page, open_tile, ruby, serialize, table_values
from server.ruby_marshal import RubyData, loads

FIELD = "route120_scorched_slab"
ROUTE120, ROUTE121, SLAB, CAVE_PALETTE = 138, 139, 196, 160
MAP_INFOS = "Data/MapInfos.rxdata"
TILESETS = "Data/Tilesets.rxdata"
TRAINERS = "PBS/trainers_hoenn_h11_routes.txt"
SLAB_NAME = b"Scorched Slab"
OUTSIDE_DOOR, OUTSIDE_LANDING = (19, 23), (18, 23)
INSIDE_DOOR, INSIDE_LANDING, SUNNY_DAY = (9, 14), (9, 13), (12, 4)
ROUTE_ENTRIES = (
    (ROUTE120, (35, 89), "YOUNGSTER", "Ivo", (("KECLEON", 30), ("ABSOL", 31))),
    (ROUTE121, (62, 9), "LASS", "Lia", (("GLOOM", 30), ("SWELLOW", 31))),
    (ROUTE121, (75, 11), "YOUNGSTER", "Nilo", (("PELIPPER", 31), ("MANECTRIC", 31))),
)

# Original chamber using the cave tiles already installed by Hoenn.
FLOORPLAN = (
    "####################",
    "####################",
    "########...#########",
    "######........######",
    "#####.....ssss..####",
    "####....##ssss..####",
    "####...###ssss..####",
    "###....##.......####",
    "###.............####",
    "####....#....##.####",
    "#####...#.......####",
    "#####..........#####",
    "####...........#####",
    "####...........#####",
    "########...#########",
    "####################",
    "####################",
)
PALETTE = {"#": 849, ".": 793, "s": 769}
# A break in the west cliff allows embarking, and the rock shelf at the
# mouth provides distinct dry stepping and return tiles.
ORIGINAL_TILES = {
    (8, 18): (1049, 1053, 0), (9, 18): (385, 1053, 0),
    (17, 23): (143, 1056, 0), (18, 23): (143, 1057, 0),
}
LANDING_TILES = dict.fromkeys(ORIGINAL_TILES, (385, 0, 0))


def map_path(mapping, key):
    return f"Data/Map{mapping[key]:03}.rxdata"


def paths(mapping):
    return {MAP_INFOS, METADATA, TRAINERS, *(map_path(mapping, key) for key in (ROUTE120, ROUTE121, SLAB))}


def trainer_data():
    return "".join(
        f"[{kind},{name},{route}]\n" + "".join(f"Pokemon = {species},{level}\n" for species, level in team)
        for route, _point, kind, name, team in ROUTE_ENTRIES
    ).encode("ascii")


def bridge_landings(route, apply):
    # The lower span is at rows 67 and 68. Enable the deck from both
    # dry ends, and clear the elevation when stepping away from either end.
    bridge_events(route, {
        2: ((22, 67), (33, 67)),
        0: ((6, 15), (6, 16), (6, 17), (7, 18),
            (29, 15), (29, 16), (29, 17),
            (21, 67), (21, 68), (34, 67), (34, 68)),
    }, apply)


def shore(world, apply):
    data = world.attrs["@data"]
    (width, height, _), cells = table_values(data.data, 3)
    updated = bytearray(data.data)
    for (x, y), tiles in LANDING_TILES.items():
        slots = [x + width * (y + height * layer) for layer in range(3)]
        expected = ORIGINAL_TILES[x, y] if apply else tiles
        if tuple(cells[i] for i in slots) != expected:
            raise ValueError(f"A margem da Scorched Slab mudou em {x}, {y}.")
        if apply:
            for i, tile in zip(slots, tiles):
                struct.pack_into("<H", updated, 20 + i * 2, tile)
    if apply:
        world.attrs["@data"] = RubyData("Table", bytes(updated))


def slab_door(world, mapping, apply):
    page = route115_door((mapping[SLAB], *INSIDE_LANDING))
    event = named(world, "HN8_Future_SCORCHED_SLAB" if apply else "HN11_SlabDoor")
    if (event["@x"], event["@y"]) != OUTSIDE_DOOR:
        raise ValueError("A entrada da Scorched Slab mudou de posição.")
    if apply:
        placeholder = event_page(script="BlueHoennPilot.stage8_future_gate(:SCORCHED_SLAB)", touch=True)
        if event["@pages"] != [placeholder]:
            raise ValueError("A entrada provisória da Scorched Slab diverge.")
        event["@name"] = b"HN11_SlabDoor"
        event["@pages"] = [page]
    elif event["@pages"] != [page]:
        raise ValueError("A entrada da Scorched Slab perdeu a transferência.")


def build_slab(mapping, tileset_id):
    width, height = len(FLOORPLAN[0]), len(FLOORPLAN)
    if any(len(row) != width for row in FLOORPLAN):
        raise ValueError("A planta da Scorched Slab precisa ser retangular.")
    ground = [PALETTE[symbol] for row in FLOORPLAN for symbol in row]
    cells = ground + [0] * (2 * len(ground))
    table = struct.pack("<5I", 3, width, height, 3, len(cells)) + struct.pack(f"<{len(cells)}H", *cells)
    audio = ruby("RPG::AudioFile", name=b"", volume=100, pitch=100)
    world = ruby("RPG::Map", width=width, height=height, tileset_id=tileset_id, events={},
                 data=RubyData("Table", table), bgm=audio, bgs=audio, autoplay_bgm=False,
                 autoplay_bgs=False, encounter_list=[], encounter_step=30)
    append_event(world, "HN11_SlabExit", *INSIDE_DOOR,
                 route115_door((mapping[ROUTE120], *OUTSIDE_LANDING)))
    reward = event_page(script="BlueHoennPilot.slab_sunny_day(@event_id)", sprite="Object_Ball")
    reward_id = append_event(world, "HN11_SunnyDay", *SUNNY_DAY, reward)
    world.attrs["@events"][reward_id].attrs["@pages"].append(gone_page())
    return world


def route_metadata(raw, mapping, apply):
    header = f"[{mapping[ROUTE120]}]"
    parts = re.split(r"(?=^\[\d+\]\r?$)", raw.decode("utf-8"), flags=re.MULTILINE)
    sections = [i for i, part in enumerate(parts) if part.splitlines()[:1] == [header]]
    if len(sections) != 1:
        raise ValueError("Metadados da Rota 120 ausentes ou duplicados.")
    i = sections[0]
    weather = re.findall(r"(?m)^Weather\s*=\s*([^\r\n]+)", parts[i])
    slab_section = f"[{mapping[SLAB]}]\nName = {SLAB_NAME.decode('ascii')}\n"
    has_slab = any(part.splitlines()[:1] == [f"[{mapping[SLAB]}]"] for part in parts)
    if weather != ([] if apply else ["Rain,100"]) or has_slab == apply:
        raise ValueError("Clima da Rota 120 ou registro da Scorched Slab divergente.")
    if apply:
        parts[i] = parts[i].rstrip("\r\n") + "\nWeather = Rain,100\n"
        return ("".join(parts).rstrip("\r\n") + "\n" + slab_section).encode("utf-8")
    if not any(part.strip() == slab_section.strip() for part in parts):
        raise ValueError("Metadados da Scorched Slab divergentes.")


def process(read, mapping, apply):
    routes = {key: loads(read(map_path(mapping, key))) for key in (ROUTE120, ROUTE121)}
    tilesets = loads(read(TILESETS))
    cave = loads(read(map_path(mapping, CAVE_PALETTE)))
    cave_tileset = cave.attrs["@tileset_id"]
    if tilesets[cave_tileset].attrs["@tileset_name"] != b"BLUE_HOENN_RSE_Caves":
        raise ValueError("Tileset instalado de cavernas de Hoenn divergente.")
    slab = build_slab(mapping, cave_tileset)
    for at in (INSIDE_DOOR, INSIDE_LANDING, SUNNY_DAY):
        if not open_tile(slab, tilesets[cave_tileset], *at):
            raise ValueError("A Scorched Slab perdeu uma célula de acesso.")
    if not apply and loads(read(map_path(mapping, SLAB))) != slab:
        raise ValueError("Mapa da Scorched Slab divergente.")

    for world in routes.values():
        normalize_doors(world, apply)
    route = routes[ROUTE120]
    shore(route, apply)
    slab_door(route, mapping, apply)
    bridge_landings(route, apply)
    route_tiles = tilesets[route.attrs["@tileset_id"]]
    if not all(open_tile(route, route_tiles, *at) for at in (*LANDING_TILES, OUTSIDE_DOOR)):
        raise ValueError("O desembarque da Scorched Slab perdeu piso caminhável.")

    for key, at, kind, name, _team in ROUTE_ENTRIES:
        world = routes[key]
        if not open_tile(world, tilesets[world.attrs["@tileset_id"]], *at):
            raise ValueError(f"Treinador de H11 fora da trilha: {name}.")
        page = event_page(script=f'BlueHoennPilot.battle_stage3(:{kind},"{name}",{key})', sprite=f"trainer_{kind}")
        installed_event(world, f"HN11_RouteTrainer_{name}", at, page, apply)

    infos = loads(read(MAP_INFOS))
    dest = mapping[SLAB]
    metadata = route_metadata(read(METADATA), mapping, apply)
    if apply:
        if dest in infos:
            raise ValueError("MapID da Scorched Slab já indexado.")
        order = max(info.attrs.get("@order", 0) for info in infos.values()) + 1
        infos[dest] = ruby("RPG::MapInfo", name=SLAB_NAME, parent_id=0, order=order,
                          expanded=False, scroll_x=0, scroll_y=0)
        return {MAP_INFOS: serialize(infos), METADATA: metadata, TRAINERS: trainer_data(),
                map_path(mapping, SLAB): serialize(slab, EVENT_CLASSES),
                **{map_path(mapping, key): serialize(world, EVENT_CLASSES) for key, world in routes.items()}}
    if dest not in infos or infos[dest].attrs["@name"] != SLAB_NAME or read(TRAINERS) != trainer_data():
        raise ValueError("Índice da Scorched Slab ou treinadores das rotas divergentes.")


def verify(read, mapping):
    process(read, mapping, False)


def overlay(read, mapping):
    writes = process(read, mapping, True)
    verify(lambda rel: writes[rel] if rel in writes else read(rel), mapping)
    return writes
