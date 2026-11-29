"""Goldenrod gym authoring only: this module never installs maps or PBS."""
from __future__ import annotations

import re
import struct
from copy import deepcopy

from build_johto_events import command, event_page
from johto_authored_well import ART_NAME, PROTECTED, TownLanding, _material, _warp
from johto_opening import add_event
from server.ruby_marshal import RubyData, RubyObject

SYMBOL = "JOHTO_GOLDENROD_GYM_AUTHORED"
CITY_KEY, CITY_SOURCE, CITY_LEGACY_ID = "JOHTO_GOLDENROD_CITY", 83, 604
WHITNEY_TYPE = "BLUE_JOHTO_WHITNEY_AUTHORED"
TYPE_PATH = "PBS/trainer_types_johto_goldenrod_gym.txt"
TEAM_PATH = "PBS/trainers_johto_goldenrod_gym.txt"
PBS = re.compile(r"PBS/(trainer_types|trainers)(?:_[^/]+)?\.txt", re.I)
HEADER = re.compile(r"^\s*\[([^\]]+)\]\s*(?:#.*)?$")
LAYOUT = (
    "#################",
    "#...............#",
    "#.......W.......#",
    "#...............#",
    "########G########",
    "#...............#",
    "#...L...C...R...#",
    "#...............#",
    "#....#.....#....#",
    "#...............#",
    "#...S...........#",
    "#...............#",
    "#.......I.......#",
    "#.......X.......#",
    "#################",
)
# HGSS reference: Clefairy and Miltank. Master adds two Normal species
# present in the tracked Bugsy/Whitney reference roster for this leader.
# Levels are original low seeds; Blue's existing scaling owns combat.
TEAMS = (
    (("CLEFAIRY", 13), ("MILTANK", 16)),
    (("CLEFAIRY", 13), ("DELCATTY", 14), ("GIRAFARIG", 14), ("MILTANK", 16)),
)


def _point(mark: str):
    hits = [(x, y) for y, row in enumerate(LAYOUT) for x, cell in enumerate(row) if cell == mark]
    if len(hits) != 1:
        raise ValueError(f"Marcador do Ginásio de Goldenrod inválido: {mark}")
    return hits[0]


def _empty_page():
    p = event_page(script="nil", touch=True)
    p.attrs["@trigger"] = 0
    p.attrs["@condition"].attrs["@self_switch_valid"] = True
    p.attrs["@condition"].attrs["@self_switch_ch"] = b"A"
    return p


def _asset(sprite, installed):
    if not isinstance(sprite, str) or not ART_NAME.fullmatch(sprite) or sprite not in installed:
        raise ValueError("Whitney, o portão e o rádio precisam de sprites nativos já disponíveis")


def _pbs(*groups: dict[str, bytes]):
    ours = {TYPE_PATH.casefold(), TEAM_PATH.casefold()}
    for group in groups:
        for name, blob in group.items():
            if not PBS.fullmatch(name):
                continue
            if name.casefold() in ours:
                raise ValueError("Arquivo PBS já existe: " + name)
            for line in blob.decode("utf-8-sig").splitlines():
                match = HEADER.fullmatch(line)
                if match and match[1].split(",", 1)[0].strip().upper() == WHITNEY_TYPE:
                    raise ValueError("Whitney autoral já registrada em " + name)
    types = (f"[{WHITNEY_TYPE}]\nName = Líder de Ginásio\nGender = Female\n"
             "BaseMoney = 60\nSkillLevel = 48\n")
    teams = []
    for version, roster in enumerate(TEAMS):
        label = f"{WHITNEY_TYPE},Whitney" + (f",{version}" if version else "")
        teams += [f"[{label}]", "LoseText = Eu preciso de um minutinho..."]
        teams.extend(f"Pokemon = {species},{seed}" for species, seed in roster)
    return {TYPE_PATH: types.encode("utf-8"),
            TEAM_PATH: ("\n".join(teams) + "\n").encode("utf-8")}


