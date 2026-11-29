"""Prove the coordinates and reciprocal passages for Hoenn's native Dive."""
from __future__ import annotations

import re
from itertools import groupby

from pilot_hoenn import EVENT_CLASSES, append_event, event_page, serialize, table_values
from server.ruby_marshal import loads, text


FIELD = "route126_dive"
NETWORK_FIELD = "dive_network"
METADATA = "PBS/map_metadata_hoenn_pilot.txt"
LINKS = "Data/blue-hoenn-dive-links.txt"
LINKS_HEADER = "BLUE_HOENN_DIVE_LINKS_V1"
SURFACE, UNDERWATER = 147, 259
LEGACY_PAIR = {SURFACE: UNDERWATER}
PAIRS = {83: 255, 146: 258, SURFACE: UNDERWATER, 148: 260, 149: 261, 150: 262, 155: 263}
DIVE_CELLS = {83: 18, 146: 24, 147: 1349, 148: 3132, 149: 491, 150: 24, 155: 34}
PARTIAL_ROUTES = frozenset((146, 148, 150))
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
    valid = set()
    for group in components(candidates):
        landings = {xy for xy in group if xy not in portals and below.floor(*xy)}
        if not landings and source in PARTIAL_ROUTES:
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
    if not apply or observed not in ({}, legacy):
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


def network_worlds(read, mapping):
    keys = PAIRS.keys() | set(PAIRS.values()) | PASSAGE_MAPS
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


def link_rows(worlds, tiles, mapping) -> bytes:
    rows = [LINKS_HEADER]
    for source, underwater in PAIRS.items():
        safe = dive_cells(worlds[source], worlds[underwater], tiles, source)
        for y, points in groupby(sorted(safe, key=lambda xy: (xy[1], xy[0])), key=lambda xy: xy[1]):
            xs = (x for x, _ in points)
            for _, group in groupby(enumerate(xs), key=lambda pair: pair[1] - pair[0]):
                interval = [x for _, x in group]
                rows.append(f"{mapping[source]},{mapping[underwater]},{y},{interval[0]},{interval[-1]}")
    return ("\n".join(rows) + "\n").encode("ascii")


def verify_network(read, mapping: dict[int, int]) -> None:
    route_catalog(read, mapping)
    metadata(read(METADATA), mapping, pairs=PAIRS)
    tiles = loads(read("Data/Tilesets.rxdata"))
    worlds = network_worlds(read, mapping)
    patch_passages(worlds, tiles)
    if read(LINKS) != link_rows(worlds, tiles, mapping):
        raise ValueError("As coordenadas da malha de Dive não correspondem aos mapas instalados.")


def network_overlay(read, mapping: dict[int, int]) -> dict[str, bytes]:
    tiles = loads(read("Data/Tilesets.rxdata"))
    worlds = network_worlds(read, mapping)
    patch_passages(worlds, tiles, apply=True)
    files = {map_file(mapping[key]): serialize(worlds[key], EVENT_CLASSES) for key in sorted(PASSAGE_MAPS)}
    files[METADATA] = metadata(read(METADATA), mapping, apply=True, pairs=PAIRS)
    files[LINKS] = link_rows(worlds, tiles, mapping)
    return files
