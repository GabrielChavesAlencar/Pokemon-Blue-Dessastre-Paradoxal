"""Source-only Ecruteak Dance Theater, with a real native Rocket and Surf gift."""
from __future__ import annotations

import re
import struct
from copy import deepcopy

from build_johto_events import command, event_page
from johto_authored_well import ART_NAME, PROTECTED, _material, _warp
from johto_ecruteak_approach import CITY, PINNED as CITY_IDS, ROUTE37, _named_commands
from johto_national_park import Endpoint, _attrs, _floor
from johto_opening import add_event
from server.ruby_marshal import RubyData, RubyObject, text

SYMBOL = "JOHTO_ECRUTEAK_DANCE_THEATER_AUTHORED"
RIVAL = "BLUE_JOHTO_DANCE_THEATER_ROCKET"
TYPES = "PBS/trainer_types_johto_dance_theater.txt"
TEAMS = "PBS/trainers_johto_dance_theater.txt"
TRAINER_FILE = re.compile(r"PBS/(trainer_types|trainers)(?:_[^/]+)?\.txt", re.I)
HEADER = re.compile(r"^\s*\[([^\]]+)\]\s*(?:#.*)?$")
PREFIX = "JH_DANCE_AUTHORED_"
LAYOUT = (
    "###################",
    "#.................#",
    "#.......KR........#",
    "#..##.........##..#",
    "#.................#",
    "#...##.......##...#",
    "#.................#",
    "#....S............#",
    "#..##.........##..#",
    "#.................#",
    "#........I........#",
    "#........X........#",
    "###################",
)


def _point(mark: str) -> tuple[int, int]:
    return next((x, y) for y, row in enumerate(LAYOUT) for x, ch in enumerate(row) if ch == mark)


def _pbs(native: dict[str, bytes], overlay: dict[str, bytes]) -> dict[str, bytes]:
    paths = {TYPES.casefold(), TEAMS.casefold()}
    for family in (native, overlay):
        for name, blob in family.items():
            if not TRAINER_FILE.fullmatch(name):
                continue
            if name.casefold() in paths:
                raise ValueError("Os dados do Rocket do teatro já existem: " + name)
            for line in blob.decode("utf-8-sig").splitlines():
                match = HEADER.fullmatch(line)
                if match and match[1].split(",", 1)[0].strip().upper() == RIVAL:
                    raise ValueError("Tipo autoral já registrado em " + name)
    kind = (f"[{RIVAL}]\nName = Recruta Rocket\nGender = Male\n"
            "BaseMoney = 26\nSkillLevel = 27\n")
    roster = (f"[{RIVAL},Rocket]\nLoseText = Não vou estragar o espetáculo de novo.\n"
              "Pokemon = KOFFING,16\n")
    return {TYPES: kind.encode("utf-8"), TEAMS: roster.encode("utf-8")}


