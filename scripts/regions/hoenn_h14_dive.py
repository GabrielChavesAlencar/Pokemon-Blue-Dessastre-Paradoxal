"""Prove the coordinates and reciprocal passages for Hoenn's native Dive."""
from __future__ import annotations

import hashlib
import re
import struct
from itertools import groupby

from pilot_hoenn import EVENT_CLASSES, append_event, command, event_page, ruby, serialize, table_values
from server.ruby_marshal import loads, text


FIELD = "route126_dive"
NETWORK_FIELD = "dive_network"
ROUTE129_FIELD = "route129_dive"
ROUTE129 = {150: 262}
ROUTE105 = {107: 256}
ROUTE105_FIELD = "route105_dive"
ROUTE105_NAME = b"Rota 105 Submersa"
METADATA = "PBS/map_metadata_hoenn_pilot.txt"
LINKS = "Data/blue-hoenn-dive-links.txt"
LINKS_HEADER = "BLUE_HOENN_DIVE_LINKS_V1"
SURFACE, UNDERWATER = 147, 259
LEGACY_PAIR = {SURFACE: UNDERWATER}
PAIRS = {83: 255, 146: 258, SURFACE: UNDERWATER, 148: 260, 149: 261, 155: 263}
DIVE_CELLS = {83: 18, 107: 24, 146: 24, 147: 1349, 148: 3132, 149: 491, 144: 136, 150: 12, 155: 34, 164: 12}
PARTIAL_ROUTES = frozenset((146, 148))
DEEP_WATER, NEUTRAL = 5, 13
HEADER = re.compile(rb"(?m)^\[(\d+)\][ \t]*\r?\n")
DIVE_MAP = re.compile(rb"(?mi)^[ \t]*DiveMap[ \t]*=[ \t]*([^\r\n]+)")

# Reauthor existing cave entrances and their landing cells. The city well
# connects the real city pool to the separate cave mouth found in the source.
PASSAGES = (
    ("HN14_SootopolisEntrance", 259, (45, 65), 255, (29, 74), 8, None),
    ("HN14_SootopolisExit", 255, (29, 75), 259, (45, 66), 2, "HN10_Warp_255_29_75"),
    ("HN14_SootopolisUp", 255, (29, 72), 255, (29, 57), 2, None),
    ("HN14_SootopolisDown", 255, (29, 56), 255, (29, 73), 2, None),
    ("HN14_SeafloorApproach", 261, (38, 26), 266, (14, 38), 2, "HN10_Warp_261_38_26"),
    ("HN14_SeafloorRetreat", 266, (14, 40), 261, (38, 27), 2, "HN10_Warp_266_14_40"),
)
PASSAGE_MAPS = frozenset(row[1] for row in PASSAGES)


def map_file(map_id: int) -> str:
    return f"Data/Map{map_id:03}.rxdata"


def route_catalog(read, mapping: dict[int, int]) -> dict[int, int]:
    infos = loads(read("Data/MapInfos.rxdata"))
    routes = {}
    for destination in mapping.values():
        match = re.fullmatch(r"(?:Route|Rota) (\d+)", text(infos[destination].attrs["@name"]))
        if not match:
            continue
        route = int(match[1])
        if route in routes:
            raise ValueError(f"Rota de Hoenn aparece em dois mapas: {route}.")
        routes[route] = destination
    if routes.keys() != set(range(101, 135)) or routes[126] != mapping[SURFACE]:
        raise ValueError("O catálogo de Hoenn deve conter as rotas 101 a 134.")
    return routes


class Terrain:
    def __init__(self, world, tilesets):
        data = world.attrs
        (self.width, self.height, self.layers), self.cells = table_values(data["@data"].data, 3)
        tiles = tilesets[data["@tileset_id"]].attrs
        self.tags = table_values(tiles["@terrain_tags"].data)[1]
        self.passages = table_values(tiles["@passages"].data)[1]
        self.priorities = table_values(tiles["@priorities"].data)[1]

    def stack(self, x, y):
        if 0 <= x < self.width and 0 <= y < self.height:
            for z in reversed(range(self.layers)):
                tile = self.cells[x + self.width * (y + self.height * z)]
                if tile:
                    yield tile

    def tag(self, x, y):
        return next((tag for tile in self.stack(x, y) if (tag := self.tags[tile]) not in (0, NEUTRAL)), 0)

    def floor(self, x, y):
        for tile in self.stack(x, y):
            if self.tags[tile] == NEUTRAL:
                continue
            if self.passages[tile] & 15:
                return False
            if self.priorities[tile] == 0:
                return True
        return False


def event_anchors(world):
    return {(event.attrs["@x"], event.attrs["@y"]): event for event in world.attrs["@events"].values()}


def components(points):
    remaining = set(points)
    while remaining:
        group = [remaining.pop()]
        for x, y in group:
            for neighbor in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                if neighbor in remaining:
                    remaining.remove(neighbor)
                    group.append(neighbor)
        yield set(group)


def dive_cells(world, submerged, tilesets, source):
    above, below = Terrain(world, tilesets), Terrain(submerged, tilesets)
    if above.layers != 3 or below.layers != 3 or above.height != below.height or above.width > below.width:
        raise ValueError(f"Camadas incompatíveis para Dive no MapKey {source}.")
    portals = event_anchors(submerged)
    candidates = {(x, y) for y in range(above.height) for x in range(above.width)
                  if above.tag(x, y) == DEEP_WATER}
    if source == 83:
        # The southern basin is a cave vestibule. Only the north pool is
        # connected to the city; its north tile leads down to the cave mouth.
        candidates = {xy for xy in candidates if xy[1] < 65 and xy != (29, 56)}
    if source == 150:
        candidates = {xy for xy in candidates if xy[1] < 40}
    if source == 107:
        candidates = {xy for xy in candidates if xy[0] >= 112}
    valid = set()
    for group in components(candidates):
        landings = {xy for xy in group if xy not in portals and below.floor(*xy)}
        if (not landings and source in PARTIAL_ROUTES) or (source == ROUTE124_SURFACE and group != landings):
            continue
        if group != landings:
            raise ValueError(f"MapKey {source} sem piso submerso em {min(group - landings)}.")
        valid.update(group)
    if len(valid) != DIVE_CELLS[source]:
        raise ValueError(f"Pontos de Dive divergentes no MapKey {source}: {len(valid)}.")
    return valid


