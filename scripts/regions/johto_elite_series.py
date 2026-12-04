"""J18.4 isolated five-room native series, not an Indigo or Hall of Fame link."""
from __future__ import annotations

import struct
from copy import deepcopy

from build_johto_events import event_page
from johto_authored_well import ART_NAME, PROTECTED, _material, _warp
from johto_ecruteak_composition import META_HEADER, META_PATTERN
from johto_jasmine_residence import _map_event
from johto_national_park import Endpoint
from johto_olivine_services import Material
from johto_opening import add_event
from johto_radio_tower_climb import HEADER, PBS
from johto_route44_ice_mouth import _ensure_geometry, _reject_native_shortcuts
from johto_victory_road import INNER, PREFIX as VICTORY, SILVER_AT, UPPER_RESCUE
from server.ruby_marshal import RubyData, RubyObject
from build_johto_elm_lab_v1 import table_values

PREFIX = "JH_J18_ELITE_SERIES_"
ROLES = ("JOHTO_ELITE_WILL_ROOM", "JOHTO_ELITE_KOGA_ROOM", "JOHTO_ELITE_BRUNO_ROOM",
         "JOHTO_ELITE_KAREN_ROOM", "JOHTO_CHAMPION_LANCE_ROOM")
TEAMS = (
    ("Will", "BLUE_JOHTO_SERIES_WILL_AUTHORED", "Male",
     (("XATU", 46), ("JYNX", 46), ("SLOWBRO", 47), ("EXEGGUTOR", 47), ("XATU", 48))),
    ("Koga", "BLUE_JOHTO_SERIES_KOGA_AUTHORED", "Male",
     (("ARIADOS", 46), ("FORRETRESS", 47), ("MUK", 47), ("VENOMOTH", 48), ("CROBAT", 49))),
    ("Bruno", "BLUE_JOHTO_SERIES_BRUNO_AUTHORED", "Male",
     (("HITMONTOP", 47), ("HITMONLEE", 48), ("HITMONCHAN", 48), ("ONIX", 48), ("MACHAMP", 50))),
    ("Karen", "BLUE_JOHTO_SERIES_KAREN_AUTHORED", "Female",
     (("UMBREON", 48), ("VILEPLUME", 48), ("MURKROW", 49), ("GENGAR", 49), ("HOUNDOOM", 51))),
    ("Lance", "BLUE_JOHTO_SERIES_LANCE_AUTHORED", "Male",
     (("GYARADOS", 49), ("DRAGONITE", 50), ("AERODACTYL", 51), ("DRAGONITE", 51),
      ("CHARIZARD", 52), ("DRAGONITE", 53))),
)
MASTER_SUBS = {"MURKROW": "HONCHKROW", "ONIX": "STEELIX", "ARIADOS": "DRAPION"}
TYPE = "PBS/trainer_types_johto_elite_series.txt"
TRAINERS = "PBS/trainers_johto_elite_series.txt"
META = "PBS/map_metadata_johto_elite_series.txt"
SOUTH = (8, 10, 8)
NORTH = (8, 1)
UPPER_EXIT = (13, 2)
LOWER_EXIT = (13, 10)
ACTOR = (8, 5)
APPROACH = Endpoint((8, 2), (8, 4), 2)