def build(*, template, interior_tileset, floor: int, wall: int, city,
          stage_row: dict, city_tilesets: list, city_endpoint: Endpoint,
          reserved_binding: dict[str, int], occupied_ids: frozenset[int],
          performer_sprite: str, rocket_sprite: str, spectator_sprite: str,
          installed_character_names: frozenset[str], registered_species: frozenset[str],
          native_pbs: dict[str, bytes], overlay_pbs: dict[str, bytes]) -> dict:
    """Author a complete room and conditional story; never modify live files.

    The city door and return are reviewed inputs, as are art, species and
    the official empty binding for the new symbolic room.
    """
    source, city_id = CITY_IDS[CITY]
    if (stage_row.get("symbol"), stage_row.get("source_id"), stage_row.get("destination_id")) != (
            CITY, source, city_id):
        raise ValueError("O Dance Theater exige a identidade histórica de Ecruteak")
    if set(reserved_binding) != {SYMBOL}:
        raise ValueError("O teatro requer uma reserva vinculada ao seu símbolo")
    mid = reserved_binding[SYMBOL]
    if type(mid) is not int or not 1 <= mid <= 999 or mid in PROTECTED or mid in occupied_ids:
        raise ValueError("O teatro precisa de um ID próprio, aprovado e desocupado")
    if city_id not in occupied_ids or not isinstance(city_endpoint, Endpoint) or city_endpoint.facing not in (2, 4, 6, 8):
        raise ValueError("Forneça os extremos previamente revisados em Ecruteak")
    prior = _named_commands(city, "JH_EC37_RETURN_SOUTH", 201)
    if len(prior) != 1 or not isinstance(prior[0], list) or prior[0][:2] != [0, CITY_IDS[ROUTE37][1]]:
        raise ValueError("O retorno existente para a Rota 37 precisa permanecer montado")
    occupied = set()
    for evt in _attrs(city)["@events"].values():
        if text(evt.attrs.get("@name")).startswith(PREFIX):
            raise ValueError("O teatro já está conectado à cidade")
        occupied.add((evt.attrs["@x"], evt.attrs["@y"]))
    for point in (city_endpoint.trigger, city_endpoint.landing):
        _floor(city, city_tilesets, point)
        if point in occupied:
            raise ValueError("Entrada e retorno precisam ser distintos e livres de outros eventos")
        occupied.add(point)
    for name in (performer_sprite, rocket_sprite, spectator_sprite):
        if not isinstance(name, str) or ART_NAME.fullmatch(name) is None or name not in installed_character_names:
            raise ValueError("Use somente sprites existentes e aprovados")
    if "KOFFING" not in registered_species:
        raise ValueError("A equipe do Rocket exige Koffing no catálogo nativo")
    _material(template, interior_tileset, floor, wall)

    width, height = len(LAYOUT[0]), len(LAYOUT)
    if any(len(row) != width for row in LAYOUT):
        raise ValueError("A planta do Dance Theater está inconsistente")
    cells = [wall if c == "#" else floor for row in LAYOUT for c in row]
    cells += [0] * (width * height * 2)
    grid = struct.pack("<5I", 3, width, height, 3, len(cells)) + struct.pack(f"<{len(cells)}H", *cells)
    room = deepcopy(template)
    room.attrs.update({"@width": width, "@height": height, "@data": RubyData("Table", grid),
                       "@events": {}, "@encounter_list": [], "@encounter_step": 30,
                       "@autoplay_bgm": False, "@autoplay_bgs": False})
    for key in ("@bgm", "@bgs"):
        audio = room.attrs.get(key)
        if isinstance(audio, RubyObject) and audio.name == "RPG::AudioFile":
            audio.attrs["@name"] = b""

    add_event(room, f"{PREFIX}PERFORMER", _point("K"), event_page(
        script=f"BlueJohtoDanceTheater.performer({mid})", sprite=performer_sprite))
    page = event_page(script="nil", sprite=rocket_sprite)
    rocket = add_event(room, f"{PREFIX}ROCKET", _point("R"), page)
    page.attrs["@list"][0] = command(
        355, f"BlueJohtoDanceTheater.rocket({mid},{rocket.attrs['@id']})".encode("ascii"))
    empty = event_page(script="nil", touch=True)
    empty.attrs["@trigger"] = 0
    condition = empty.attrs["@condition"].attrs
    condition["@self_switch_valid"], condition["@self_switch_ch"] = True, b"A"
    rocket.attrs["@pages"].append(empty)
    add_event(room, f"{PREFIX}SPECTATOR", _point("S"), event_page(
        script=f"BlueJohtoDanceTheater.spectator({mid})", sprite=spectator_sprite))
    add_event(room, f"{PREFIX}RETURN", _point("X"), _warp(
        city_id, city_endpoint.landing, city_endpoint.facing))
    outside = deepcopy(city)
    add_event(outside, f"{PREFIX}ENTER", city_endpoint.trigger, _warp(mid, _point("I"), 8))
    return {"maps": {city_id: outside, mid: room}, "logical_ids": {CITY: city_id, SYMBOL: mid},
            "labels": {mid: "Teatro de Dança de Ecruteak"},
            "files": _pbs(native_pbs, overlay_pbs),
            "required_items": ("HM03",),
            "required_trainer_keys": ((RIVAL, "Rocket", 0),),
            "required_front_sprites": (f"Graphics/Trainers/{RIVAL}.png",),
            "runtime": ("JohtoEcruteak.rb", "JohtoDanceTheater.rb")}