def verify_geometry(read, mapping: dict[int, int]) -> None:
    tiles = loads(read("Data/Tilesets.rxdata"))
    worlds = [loads(read(map_file(mapping[key]))) for key in (SURFACE, UNDERWATER)]
    if worlds[1].attrs["@events"]:
        raise ValueError("O Dive anterior da Rota 126 ainda não prevê eventos submersos.")
    dive_cells(*worlds, tiles, SURFACE)


def metadata(raw: bytes, mapping: dict[int, int], *, apply: bool = False, pairs=None) -> bytes:
    pairs = LEGACY_PAIR if pairs is None else pairs
    required = {mapping[key] for key in (*pairs.keys(), *pairs.values())}
    desired = {mapping[src]: str(mapping[dest]).encode("ascii") for src, dest in pairs.items()}
    headers = list(HEADER.finditer(raw))
    relevant = [int(header[1]) for header in headers if int(header[1]) in required]
    if set(relevant) != required or len(relevant) != len(required):
        raise ValueError("As seções da superfície e do fundo de Hoenn precisam ser únicas no PBS.")
    observed = {}
    insert_at = []
    for index, header in enumerate(headers):
        section_id = int(header[1])
        end = headers[index + 1].start() if index + 1 < len(headers) else len(raw)
        found = DIVE_MAP.findall(raw[header.end():end])
        if found:
            if len(found) != 1 or section_id in observed or not found[0].isdigit():
                raise ValueError("O PBS de Hoenn contém um vínculo DiveMap inesperado.")
            observed[section_id] = found[0]
        if section_id in desired and not found:
            newline = b"\r\n" if header[0].endswith(b"\r\n") else b"\n"
            insert_at.append((header.end(), b"DiveMap = " + desired[section_id] + newline))
    if len(DIVE_MAP.findall(raw)) != len(observed):
        raise ValueError("O PBS de Hoenn contém um vínculo DiveMap fora de uma seção.")
    if observed == desired:
        return raw
    legacy = {mapping[SURFACE]: str(mapping[UNDERWATER]).encode("ascii")}
    accepted = ({}, legacy)
    for predecessor in (PAIRS, PAIRS | ROUTE129, PAIRS | ROUTE129 | ROUTE105, PAIRS | ROUTE129 | ROUTE105 | SHIP_DIVE):
        if predecessor.items() < pairs.items():
            accepted += ({mapping[src]: str(mapping[dest]).encode("ascii")
                          for src, dest in predecessor.items()},)
    if not apply or observed not in accepted:
        raise ValueError("O PBS de Hoenn contém um vínculo DiveMap inesperado.")
    for offset, entry in reversed(insert_at):
        raw = raw[:offset] + entry + raw[offset:]
    return raw


def verify(read, mapping: dict[int, int]) -> None:
    route_catalog(read, mapping)
    verify_geometry(read, mapping)
    metadata(read(METADATA), mapping)


def network_paths(mapping: dict[int, int]) -> set[str]:
    return {METADATA, LINKS, *(map_file(mapping[key]) for key in PASSAGE_MAPS)}


def route129_paths(mapping):
    return {METADATA, LINKS, *(map_file(mapping[key]) for key in (150, 262))}


def network_worlds(read, mapping, pairs=PAIRS):
    keys = pairs.keys() | set(pairs.values()) | PASSAGE_MAPS
    return {key: loads(read(map_file(mapping[key]))) for key in keys}


def passage_script(src, dest, xy, direction):
    return f"BlueHoennPilot.dive_passage({src},{dest},{xy[0]},{xy[1]},{direction})"


def patch_passages(worlds, tilesets, *, apply=False):
    for name, src, xy, dest, arrival, direction, predecessor in PASSAGES:
        for key, point in ((src, xy), (dest, arrival)):
            if not Terrain(worlds[key], tilesets).floor(*point):
                raise ValueError(f"Passagem submersa sem piso em {key} {point}.")
        anchors = event_anchors(worlds[src])
        event = anchors.get(xy)
        script = passage_script(src, dest, arrival, direction)
        if apply:
            page = event_page(script=script, touch=True)
            page.attrs["@through"] = True
            if predecessor:
                if not event or text(event.attrs["@name"]) != predecessor:
                    raise ValueError(f"Passagem submersa de origem ausente: {predecessor}.")
                event.attrs.update({"@name": name.encode("ascii"), "@pages": [page]})
            else:
                append_event(worlds[src], name, *xy, page)
        else:
            if (not event or text(event.attrs["@name"]) != name or len(event.attrs["@pages"]) != 1):
                raise ValueError(f"Passagem submersa incompleta: {name}.")
            page = event.attrs["@pages"][0].attrs
            ops = [(item.attrs["@code"], item.attrs["@parameters"]) for item in page["@list"]]
            if (page["@trigger"] != 1 or not page["@through"] or
                    ops != [(355, [script.encode("ascii")]), (0, [])]):
                raise ValueError(f"Passagem submersa divergente: {name}.")
            if arrival in event_anchors(worlds[dest]):
                raise ValueError(f"A passagem {name} retorna para cima de um gatilho.")


def link_rows(worlds, tiles, mapping, pairs=PAIRS) -> bytes:
    rows = [LINKS_HEADER]
    for source, underwater in pairs.items():
        safe = dive_cells(worlds[source], worlds[underwater], tiles, source)
        for y, points in groupby(sorted(safe, key=lambda xy: (xy[1], xy[0])), key=lambda xy: xy[1]):
            xs = (x for x, _ in points)
            for _, group in groupby(enumerate(xs), key=lambda pair: pair[1] - pair[0]):
                interval = [x for _, x in group]
                rows.append(f"{mapping[source]},{mapping[underwater]},{y},{interval[0]},{interval[-1]}")
    return ("\n".join(rows) + "\n").encode("ascii")


def verify_network(read, mapping: dict[int, int], *, route129=False, route105=False, ship=False, route124=False) -> None:
    route_catalog(read, mapping)
    pairs = PAIRS | (ROUTE129 if route129 else {}) | (ROUTE105 if route105 else {})
    if ship:
        pairs.update(SHIP_DIVE)
    if route124:
        pairs.update(ROUTE124)
    metadata(read(METADATA), mapping, pairs=pairs)
    tiles = loads(read("Data/Tilesets.rxdata"))
    worlds = network_worlds(read, mapping, pairs)
    patch_passages(worlds, tiles)
    if route129:
        align_route129(worlds, tiles)
    if route105:
        verify_route105_layout(read, mapping, worlds, tiles)
    if ship:
        verify_ship(read, mapping, worlds, tiles)
    if route124:
        verify_route124(read, mapping, worlds)
    if read(LINKS) != link_rows(worlds, tiles, mapping, pairs):
        raise ValueError("As coordenadas da malha de Dive não correspondem aos mapas instalados.")


