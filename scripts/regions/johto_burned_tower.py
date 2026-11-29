"""Original two-floor Burned Tower connected to a reviewed Ecruteak copy."""
from __future__ import annotations

import re
import struct
from copy import deepcopy

from build_johto_events import event_page
from johto_authored_well import ART_NAME, PROTECTED, _material, _warp
from johto_dance_theater import PREFIX as DANCE_PREFIX, SYMBOL as DANCE_SYMBOL
from johto_ecruteak_approach import CITY, PINNED as CITY_IDS, ROUTE37, _named_commands
from johto_national_park import Endpoint, _attrs, _floor
from johto_opening import add_event
from server.ruby_marshal import RubyData, RubyObject, text

FOYER = "JOHTO_BURNED_TOWER_AUTHORED_FOYER"
BASEMENT = "JOHTO_BURNED_TOWER_AUTHORED_BASEMENT"
PREFIX = "JH_BURNED_AUTHORED_"
RIVAL = "BLUE_JOHTO_BURNED_AUTHORED_RIVAL"
TYPES = "PBS/trainer_types_johto_burned_tower.txt"
TEAMS = "PBS/trainers_johto_burned_tower.txt"
TRAINER_FILE = re.compile(r"PBS/(trainer_types|trainers)(?:_[^/]+)?\.txt", re.I)
HEADER = re.compile(r"^\s*\[([^\]]+)\]\s*(?:#.*)?$")
# Preserve the existing game order: CHIKORITA, CYNDAQUIL, TOTODILE.
COUNTERS = ("QUILAVA", "CROCONAW", "BAYLEEF")
BEASTS = {"RAIKOU": "A", "ENTEI": "E", "SUICUNE": "S"}
LAYOUT = {
    FOYER: (
        "###################",
        "#.................#",
        "#........D........#",
        "#..##.........##..#",
        "#........U........#",
        "#........R........#",
        "#.................#",
        "#....E............#",
        "#..##.........##..#",
        "#.................#",
        "#........I........#",
        "#........X........#",
        "###################",
    ),
    BASEMENT: (
        "###################",
        "#.................#",
        "#....A...E...S....#",
        "#..##.........##..#",
        "#.................#",
        "#...##.......##...#",
        "#.................#",
        "#.................#",
        "#..##.........##..#",
        "#.................#",
        "#........I........#",
        "#........X........#",
        "###################",
    ),
}


def _point(key: str, mark: str) -> tuple[int, int]:
    matches = [(x, y) for y, row in enumerate(LAYOUT[key]) for x, tile in enumerate(row) if tile == mark]
    if len(matches) != 1:
        raise ValueError(f"Marcador duplicado ou ausente na Torre Queimada: {key}/{mark}")
    return matches[0]


def _room(template, key: str, floor: int, wall: int):
    source = LAYOUT[key]
    width, height = len(source[0]), len(source)
    if any(len(row) != width for row in source):
        raise ValueError("Dimensões inconsistentes na Torre Queimada")
    cells = [wall if c == "#" else floor for row in source for c in row]
    cells += [0] * (width * height * 2)
    data = struct.pack("<5I", 3, width, height, 3, len(cells)) + struct.pack(f"<{len(cells)}H", *cells)
    target = deepcopy(template)
    target.attrs.update({"@width": width, "@height": height, "@data": RubyData("Table", data),
                         "@events": {}, "@encounter_list": [], "@encounter_step": 30,
                         "@autoplay_bgm": False, "@autoplay_bgs": False})
    for field in ("@bgm", "@bgs"):
        sound = target.attrs.get(field)
        if isinstance(sound, RubyObject) and sound.name == "RPG::AudioFile":
            sound.attrs["@name"] = b""
    return target


def _hidden_page():
    page = event_page(script="nil", touch=True)
    page.attrs["@trigger"] = 0
    cond = page.attrs["@condition"].attrs
    cond["@self_switch_valid"], cond["@self_switch_ch"] = True, b"A"
    return page


def _pbs(native, overlay, species):
    requirement = frozenset((*COUNTERS, "GASTLY", "ZUBAT", "MAGNEMITE"))
    if not requirement <= species:
        raise ValueError("Espécies do rival ausentes: " + ", ".join(sorted(requirement - species)))
    for group in (native, overlay):
        for name, body in group.items():
            if not TRAINER_FILE.fullmatch(name):
                continue
            if name.casefold() in (TYPES.casefold(), TEAMS.casefold()):
                raise ValueError("Arquivo do rival da torre já está registrado")
            for line in body.decode("utf-8-sig").splitlines():
                m = HEADER.fullmatch(line)
                if m and m[1].split(",", 1)[0].strip().upper() == RIVAL:
                    raise ValueError("Tipo do rival da torre já existe em " + name)
    classes = f"[{RIVAL}]\nName = Rival\nGender = Male\nBaseMoney = 36\nSkillLevel = 36\n"
    entries = []
    for version, evolved_starter in enumerate(COUNTERS):
        suffix = f",{version}" if version else ""
        entries.extend((f"[{RIVAL},Rival{suffix}]", "LoseText = Ainda vou descobrir como ficar mais forte.",
                        "Pokemon = GASTLY,17", "Pokemon = ZUBAT,17", "Pokemon = MAGNEMITE,18",
                        f"Pokemon = {evolved_starter},20"))
    return {TYPES: classes.encode("utf-8"), TEAMS: ("\n".join(entries) + "\n").encode("utf-8")}


