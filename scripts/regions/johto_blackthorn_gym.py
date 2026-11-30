"""Original Blackthorn Gym; two rotating bridges and native Clair, without badge."""
from __future__ import annotations

import struct
from copy import deepcopy

from build_johto_events import event_page
from johto_authored_well import ART_NAME, PROTECTED, _material, _warp
from johto_blackthorn_approach import CITY
from johto_blackthorn_services import PREFIX as SERVICES
from johto_ecruteak_composition import META_HEADER, META_PATTERN
from johto_jasmine_residence import _map_event
from johto_olivine_services import Material
from johto_opening import add_event
from johto_radio_tower_climb import HEADER, PBS
from johto_route44_ice_mouth import _ensure_geometry, _reject_native_shortcuts
from server.ruby_marshal import RubyData, RubyObject
from stage import table_values

GYM = "JOHTO_BLACKTHORN_GYM"
PREFIX = "JH_J16_BLACKTHORN_GYM_"
CLAIR = "BLUE_JOHTO_CLAIR_AUTHORED"
TYPES = "PBS/trainer_types_johto_blackthorn_gym.txt"
TRAINERS = "PBS/trainers_johto_blackthorn_gym.txt"
META = "PBS/map_metadata_johto_blackthorn_gym.txt"
TEAMS = ((("GYARADOS", 39), ("DRAGONAIR", 40), ("DRAGONAIR", 41), ("KINGDRA", 43)),
         (("GYARADOS", 42), ("DRAGONAIR", 43), ("KINGDRA", 45), ("DRAGONITE", 46)))
ENTRY = (8, 15)
EXIT = (8, 16)
LEVERS = ((8, 14), (8, 8))
LANES = (((4, 12), (12, 12)), ((4, 6), (12, 6)))
LEADER = (10, 2)
RETREATS = ((13, 11), (15, 9), (3, 5), (15, 3))
SIZE = (17, 18)


def _board():
    w, h = SIZE
    floor = set()
    # Lower deck, with separate bays beyond the first bridge. Only the
    # western bay continues north. In the second bay the east lane continues.
    floor |= {(x, y) for x in range(1, 16) for y in range(13, 17)}
    floor |= {(x, 11) for x in (*range(2, 7), *range(10, 15))}
    floor.add((4, 10))
    floor |= {(x, y) for x in range(1, 16) for y in range(7, 10)}
    floor |= {(x, 5) for x in (*range(2, 7), *range(10, 15))}
    floor.add((12, 4))
    floor |= {(x, y) for x in range(1, 16) for y in range(1, 4)}
    floor.update(p for pair in LANES for p in pair)
    return floor


def _room(material, dry_tags):
    if not isinstance(material, Material):
        raise ValueError("O ginásio exige tile nativo autorizado")
    _material(material.template, material.tileset, material.floor, material.wall)
    _, terrain = table_values(material.tileset.attrs["@terrain_tags"].data, 1)
    if material.floor >= len(terrain) or terrain[material.floor] not in dry_tags:
        raise ValueError("O piso de travessia exige terreno seco real aprovado")
    w, h = SIZE
    floor = _board()
    cells = [material.floor if (x, y) in floor else material.wall for y in range(h) for x in range(w)]
    tiles = cells + [0] * (w * h * 2)
    packed = struct.pack("<5I", 3, w, h, 3, len(tiles)) + struct.pack(f"<{len(tiles)}H", *tiles)
    room = deepcopy(material.template)
    room.attrs.update({"@width": w, "@height": h, "@data": RubyData("Table", packed),
                       "@events": {}, "@encounter_list": [], "@encounter_step": 30,
                       "@autoplay_bgm": False, "@autoplay_bgs": False})
    for field in ("@bgm", "@bgs"):
        audio = room.attrs.get(field)
        if isinstance(audio, RubyObject) and audio.name == "RPG::AudioFile":
            audio.attrs["@name"] = b""
    return room


def _pbs(effective, mid, species, fronts):
    if (CLAIR not in fronts or not {mon for team in TEAMS for mon, _ in team} <= species
            or len({f.casefold() for f in effective}) != len(effective)):
        raise ValueError("Equipe e retrato autênticos de Clair são obrigatórios")
    for name, data in effective.items():
        if name.casefold() in (TYPES.casefold(), TRAINERS.casefold(), META.casefold()):
            raise ValueError("Não sobrescreva um registro anterior de Clair")
        family = PBS.fullmatch(name)
        if family and family[1].casefold() != "items":
            for row in data.decode("utf-8-sig").splitlines():
                h = HEADER.fullmatch(row.partition("#")[0].strip())
                if h and h[1].split(",", 1)[0].strip().casefold() == CLAIR.casefold():
                    raise ValueError("A identidade autoral da líder já existe")
        if META_PATTERN.fullmatch(name):
            for row in data.decode("utf-8-sig").splitlines():
                h = META_HEADER.fullmatch(row)
                if h and int(h[1]) == mid:
                    raise ValueError("O ginásio possui metadado anterior")
    rows = []
    for mode, team in enumerate(TEAMS):
        rows += [f"[{CLAIR},Clair{',' + str(mode) if mode else ''}]",
                 "LoseText = Você venceu a batalha. Ainda resta ouvir a avaliação do clã."]
        rows += [f"Pokemon = {mon},{level}" for mon, level in team]
        rows.append("")
    return {TYPES: (f"[{CLAIR}]\nName = Líder de Ginásio\nGender = Female\nBaseMoney = 84\n"
                    "SkillLevel = 85\n").encode("utf-8"),
            TRAINERS: ("\n".join(rows) + "\n").encode("utf-8"),
            META: (f"[{mid:03d}]\nName = Ginásio de Blackthorn\nSnapEdges = true\n"
                   "Bicycle = false\n").encode("utf-8")}