def network_overlay(read, mapping: dict[int, int]) -> dict[str, bytes]:
    tiles = loads(read("Data/Tilesets.rxdata"))
    worlds = network_worlds(read, mapping)
    patch_passages(worlds, tiles, apply=True)
    files = {map_file(mapping[key]): serialize(worlds[key], EVENT_CLASSES) for key in sorted(PASSAGE_MAPS)}
    files[METADATA] = metadata(read(METADATA), mapping, apply=True, pairs=PAIRS)
    files[LINKS] = link_rows(worlds, tiles, mapping)
    return files


def align_route129(worlds, tilesets, *, apply=False):
    """Bring the source's first matching pocket into the continuous Surf lane."""
    surface, seabed = (Terrain(worlds[key], tilesets) for key in (150, 262))
    for terrain in (surface, seabed):
        if (terrain.width, terrain.height, terrain.layers) != (80, 160, 3):
            raise ValueError("Dimensões inesperadas na Rota 129.")
    source = {(x, y) for x in range(15, 19) for y in range(74, 78)
              if surface.tag(x, y) == DEEP_WATER}
    if len(source) != DIVE_CELLS[150]:
        raise ValueError("A faixa de água funda da Rota 129 mudou.")
    floor = {(x, y) for x in range(12, 30) for y in range(63, 79) if seabed.floor(x, y)}
    if len(floor) != 108 or not any(source <= group for group in components(floor)):
        raise ValueError("O piso correspondente da Rota 129 mudou.")

    def offset(x, y, layer):
        return x + 80 * (y + 160 * layer)

    def update(key, terrain, points):
        table = worlds[key].attrs["@data"]
        raw = bytearray(table.data)
        portals = event_anchors(worlds[key])
        for x, y in points:
            target_y = y - 60
            if (x, target_y) in portals:
                raise ValueError("Um evento ocupa o novo ponto submerso da Rota 129.")
            original = [terrain.cells[offset(x, y, z)] for z in range(3)]
            target = [terrain.cells[offset(x, target_y, z)] for z in range(3)]
            if apply:
                expected = [tile if terrain.tags[tile] != DEEP_WATER else 0 for tile in original]
                if key == 262:
                    expected = [444, 0, 0]  # Solid backdrop in the primary variant.
                if target != expected:
                    raise ValueError(f"A geometria primária da Rota 129 mudou em {x}, {target_y}.")
                for layer, tile in enumerate(original):
                    struct.pack_into("<H", raw, 20 + 2 * offset(x, target_y, layer), tile)
            elif target != original:
                raise ValueError(f"A faixa transposta da Rota 129 diverge em {x}, {target_y}.")
        if apply:
            table.data = bytes(raw)

    update(150, surface, source)
    update(262, seabed, floor)
    surface = Terrain(worlds[150], tilesets)
    water = {(x, y) for x in range(80) for y in range(40) if surface.tag(x, y) in (5, 6, 7)}
    landing = {(x, y - 60) for x, y in source}
    if not any((35, 0) in group and landing <= group for group in components(water)):
        raise ValueError("A faixa de Dive não é acessível pela entrada de Surf da Rota 129.")


def route129_overlay(read, mapping):
    pairs = PAIRS | ROUTE129
    tiles = loads(read("Data/Tilesets.rxdata"))
    worlds = network_worlds(read, mapping, pairs)
    align_route129(worlds, tiles, apply=True)
    files = {map_file(mapping[key]): serialize(worlds[key], EVENT_CLASSES) for key in (150, 262)}
    files[METADATA] = metadata(read(METADATA), mapping, apply=True, pairs=pairs)
    files[LINKS] = link_rows(worlds, tiles, mapping, pairs)
    return files


def route105_paths(map_id, surface_id):
    return {"Data/MapInfos.rxdata", METADATA, LINKS, map_file(map_id), map_file(surface_id)}


def route105_floor():
    # Two chambers under the deep patches and an original stepped passage.
    spans = ((116, 125, 26, 34), (122, 131, 31, 34), (128, 131, 33, 44),
             (128, 135, 42, 45), (132, 135, 44, 49), (126, 137, 48, 59))
    return {(x, y) for x0, x1, y0, y1 in spans for x in range(x0, x1 + 1)
            for y in range(y0, y1 + 1)}


def route105_surface(world, tiles, *, apply=False):
    # Each original patch uses the same shallow underlay as its counterpart
    # in the third coastal strip, the one accessible from Dewford.
    terrain = Terrain(world, tiles)
    if (terrain.width, terrain.height, terrain.layers) != (150, 80, 3):
        raise ValueError("Dimensões inesperadas na superfície da Rota 105.")
    table = world.attrs["@data"]
    raw = bytearray(table.data)
    events = event_anchors(world)
    for x0, y0, shift in ((19, 28, 100), (79, 53, 50)):
        points = [(x, y) for x in range(x0, x0 + 4) for y in range(y0, y0 + 4)
                  if terrain.tag(x, y) == DEEP_WATER]
        if len(points) != 12:
            raise ValueError("A faixa de Dive da Rota 105 mudou.")
        for x, y in points:
            target = x + shift
            if (target, y) in events:
                raise ValueError("Um evento ocupa a faixa de Dive da Rota 105.")
            for layer in range(3):
                slot = 150 * (y + 80 * layer)
                tile = terrain.cells[slot + x]
                expected = 0 if apply and terrain.tags[tile] == DEEP_WATER else tile
                if terrain.cells[slot + target] != expected:
                    raise ValueError(f"A faixa costeira da Rota 105 diverge em {target}, {y}.")
                if apply:
                    struct.pack_into("<H", raw, 20 + 2 * (slot + target), tile)
    if apply:
        table.data = bytes(raw)


def verify_route105_layout(read, mapping, worlds, tiles):
    route105_surface(worlds[107], tiles)
    terrain = Terrain(worlds[256], tiles)
    floor = route105_floor()
    actual = {(x, y) for x in range(terrain.width) for y in range(terrain.height)
              if terrain.floor(x, y)}
    infos = loads(read("Data/MapInfos.rxdata"))
    if (actual != floor or worlds[256].attrs["@events"] or
            infos[mapping[256]].attrs["@name"] != ROUTE105_NAME):
        raise ValueError("A galeria submersa da Rota 105 diverge da planta auditada.")
    landings = dive_cells(worlds[107], worlds[256], tiles, 107)
    if len(list(components(landings))) != 2 or len(list(components(actual))) != 1:
        raise ValueError("A galeria da Rota 105 não liga as duas áreas de Dive.")


