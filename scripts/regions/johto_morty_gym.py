"""Source-only authored Ecruteak gym, Morty trainer data and return."""
from __future__ import annotations

import re
import struct
from copy import deepcopy

from build_johto_events import event_page
from johto_authored_well import ART_NAME, PROTECTED, _material, _warp
from johto_burned_tower import FOYER as TOWER_FOYER, PREFIX as TOWER_PREFIX
from johto_dance_theater import PREFIX as DANCE_PREFIX
from johto_ecruteak_approach import CITY, PINNED as CITY_IDS, ROUTE37, _named_commands
from johto_national_park import Endpoint, _attrs, _floor
from johto_opening import add_event
from server.ruby_marshal import RubyData, RubyObject, text

SYMBOL = "JOHTO_ECRUTEAK_GYM_AUTHORED"
PREFIX = "JH_MORTY_AUTHORED_"
MORTY = "BLUE_JOHTO_LEADER_MORTY_AUTHORED"
TYPES = "PBS/trainer_types_johto_morty_gym.txt"
TEAMS = "PBS/trainers_johto_morty_gym.txt"
FILE = re.compile(r"PBS/(trainer_types|trainers)(?:_[^/]+)?\.txt", re.I)
HEADER = re.compile(r"^\s*\[([^\]]+)\]\s*(?:#.*)?$")
# Original alternate hall. "+" is a visible safe passage and "!" is a
# locally scripted return floor. No copied maps or opaque quiz guessing.
LAYOUT = (
    "###############",
    "#......M......#",
    "#......C......#",
    "#######+#######",
    "#####..+..#####",
    "#!!+++++!!!!!!#",
    "#!!+!!!!!!!!!!#",
    "#!!+++++++!!!!#",
    "#!!!!!!!!+!!!!#",
    "#!!!!+++++!!!!#",
    "#!!!!+!!!!!!!!#",
    "#....+........#",
    "#..G..........#",
    "#......I......#",
    "#......X......#",
    "###############",
)
TEAMS_BY_MODE = (
    (("GASTLY", 18), ("HAUNTER", 19), ("HAUNTER", 19), ("GENGAR", 22)),
    (("GASTLY", 18), ("HAUNTER", 19), ("MISDREAVUS", 20), ("GENGAR", 22)),
)


def _point(token):
    return next((x, y) for y, row in enumerate(LAYOUT) for x, chip in enumerate(row) if chip == token)


def _pbs(native, overlay, registered_species):
    owned = {TYPES.casefold(), TEAMS.casefold()}
    needed = {species for roster in TEAMS_BY_MODE for species, _ in roster}
    if not needed <= registered_species:
        raise ValueError("Espécies de Morty ausentes: " + ", ".join(sorted(needed - registered_species)))
    for group in (native, overlay):
        for name, data in group.items():
            if not FILE.fullmatch(name):
                continue
            if name.casefold() in owned:
                raise ValueError("PBS do Ginásio de Ecruteak já existe: " + name)
            for line in data.decode("utf-8-sig").splitlines():
                m = HEADER.fullmatch(line)
                if m and m[1].split(",", 1)[0].strip().upper() == MORTY:
                    raise ValueError("Tipo de Morty já pertence a outro arquivo: " + name)
    classes = (f"[{MORTY}]\nName = Líder de Ginásio\nGender = Male\n"
               "BaseMoney = 68\nSkillLevel = 54\n")
    rows = []
    for version, roster in enumerate(TEAMS_BY_MODE):
        suffix = f",{version}" if version else ""
        rows.extend((f"[{MORTY},Morty{suffix}]", "LoseText = Sua equipe enfrentou a escuridão."))
        rows.extend(f"Pokemon = {species},{level}" for species, level in roster)
    return {TYPES: classes.encode("utf-8"), TEAMS: ("\n".join(rows) + "\n").encode("utf-8")}


def _preserve_city(city, city_id, tower_id):
    direct = _named_commands(city, "JH_EC37_RETURN_SOUTH", 201)
    theater = _named_commands(city, DANCE_PREFIX + "ENTER", 201)
    tower = _named_commands(city, TOWER_PREFIX + "ENTER", 355)
    if (len(direct) != 1 or not isinstance(direct[0], list)
            or direct[0][:2] != [0, CITY_IDS[ROUTE37][1]]
            or len(theater) != 1 or not isinstance(theater[0], list)
            or len(theater[0]) < 5 or theater[0][0] != 0 or theater[0][1] == city_id
            or len(tower) != 1 or not isinstance(tower[0], list) or len(tower[0]) != 1
            or not re.fullmatch(rf"BlueJohtoBurnedTower\.enter\({city_id},{tower_id},\d+,\d+,[2468]\)",
                                text(tower[0][0]))):
        raise ValueError("Preserve as ligações da Rota 37, do Teatro e da Torre Queimada")