def _room(i, material, dry_tags):
    if not isinstance(material, Material):
        raise ValueError("Material autorizado é obrigatório para cada sala")
    _material(material.template, material.tileset, material.floor, material.wall)
    _, tags = table_values(material.tileset.attrs["@terrain_tags"].data, 1)
    if material.floor >= len(tags) or tags[material.floor] not in dry_tags:
        raise ValueError("A passagem da série exige piso seco reconhecido")
    w, h = 17, 13
    floor = {(x, y) for x in range(2, 15) for y in (*range(2, 5), *range(6, 12))}
    floor.add(ACTOR)
    if i != 4:
        floor.add(NORTH)
    # Alternate native layout details without altering the one true gate.
    floor -= {(3 + i, 7), (13 - i, 7), (3 + i, 3), (13 - i, 3)}
    cells = [material.floor if (x, y) in floor else material.wall for y in range(h) for x in range(w)]
    tiles = cells + [0] * (w * h * 2)
    raw = struct.pack("<5I", 3, w, h, 3, len(tiles)) + struct.pack(f"<{len(tiles)}H", *tiles)
    room = deepcopy(material.template)
    room.attrs.update({"@width": w, "@height": h, "@data": RubyData("Table", raw),
                       "@events": {}, "@encounter_list": [], "@encounter_step": 30,
                       "@autoplay_bgm": False, "@autoplay_bgs": False})
    for field in ("@bgm", "@bgs"):
        audio = room.attrs.get(field)
        if isinstance(audio, RubyObject) and audio.name == "RPG::AudioFile":
            audio.attrs["@name"] = b""
    return room


def _pbs(effective, mids, species, fronts):
    identities = {kind for _, kind, _, _ in TEAMS}
    contents = {mon for _, _, _, team in TEAMS for mon, _ in team} | set(MASTER_SUBS.values())
    if not identities <= fronts or not contents <= species or len({p.casefold() for p in effective}) != len(effective):
        raise ValueError("Equipes e retratos de Johto precisam existir no catálogo revisado")
    accepted = {kind.casefold() for kind in identities}
    for path, blob in effective.items():
        if path.casefold() in (TYPE.casefold(), TRAINERS.casefold(), META.casefold()):
            raise ValueError("Não sobrescreva os PBS da série de Johto")
        trainer = PBS.fullmatch(path)
        maps = META_PATTERN.fullmatch(path)
        if not trainer and not maps:
            continue
        for line in blob.decode("utf-8-sig").splitlines():
            if maps:
                h = META_HEADER.fullmatch(line)
                if h and int(h[1]) in mids:
                    raise ValueError("Metadado anterior em mapa reservado")
            elif trainer[1].casefold() != "items":
                h = HEADER.fullmatch(line.split("#", 1)[0].strip())
                if h and h[1].split(",", 1)[0].strip().casefold() in accepted:
                    raise ValueError("Identidade de treinador duplicada; não reutilize a Elite de Kanto")
    kinds, teams = [], []
    for index, (who, key, gender, party) in enumerate(TEAMS):
        label = "Campeão de Johto" if index == 4 else "Elite de Johto"
        kinds += [f"[{key}]", f"Name = {label}", f"Gender = {gender}",
                  "BaseMoney = 90", "SkillLevel = 92", ""]
        for tier in range(2):
            teams += [f"[{key},{who}{',1' if tier else ''}]", "LoseText = Você venceu esta batalha."]
            for mon, lv in party:
                teams.append(f"Pokemon = {MASTER_SUBS.get(mon, mon) if tier else mon},{lv + 3 * tier}")
            teams.append("")
    return {TYPE: ("\n".join(kinds) + "\n").encode("utf-8"), TRAINERS: ("\n".join(teams) + "\n").encode("utf-8")}