def route105_overlay(read, mapping):
    dest = mapping[256]
    tiles = loads(read("Data/Tilesets.rxdata"))
    surface = loads(read(map_file(mapping[107])))
    route105_surface(surface, tiles, apply=True)
    # Keep the native floor palette, audio and map format already used for Dive.
    # The new terrain is authored here; no source events or level layout are imported.
    world = loads(read(map_file(mapping[259])))
    width, height = surface.attrs["@width"], surface.attrs["@height"]
    if (width, height) != (150, 80):
        raise ValueError("Dimensões inesperadas na superfície da Rota 105.")
    area = width * height
    cells = [444] * area + [0] * (area * 2)
    for x, y in route105_floor():
        cells[x + y * width] = 387
    table = struct.pack("<5I", 3, width, height, 3, len(cells))
    world.attrs["@data"].data = table + struct.pack(f"<{len(cells)}H", *cells)
    world.attrs.update({"@width": width, "@height": height, "@events": {}})

    infos = loads(read("Data/MapInfos.rxdata"))
    if dest in infos:
        raise ValueError("MapID da galeria submersa da Rota 105 já existe.")
    order = max(info.attrs.get("@order", 0) for info in infos.values()) + 1
    infos[dest] = ruby("RPG::MapInfo", name=ROUTE105_NAME, parent_id=0, order=order,
                      expanded=False, scroll_x=0, scroll_y=0)
    raw_metadata = read(METADATA).rstrip(b"\r\n") + f"\n[{dest}]\n".encode("ascii") + b"Name = " + ROUTE105_NAME + b"\n"
    pairs = PAIRS | ROUTE129 | ROUTE105
    worlds = {key: loads(read(map_file(mapping[key])))
              for key in (pairs.keys() | set(pairs.values())) - {107, 256}}
    worlds.update({107: surface, 256: world})
    return {
        "Data/MapInfos.rxdata": serialize(infos),
        map_file(dest): serialize(world, EVENT_CLASSES),
        map_file(mapping[107]): serialize(surface, EVENT_CLASSES),
        METADATA: metadata(raw_metadata, mapping, apply=True, pairs=pairs),
        LINKS: link_rows(worlds, tiles, mapping, pairs),
    }

CURRENT_FIELD = "coast_currents"
CURRENT_TRAINERS = "PBS/trainers_hoenn_h14_currents.txt"
CURRENT_ROUTES = (153, 154, 155)
CURRENT_TILES = {(406, 228), (415, 230), (407, 226), (405, 232)}
CURRENT_TRAINER = b"""[SWIMMER_M,Mauro,1531]
Pokemon = WAILMER,36
Pokemon = TENTACOOL,35
"""
CURRENT_EXITS = ((155, 62, 31), (155, 14, 21))
CALM_SPANS = {
    153: (
        (5, 3, 3), (5, 18, 27),
        (6, 27, 30),
        (7, 30, 32),
        (8, 32, 35),
        (9, 35, 35),
        (10, 35, 37), (10, 53, 60),
        (11, 52, 53),
    ),
    154: (
        (2, 55, 56), (2, 65, 69),
        (3, 20, 24), (3, 52, 55), (3, 62, 65),
        (4, 1, 1), (4, 31, 34), (4, 42, 42), (4, 76, 79),
        (5, 42, 42),
    ),
    155: (
        (3, 30, 30), (3, 35, 37),
        (4, 25, 27), (4, 30, 35), (4, 72, 79),
        (5, 71, 72),
        (6, 71, 71),
        (7, 61, 71),
        (8, 71, 71),
        (9, 71, 71),
        (10, 71, 71),
        (11, 69, 71),
        (12, 69, 69),
        (13, 68, 69),
        (14, 68, 68),
        (15, 67, 68),
        (16, 66, 67),
        (17, 64, 66),
        (18, 11, 11), (18, 62, 64),
        (19, 62, 62),
        (20, 62, 62),
        (21, 62, 62),
        (22, 62, 62),
        (23, 62, 62),
        (24, 62, 62),
        (25, 62, 62),
        (26, 62, 62),
        (27, 62, 62),
        (28, 62, 62),
    ),
}


def current_paths(mapping):
    return {CURRENT_TRAINERS, *(map_file(mapping[key]) for key in (88, *CURRENT_ROUTES))}


def current_at(terrain, x, y):
    return (terrain.cells[x + y * terrain.width],
            terrain.cells[x + (y + terrain.height) * terrain.width]) in CURRENT_TILES


def calm_current_cells(world, terrain, source, *, apply=False):
    table = world.attrs["@data"]
    raw = bytearray(table.data)
    for y, first, last in CALM_SPANS[source]:
        for x in range(first, last + 1):
            if apply:
                if terrain.tag(x, y) != 7 or not current_at(terrain, x, y):
                    raise ValueError(f"A faixa de corrente da Rota {source - 21} mudou em {x}, {y}.")
                slot = x + terrain.width * y
                struct.pack_into("<H", raw, 20 + 2 * slot, 48)
                struct.pack_into("<H", raw, 20 + 2 * (slot + terrain.width * terrain.height), 0)
            elif terrain.tag(x, y) != 7 or current_at(terrain, x, y):
                raise ValueError(f"A passagem de retorno não foi aberta em {source}, {x}, {y}.")
    if apply:
        table.data = bytes(raw)


def check_current_return(terrains):
    # These four maps share the installed east-west connections at offset 0.
    sequence = (155, 154, 153, 88)
    for start in CURRENT_EXITS:
        seen = {start}
        queue = [start]
        for key, x, y in queue:
            if (key, x, y) == (88, 0, 28):
                break
            if key in CURRENT_ROUTES and current_at(terrains[key], x, y) and (key, x, y) != start:
                continue
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                other, px, py = key, x + dx, y + dy
                pos = sequence.index(key)
                if px < 0 and pos > 0:
                    other = sequence[pos - 1]
                    px = terrains[other].width - 1
                elif px >= terrains[key].width and pos < len(sequence) - 1:
                    other = sequence[pos + 1]
                    px = 0
                point = (other, px, py)
                if point not in seen and terrains[other].tag(px, py) in (5, 6, 7):
                    seen.add(point)
                    queue.append(point)
        else:
            raise ValueError(f"A corrente de Hoenn não tem retorno por Surf de {start}.")


