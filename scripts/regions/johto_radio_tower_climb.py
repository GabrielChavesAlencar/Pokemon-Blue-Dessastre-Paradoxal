"""Four original Tower floors and the native Petrel/Basement Key encounter."""
from __future__ import annotations

import re
import struct
from copy import deepcopy

from build_johto_events import event_page
from johto_authored_well import ART_NAME, PROTECTED, _material, _warp
from johto_ecruteak_composition import META_HEADER, META_PATTERN
from johto_jasmine_residence import _map_event
from johto_olivine_services import Material
from johto_opening import add_event
from johto_radio_disguise import UNDERGROUND, _walk
from johto_radio_lobby import SYMBOL as LOBBY
from johto_radio_occupation import PREFIX as OCCUPATION, _transfer
from johto_whitney_gym import CITY_KEY, CITY_LEGACY_ID
from server.ruby_marshal import RubyData, RubyObject, text

FLOORS = tuple(f"JOHTO_GOLDENROD_RADIO_TOWER_{number}F" for number in range(2, 6))
LABELS = ("Rádio de Goldenrod - Arquivo", "Rádio de Goldenrod - Transmissão",
          "Rádio de Goldenrod - Estúdio", "Rádio de Goldenrod - Gabinete")
KEY = "BASEMENTKEY"
PREFIX = "JH_J15_RADIO_TOWER_"
TYPE = "PBS/trainer_types_johto_radio_petrel.txt"
TRAINERS = "PBS/trainers_johto_radio_petrel.txt"
ITEMS = "PBS/items_johto_radio_basement_key.txt"
META = "PBS/map_metadata_johto_radio_tower.txt"
PETREL = "BLUE_JOHTO_RADIO_PETREL_AUTHORED"
HEADER = re.compile(r"^\s*\[([^\]]+)\]\s*$")
PBS = re.compile(r"PBS/(trainer_types|trainers|items)(?:_[^/]+)?\.txt", re.I)
TEAMS = ((("KOFFING", 32), ("MUK", 33), ("WEEZING", 35)),
         (("KOFFING", 35), ("GOLBAT", 36), ("MUK", 37), ("WEEZING", 38)))
LAYOUTS = (
    ("#################", "#.......U.......#", "#...............#", "#..##.......##..#",
     "#....S..........#", "#...............#", "#.......I.......#", "#.......X.......#", "#################"),
    ("#################", "#.......U.......#", "#...............#", "#.####.....####.#",
     "#.......S.......#", "#.##.........##.#", "#.......I.......#", "#.......X.......#", "#################"),
    ("#################", "#.......U.......#", "#...............#", "#...###...###...#",
     "#..........S....#", "#...............#", "#.......I.......#", "#.......X.......#", "#################"),
    ("#################", "#...............#", "#.###...P...###.#", "#...............#",
     "#....S..........#", "#...............#", "#.......I.......#", "#.......X.......#", "#################"),
)


def _point(index, mark):
    found = [(x, y) for y, row in enumerate(LAYOUTS[index]) for x, value in enumerate(row) if value == mark]
    if len(found) != 1:
        raise ValueError("Marco de andar é inválido")
    return found[0]


def _room(index, material):
    if not isinstance(material, Material):
        raise ValueError("Informe materiais autorizados em cada andar")
    _material(material.template, material.tileset, material.floor, material.wall)
    layout = LAYOUTS[index]
    w, h = len(layout[0]), len(layout)
    if any(len(row) != w for row in layout):
        raise ValueError("Andar da Rádio tem dimensões inválidas")
    cells = [material.wall if ch == "#" else material.floor for row in layout for ch in row]
    cells += [0] * (2 * w * h)
    table = struct.pack("<5I", 3, w, h, 3, len(cells)) + struct.pack(f"<{len(cells)}H", *cells)
    room = deepcopy(material.template)
    room.attrs.update({"@width": w, "@height": h, "@data": RubyData("Table", table),
                       "@events": {}, "@encounter_list": [], "@encounter_step": 30,
                       "@autoplay_bgm": False, "@autoplay_bgs": False})
    for field in ("@bgm", "@bgs"):
        audio = room.attrs.get(field)
        if isinstance(audio, RubyObject) and audio.name == "RPG::AudioFile":
            audio.attrs["@name"] = b""
    return room