def build(*, victory_road: dict, reservations: dict[str, int], approved_reservations: dict[str, int],
          effective_maps: dict[int, object], effective_pbs: dict[str, bytes], native_tilesets: list,
          dry_tags: frozenset[int], materials: dict[str, Material], sprites: dict[str, str],
          approved_sprites: frozenset[str], registered_species: frozenset[str],
          approved_native_fronts: frozenset[str]) -> dict:
    if (victory_road.get("ready") is not False or victory_road.get("league_exit_still_sealed") is not True
            or victory_road.get("no_guardian_or_campaign_change") is not True
            or victory_road["pending_registration"]["method"] != "BlueJohtoVictoryRoad.register"):
        raise ValueError("Use a Victory Road autoral com Silver e retorno íntegros")
    if set(reservations) != set(ROLES) or reservations != approved_reservations or set(materials) != set(ROLES):
        raise ValueError("Vincule somente as cinco salas Johto já autorizadas")
    road = victory_road["logical_ids"][INNER]
    rooms = [reservations[role] for role in ROLES]
    all_maps = {**effective_maps, **victory_road["maps"]}
    if (len(set(rooms)) != 5 or any(type(mid) is not int or not 1 <= mid <= 999 or mid in PROTECTED
                                   or mid in all_maps for mid in rooms)):
        raise ValueError("Não reserve números, não reutilize salas ou dados de Kanto")
    if (not dry_tags or set(dry_tags) & {6, 7, 8, 9, 12}
            or any(type(n) is not int or n < 0 for n in dry_tags)
            or set(sprites) != {team[0] for team in TEAMS}
            or any(not isinstance(s, str) or not ART_NAME.fullmatch(s) or s not in approved_sprites
                   for s in sprites.values())):
        raise ValueError("Piso e atores de Johto exigem material autorizado")
    previous = all_maps[road]
    rival = _map_event(previous, VICTORY + "SILVER").attrs
    retreat = _map_event(previous, VICTORY + "UPPER_RETREAT").attrs
    if (rival["@id"] != victory_road["pending_registration"]["silver"]
            or (rival["@x"], rival["@y"]) != SILVER_AT or (retreat["@x"], retreat["@y"]) != UPPER_RESCUE):
        raise ValueError("Preserve Silver e recuo de Victory Road")
    _ensure_geometry(previous, native_tilesets, dry_tags, ((8, 5),), (APPROACH,))
    _reject_native_shortcuts(effective_pbs, all_maps, set(rooms), {road})
    maps = {road: deepcopy(previous)}
    maps.update({mid: _room(i, materials[ROLES[i]], dry_tags) for i, mid in enumerate(rooms)})
    gates, actors = [], []
    for i, mid in enumerate(rooms):
        parent = road if i == 0 else rooms[i - 1]
        at = APPROACH.trigger if i == 0 else NORTH
        gate = add_event(maps[parent], PREFIX + f"GO{i}", at,
                         event_page(script=f"BlueJohtoEliteSeries.enter({i})", touch=True))
        gates.append([parent, gate.attrs["@id"], list(at), [mid, *SOUTH]])
        name = TEAMS[i][0]
        ev = add_event(maps[mid], PREFIX + name, ACTOR,
                       event_page(script=f"BlueJohtoEliteSeries.challenge({i})", sprite=sprites[name]))
        passage = event_page(script="nil", touch=True)
        passage.attrs["@condition"].attrs.update({"@self_switch_valid": True, "@self_switch_ch": b"A"})
        ev.attrs["@pages"].append(passage)
        actors.append(ev.attrs["@id"])
        for j, pt in enumerate((LOWER_EXIT, UPPER_EXIT)):
            add_event(maps[mid], PREFIX + f"RETREAT{j}", pt, _warp(road, APPROACH.landing, APPROACH.facing))
    files = _pbs(effective_pbs, set(rooms), registered_species, approved_native_fronts)
    files[META] = "".join(f"[{mid:03d}]\nName = Série de Johto - {party[0]}\nSnapEdges = true\nBicycle = false\n\n"
                          for mid, party in zip(rooms, TEAMS)).encode("utf-8")
    return {"maps": maps, "files": files, "logical_ids": {INNER: road, **dict(zip(ROLES, rooms))},
            "runtime": ("JohtoVictoryRoad.rb", "JohtoEliteSeries.rb"),
            "room_parent_ids": {mid: (road if i == 0 else rooms[i - 1]) for i, mid in enumerate(rooms)},
            "pending_registration": {"method": "BlueJohtoEliteSeries.register", "gates": gates, "actors": actors},
            "no_hall_or_indigo": True, "ready": False}