def verify_current_content(read, mapping, *, apply=False):
    worlds = {key: loads(read(map_file(mapping[key]))) for key in (88, *CURRENT_ROUTES)}
    tiles = loads(read("Data/Tilesets.rxdata"))
    for key in CURRENT_ROUTES:
        terrain = Terrain(worlds[key], tiles)
        if terrain.width != 80 or terrain.height != (60 if key == 155 else 40) or terrain.layers != 3:
            raise ValueError("Dimensões inesperadas nas rotas das correntes.")
        calm_current_cells(worlds[key], terrain, key, apply=apply)
    terrains = {key: Terrain(world, tiles) for key, world in worlds.items()}
    check_current_return(terrains)
    encounters = read("PBS/encounters_hoenn_pilot.txt")
    for key in CURRENT_ROUTES:
        match = re.search(rb"(?m)^\[" + str(mapping[key]).encode("ascii") + rb"\][^\r\n]*\r?\n", encounters)
        body = encounters[match.end():].split(b"\n[", 1)[0] if match else b""
        methods = {row.split(b",", 1)[0] for row in body.splitlines() if row and not row[:1].isspace()}
        if not {b"Water", b"OldRod", b"GoodRod", b"SuperRod"} <= methods:
            raise ValueError("As rotas das correntes perderam encontros de água ou pesca.")
    pages = (
        (153, (76, 27), "HN14_CurrentSwimmer",
         'BlueHoennPilot.battle_stage3(:SWIMMER_M,"Mauro",1531)', "NPC_HGSS_Swimmer_Man_Swimming"),
        (88, (8, 20), "HN14_CurrentAdvice", "BlueHoennPilot.current_advice", "trainer_FISHERMAN"),
    )
    for key, xy, name, script, sprite in pages:
        anchors = event_anchors(worlds[key])
        if apply:
            append_event(worlds[key], name, *xy, event_page(script=script, sprite=sprite))
        else:
            event = anchors.get(xy)
            if not event or event.attrs["@name"] != name.encode("ascii"):
                raise ValueError(f"Evento das correntes ausente: {name}.")
            page, = event.attrs["@pages"]
            if page.attrs["@list"][0].attrs["@parameters"] != [script.encode("ascii")]:
                raise ValueError(f"Evento das correntes divergente: {name}.")
    if apply:
        return {CURRENT_TRAINERS: CURRENT_TRAINER,
                **{map_file(mapping[key]): serialize(world, EVENT_CLASSES) for key, world in worlds.items()}}
    if read(CURRENT_TRAINERS) != CURRENT_TRAINER:
        raise ValueError("Equipe do nadador das correntes diverge.")


SHIP_FIELD = "abandoned_ship"
SHIP_ACCESS = 110
SHIP_DIVE = {164: 264}
SHIP_NAMES = {164: b"Navio Abandonado", 264: b"Navio Abandonado - Compartimento Submerso"}
SHIP_BOARD = (29, 5)
SHIP_APPROACH = (29, 6)
SHIP_WATER = (29, 7)
SHIP_RETURN = (29, 8)
SHIP_LANDING = (12, 18)
SHIP_POOL = frozenset((x, y) for x in range(18, 22) for y in range(15, 18))

# Original floor plan. The upper storeroom has a single door, and the
# lower starboard corridor follows a ladder into the flooded hold.
SHIP_DECK = (
    "##########################",
    "##########################",
    "#########........#########",
    "#########........#########",
    "#########........#########",
    "#########........#########",
    "#############+############",
    "#####...............######",
    "#####...............######",
    "#####.k.............######",
    "#####...............######",
    "########...........#######",
    "########.........l########",
    "#########....####.......##",
    "#########....####.~~~~..##",
    "#########....####.dddd..##",
    "#########....####.dddd..##",
    "##########.....##.dddd..##",
    "##########.....##.......##",
    "############e#############",
    "##########################",
    "##########################",
)


def ship_paths(mapping):
    return {"Data/MapInfos.rxdata", METADATA, LINKS,
            *(map_file(mapping[key]) for key in (SHIP_ACCESS, *SHIP_NAMES))}


def ship_world(template, cells, *, tileset_id=None):
    width, height = len(SHIP_DECK[0]), len(SHIP_DECK)
    if len(cells) != width * height:
        raise ValueError("Planta do Navio Abandonado com tamanho inesperado.")
    world = loads(template)
    layers = cells + [0] * (2 * len(cells))
    world.attrs["@data"].data = (struct.pack("<5I", 3, width, height, 3, len(layers)) +
                                  struct.pack(f"<{len(layers)}H", *layers))
    world.attrs.update({"@width": width, "@height": height, "@events": {}, "@encounter_list": []})
    if tileset_id is not None:
        world.attrs["@tileset_id"] = tileset_id
    return world


def ship_event(world, name, xy, script, *, sprite="", opened=False):
    page = event_page(script=script, sprite=sprite)
    event_id = append_event(world, name, *xy, page)
    if opened:
        clear = event_page(script="nil")
        clear.attrs["@condition"].attrs["@self_switch_valid"] = True
        clear.attrs["@list"] = [command(0)]
        world.attrs["@events"][event_id].attrs["@pages"].append(clear)
    return page, event_id


def ship_switch_event(world, name, xy, handler, *, sprite="Object_Ball"):
    page, event_id = ship_event(world, name, xy, "nil", sprite=sprite, opened=True)
    page.attrs["@list"][0] = command(355, f"BlueHoennPilot.{handler}({event_id})".encode("ascii"))


def ship_item(world, xy, item, key):
    page, event_id = ship_event(world, f"HN14_ShipItem_{key}", xy, "nil", sprite="Object_Ball", opened=True)
    page.attrs["@list"][0] = command(355, f'BlueHoennPilot.pickup(:{item}, "{key}", {event_id})'.encode("ascii"))