def build(*, template, tileset, floor: int, wall: int, pad_tile: int,
          city_row: dict, city, reserved_binding: dict[str, int], occupied_ids: frozenset[int],
          city_return: TownLanding, whitney_sprite: str, gate_sprite: str,
          installed_character_names: frozenset[str], native_pbs: dict[str, bytes],
          overlay_pbs: dict[str, bytes]) -> dict:
    """Return an original gym and its unplaced Goldenrod entrance."""
    if set(reserved_binding) != {SYMBOL}:
        raise ValueError("Use uma reserva oficial vinculada ao Ginásio de Goldenrod")
    mid = reserved_binding[SYMBOL]
    if type(mid) is not int or not 1 <= mid <= 999 or mid in PROTECTED or mid in occupied_ids:
        raise ValueError("O Ginásio de Goldenrod precisa de ID próprio e desocupado")
    if (city_row.get("symbol"), city_row.get("source_id"), city_row.get("destination_id")) != (
            CITY_KEY, CITY_SOURCE, CITY_LEGACY_ID):
        raise ValueError("A cidade de Goldenrod não corresponde à fonte fixada")
    if not isinstance(city, RubyObject) or city.name != "RPG::Map":
        raise ValueError("Forneça o mapa nativo de Goldenrod com o retorno revisado")
    if (not isinstance(city_return, TownLanding) or city_return.map_id != CITY_LEGACY_ID
            or city_return.map_id not in occupied_ids
            or type(city_return.x) is not int or type(city_return.y) is not int
            or not 0 <= city_return.x < city.attrs["@width"]
            or not 0 <= city_return.y < city.attrs["@height"]
            or city_return.direction not in (2, 4, 6, 8)):
        raise ValueError("Ponto de retorno não revisado para a cidade")
    for sprite in (whitney_sprite, gate_sprite):
        _asset(sprite, installed_character_names)
    _material(template, tileset, floor, wall)
    _material(template, tileset, pad_tile, wall)
    if pad_tile == floor:
        raise ValueError("O tile da placa precisa se destacar do piso")

    width, height = len(LAYOUT[0]), len(LAYOUT)
    if any(len(row) != width for row in LAYOUT):
        raise ValueError("Planta do ginásio inconsistente")
    cells = [wall if c == "#" else pad_tile if c in "LCR" else floor for row in LAYOUT for c in row]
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

    gate_page = event_page(script="nil", sprite=gate_sprite)
    gate = add_event(room, "JH_GOLDENROD_GYM_GATE", _point("G"), gate_page)
    gate_id = gate.attrs["@id"]
    gate_page.attrs["@list"][0] = command(
        355, f"BlueJohtoWhitneyAuthored.gate({mid},{gate_id})".encode("ascii"))
    gate.attrs["@pages"].append(_empty_page())
    for index, marker in enumerate(("C", "L", "R")):
        add_event(room, f"JH_GOLDENROD_GYM_PAD_{index}", _point(marker), event_page(
            script=f"BlueJohtoWhitneyAuthored.pad({mid},{gate_id},{index})", touch=True))
    add_event(room, "JH_GOLDENROD_GYM_CLUE", _point("S"), event_page(
        script=f"BlueJohtoWhitneyAuthored.clue({mid})"))
    add_event(room, "JH_GOLDENROD_GYM_WHITNEY", _point("W"), event_page(
        script=f"BlueJohtoWhitneyAuthored.battle({mid})", sprite=whitney_sprite))
    add_event(room, "JH_GOLDENROD_GYM_EXIT", _point("X"), _warp(
        city_return.map_id, (city_return.x, city_return.y), city_return.direction))
    return {
        "maps": {mid: room}, "logical_ids": {SYMBOL: mid}, "labels": {mid: "Ginásio de Goldenrod"},
        "city_entrance_page": _warp(mid, _point("I"), 8),
        "city_entrance_event_name": "JH_GOLDENROD_GYM_ENTER",
        "trainer_pbs": _pbs(native_pbs, overlay_pbs),
        "required_trainer_keys": ((WHITNEY_TYPE, "Whitney", 0), (WHITNEY_TYPE, "Whitney", 1)),
        "required_front_sprites": (f"Graphics/Trainers/{WHITNEY_TYPE}.png",),
        "runtime": ("JohtoGoldenrod.rb", "JohtoWhitneyAuthored.rb"),
    }


def radio_quiz_page(*, approved_radio_map_binding: int, sprite: str,
                    installed_character_names: frozenset[str]):
    """An unplaced quiz attendant for a separately approved Radio Tower room."""
    if type(approved_radio_map_binding) is not int or not 1 <= approved_radio_map_binding <= 999:
        raise ValueError("A rádio precisa de um mapa previamente aprovado")
    _asset(sprite, installed_character_names)
    return event_page(script=f"BlueJohtoWhitneyAuthored.radio({approved_radio_map_binding})", sprite=sprite)