def build(*, approach: dict, services: dict | None, entrance, reviewed_walk: tuple, native_tilesets: list,
          dry_tags: frozenset[int], reservations: dict[str, int], approved_reservations: dict[str, int],
          effective_maps: dict[int, object], effective_pbs: dict[str, bytes], material: Material,
          sprites: dict[str, str], approved_sprites: frozenset[str], registered_species: frozenset[str],
          approved_trainer_front_types: frozenset[str]) -> dict:
    if (approach.get("ready") is not False or approach.get("preserves_ice_west_and_legacy") is not True
            or approach["pending_registration"]["method"] != "BlueJohtoBlackthornApproach.register"):
        raise ValueError("Use a entrada comprovada do Ice Path para Blackthorn")
    cid = approach["logical_ids"][CITY]
    if set(reservations) != {GYM} or reservations != approved_reservations:
        raise ValueError("Use só o símbolo do ginásio já autorizado para a composição")
    gid = reservations[GYM]
    maps = {**effective_maps, **approach["maps"]}
    if services is not None:
        if (services.get("ready") is not False or services.get("no_clair") is not True
                or services["logical_ids"].get(CITY) != cid):
            raise ValueError("Não misture com serviços sem procedência de Blackthorn")
        maps.update(services["maps"])
        for i, spec in enumerate(services["pending_registration"]["entries"]):
            door = _map_event(maps[cid], SERVICES + f"DOOR{i}")
            if door.attrs["@id"] != spec[0] or [door.attrs["@x"], door.attrs["@y"]] != spec[1]:
                raise ValueError("A porta do ginásio não pode deslocar os serviços anteriores")
    if (type(gid) is not int or not 1 <= gid <= 999 or gid in PROTECTED or gid in maps
            or gid in approach["logical_ids"].values()):
        raise ValueError("Não atribua novos números, não reutilize mapa ocupado")
    names = {"clair", "lever", "rail_closed", "bridge_west", "bridge_east"}
    if (set(sprites) != names or any(not isinstance(s, str) or not ART_NAME.fullmatch(s) or s not in approved_sprites
                                     for s in sprites.values()) or sprites["bridge_west"] == sprites["bridge_east"]):
        raise ValueError("Use arte nativa aprovada para Clair e as duas posições físicas da plataforma")
    if (not reviewed_walk or not dry_tags or 12 in dry_tags
            or any(type(tag) is not int or tag < 0 for tag in dry_tags)):
        raise ValueError("A porta e retornos exigem a via pública seca revisada")
    first = tuple(approach["pending_registration"]["links"][1][3][1:3])
    _ensure_geometry(maps[cid], native_tilesets, dry_tags, (first, *reviewed_walk), (entrance,))
    _reject_native_shortcuts(effective_pbs, maps, {gid}, {cid})
    town, room = deepcopy(maps[cid]), _room(material, dry_tags)
    door = add_event(town, PREFIX + "ENTER", entrance.trigger, event_page(
        script="BlueJohtoClairGym.enter", touch=True))
    for i, at in enumerate((EXIT, *RETREATS)):
        add_event(room, PREFIX + f"FREE_BACK{i}", at, _warp(cid, entrance.landing, entrance.facing))
    levers, lanes = [], []
    for index in range(2):
        lever = add_event(room, PREFIX + f"LEVER{index}", LEVERS[index], event_page(
            script=f"BlueJohtoClairGym.rotate({index})", sprite=sprites["lever"]))
        levers.append(lever.attrs["@id"])
        row = []
        for side in range(2):
            gate = add_event(room, PREFIX + f"BRIDGE{index}_{side}", LANES[index][side],
                             event_page(script="nil", sprite=sprites["rail_closed"]))
            opened = event_page(script=f"BlueJohtoClairGym.cross({index},{side})", touch=True,
                                sprite=sprites[("bridge_west", "bridge_east")[side]])
            opened.attrs["@condition"].attrs.update({"@self_switch_valid": True, "@self_switch_ch": b"A"})
            opened.attrs["@graphic"].attrs["@direction"] = (4, 6)[side]
            gate.attrs["@pages"].append(opened)
            row.append(gate.attrs["@id"])
        lanes.append(row)
    clair = add_event(room, PREFIX + "CLAIR", LEADER, event_page(script="BlueJohtoClairGym.challenge",
                                                                sprite=sprites["clair"]))
    return {"maps": {cid: town, gid: room},
            "files": _pbs(effective_pbs, gid, registered_species, approved_trainer_front_types),
            "logical_ids": {CITY: cid, GYM: gid}, "room_parent_ids": {gid: cid},
            "runtime": ("JohtoBlackthornApproach.rb", "JohtoClairGym.rb"),
            "pending_registration": {"method": "BlueJohtoClairGym.register", "city": cid,
                                     "door": [door.attrs["@id"], list(entrance.trigger)],
                                     "destination": [gid, *ENTRY, 8], "levers": levers,
                                     "bridges": lanes, "clair": clair.attrs["@id"]},
            "no_rising_or_field_moves": True, "no_dragons_den": True, "ready": False}