def build(*, template, interior_tileset, floor: int, wall: int, city_tilesets: list,
          stage_row: dict, dance_overlay: dict, city_endpoint: Endpoint,
          reserved_bindings: dict[str, int], occupied_ids: frozenset[int],
          rival_sprite: str, eusine_sprite: str, beast_sprites: dict[str, str],
          installed_character_names: frozenset[str], registered_species: frozenset[str],
          native_pbs: dict[str, bytes], overlay_pbs: dict[str, bytes]) -> dict:
    """Return both native tower floors and a copied, linked Ecruteak map."""
    source, city_id = CITY_IDS[CITY]
    if (stage_row.get("symbol"), stage_row.get("source_id"), stage_row.get("destination_id")) != (CITY, source, city_id):
        raise ValueError("A torre requer Ecruteak na identidade histórica fixada")
    if set(reserved_bindings) != {FOYER, BASEMENT}:
        raise ValueError("Reserve separadamente o térreo e o porão da Torre Queimada")
    dests = set(reserved_bindings.values())
    if (len(dests) != 2 or any(type(x) is not int or not 1 <= x <= 999 for x in dests)
            or dests & PROTECTED or dests & occupied_ids or city_id not in occupied_ids):
        raise ValueError("Os dois destinos precisam de IDs oficiais livres fora da prévia legada")

    mounted_ids, mounted_maps = dance_overlay.get("logical_ids", {}), dance_overlay.get("maps", {})
    theater_id = mounted_ids.get(DANCE_SYMBOL)
    if mounted_ids.get(CITY) != city_id or city_id not in mounted_maps or type(theater_id) is not int or theater_id not in mounted_maps:
        raise ValueError("Preserve a montagem do teatro ao acrescentar a torre")
    if dests & set(mounted_maps):
        raise ValueError("A torre não pode usar os IDs que o Dance Theater está montando")
    exterior = mounted_maps[city_id]
    for name, dest in (("JH_EC37_RETURN_SOUTH", CITY_IDS[ROUTE37][1]),
                       (DANCE_PREFIX + "ENTER", theater_id)):
        commands = _named_commands(exterior, name, 201)
        if len(commands) != 1 or not isinstance(commands[0], list) or commands[0][:2] != [0, dest]:
            raise ValueError("Uma ligação existente de Ecruteak foi alterada: " + name)

    if not isinstance(city_endpoint, Endpoint) or city_endpoint.facing not in (2, 4, 6, 8):
        raise ValueError("Os pontos externos de Ecruteak devem ser previamente revisados")
    filled = set()
    for event in _attrs(exterior)["@events"].values():
        if text(event.attrs.get("@name")).startswith(PREFIX):
            raise ValueError("A torre já foi conectada; nenhum evento é substituído")
        filled.add((event.attrs["@x"], event.attrs["@y"]))
    for point in (city_endpoint.trigger, city_endpoint.landing):
        _floor(exterior, city_tilesets, point)
        if point in filled:
            raise ValueError("Posição duplicada, evento sobreposto ou retorno em ciclo")
        filled.add(point)
    if set(beast_sprites) != set(BEASTS):
        raise ValueError("Forneça os três sprites nativos aprovados das feras")
    art = (rival_sprite, eusine_sprite, *beast_sprites.values())
    if any(not isinstance(sprite, str) or ART_NAME.fullmatch(sprite) is None or
           sprite not in installed_character_names for sprite in art):
        raise ValueError("Use somente sprites existentes e aprovados")
    _material(template, interior_tileset, floor, wall)

    upstairs = _room(template, FOYER, floor, wall)
    basement = _room(template, BASEMENT, floor, wall)
    first, lower = reserved_bindings[FOYER], reserved_bindings[BASEMENT]
    add_event(upstairs, PREFIX + "RIVAL", _point(FOYER, "R"), event_page(
        script=f"BlueJohtoBurnedTower.rival({first})", sprite=rival_sprite))
    add_event(upstairs, PREFIX + "EUSINE", _point(FOYER, "E"), event_page(
        script=f"BlueJohtoBurnedTower.eusine({first})", sprite=eusine_sprite))
    x, y = _point(BASEMENT, "I")
    add_event(upstairs, PREFIX + "DOWN", _point(FOYER, "D"), event_page(
        script=f"BlueJohtoBurnedTower.descend({first},{lower},{x},{y},8)", touch=True))
    add_event(basement, PREFIX + "UP", _point(BASEMENT, "X"), _warp(first, _point(FOYER, "U"), 2))
    for beast, mark in BEASTS.items():
        page = event_page(script=f"BlueJohtoBurnedTower.awaken({lower})", sprite=beast_sprites[beast])
        event = add_event(basement, PREFIX + beast, _point(BASEMENT, mark), page)
        event.attrs["@pages"].append(_hidden_page())
    add_event(upstairs, PREFIX + "EXIT", _point(FOYER, "X"), _warp(
        city_id, city_endpoint.landing, city_endpoint.facing))

    city = deepcopy(exterior)
    x, y = _point(FOYER, "I")
    add_event(city, PREFIX + "ENTER", city_endpoint.trigger, event_page(
        script=f"BlueJohtoBurnedTower.enter({city_id},{first},{x},{y},8)", touch=True))
    return {"maps": {city_id: city, first: upstairs, lower: basement},
            "logical_ids": {CITY: city_id, FOYER: first, BASEMENT: lower},
            "labels": {first: "Torre Queimada", lower: "Torre Queimada — porão"},
            "files": _pbs(native_pbs, overlay_pbs, registered_species),
            "required_trainer_keys": tuple((RIVAL, "Rival", v) for v in range(len(COUNTERS))),
            "required_front_sprites": (f"Graphics/Trainers/{RIVAL}.png",),
            "runtime": ("JohtoEcruteak.rb", "JohtoBurnedTower.rb")}
