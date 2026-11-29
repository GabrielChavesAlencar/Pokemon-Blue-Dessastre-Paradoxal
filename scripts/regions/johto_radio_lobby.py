"""Author Goldenrod's Radio Tower lobby and item, without mounting them."""
from __future__ import annotations

import re
import struct
from copy import deepcopy

from build_johto_events import event_page
from johto_authored_well import PROTECTED, TownLanding, _material, _warp
from johto_opening import add_event
from johto_whitney_gym import CITY_KEY, CITY_LEGACY_ID, CITY_SOURCE, _asset
from server.ruby_marshal import RubyData, RubyObject

SYMBOL = "JOHTO_GOLDENROD_RADIO_LOBBY_AUTHORED"
ITEM_PATH = "PBS/items_johto_goldenrod_radio.txt"
CARD = "BLUEJOHTORADIOCARD"
NATIVE_CARD = "RADIOCARD"
ITEM_FILE = re.compile(r"PBS/items(?:_[^/]+)?\.txt", re.I)
HEADER = re.compile(r"^\s*\[([^\]]+)\]\s*(?:#.*)?$")
LAYOUT = (
    "#################",
    "#...............#",
    "#..##.......##..#",
    "#...............#",
    "#....##C##......#",
    "#...............#",
    "#..S.........T..#",
    "#...............#",
    "#.......I.......#",
    "#.......X.......#",
    "#################",
)


def _point(token):
    return next((x, y) for y, row in enumerate(LAYOUT) for x, cell in enumerate(row) if cell == token)


def _build_card(native_pbs, overlay_pbs, pocket: int):
    if type(pocket) is not int or not 1 <= pocket <= 99:
        raise ValueError("Forneça a bolsa de itens-chave confirmada para este build Essentials")
    native = False
    for group in (native_pbs, overlay_pbs):
        for name, data in group.items():
            if not ITEM_FILE.fullmatch(name):
                continue
            if name.casefold() == ITEM_PATH.casefold():
                raise ValueError("O arquivo PBS do Cartão de Rádio já existe")
            known = [match[1].strip().upper() for line in data.decode("utf-8-sig").splitlines()
                     if (match := HEADER.fullmatch(line))]
            if CARD in known:
                raise ValueError("O Cartão de Rádio autoral já foi cadastrado: " + name)
            if NATIVE_CARD in known:
                if native:
                    raise ValueError("O Cartão de Rádio nativo está registrado mais de uma vez")
                native = True
    if native:
        return NATIVE_CARD, {}
    data = (f"[{CARD}]\nName = Cartão de Rádio\nNamePlural = Cartões de Rádio\n"
            f"Pocket = {pocket}\nPrice = 0\nFlags = KeyItem\n"
            "Description = Emitido pela Rádio de Goldenrod após concluir o quiz. "
            "Libera o terminal de programação da emissora.\n")
    return CARD, {ITEM_PATH: data.encode("utf-8")}


def build(*, template, tileset, floor: int, wall: int, city_row: dict, city,
          reserved_binding: dict[str, int], occupied_ids: frozenset[int],
          city_return: TownLanding, clerk_sprite: str, terminal_sprite: str,
          installed_character_names: frozenset[str], key_item_pocket: int,
          native_pbs: dict[str, bytes], overlay_pbs: dict[str, bytes]) -> dict:
    if set(reserved_binding) != {SYMBOL}:
        raise ValueError("Use uma reserva oficial vinculada ao vestíbulo da Rádio de Goldenrod")
    mid = reserved_binding[SYMBOL]
    if type(mid) is not int or not 1 <= mid <= 999 or mid in PROTECTED or mid in occupied_ids:
        raise ValueError("O vestíbulo de rádio precisa de ID próprio e desocupado")
    if (city_row.get("symbol"), city_row.get("source_id"), city_row.get("destination_id")) != (
            CITY_KEY, CITY_SOURCE, CITY_LEGACY_ID):
        raise ValueError("A rádio precisa da identidade fixada de Goldenrod")
    if not isinstance(city, RubyObject) or city.name != "RPG::Map":
        raise ValueError("Forneça o mapa nativo de Goldenrod")
    if (not isinstance(city_return, TownLanding) or city_return.map_id != CITY_LEGACY_ID
            or city_return.map_id not in occupied_ids
            or type(city_return.x) is not int or type(city_return.y) is not int
            or not 0 <= city_return.x < city.attrs["@width"]
            or not 0 <= city_return.y < city.attrs["@height"]
            or city_return.direction not in (2, 4, 6, 8)):
        raise ValueError("O retorno à rua deve ser aprovado pelo integrador")
    for sprite in (clerk_sprite, terminal_sprite):
        _asset(sprite, installed_character_names)
    _material(template, tileset, floor, wall)
    card_id, item_files = _build_card(native_pbs, overlay_pbs, key_item_pocket)

    width, height = len(LAYOUT[0]), len(LAYOUT)
    cells = [wall if c == "#" else floor for row in LAYOUT for c in row]
    cells += [0] * (width * height * 2)
    grid = struct.pack("<5I", 3, width, height, 3, len(cells)) + struct.pack(f"<{len(cells)}H", *cells)
    room = deepcopy(template)
    room.attrs.update({"@width": width, "@height": height, "@data": RubyData("Table", grid),
                       "@events": {}, "@encounter_list": [], "@encounter_step": 30,
                       "@autoplay_bgm": False, "@autoplay_bgs": False})
    for field in ("@bgm", "@bgs"):
        audio = room.attrs.get(field)
        if isinstance(audio, RubyObject) and audio.name == "RPG::AudioFile":
            audio.attrs["@name"] = b""
    add_event(room, "JH_GOLDENROD_RADIO_QUIZ", _point("C"), event_page(
        script=f"BlueJohtoRadioLobby.quiz({mid},:{card_id})", sprite=clerk_sprite))
    add_event(room, "JH_GOLDENROD_RADIO_TERMINAL", _point("T"), event_page(
        script=f"BlueJohtoRadioLobby.broadcast({mid},:{card_id})", sprite=terminal_sprite))
    add_event(room, "JH_GOLDENROD_RADIO_RULES", _point("S"), event_page(
        script=f"BlueJohtoRadioLobby.rules({mid})"))
    add_event(room, "JH_GOLDENROD_RADIO_EXIT", _point("X"), _warp(
        city_return.map_id, (city_return.x, city_return.y), city_return.direction))
    return {
        "maps": {mid: room}, "logical_ids": {SYMBOL: mid}, "labels": {mid: "Rádio de Goldenrod"},
        "city_entrance_page": _warp(mid, _point("I"), 8),
        "city_entrance_event_name": "JH_GOLDENROD_RADIO_ENTER",
        "item_pbs": item_files, "required_item": card_id,
        "runtime": ("JohtoGoldenrod.rb", "JohtoRadioLobby.rb"),
    }