def ship_layouts(read, mapping):
    access_file = map_file(mapping[SHIP_ACCESS])
    access = loads(read(access_file))
    ship_event(access, "HN14_ShipBoard", SHIP_BOARD, "BlueHoennPilot.abandoned_ship_board")
    legend = {".": 450, "+": 450, "k": 450, "l": 410, "e": 409, "~": 96, "d": 144}
    deck = ship_world(read(access_file), [legend.get(ch, 384) for row in SHIP_DECK for ch in row],
                      tileset_id=9)
    ship_event(deck, "HN14_ShipDisembark", (12, 19), "BlueHoennPilot.abandoned_ship_exit")
    ship_switch_event(deck, "HN14_ShipLockerKey", (6, 9), "abandoned_ship_key")
    ship_switch_event(deck, "HN14_ShipLocker", (13, 6), "abandoned_ship_unlock", sprite="doors1")
    ship_item(deck, (14, 3), "WATERSTONE", "wreck_store")

    floor = SHIP_POOL | {(x, y) for x in range(19, 23) for y in range(11, 16)}
    floor |= {(x, y) for x in range(12, 23) for y in range(9, 13)}
    floor |= {(x, y) for x in range(12, 25) for y in range(5, 10)}
    submerged = ship_world(
        read(map_file(mapping[UNDERWATER])),
        [387 if (x, y) in floor else 444 for y, row in enumerate(SHIP_DECK)
         for x in range(len(row))],
    )
    ship_item(submerged, (23, 7), "PEARLSTRING", "wreck_dive")
    return {SHIP_ACCESS: access, 164: deck, 264: submerged}


def verify_ship(read, mapping, worlds, tiles) -> None:
    access = loads(read(map_file(mapping[SHIP_ACCESS])))
    terrain = Terrain(access, tiles)
    events = event_anchors(access)
    if (terrain.floor(*SHIP_BOARD) or not terrain.floor(*SHIP_APPROACH) or terrain.tag(*SHIP_WATER) != 7 or
            terrain.tag(*SHIP_RETURN) != 7 or SHIP_RETURN in events or
            SHIP_BOARD not in events or events[SHIP_BOARD].attrs["@name"] != b"HN14_ShipBoard"):
        raise ValueError("O embarque do Navio Abandonado perdeu a ligação com a Rota 108.")
    deck, submerged = worlds[164], worlds[264]
    dry, wet = Terrain(deck, tiles), Terrain(submerged, tiles)
    deck_floor = {(x, y) for y in range(dry.height) for x in range(dry.width) if dry.floor(x, y)}
    dry_chambers = list(components(deck_floor - {(13, 6)}))
    if (len(dry_chambers) != 2 or any(SHIP_LANDING in chamber and (14, 3) in chamber
                                       for chamber in dry_chambers) or
            len(list(components(deck_floor))) != 1 or
            dry.tag(18, 14) != 7 or not dry.floor(17, 14)):
        raise ValueError("A porta ou o acesso ao porão do Navio Abandonado diverge da planta.")
    submerged_floor = {(x, y) for y in range(wet.height) for x in range(wet.width) if wet.floor(x, y)}
    if (dive_cells(deck, submerged, tiles, 164) != SHIP_POOL or len(list(components(submerged_floor))) != 1
            or (23, 7) not in submerged_floor):
        raise ValueError("O compartimento submerso do Navio Abandonado perdeu o retorno de Dive.")
    infos = loads(read("Data/MapInfos.rxdata"))
    if any(infos[mapping[key]].attrs["@name"] != name for key, name in SHIP_NAMES.items()):
        raise ValueError("Identidade dos mapas do Navio Abandonado divergente.")


def ship_overlay(read, mapping):
    infos = loads(read("Data/MapInfos.rxdata"))
    order = max(info.attrs.get("@order", 0) for info in infos.values())
    raw = read(METADATA).rstrip(b"\r\n") + b"\n"
    for key, name in SHIP_NAMES.items():
        dest = mapping[key]
        if dest in infos:
            raise ValueError("MapID do Navio Abandonado já existe.")
        order += 1
        infos[dest] = ruby("RPG::MapInfo", name=name, parent_id=0, order=order,
                          expanded=False, scroll_x=0, scroll_y=0)
        raw += f"[{dest}]\n".encode("ascii") + b"Name = " + name + b"\n"
    tiles = loads(read("Data/Tilesets.rxdata"))
    if tiles[9].attrs["@tileset_name"] != b"Boat":
        raise ValueError("O tileset nativo Boat do Navio Abandonado não está disponível.")
    ship = ship_layouts(read, mapping)
    pairs = PAIRS | ROUTE129 | ROUTE105 | SHIP_DIVE
    worlds = network_worlds(read, mapping, PAIRS | ROUTE129 | ROUTE105) | ship
    return {
        "Data/MapInfos.rxdata": serialize(infos),
        **{map_file(mapping[key]): serialize(world, EVENT_CLASSES) for key, world in ship.items()},
        METADATA: metadata(raw, mapping, apply=True, pairs=pairs),
        LINKS: link_rows(worlds, tiles, mapping, pairs),
    }


SEAFLOOR_ENTRY_FIELD = "seafloor_entry"
SEAFLOOR_ENTRY_POINTS = {
    266: ((14, 37), (14, 38), "HN15_SeafloorSurface", "seafloor_pool_surface"),
    227: ((15, 22), (15, 23), "HN15_SeafloorDive", "seafloor_pool_dive"),
}


def seafloor_entry_paths(mapping):
    return {map_file(mapping[key]) for key in SEAFLOOR_ENTRY_POINTS}


def seafloor_entry_overlay(read, mapping, *, apply=False):
    tiles = loads(read("Data/Tilesets.rxdata"))
    changes = {}
    for key, (trigger, landing, name, handler) in SEAFLOOR_ENTRY_POINTS.items():
        relative = map_file(mapping[key])
        world = loads(read(relative))
        terrain = Terrain(world, tiles)
        usable = terrain.floor if key == 266 else lambda x, y: terrain.tag(x, y) == DEEP_WATER
        if not usable(*trigger) or not usable(*landing):
            raise ValueError("A ligação entre o poço e a entrada da Seafloor Cavern perdeu o piso previsto.")
        events = event_anchors(world)
        expected = event_page(script=f"BlueHoennPilot.{handler}", touch=True)
        if landing in events:
            raise ValueError("Um evento ocupa a chegada da passagem da Seafloor Cavern.")
        if key == 227 and (not terrain.floor(15, 7) or (15, 7) in events):
            raise ValueError("O primeiro salão da Seafloor Cavern perdeu a saída livre.")
        if apply:
            append_event(world, name, *trigger, expected)
            changes[relative] = serialize(world, EVENT_CLASSES)
        else:
            event = events.get(trigger)
            if (event is None or event.attrs["@name"] != name.encode("ascii") or
                    serialize(event.attrs["@pages"], EVENT_CLASSES) != serialize([expected], EVENT_CLASSES)):
                raise ValueError("Evento de ligação da Seafloor Cavern ausente ou alterado.")
    return changes

