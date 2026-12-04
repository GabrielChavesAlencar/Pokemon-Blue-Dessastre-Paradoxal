"""J18.1: physically traverse authored Tohjo Falls; no New Bark/R26 outlet."""
from __future__ import annotations

import struct
from copy import deepcopy

from build_johto_events import event_page
from johto_authored_well import PROTECTED, _material, _warp
from johto_ecruteak_composition import META_HEADER, META_PATTERN
from johto_olivine_services import Material
from johto_opening import add_event
from johto_route44_ice_mouth import _ensure_geometry, _reject_native_shortcuts
from server.ruby_marshal import RubyData, RubyObject
from build_johto_elm_lab_v1 import table_values

ROUTE = "JOHTO_ROUTE_27"
FOYER = "JOHTO_TOHJO_FALLS_ENTRANCE"
FALLS = "JOHTO_TOHJO_FALLS_INTERIOR"
META = "PBS/map_metadata_johto_tohjo_falls.txt"
PREFIX = "JH_J18_TOHJO_"
ARRIVE = ((7, 8, 8), (8, 12, 8))
OUT = ((7, 9), (8, 13))
INTO_FALLS = (7, 2)
LOWER = (8, 8)
UPPER = (8, 3)
UPPER_RETURN = (9, 2)


def _room(index, material, dry_tags, chips):
    if not isinstance(material, Material):
        raise ValueError("As duas salas precisam usar materiais RMXP autorizados")
    _material(material.template, material.tileset, material.floor, material.wall)
    _, tags = table_values(material.tileset.attrs["@terrain_tags"].data, 1)
    if material.floor >= len(tags) or tags[material.floor] not in dry_tags:
        raise ValueError("As chegadas precisam de piso seco nativo")
    w, h = ((15, 11), (17, 15))[index]
    if index == 0:
        floor = {(x, y): material.floor for x in range(2, w - 2) for y in range(2, h - 1)}
        for at in ((4, 4), (10, 4), (4, 6), (10, 6)):
            del floor[at]
    else:
        _, passage = table_values(material.tileset.attrs["@passages"].data, 1)
        _, priority = table_values(material.tileset.attrs["@priorities"].data, 1)

        def chip(value, accepted):
            if (type(value) is not int or not 0 < value < min(len(tags), len(passage), len(priority))
                    or tags[value] not in accepted or priority[value] != 0 or (passage[value] & 15) != 15):
                raise ValueError("A água e a cachoeira devem bloquear passo comum, com Surf e Waterfall nativos")
            return value

        water, shaft, crest = (chip(chips[0], {6, 7}), chip(chips[1], {8}), chip(chips[2], {9}))
        # Upper and lower decks are physically disconnected except for
        # this exact native column, with no additional water connection.
        floor = {(x, y): material.floor for x in range(4, 13) for y in range(11, 14)}
        floor.update({(x, 2): material.floor for x in range(7, 10)})
        floor.update({(8, y): water for y in (3, 8, 9, 10)})
        floor.update({(8, y): shaft for y in (5, 6, 7)})
        floor[(8, 4)] = crest
    tiles = [floor.get((x, y), material.wall) for y in range(h) for x in range(w)] + [0] * (w * h * 2)
    data = struct.pack("<5I", 3, w, h, 3, len(tiles)) + struct.pack(f"<{len(tiles)}H", *tiles)
    room = deepcopy(material.template)
    room.attrs.update({"@width": w, "@height": h, "@data": RubyData("Table", data),
                       "@events": {}, "@encounter_list": [], "@encounter_step": 30,
                       "@autoplay_bgm": False, "@autoplay_bgs": False})
    for field in ("@bgm", "@bgs"):
        audio = room.attrs.get(field)
        if isinstance(audio, RubyObject) and audio.name == "RPG::AudioFile":
            audio.attrs["@name"] = b""
    return room