def _pbs(effective, ids, species, fronts, known_items, pockets):
    if (PETREL not in fronts or not {mon for team in TEAMS for mon, _ in team} <= species
            or len({name.casefold() for name in effective}) != len(effective)):
        raise ValueError("O treinador de Petrel, as espécies e os PBS devem estar autorizados")
    keys = []
    for name, data in effective.items():
        if name.casefold() in (TYPE.casefold(), TRAINERS.casefold(), ITEMS.casefold(), META.casefold()):
            raise ValueError("Não substitua PBS já criado da Torre")
        f = PBS.fullmatch(name)
        if not f and not META_PATTERN.fullmatch(name):
            continue
        active = None
        for row in data.decode("utf-8-sig").splitlines():
            if META_PATTERN.fullmatch(name):
                match = META_HEADER.fullmatch(row)
                if match and int(match[1]) in ids:
                    raise ValueError("Existe metadado anterior de um dos pisos")
                continue
            line = row.partition("#")[0].strip()
            h = HEADER.fullmatch(line)
            if h:
                active = None
                symbol = h[1].split(",", 1)[0].strip()
                if f[1].casefold() != "items" and symbol.casefold() == PETREL.casefold():
                    raise ValueError("A identidade de Petrel já foi ocupada")
                if f[1].casefold() == "items" and symbol.casefold() == KEY.casefold():
                    if symbol != KEY:
                        raise ValueError("A chave tem grafia nativa inesperada")
                    active = {}
                    keys.append(active)
                continue
            if active is not None and line:
                field, sep, value = line.partition("=")
                field = field.strip().casefold()
                if not sep or field in active:
                    raise ValueError("Registro da chave ambíguo")
                active[field] = value.strip().casefold()
    if len(keys) > 1:
        raise ValueError("A Basement Key já está duplicada")
    files = {}
    if keys:
        entry = keys[0]
        tags = {x.strip() for x in entry.get("flags", "").split(",")}
        if (KEY not in known_items or entry.get("pocket") != "keyitems" or entry.get("price") != "0"
                or "keyitem" not in tags or "move" in entry or entry.get("sellprice", "0") != "0"
                or any(entry.get(field, "") not in ("", "0", "none") for field in ("fielduse", "battleuse"))):
            raise ValueError("Reuse apenas a Basement Key nativa inerte e não vendável")
    else:
        if KEY in known_items or "KeyItems" not in pockets:
            raise ValueError("Não sobreponha um item ou pocket não comprovado")
        files[ITEMS] = ("[BASEMENTKEY]\nName = Chave do Subsolo\nNamePlural = Chaves do Subsolo\n"
                        "Pocket = KeyItems\nPrice = 0\nFlags = KeyItem\n"
                        "Description = Abre a passagem de investigação no Subsolo de Goldenrod.\n").encode("utf-8")
    files[TYPE] = (f"[{PETREL}]\nName = Executivo Rocket\nGender = Male\nBaseMoney = 70\nSkillLevel = 65\n").encode("utf-8")
    rows = []
    for mode, team in enumerate(TEAMS):
        rows.extend([f"[{PETREL},Petrel{',' + str(mode) if mode else ''}]",
                     "LoseText = Então você descobriu o disfarce..."])
        rows += [f"Pokemon = {mon},{level}" for mon, level in team]
        rows.append("")
    files[TRAINERS] = ("\n".join(rows) + "\n").encode("utf-8")
    return files


