"""Original Olivine Lighthouse entrance and lantern room; no activation."""
from __future__ import annotations

import struct
from copy import deepcopy

from build_johto_events import event_page
from johto_authored_well import ART_NAME, PROTECTED, _material, _warp
from johto_ecruteak_composition import META_HEADER, META_PATTERN
from johto_national_park import Endpoint, _attrs, _floor
from johto_olivine_approach import CONNECTION, EDGES, NATIVE_IDS, OLIVINE, PINNED, ROUTE39, _canonical
from johto_opening import add_event
from johto_route42_surf import _graph, _surface
from server.ruby_marshal import RubyData, RubyObject, text

FOYER = "JOHTO_OLIVINE_LIGHTHOUSE_FOYER_AUTHORED"
LANTERN = "JOHTO_OLIVINE_LIGHTHOUSE_LANTERN_AUTHORED"
PREFIX = "JH_J12_LIGHTHOUSE_"
META = "PBS/map_metadata_johto_olivine_lighthouse.txt"
LABELS = {FOYER: "Farol de Olivine - Entrada", LANTERN: "Farol de Olivine - Sala da luz"}
LAYOUTS = {
    FOYER: (
        "#################",
        "#.......S.......#",
        "#.......U.......#",
        "#.#####...#####.#",
        "#...............#",
        "#...G...........#",
        "#...............#",
        "#.......I.......#",
        "#.......X.......#",
        "#################",
    ),
    LANTERN: (
        "#################",
        "#....#######....#",
        "#.......A.......#",
        "#.....J.........#",
        "#...............#",
        "#...........B...#",
        "#....##...##....#",
        "#.......I.......#",
        "#.......X.......#",
        "#################",
    ),
}


def _point(key, mark):
    places = [(x, y) for y, row in enumerate(LAYOUTS[key]) for x, ch in enumerate(row) if ch == mark]
    if len(places) != 1:
        raise ValueError("Marco autoral de farol inválido: " + mark)
    return places[0]


def _room(template, key, floor, wall):
    rows = LAYOUTS[key]
    width, height = len(rows[0]), len(rows)
    if any(len(row) != width for row in rows):
        raise ValueError("Planta do farol fora das dimensões")
    cells = [wall if c == "#" else floor for row in rows for c in row]
    cells += [0] * (2 * width * height)
    table = struct.pack("<5I", 3, width, height, 3, len(cells)) + struct.pack(f"<{len(cells)}H", *cells)
    result = deepcopy(template)
    result.attrs.update({"@width": width, "@height": height, "@data": RubyData("Table", table),
                         "@events": {}, "@encounter_list": [], "@encounter_step": 30,
                         "@autoplay_bgm": False, "@autoplay_bgs": False})
    for field in ("@bgm", "@bgs"):
        audio = result.attrs.get(field)
        if isinstance(audio, RubyObject) and audio.name == "RPG::AudioFile":
            audio.attrs["@name"] = b""
    return result


def _pbs(effective, slot_ids):
    if len({path.casefold() for path in effective}) != len(effective):
        raise ValueError("PBS efetivo contém nome duplicado")
    a, sa, oa, b, sb, ob = EDGES[1]
    native = _canonical((NATIVE_IDS[a], sa, oa, NATIVE_IDS[b], sb, ob))
    pair = {PINNED[OLIVINE][1], PINNED[ROUTE39][1]}
    north = PINNED[OLIVINE][1], "North"
    found = False
    for path, blob in effective.items():
        if path.casefold() == META.casefold():
            raise ValueError("O arquivo de metadado do farol já existe")
        if META_PATTERN.fullmatch(path):
            for row in blob.decode("utf-8-sig").splitlines():
                head = META_HEADER.fullmatch(row)
                if head and int(head[1]) in slot_ids:
                    raise ValueError("Uma sala do farol já aparece no metadado efetivo")
        if not CONNECTION.fullmatch(path):
            continue
        for raw in blob.decode("utf-8-sig").splitlines():
            row = raw.partition("#")[0].strip()
            if not row:
                continue
            a, sa, oa, b, sb, ob = (field.strip() for field in row.split(","))
            a, b = int(a), int(b)
            if {a, b} != pair and north not in ((a, sa), (b, sb)):
                continue
            if found or _canonical((a, sa, int(oa), b, sb, int(ob))) != native:
                raise ValueError("Não sobrescreva nem duplique a borda norte de Olivine")
            found = True
    if not found:
        raise ValueError("Prepare primeiro a caminhada nativa R39–Olivine")