def build(*, route_record: dict, route_map_id: int, reviewed_route_registry: dict[str, int], route_door,
          route_walk: tuple, effective_maps: dict[int, object], effective_pbs: dict[str, bytes],
          dry_tags: frozenset[int], native_tilesets: list, material: dict[str, Material],
          approved_maps: dict[str, int], reserved: dict[str, int], water_tiles: tuple[int, int, int]) -> dict:
    if (type(route_map_id) is not int or not 1 <= route_map_id <= 999 or route_map_id in PROTECTED
            or route_map_id not in effective_maps or reviewed_route_registry.get(ROUTE) != route_map_id
            or (route_record.get("symbol"), route_record.get("source_id"), route_record.get("destination_id")) != (
                ROUTE, 99, route_map_id)):
        raise ValueError("Use a Rota 27 nativa com registro próprio revisado, sem reutilizar a faixa de Kanto")
    if (set(reserved) != {FOYER, FALLS} or reserved != approved_maps or set(material) != set(reserved)):
        raise ValueError("Vincule somente as duas reservas aprovadas já existentes")
    mids = [reserved[role] for role in (FOYER, FALLS)]
    if len(set(mids)) != 2 or any(type(mid) is not int or not 1 <= mid <= 999 or mid in PROTECTED
                                   or mid in effective_maps for mid in mids):
        raise ValueError("Não escolha números novos nem sobrescreva uma caverna existente")
    if (not route_walk or not dry_tags or set(dry_tags) & {6, 7, 8, 9, 12}
            or any(type(tag) is not int or tag < 0 for tag in dry_tags)
            or not isinstance(water_tiles, tuple) or len(water_tiles) != 3):
        raise ValueError("Forneça a geometria seca revisada e os três tiles nativos de água")
    route = effective_maps[route_map_id]
    _ensure_geometry(route, native_tilesets, dry_tags, route_walk, (route_door,))
    _reject_native_shortcuts(effective_pbs, effective_maps, set(mids), {route_map_id})
    for name, data in effective_pbs.items():
        if name.casefold() == META.casefold():
            raise ValueError("Já há metadados autorais de Tohjo Falls")
        if META_PATTERN.fullmatch(name):
            for row in data.decode("utf-8-sig").splitlines():
                h = META_HEADER.fullmatch(row)
                if h and int(h[1]) in mids:
                    raise ValueError("Não substitua o cadastro de MapID anterior")
    maps = {route_map_id: deepcopy(route), mids[0]: _room(0, material[FOYER], dry_tags, water_tiles),
            mids[1]: _room(1, material[FALLS], dry_tags, water_tiles)}
    regs = []
    for i, (source, at) in enumerate(((route_map_id, route_door.trigger), (mids[0], INTO_FALLS))):
        e = add_event(maps[source], PREFIX + f"GO{i}", at, event_page(
            script=f"BlueJohtoTohjoFalls.enter({i})", touch=True))
        regs.append([source, e.attrs["@id"], list(at), [mids[i], *ARRIVE[i]]])
    add_event(maps[mids[0]], PREFIX + "BACK_TO_27", OUT[0],
              _warp(route_map_id, route_door.landing, route_door.facing))
    add_event(maps[mids[1]], PREFIX + "LOWER_RETURN", OUT[1], _warp(mids[0], (7, 3), 2))
    add_event(maps[mids[1]], PREFIX + "UPPER_RETURN", UPPER_RETURN, _warp(mids[0], (7, 3), 2))
    labels = ("Tohjo Falls - Entrada de Johto", "Tohjo Falls - Cachoeira")
    meta = "".join(f"[{mid:03d}]\nName = {label}\nSnapEdges = true\nBicycle = false\n\n"
                   for mid, label in zip(mids, labels)).encode("utf-8")
    return {"maps": maps, "files": {META: meta}, "logical_ids": {ROUTE: route_map_id, FOYER: mids[0], FALLS: mids[1]},
            "room_parent_ids": {mids[0]: route_map_id, mids[1]: mids[0]},
            "runtime": ("JohtoTohjoFalls.rb",),
            "pending_registration": {"method": "BlueJohtoTohjoFalls.register", "links": regs},
            "leaves_new_bark_route26_and_guardian_unchanged": True, "ready": False}