def build(*, template, interior_tileset, floor: int, wall: int, lantern_tile: int,
          stage_row: dict, tower_overlay: dict, city_tilesets: list,
          city_endpoint: Endpoint, reserved_binding: dict[str, int],
          occupied_ids: frozenset[int], morty_sprite: str, guide_sprite: str,
          installed_character_names: frozenset[str], registered_species: frozenset[str],
          native_pbs: dict[str, bytes], overlay_pbs: dict[str, bytes]) -> dict:
    """Return separately staged copies; do not mount the gym or spend a slot."""
    source, city_id = CITY_IDS[CITY]
    if (stage_row.get("symbol"), stage_row.get("source_id"), stage_row.get("destination_id")) != (
            CITY, source, city_id):
        raise ValueError("O ginásio precisa da identidade histórica de Ecruteak")
    if set(reserved_binding) != {SYMBOL}:
        raise ValueError("O ginásio precisa de uma reserva oficial para seu símbolo")
    mid = reserved_binding[SYMBOL]
    prior_ids, prior_maps = tower_overlay.get("logical_ids", {}), tower_overlay.get("maps", {})
    tower_id = prior_ids.get(TOWER_FOYER)
    if (type(mid) is not int or not 1 <= mid <= 999 or mid in occupied_ids or mid in PROTECTED
            or mid in prior_maps or city_id not in occupied_ids):
        raise ValueError("O ginásio precisa de um ID próprio, aprovado e desocupado")
    if (prior_ids.get(CITY) != city_id or city_id not in prior_maps
            or type(tower_id) is not int or tower_id not in prior_maps):
        raise ValueError("O ginásio precisa ser montado sobre a cópia com a Torre Queimada")
    city = prior_maps[city_id]
    _preserve_city(city, city_id, tower_id)
    if not isinstance(city_endpoint, Endpoint) or city_endpoint.facing not in (2, 4, 6, 8):
        raise ValueError("Indique a entrada e o retorno externos já revisados")
    used = set()
    for evt in _attrs(city)["@events"].values():
        if text(evt.attrs.get("@name")).startswith(PREFIX):
            raise ValueError("O Ginásio de Ecruteak já está montado")
        used.add((evt.attrs["@x"], evt.attrs["@y"]))
    for location in (city_endpoint.trigger, city_endpoint.landing):
        _floor(city, city_tilesets, location)
        if location in used:
            raise ValueError("O ginásio precisa de entrada e chegada distintas e sem eventos existentes")
        used.add(location)
    for name in (morty_sprite, guide_sprite):
        if not isinstance(name, str) or ART_NAME.fullmatch(name) is None or name not in installed_character_names:
            raise ValueError("Morty e o guia requerem sprites existentes e aprovados")
    _material(template, interior_tileset, floor, wall)
    _material(template, interior_tileset, lantern_tile, wall)
    if floor == lantern_tile:
        raise ValueError("A placa de luz precisa ser visualmente distinta do piso comum")

    width, height = len(LAYOUT[0]), len(LAYOUT)
    if any(len(row) != width for row in LAYOUT):
        raise ValueError("Dimensões inconsistentes na planta do ginásio")
    cells = [wall if c == "#" else lantern_tile if c in "+C" else floor for row in LAYOUT for c in row]
    cells += [0] * (width * height * 2)
    grid = struct.pack("<5I", 3, width, height, 3, len(cells)) + struct.pack(f"<{len(cells)}H", *cells)
    room = deepcopy(template)
    room.attrs.update({"@width": width, "@height": height, "@data": RubyData("Table", grid),
                       "@events": {}, "@encounter_list": [], "@encounter_step": 30,
                       "@autoplay_bgm": False, "@autoplay_bgs": False})
    for field in ("@bgm", "@bgs"):
        sound = room.attrs.get(field)
        if isinstance(sound, RubyObject) and sound.name == "RPG::AudioFile":
            sound.attrs["@name"] = b""

    sx, sy = _point("I")
    for y, row in enumerate(LAYOUT):
        for x, cell in enumerate(row):
            if cell == "!":
                add_event(room, f"{PREFIX}PIT_{x}_{y}", (x, y), event_page(
                    script=f"BlueJohtoMortyGym.return_to_start({mid},{sx},{sy})", touch=True))
    add_event(room, PREFIX + "GUIDE", _point("G"), event_page(
        script=f"BlueJohtoMortyGym.guide({mid})", sprite=guide_sprite))
    add_event(room, PREFIX + "CHECKPOINT", _point("C"), event_page(
        script=f"BlueJohtoMortyGym.finish_path({mid})", touch=True))
    add_event(room, PREFIX + "LEADER", _point("M"), event_page(
        script=f"BlueJohtoMortyGym.battle({mid})", sprite=morty_sprite))
    add_event(room, PREFIX + "RETURN", _point("X"), _warp(
        city_id, city_endpoint.landing, city_endpoint.facing))
    outside = deepcopy(city)
    add_event(outside, PREFIX + "ENTER", city_endpoint.trigger, _warp(mid, (sx, sy), 8))
    return {"maps": {city_id: outside, mid: room}, "logical_ids": {CITY: city_id, SYMBOL: mid},
            "labels": {mid: "Ginásio de Ecruteak"}, "files": _pbs(native_pbs, overlay_pbs, registered_species),
            "required_trainer_keys": ((MORTY, "Morty", 0), (MORTY, "Morty", 1)),
            "required_front_sprites": (f"Graphics/Trainers/{MORTY}.png",),
            "runtime": ("JohtoEcruteak.rb", "JohtoMortyGym.rb")}
