"""Original Ice Path B1F/B2F/B3F. No installation, new numeric IDs or east exit."""
from __future__ import annotations

import struct
from copy import deepcopy

from build_johto_elm_lab_v1 import table_values
from build_johto_events import event_page
from johto_authored_well import ART_NAME, PROTECTED, _material, _warp
from johto_ecruteak_composition import META_HEADER, META_PATTERN
from johto_national_park import Endpoint, _attrs
from johto_olivine_services import Material
from johto_opening import add_event
from johto_route44_ice_mouth import ICE, PREFIX as APPROACH, _ensure_geometry, _reject_native_shortcuts
from server.ruby_marshal import RubyData, RubyObject, text

ROLES = ("JOHTO_ICE_PATH_B1F", "JOHTO_ICE_PATH_B2F", "JOHTO_ICE_PATH_B3F")
PREFIX = "JH_J16_ICE_DEPTHS_"
METADATA = "PBS/map_metadata_johto_ice_depths.txt"
LABELS = ("Ice Path - Circuito do Gelo", "Ice Path - Poços das Rochas", "Ice Path - Câmara do HM")
LAND = ((3, 10, 8), (3, 15, 8), (3, 7, 8))
OUT = ((3, 11), (3, 16), (3, 8))
NEXT = ((13, 2), (14, 2))
EXTRA = (14, 3)
MARKS = ((7, 9), (13, 6))
TRACKS = (3, 6, 9, 12)
START_X, PIT_X = 6, 11
RESET = (4, 14)
CACHE = (9, 3)


def _board(index):
    w, h = ((17, 13), (18, 18), (15, 10))[index]
    cells = {(x, y): "#" for x in range(w) for y in range(h)}
    if index == 0:
        route = {(3, y) for y in (9, 10, 11)} | {(13, y) for y in (2, 3, 9)} | {EXTRA}
        ice = {(x, 9) for x in range(4, 13)} | {(13, y) for y in range(4, 9)}
        branches = {(x, 10) for x in range(4, 7)}
        cells.update({p: "." for p in route | branches})
        cells.update({p: "~" for p in ice})
    elif index == 1:
        left = {(x, y) for x in range(2, 6) for y in range(2, 17)}
        right = {(x, y) for x in range(12, 16) for y in range(2, 17)}
        bottom = {(x, y) for x in range(5, 13) for y in (14, 15)}
        rails = {(x, y) for x in range(6, 12) for y in TRACKS}
        cells.update({p: "." for p in left | right | bottom | rails})
    else:
        walkway = {(x, y) for x in range(2, 12) for y in range(2, 9)}
        columns = {(5, y) for y in range(3, 7)} | {(7, y) for y in range(4, 6)}
        cells.update({p: "." for p in walkway - columns})
    return w, h, cells


def _room(index, material, ice_chip, dry_tags):
    if not isinstance(material, Material):
        raise ValueError("Material RMXP autorizado é necessário em cada piso")
    _material(material.template, material.tileset, material.floor, material.wall)
    _, terrain = table_values(material.tileset.attrs["@terrain_tags"].data, 1)
    if material.floor >= len(terrain) or terrain[material.floor] not in dry_tags:
        raise ValueError("As áreas fora do gelo exigem piso seco no catálogo revisto")
    if index == 0:
        _, passage = table_values(material.tileset.attrs["@passages"].data, 1)
        _, priority = table_values(material.tileset.attrs["@priorities"].data, 1)
        # Essentials terrain ID 12 = Ice; do not fake friction with a floor sprite.
        if (type(ice_chip) is not int or not 0 < ice_chip < min(len(terrain), len(passage), len(priority))
                or terrain[ice_chip] != 12 or passage[ice_chip] & 15 or priority[ice_chip] != 0):
            raise ValueError("Use Ice nativo real com todas as direções livres")
    w, h, board = _board(index)
    tile = {"#": material.wall, ".": material.floor, "~": ice_chip}
    cells = [tile[board[x, y]] for y in range(h) for x in range(w)] + [0] * (w * h * 2)
    table = struct.pack("<5I", 3, w, h, 3, len(cells)) + struct.pack(f"<{len(cells)}H", *cells)
    room = deepcopy(material.template)
    room.attrs.update({"@width": w, "@height": h, "@data": RubyData("Table", table),
                       "@events": {}, "@encounter_list": [], "@encounter_step": 30,
                       "@autoplay_bgm": False, "@autoplay_bgs": False})
    for key in ("@bgm", "@bgs"):
        audio = room.attrs.get(key)
        if isinstance(audio, RubyObject) and audio.name == "RPG::AudioFile":
            audio.attrs["@name"] = b""
    return room