ROUTE124_FIELD = "route124_dive"
ROUTE124_SURFACE, ROUTE124_BOTTOM = 144, 257
ROUTE124 = {ROUTE124_SURFACE: ROUTE124_BOTTOM}
ROUTE124_NAME = b"Rota 124 Submersa"
ROUTE124_MAP_BLOB = (42709, "40231f77c236c335081482b633651dc29529e897")
ROUTE124_METADATA_BLOB = (45085, "57745c9fdd7da4d10ae792e444b87889c9ca6aff")
ROUTE124_TERRAIN_SHA256 = "50aea39a607a6e43f2a1efaa970f4317452e8b1f2e9b93c09552e0891983e496"
SOURCE_HEADER = re.compile(rb"(?m)^\[(\d+)\][ \t]*(?:#[^\r\n]*)?\r?\n")


def route124_paths(destination):
    return {"Data/MapInfos.rxdata", METADATA, LINKS, map_file(destination)}


def route124_source(read_source):
    from ensure_hoenn_source import sha_git

    original = read_source(map_file(ROUTE124_BOTTOM))
    original_metadata = read_source("PBS/map_metadata.txt")
    for raw, (size, blob) in ((original, ROUTE124_MAP_BLOB), (original_metadata, ROUTE124_METADATA_BLOB)):
        if len(raw) != size or sha_git(raw) != blob:
            raise ValueError("A fonte da Rota 124 não corresponde aos blobs fixados.")
    sections = SOURCE_HEADER.split(original_metadata)
    records = dict(zip(sections[1::2], sections[2::2]))
    if DIVE_MAP.findall(records.get(b"144", b"")) != [b"257"] or b"257" not in records:
        raise ValueError("A fonte não confirma 144 → 257 para a Rota 124.")
    world = loads(original)
    if world.name != "RPG::Map" or world.attrs.get("@tileset_id") != 50:
        raise ValueError("O fundo da Rota 124 não usa o tileset auditado.")
    return world


def verify_route124(read, mapping, worlds):
    bottom = worlds[ROUTE124_BOTTOM]
    infos = loads(read("Data/MapInfos.rxdata"))
    template = worlds[UNDERWATER]
    if (bottom.attrs["@events"] or bottom.attrs["@encounter_list"] or
            hashlib.sha256(bottom.attrs["@data"].data).hexdigest() != ROUTE124_TERRAIN_SHA256 or
            bottom.attrs["@tileset_id"] != template.attrs["@tileset_id"] or
            infos[mapping[ROUTE124_BOTTOM]].attrs["@name"] != ROUTE124_NAME):
        raise ValueError("A Rota 124 submersa diverge da integração sem eventos do doador.")


def route124_overlay(read, mapping, read_source):
    original = route124_source(read_source)
    dest = mapping[ROUTE124_BOTTOM]
    infos = loads(read("Data/MapInfos.rxdata"))
    if dest in infos:
        raise ValueError("MapID da Rota 124 submersa já existe.")
    order = max(info.attrs.get("@order", 0) for info in infos.values()) + 1
    infos[dest] = ruby("RPG::MapInfo", name=ROUTE124_NAME, parent_id=0, order=order,
                      expanded=False, scroll_x=0, scroll_y=0)
    raw = read(METADATA).rstrip(b"\r\n") + f"\n[{dest}]\n".encode("ascii") + b"Name = " + ROUTE124_NAME + b"\n"
    tiles = loads(read("Data/Tilesets.rxdata"))
    previous = PAIRS | ROUTE129 | ROUTE105 | SHIP_DIVE
    worlds = network_worlds(read, mapping, previous)
    worlds[ROUTE124_SURFACE] = loads(read(map_file(mapping[ROUTE124_SURFACE])))
    bottom = loads(read(map_file(mapping[UNDERWATER])))
    # Keep the source geometry byte for byte. Use the installed underwater
    # tileset and audio, with no donor events, encounters or script commands.
    bottom.attrs.update({field: original.attrs[field] for field in ("@data", "@width", "@height")})
    bottom.attrs.update({"@events": {}, "@encounter_list": []})
    worlds[ROUTE124_BOTTOM] = bottom
    pairs = previous | ROUTE124
    return {
        "Data/MapInfos.rxdata": serialize(infos),
        map_file(dest): serialize(bottom, EVENT_CLASSES),
        METADATA: metadata(raw, mapping, apply=True, pairs=pairs),
        LINKS: link_rows(worlds, tiles, mapping, pairs),
    }

SOOTOPOLIS_CRISIS_FIELD = "sootopolis_h15"
CRISIS_EXITS = {
    236: ((27, 47), "HN15_SeafloorEastExit", "BlueHoennPilot.seafloor_east_exit"),
    238: ((10, 22), "HN15_OriginCityExit", "BlueHoennPilot.stage10_transfer(238,83,32,20)"),
}
CRISIS_CITY_EVENT = b"HN10_Story_Sootopolis"
CRISIS_CITY_TRIGGER = (32, 24)
CRISIS_SAFE_LANDINGS = {83: (32, 20), 238: (10, 7), 239: (15, 7), 240: (11, 7)}


def sootopolis_crisis_paths(mapping):
    return {map_file(mapping[key]) for key in (83, *CRISIS_EXITS)}