def _city_access(city, tilesets, endpoint, north_landing, preserve_points, dry_tags):
    if not isinstance(endpoint, Endpoint) or endpoint.facing not in (2, 4, 6, 8):
        raise ValueError("Forneça os pontos revisados de entrada e retorno de Olivine")
    if not dry_tags or any(type(t) is not int or t < 0 for t in dry_tags):
        raise ValueError("Forneça os TerrainTags nativos de piso seco de Olivine")
    occupied = set()
    for event in _attrs(city)["@events"].values():
        if text(event.attrs["@name"]).startswith(PREFIX):
            raise ValueError("A entrada do farol já está montada")
        occupied.add((event.attrs["@x"], event.attrs["@y"]))
    points = (endpoint.trigger, endpoint.landing, north_landing, *preserve_points)
    for point in points:
        _floor(city, tilesets, point)
    if len(set(points)) != len(points) or occupied.intersection(points) or north_landing[1] != 0:
        raise ValueError("A entrada não deve substituir eventos, bordas ou outros pontos do porto")
    surface = _surface(city, tilesets, frozenset(), dry_tags)
    if any(surface.get(point, ("unknown",))[0] != "dry" for point in points):
        raise ValueError("Farol e corredor já montado requerem retorno por terra seca")
    # The touch transfer is optional: the north border and other reviewed
    # city destinations must still be reachable without entering the door.
    walk = _graph(surface, endpoint.landing, {"dry"}, occupied | {endpoint.trigger})
    if not {north_landing, *preserve_points} <= walk:
        raise ValueError("A nova porta bloquearia outro acesso de Olivine")
    if endpoint.trigger not in _graph(surface, endpoint.landing, {"dry"}, occupied):
        raise ValueError("A porta precisa ser alcançável por terra")


def build(*, city, city_row: dict, native_tilesets: list, city_endpoint: Endpoint,
          north_landing: tuple[int, int], preserve_points: tuple[tuple[int, int], ...],
          reviewed_dry_tags: frozenset[int], effective_pbs: dict[str, bytes],
          template, room_tileset, floor: int, wall: int, reserved_bindings: dict[str, int],
          occupied_ids: frozenset[int], approved_character_names: frozenset[str],
          registered_species: frozenset[str], attendant_sprite: str, jasmine_sprite: str,
          ampharos_sprite: str, board_sprite: str) -> dict:
    """Return both original rooms, a surgical exterior overlay and owned PBS.

    The builder cannot choose any destination IDs or external coordinates.
    An integrator must later add two authorized MapInfos and mount all maps
    and runtime together; native city/PBS/etc. are never written here.
    """
    source, city_id = PINNED[OLIVINE]
    if (city_row.get("symbol"), city_row.get("source_id"), city_row.get("destination_id")) != (
            OLIVINE, source, city_id) or city_id not in occupied_ids:
        raise ValueError("O farol só se conecta à identidade histórica de Olivine")
    if set(reserved_bindings) != {FOYER, LANTERN}:
        raise ValueError("O farol precisa de duas reservas amarradas aos seus símbolos")
    mids = set(reserved_bindings.values())
    if (len(mids) != 2 or mids & PROTECTED or mids & occupied_ids
            or any(type(mid) is not int or not 1 <= mid <= 999 for mid in mids)):
        raise ValueError("Use apenas reservas individuais aprovadas e desocupadas")
    if "AMPHAROS" not in registered_species:
        raise ValueError("Ampharos precisa constar no catálogo desta revisão")
    for sprite in (attendant_sprite, jasmine_sprite, ampharos_sprite, board_sprite):
        if not isinstance(sprite, str) or ART_NAME.fullmatch(sprite) is None or sprite not in approved_character_names:
            raise ValueError("O farol requer quatro sprites nativos autorizados")
    _pbs(effective_pbs, mids)
    _city_access(city, native_tilesets, city_endpoint, north_landing, preserve_points, reviewed_dry_tags)
    _material(template, room_tileset, floor, wall)
    foyer, lantern = (_room(template, key, floor, wall) for key in (FOYER, LANTERN))
    fmid, lmid = reserved_bindings[FOYER], reserved_bindings[LANTERN]
    exterior = deepcopy(city)
    add_event(exterior, PREFIX + "ENTER", city_endpoint.trigger, _warp(fmid, _point(FOYER, "I"), 8))
    add_event(foyer, PREFIX + "EXIT", _point(FOYER, "X"), _warp(
        city_id, city_endpoint.landing, city_endpoint.facing))
    add_event(foyer, PREFIX + "UP", _point(FOYER, "S"), _warp(lmid, _point(LANTERN, "I"), 8))
    add_event(lantern, PREFIX + "DOWN", _point(LANTERN, "X"), _warp(fmid, _point(FOYER, "U"), 2))

    for room, role, mark, name, method, sprite in (
            (foyer, FOYER, "G", "GUIDE", "guide", attendant_sprite),
            (lantern, LANTERN, "J", "JASMINE", "jasmine", jasmine_sprite),
            (lantern, LANTERN, "A", "AMPHAROS", "ampharos", ampharos_sprite),
            (lantern, LANTERN, "B", "LOG", "log", board_sprite)):
        mid = reserved_bindings[role]
        add_event(room, PREFIX + name, _point(role, mark), event_page(
            script=f"BlueJohtoOlivineLighthouse.{method}({mid})", sprite=sprite))

    labels = {reserved_bindings[role]: label for role, label in LABELS.items()}
    metadata = "".join(f"[{mid:03d}]\nName = {label}\nSnapEdges = true\nBicycle = false\n\n"
                       for mid, label in sorted(labels.items())).encode("utf-8")
    return {"maps": {city_id: exterior, fmid: foyer, lmid: lantern},
            "logical_ids": {OLIVINE: city_id, **reserved_bindings},
            "labels": labels, "room_parent_ids": {fmid: city_id, lmid: fmid},
            "files": {META: metadata}, "runtime": ("JohtoPilot.rb", "JohtoOlivineLighthouse.rb"),
            "ready": False}