def build(*, disguise: dict, native_tilesets: list, lobby_return: tuple[int, int], facing: int,
          reviewed_dry_tags: frozenset[int], material: dict[str, Material], reserved_floors: dict[str, int],
          occupied_ids: frozenset[int], disguise_sprite: str, petrel_sprite: str,
          approved_character_names: frozenset[str], effective_pbs: dict[str, bytes],
          registered_species: frozenset[str], known_items: frozenset[str], bag_pockets: frozenset[str],
          approved_trainer_front_types: frozenset[str]) -> dict:
    if (disguise.get("ready") is not False or disguise.get("upper_floor_still_sealed") is not True
            or disguise.get("preserves_quiz") is not True):
        raise ValueError("A Torre prolonga somente o arco autêntico do uniforme")
    if set(material) != set(FLOORS) or set(reserved_floors) != set(FLOORS):
        raise ValueError("Use somente as quatro reservas oficiais dos andares")
    old = disguise["logical_ids"]
    lobby = old[LOBBY]
    ids = [reserved_floors[role] for role in FLOORS]
    existing = {old[CITY_KEY], old[UNDERGROUND], lobby}
    if (old[CITY_KEY] != CITY_LEGACY_ID or set(disguise["maps"]) != existing
            or len(set(ids)) != 4 or set(ids) & (existing | occupied_ids | PROTECTED)
            or any(type(i) is not int or not 1 <= i <= 999 for i in ids)):
        raise ValueError("Preserve saguão/cidade/subsolo e use reservas distintas")
    if facing not in (2, 4, 6, 8) or not reviewed_dry_tags or any(type(t) is not int or t < 0 for t in reviewed_dry_tags):
        raise ValueError("O retorno ao saguão exige piso/direção revisados")
    for sprite in (disguise_sprite, petrel_sprite):
        if not isinstance(sprite, str) or not ART_NAME.fullmatch(sprite) or sprite not in approved_character_names:
            raise ValueError("Use as duas apresentações aprovadas de Petrel")
    room = deepcopy(disguise["maps"][lobby])
    gate = _map_event(room, OCCUPATION + "UPPER_GUARD")
    gate_id = gate.attrs["@id"]
    if gate_id != disguise["pending_registration"]["guard"]:
        raise ValueError("Use somente a guarda desmascarada anterior")
    gate_at = (gate.attrs["@x"], gate.attrs["@y"])
    exit_at, _ = _transfer(room, "JH_GOLDENROD_RADIO_EXIT", CITY_LEGACY_ID)
    _walk(room, native_tilesets, reviewed_dry_tags, (lobby_return,), (exit_at, gate_at))
    pages = gate.attrs["@pages"]
    op = pages[1].attrs["@list"][0] if len(pages) == 3 else None
    if not op or op.attrs.get("@code") != 355 or op.attrs.get("@parameters") != [
            f"BlueJohtoRadioDisguise.guard({lobby},{gate_id})".encode("ascii")]:
        raise ValueError("Preserve toda a lógica anterior antes de deixar passar")
    vacant = pages[2].attrs
    condition, commands = vacant["@condition"].attrs, vacant["@list"]
    if (condition.get("@self_switch_valid") is not True or text(condition.get("@self_switch_ch")) != "B"
            or vacant.get("@through") is not True or vacant.get("@trigger") != 0 or len(commands) != 2
            or commands[0].attrs.get("@code") != 355 or commands[0].attrs.get("@parameters") != [b"nil"]
            or commands[1].attrs.get("@code") != 0):
        raise ValueError("A página do corredor livre não corresponde ao roteiro anterior")
    x, y = _point(0, "I")
    entry = event_page(script=f"BlueJohtoRadioTowerClimb.up({lobby},-1,{ids[0]},{x},{y})", touch=True)
    entry.attrs["@condition"].attrs.update({"@self_switch_valid": True, "@self_switch_ch": b"B"})
    pages[2] = entry
    output = {lobby: room}
    landings = []
    for index, role in enumerate(FLOORS):
        mid = ids[index]
        room = _room(index, material[role])
        landings.append(list(_point(index, "I")))
        if index == 0:
            target, landing, direction = lobby, lobby_return, facing
        else:
            px, py = _point(index - 1, "U")
            target, landing, direction = ids[index - 1], (px, py + 1), 2
            if LAYOUTS[index - 1][py + 1][px] != ".":
                raise ValueError("A escada não pode devolver ao gatilho")
        add_event(room, PREFIX + "EXIT", _point(index, "X"), _warp(target, landing, direction))
        add_event(room, PREFIX + "SIGN", _point(index, "S"), event_page(
            script=f"BlueJohtoRadioTowerClimb.sign({mid},{index})"))
        if index < 3:
            a, b = _point(index + 1, "I")
            add_event(room, PREFIX + "UP", _point(index, "U"), event_page(
                script=f"BlueJohtoRadioTowerClimb.up({mid},{index},{ids[index + 1]},{a},{b})", touch=True))
        output[mid] = room
    petrel = add_event(output[ids[-1]], PREFIX + "PETREL", _point(3, "P"), event_page(
        script=f"BlueJohtoRadioTowerClimb.petrel({ids[-1]})", sprite=disguise_sprite))
    unmasked = event_page(script=f"BlueJohtoRadioTowerClimb.petrel({ids[-1]})", sprite=petrel_sprite)
    unmasked.attrs["@condition"].attrs.update({"@self_switch_valid": True, "@self_switch_ch": b"A"})
    petrel.attrs["@pages"].append(unmasked)
    files = _pbs(effective_pbs, ids, registered_species, approved_trainer_front_types, known_items, bag_pockets)
    labels = dict(zip(ids, LABELS))
    files[META] = "".join(f"[{mid:03d}]\nName = {label}\nSnapEdges = true\nBicycle = false\n\n"
                          for mid, label in labels.items()).encode("utf-8")
    return {"maps": output, "files": files, "labels": labels,
            "room_parent_ids": {mid: (lobby if i == 0 else ids[i - 1]) for i, mid in enumerate(ids)},
            "logical_ids": {LOBBY: lobby, **dict(zip(FLOORS, ids))},
            "runtime": ("JohtoRadioDisguise.rb", "JohtoRadioTowerClimb.rb"),
            "pending_registration": {"method": "BlueJohtoRadioTowerClimb.register",
                                     "lobby": lobby, "guard": gate_id, "guard_at": list(gate_at), "floors": ids,
                                     "landings": landings, "petrel": petrel.attrs["@id"]},
            "no_director_or_completion": True, "ready": False}
