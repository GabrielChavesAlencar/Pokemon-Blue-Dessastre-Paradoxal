"""Original Blackthorn Center and Poké Mart, staged only on reviewed doors."""
from __future__ import annotations

import struct
from copy import deepcopy

from build_johto_events import event_page
from johto_authored_well import ART_NAME, PROTECTED, _material, _warp
from johto_blackthorn_approach import CITY
from johto_ecruteak_composition import META_HEADER, META_PATTERN
from johto_olivine_services import Material
from johto_opening import add_event
from johto_route44_ice_mouth import _ensure_geometry, _reject_native_shortcuts
from server.ruby_marshal import RubyData, RubyObject

CENTER = "JOHTO_BLACKTHORN_POKEMON_CENTER"
MART = "JOHTO_BLACKTHORN_MART"
STOCK = ("ULTRABALL", "HYPERPOTION", "FULLHEAL", "REVIVE", "MAXREPEL")
META = "PBS/map_metadata_johto_blackthorn_services.txt"
PREFIX = "JH_J16_BLACKTHORN_SERVICE_"
PLANS = {
    CENTER: ("###############", "#.............#", "#...#N#...P...#", "#......#......#",
             "#.............#", "#......I......#", "#......X......#", "###############"),
    MART: ("###############", "#.............#", "#..C..........#", "#.##....###...#",
           "#....#........#", "#......I......#", "#......X......#", "###############"),
}


def _point(role, letter):
    coords = [(x, y) for y, row in enumerate(PLANS[role]) for x, tile in enumerate(row) if letter == tile]
    if len(coords) != 1:
        raise ValueError("Marco incorreto nos serviços de Blackthorn")
    return coords[0]


def _room(role, mat):
    if not isinstance(mat, Material):
        raise ValueError("Cada serviço exige material autorizado")
    _material(mat.template, mat.tileset, mat.floor, mat.wall)
    layout = PLANS[role]
    w, h = len(layout[0]), len(layout)
    if any(len(row) != w for row in layout):
        raise ValueError("Geometria autoral dos serviços de Blackthorn inválida")
    cells = [mat.wall if ch == "#" else mat.floor for row in layout for ch in row] + [0] * (w * h * 2)
    data = struct.pack("<5I", 3, w, h, 3, len(cells)) + struct.pack(f"<{len(cells)}H", *cells)
    room = deepcopy(mat.template)
    room.attrs.update({"@width": w, "@height": h, "@data": RubyData("Table", data),
                       "@events": {}, "@encounter_list": [], "@encounter_step": 30,
                       "@autoplay_bgm": False, "@autoplay_bgs": False})
    for field in ("@bgm", "@bgs"):
        audio = room.attrs.get(field)
        if isinstance(audio, RubyObject) and audio.name == "RPG::AudioFile":
            audio.attrs["@name"] = b""
    return room


def build(*, approach: dict, doors: dict, reserved_rooms: dict[str, int], approved_reservations: dict[str, int],
          materials: dict[str, Material], sprites: dict[str, str], approved_sprites: frozenset[str],
          effective_maps: dict[int, object], effective_pbs: dict[str, bytes], reviewed_walk: tuple,
          reviewed_dry_tags: frozenset[int], native_tilesets: list, registered_stock: frozenset[str]) -> dict:
    if (approach.get("ready") is not False or approach.get("preserves_ice_west_and_legacy") is not True
            or approach["pending_registration"]["method"] != "BlueJohtoBlackthornApproach.register"):
        raise ValueError("Exige Blackthorn acessível por chegada física autêntica")
    if set(doors) != {CENTER, MART} or set(materials) != set(doors) or set(reserved_rooms) != set(doors):
        raise ValueError("Apenas os centros oficialmente planejados, sem casas adicionais")
    if approved_reservations != reserved_rooms:
        raise ValueError("Use somente reservas já aprovadas")
    city = approach["logical_ids"][CITY]
    rooms = [reserved_rooms[key] for key in (CENTER, MART)]
    if (not reviewed_walk or not reviewed_dry_tags or 12 in reviewed_dry_tags
            or len(set(rooms)) != 2 or any(type(mid) is not int or not 1 <= mid <= 999 or mid in PROTECTED or
                                          mid in effective_maps or mid in approach["maps"] for mid in rooms)
            or not set(STOCK) <= registered_stock):
        raise ValueError("Os serviços exigem estoque, espaço e tráfego já revisados")
    if (set(sprites) != {"NURSE", "PC", "MART"} or
            any(not isinstance(s, str) or not ART_NAME.fullmatch(s) or s not in approved_sprites
                for s in sprites.values())):
        raise ValueError("Sprites nativos do balcão/PC precisam ser autorizados")
    old = approach["maps"][city]
    base_land = tuple(approach["pending_registration"]["links"][1][3][1:3])
    _ensure_geometry(old, native_tilesets, reviewed_dry_tags, (base_land, *reviewed_walk), (doors[CENTER], doors[MART]))
    _reject_native_shortcuts(effective_pbs, {**effective_maps, **approach["maps"]}, set(rooms), {city})
    for name, data in effective_pbs.items():
        if name.casefold() == META.casefold():
            raise ValueError("Não sobreponha metadados dos serviços")
        if META_PATTERN.fullmatch(name):
            for row in data.decode("utf-8-sig").splitlines():
                h = META_HEADER.fullmatch(row)
                if h and int(h[1]) in rooms:
                    raise ValueError("Um dos serviços já tem metadados")
    output = {city: deepcopy(old)}
    entries, staff = [], []
    labels = ("Centro Pokémon de Blackthorn", "Poké Mart de Blackthorn")
    for index, (role, mid) in enumerate(zip((CENTER, MART), rooms)):
        room = _room(role, materials[role])
        threshold = doors[role]
        gate = add_event(output[city], PREFIX + f"DOOR{index}", threshold.trigger, event_page(
            script=f"BlueJohtoBlackthornServices.enter({index})", touch=True))
        entries.append([gate.attrs["@id"], list(threshold.trigger), [mid, *_point(role, "I"), 8]])
        add_event(room, PREFIX + "EXIT", _point(role, "X"), _warp(city, threshold.landing, threshold.facing))
        events = (("NURSE", "N"), ("PC", "P")) if index == 0 else (("MART", "C"),)
        for name, token in events:
            e = add_event(room, PREFIX + name, _point(role, token), event_page(
                script=f"BlueJohtoBlackthornServices.use(:{name})", sprite=sprites[name]))
            staff.append(e.attrs["@id"])
        output[mid] = room
    meta = "".join(f"[{mid:03d}]\nName = {label}\nSnapEdges = true\nBicycle = false\n\n"
                   for mid, label in zip(rooms, labels)).encode("utf-8")
    return {"maps": output, "files": {META: meta}, "logical_ids": {CITY: city, CENTER: rooms[0], MART: rooms[1]},
            "room_parent_ids": {mid: city for mid in rooms}, "runtime": ("JohtoBlackthornServices.rb",),
            "pending_registration": {"method": "BlueJohtoBlackthornServices.register", "city": city,
                                     "entries": entries, "staff": staff},
            "no_clair": True, "ready": False}