def _ev(room, name, point, script, *, sprite="", touch=False, hide=False):
    event = add_event(room, PREFIX + name, point, event_page(script=script, sprite=sprite, touch=touch))
    if hide:
        vacant = event_page(script="nil", touch=True)
        vacant.attrs["@condition"].attrs.update({"@self_switch_valid": True, "@self_switch_ch": b"A"})
        event.attrs["@pages"].append(vacant)
    return event.attrs["@id"]


def build(*, approach: dict, reservations: dict[str, int], approved_reservations: dict[str, int],
          effective_maps: dict[int, object], effective_pbs: dict[str, bytes],
          stairs_1f: Endpoint, dry_1f_anchors: tuple[tuple[int, int], ...], native_tilesets: list,
          dry_terrain_tags: frozenset[int], materials: dict[str, Material], ice_chip: int, sprites: dict[str, str],
          approved_sprites: frozenset[str], waterfall_key: str, registered_hms: dict[str, str]) -> dict:
    if (approach.get("ready") is not False or approach.get("first_approach_only") is not True
            or approach.get("preserves_legacy_flags_and_exits") is not True):
        raise ValueError("Preserve exclusivamente a entrada oeste autêntica")
    if set(reservations) != set(ROLES) or reservations != approved_reservations or set(materials) != set(ROLES):
        raise ValueError("Use somente as três identidades previamente autorizadas no registro central")
    floors = [reservations[role] for role in ROLES]
    ice = approach["logical_ids"][ICE]
    if (len(set(floors)) != 3 or any(type(mid) is not int or not 1 <= mid <= 999 or mid in PROTECTED
            or mid in effective_maps or mid in approach["logical_ids"].values() for mid in floors)):
        raise ValueError("O código não aloca IDs nem substitui mapas de outra região")
    old = approach["maps"][ice]
    if waterfall_key not in ("HM07", "HMWATERFALL") or registered_hms.get(waterfall_key) != "WATERFALL":
        raise ValueError("Use exclusivamente a HM Waterfall autenticada do catálogo nativo")
    if sum(registered_hms.get(key) == "WATERFALL" for key in ("HM07", "HMWATERFALL")) != 1:
        raise ValueError("Não selecione entre duas HMs Waterfall ativas sem resolução")
    if (set(sprites) != {"rock", "pit", "reset", "hm"} or
            any(not isinstance(s, str) or not ART_NAME.fullmatch(s) or s not in approved_sprites
                for s in sprites.values())):
        raise ValueError("Use quatro sprites nativos autorizados")
    if (not dry_terrain_tags or 12 in dry_terrain_tags or
            any(type(t) is not int or t < 0 for t in dry_terrain_tags)):
        raise ValueError("O gelo não substitui os pontos seguros de entrada da 1F")
    source_exit_id, source_landing = approach["pending_registration"]["links"][1][3][0], tuple(
        approach["pending_registration"]["links"][1][3][1:3])
    if source_exit_id != ice or not dry_1f_anchors or source_landing in dry_1f_anchors:
        raise ValueError("O patamar oeste revisado e suas rotas devem ser mantidos")
    _ensure_geometry(old, native_tilesets, dry_terrain_tags,
                     (source_landing, *dry_1f_anchors), (stairs_1f,))
    _reject_native_shortcuts(effective_pbs, {**effective_maps, ice: old}, set(floors), set())
    # The existing approach owns its return event on 1F. Preserve it and
    # reject ambiguous local transfers rather than treating that legitimate
    # J16.1 prefix as if the depths had already been installed.
    back = []
    for event in _attrs(old)["@events"].values():
        name = text(event.attrs.get("@name"))
        if name.startswith(PREFIX):
            raise ValueError("A escada para as profundezas já existe")
        if name == APPROACH + "BACK_TO_R44":
            back.append(event)
        for page in event.attrs["@pages"]:
            for op in page.attrs["@list"]:
                if op.attrs.get("@code") == 201:
                    args = op.attrs.get("@parameters", ())
                    if len(args) != 6 or args[0] != 0 or type(args[1]) is not int:
                        raise ValueError("Transferência ambígua na 1F requer revisão")
    route44 = approach["pending_registration"]["links"][1][0]
    commands = back[0].attrs["@pages"][0].attrs["@list"] if len(back) == 1 else ()
    if (not commands or commands[0].attrs.get("@code") != 201
            or commands[0].attrs["@parameters"][:2] != [0, route44]):
        raise ValueError("A saída verdadeira de J16.1 precisa permanecer intacta")
    for path, blob in effective_pbs.items():
        if path.casefold() == METADATA.casefold():
            raise ValueError("Não substitua metadados existentes dos três pisos")
        if META_PATTERN.fullmatch(path):
            for row in blob.decode("utf-8-sig").splitlines():
                header = META_HEADER.fullmatch(row)
                if header and int(header[1]) in floors:
                    raise ValueError("Mapa já cadastrado para outro piso")
    maps = {ice: deepcopy(old)}
    maps.update({mid: _room(i, materials[ROLES[i]], ice_chip, dry_terrain_tags) for i, mid in enumerate(floors)})
    b1, b2, b3 = floors
    route = ((ice, stairs_1f.trigger, b1, LAND[0], stairs_1f.landing, stairs_1f.facing),
             (b1, NEXT[0], b2, LAND[1], (13, 3), 2),
             (b2, NEXT[1], b3, LAND[2], (14, 3), 2))
    stairs = []
    for i, (origin, trigger, target, arrival, old_landing, reverse_facing) in enumerate(route):
        eid = _ev(maps[origin], f"DOWN{i}", trigger, f"BlueJohtoIceDepths.down({i})", touch=True)
        stairs.append([origin, eid, list(trigger), [target, *arrival]])
        add_event(maps[target], PREFIX + f"UP{i}", OUT[i], _warp(origin, old_landing, reverse_facing))
    add_event(maps[b1], PREFIX + "RETREAT", EXTRA, _warp(ice, stairs_1f.landing, stairs_1f.facing))
    rocks, pits = [], []
    for n, y in enumerate(TRACKS):
        rocks.append(_ev(maps[b2], f"ROCK{n}", (START_X, y), f"BlueJohtoIceDepths.push({n})",
                         sprite=sprites["rock"], hide=True))
        pits.append(_ev(maps[b2], f"PIT{n}", (PIT_X, y), f"BlueJohtoIceDepths.pit({n})",
                        sprite=sprites["pit"], touch=True, hide=True))
    reset = _ev(maps[b2], "RESET", RESET, "BlueJohtoIceDepths.reset", sprite=sprites["reset"])
    item = _ev(maps[b3], "HM", CACHE, "BlueJohtoIceDepths.claim", sprite=sprites["hm"], hide=True)
    meta = "".join(f"[{mid:03d}]\nName = {label}\nSnapEdges = true\nBicycle = false\n\n"
                   for mid, label in zip(floors, LABELS)).encode("utf-8")
    return {"maps": maps, "files": {METADATA: meta}, "logical_ids": {ICE: ice, **dict(zip(ROLES, floors))},
            "room_parent_ids": {b1: ice, b2: b1, b3: b2},
            "runtime": ("JohtoRoute44Ice.rb", "JohtoIceDepths.rb"),
            "pending_registration": {"method": "BlueJohtoIceDepths.register", "stairs": stairs,
                                     "rocks": rocks, "pits": pits, "reset": reset, "item": item,
                                     "waterfall_key": waterfall_key},
            "east_still_sealed": True, "no_waterfall_field": True, "ready": False}