def sootopolis_crisis_overlay(read, mapping, *, apply=False):
    tiles = loads(read("Data/Tilesets.rxdata"))
    worlds = {key: loads(read(map_file(mapping[key]))) for key in {83, 149, 236, 238, 239, 240}}
    for key, at in CRISIS_SAFE_LANDINGS.items():
        if not Terrain(worlds[key], tiles).floor(*at) or at in event_anchors(worlds[key]):
            raise ValueError("A transição de retorno da Cave of Origin perdeu a casa livre.")
    if Terrain(worlds[149], tiles).tag(38, 27) != DEEP_WATER:
        raise ValueError("A saída da Seafloor Cavern perdeu o ponto de retorno da Rota 128.")
    city = worlds[83]
    trigger = next((event for event in city.attrs["@events"].values()
                    if event.attrs["@name"] == CRISIS_CITY_EVENT), None)
    if trigger is None or not Terrain(city, tiles).floor(*CRISIS_CITY_TRIGGER):
        raise ValueError("O gatilho da crise de Sootopolis perdeu a passagem.")
    if apply:
        if (trigger.attrs["@x"], trigger.attrs["@y"]) != (32, 33) or CRISIS_CITY_TRIGGER in event_anchors(city):
            raise ValueError("A posição do gatilho da crise de Sootopolis diverge da revisão anterior.")
        trigger.attrs["@x"], trigger.attrs["@y"] = CRISIS_CITY_TRIGGER
    elif event_anchors(city).get(CRISIS_CITY_TRIGGER) is not trigger:
        raise ValueError("O gatilho da crise de Sootopolis não está na passagem auditada.")
    for key, (at, name, script) in CRISIS_EXITS.items():
        world = worlds[key]
        if not Terrain(world, tiles).floor(*at):
            raise ValueError("A saída da sequência de Sootopolis perdeu o piso.")
        page = event_page(script=script, touch=True)
        if apply:
            append_event(world, name, *at, page)
        else:
            event = event_anchors(world).get(at)
            if (event is None or event.attrs["@name"] != name.encode("ascii") or
                    serialize(event.attrs["@pages"], EVENT_CLASSES) != serialize([page], EVENT_CLASSES)):
                raise ValueError("A saída da sequência de Sootopolis diverge da revisão auditada.")
    if not apply:
        return {}
    return {map_file(mapping[key]): serialize(worlds[key], EVENT_CLASSES) for key in (83, *CRISIS_EXITS)}

SEAFLOOR_OBSTACLES_FIELD = "seafloor_obstacles"
SEAFLOOR_ROCKS = {228: ((9, 14),), 229: ((13, 12), (14, 8)), 232: ((18, 13), (8, 18))}
SEAFLOOR_RAPIDS_EXIT = (14, 25)
SEAFLOOR_RAPIDS_DOOR = b"HN10_Warp_233_17_27"
SEAFLOOR_CURRENT_TILES = {388: (0, -1), 389: (0, 1), 390: (1, 0), 391: (-1, 0)}
SEAFLOOR_CURRENT_COUNTS = {233: 108, 234: 117}


def seafloor_obstacle_paths(mapping):
    return {map_file(mapping[key]) for key in (*SEAFLOOR_ROCKS, 233)}


def verify_seafloor_currents(world, tiles, key):
    terrain = Terrain(world, tiles)
    currents = {}
    for x in range(terrain.width):
        for y in range(terrain.height):
            if terrain.tag(x, y) != 7:
                continue
            vector = next((SEAFLOOR_CURRENT_TILES[tile] for tile in terrain.stack(x, y)
                           if tile in SEAFLOOR_CURRENT_TILES), None)
            if vector:
                currents[x, y] = (x + vector[0], y + vector[1])
    if len(currents) != SEAFLOOR_CURRENT_COUNTS[key]:
        raise ValueError("As direções de corrente da Seafloor Cavern mudaram.")
    for start in currents:
        path = set()
        pos = start
        while pos in currents:
            if pos in path:
                raise ValueError("Uma corrente da Seafloor Cavern não permite recuperar o controle.")
            path.add(pos)
            pos = currents[pos]


def seafloor_obstacle_overlay(read, mapping, *, apply=False):
    tiles = loads(read("Data/Tilesets.rxdata"))
    worlds = {key: loads(read(map_file(mapping[key]))) for key in (*SEAFLOOR_ROCKS, 233, 234)}
    for key in SEAFLOOR_CURRENT_COUNTS:
        verify_seafloor_currents(worlds[key], tiles, key)
    if not Terrain(worlds[229], tiles).floor(8, 15) or (8, 15) in event_anchors(worlds[229]):
        raise ValueError("O retorno ao lado do bloco de Strength perdeu a casa livre.")
    for key, rocks in SEAFLOOR_ROCKS.items():
        world = worlds[key]
        terrain = Terrain(world, tiles)
        for x, y in rocks:
            name = f"HN15_SeafloorRock_{key}_{x}_{y}"
            found = event_anchors(world).get((x, y))
            if not terrain.floor(x, y):
                raise ValueError("Uma pedra de Rock Smash perdeu o piso da Seafloor Cavern.")
            if apply:
                page = event_page(script="nil", sprite="Object_RockSmash")
                event_id = append_event(world, name, x, y, page)
                page.attrs["@list"][0] = command(355, f"BlueHoennPilot.rock_smash_obstacle({event_id})".encode("ascii"))
                cleared = event_page(script="nil", touch=True)
                cleared.attrs["@condition"].attrs["@self_switch_valid"] = True
                cleared.attrs["@condition"].attrs["@self_switch_ch"] = b"A"
                cleared.attrs["@list"] = [command(0)]
                world.attrs["@events"][event_id].attrs["@pages"].append(cleared)
            elif (found is None or found.attrs["@name"] != name.encode("ascii") or
                    len(found.attrs["@pages"]) != 2):
                raise ValueError("Uma pedra de Rock Smash da Seafloor Cavern está ausente.")
    rapids = worlds[233]
    terrain = Terrain(rapids, tiles)
    if not terrain.floor(*SEAFLOOR_RAPIDS_EXIT) or terrain.tag(14, 24) != 7:
        raise ValueError("A saída das corredeiras da Seafloor Cavern perdeu a margem.")
    at = (17, 27) if apply else SEAFLOOR_RAPIDS_EXIT
    door = event_anchors(rapids).get(at)
    if door is None or door.attrs["@name"] != SEAFLOOR_RAPIDS_DOOR:
        raise ValueError("A saída das corredeiras da Seafloor Cavern diverge.")
    if apply:
        if SEAFLOOR_RAPIDS_EXIT in event_anchors(rapids):
            raise ValueError("A margem da Seafloor Cavern já tem um evento.")
        door.attrs["@x"], door.attrs["@y"] = SEAFLOOR_RAPIDS_EXIT
        door.attrs["@pages"] = [event_page(script="BlueHoennPilot.seafloor_rapids_retreat")]
        return {map_file(mapping[key]): serialize(worlds[key], EVENT_CLASSES) for key in (*SEAFLOOR_ROCKS, 233)}
    if serialize(door.attrs["@pages"], EVENT_CLASSES) != serialize(
            [event_page(script="BlueHoennPilot.seafloor_rapids_retreat")], EVENT_CLASSES):
        raise ValueError("A ligação de retorno das corredeiras da Seafloor Cavern diverge.")
    return {}
