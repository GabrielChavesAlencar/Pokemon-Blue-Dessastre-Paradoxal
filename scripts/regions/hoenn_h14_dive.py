"""Enable the native Dive pair whose shared coordinates have been verified."""
from __future__ import annotations

import re

from pilot_hoenn import table_values
from server.ruby_marshal import loads, text


FIELD = "route126_dive"
METADATA = "PBS/map_metadata_hoenn_pilot.txt"
SURFACE, UNDERWATER = 147, 259
DEEP_WATER, NEUTRAL = 5, 13
HEADER = re.compile(rb"(?m)^\[(\d+)\][ \t]*\r?\n")
DIVE_MAP = re.compile(rb"(?mi)^[ \t]*DiveMap[ \t]*=[ \t]*([^\r\n]+)")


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


def verify_geometry(read, mapping: dict[int, int]) -> None:
    tilesets = loads(read("Data/Tilesets.rxdata"))
    surface, underwater = (
        loads(read(f"Data/Map{mapping[key]:03}.rxdata")).attrs for key in (SURFACE, UNDERWATER)
    )
    (width, height, layers), surface_tiles = table_values(surface["@data"].data, 3)
    underwater_size, underwater_tiles = table_values(underwater["@data"].data, 3)
    if (width, height, layers) != underwater_size or layers != 3:
        raise ValueError("As camadas da Rota 126 têm dimensões incompatíveis.")
    if underwater["@events"]:
        raise ValueError("Reavalie os pontos de Dive da Rota 126 após editar os eventos submersos.")
    surface_tags = table_values(tilesets[surface["@tileset_id"]].attrs["@terrain_tags"].data)[1]
    tiles = tilesets[underwater["@tileset_id"]].attrs
    underwater_tags = table_values(tiles["@terrain_tags"].data)[1]
    passages = table_values(tiles["@passages"].data)[1]
    priorities = table_values(tiles["@priorities"].data)[1]
    area = width * height

    def landing_open(pos: int) -> bool:
        for z in (2, 1, 0):
            tile = underwater_tiles[pos + area * z]
            if not tile or underwater_tags[tile] == NEUTRAL:
                continue
            if passages[tile] & 15:
                return False
            if priorities[tile] == 0:
                return True
        return False

    found = False
    for pos in range(area):
        stack = (pos + area * z for z in (2, 1, 0))
        terrain = next((tag for idx in stack
                        if (tag := surface_tags[surface_tiles[idx]]) not in (0, NEUTRAL)), 0)
        if terrain != DEEP_WATER:
            continue
        found = True
        if not landing_open(pos):
            raise ValueError(f"Dive na Rota 126 não tem piso de chegada em ({pos % width}, {pos // width}).")
    if not found:
        raise ValueError("A Rota 126 não tem terreno de mergulho.")


def metadata(raw: bytes, mapping: dict[int, int], *, apply: bool = False) -> bytes:
    surface, underwater = mapping[SURFACE], mapping[UNDERWATER]
    headers = list(HEADER.finditer(raw))
    sources = [index for index, header in enumerate(headers) if int(header[1]) == surface]
    if len(sources) != 1 or sum(int(header[1]) == underwater for header in headers) != 1:
        raise ValueError("As duas seções da Rota 126 precisam ser únicas no PBS.")
    index = sources[0]
    start = headers[index].end()
    end = headers[index + 1].start() if index + 1 < len(headers) else len(raw)
    existing = DIVE_MAP.findall(raw)
    if apply and not existing:
        pair = f"DiveMap = {underwater}".encode("ascii")
        newline = b"\r\n" if headers[index][0].endswith(b"\r\n") else b"\n"
        return raw[:start] + pair + newline + raw[start:]
    if existing != [str(underwater).encode("ascii")] or not DIVE_MAP.search(raw[start:end]):
        raise ValueError("O PBS de Hoenn contém um vínculo DiveMap inesperado.")
    return raw


def verify(read, mapping: dict[int, int]) -> None:
    route_catalog(read, mapping)
    verify_geometry(read, mapping)
    metadata(read(METADATA), mapping)


def overlay(read, mapping: dict[int, int]) -> dict[str, bytes]:
    route_catalog(read, mapping)
    verify_geometry(read, mapping)
    return {METADATA: metadata(read(METADATA), mapping, apply=True)}
