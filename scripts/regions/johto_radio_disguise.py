"""Source-only Goldenrod underground uniform, Silver reveal and native grunt."""
from __future__ import annotations

import re
import struct
from copy import deepcopy

from build_johto_events import event_page
from johto_authored_well import ART_NAME, PROTECTED, _material, _warp
from johto_ecruteak_composition import META_HEADER, META_PATTERN
from johto_jasmine_residence import _map_event
from johto_national_park import Endpoint, _attrs, _floor
from johto_opening import add_event
from johto_radio_lobby import SYMBOL as LOBBY
from johto_radio_occupation import PREFIX as OCCUPATION, _transfer
from johto_route42_surf import DIRECTIONS, _graph, _surface
from johto_whitney_gym import CITY_KEY, CITY_LEGACY_ID
from server.ruby_marshal import RubyData, RubyObject, text

UNDERGROUND = "JOHTO_GOLDENROD_UNDERGROUND"
PREFIX = "JH_J15_RADIO_DISGUISE_"
TYPE = "PBS/trainer_types_johto_radio_disguise.txt"
TEAM = "PBS/trainers_johto_radio_disguise.txt"
META = "PBS/map_metadata_johto_radio_underground.txt"
KIND = "BLUE_JOHTO_RADIO_UNMASK_GRUNT"
FAMILY = re.compile(r"PBS/(?:trainer_types|trainers)(?:_[^/]+)?\.txt", re.I)
HEADER = re.compile(r"^\s*\[\s*([^\],]+)[^\]]*\]\s*(?:#.*)?$")
TEAMS = ((("GOLBAT", 32), ("RATICATE", 33)), (("GOLBAT", 35), ("MUK", 35), ("RATICATE", 36)))
LAYOUT = (
    "#################", "#.....#####.....#", "#.....#C#.......#",
    "#...............#", "#.##.........##.#", "#...............#",
    "#.......I.......#", "#.......X.......#", "#################",
)


def _point(token):
    entries = [(x, y) for y, row in enumerate(LAYOUT) for x, ch in enumerate(row) if ch == token]
    if len(entries) != 1:
        raise ValueError("Marco do camarim autoral inválido")
    return entries[0]


def _room(template, floor, wall):
    w, h = len(LAYOUT[0]), len(LAYOUT)
    if any(len(row) != w for row in LAYOUT):
        raise ValueError("Planta do camarim inválida")
    tiles = [wall if c == "#" else floor for row in LAYOUT for c in row]
    tiles += [0] * (2 * w * h)
    table = struct.pack("<5I", 3, w, h, 3, len(tiles)) + struct.pack(f"<{len(tiles)}H", *tiles)
    room = deepcopy(template)
    room.attrs.update({"@width": w, "@height": h, "@data": RubyData("Table", table),
                       "@events": {}, "@encounter_list": [], "@encounter_step": 30,
                       "@autoplay_bgm": False, "@autoplay_bgs": False})
    for key in ("@bgm", "@bgs"):
        audio = room.attrs.get(key)
        if isinstance(audio, RubyObject) and audio.name == "RPG::AudioFile":
            audio.attrs["@name"] = b""
    return room


def _page(script="nil", sprite="", switch=None):
    result = event_page(script=script, sprite=sprite, touch=not bool(sprite))
    result.attrs["@trigger"] = 0
    if switch:
        result.attrs["@condition"].attrs.update({"@self_switch_valid": True,
                                                  "@self_switch_ch": switch.encode("ascii")})
    return result


def _walk(map_, tilesets, dry_tags, anchors, triggers, standing=()):
    used = set()
    for event in _attrs(map_)["@events"].values():
        if text(event.attrs["@name"]).startswith(PREFIX):
            raise ValueError("Os eventos de uniforme já estão montados")
        used.add((event.attrs["@x"], event.attrs["@y"]))
    for point in (*anchors, *triggers, *standing):
        _floor(map_, tilesets, point)
    if len(set(anchors)) != len(anchors) or set(anchors) & (used | set(triggers) | set(standing)):
        raise ValueError("Não bloqueie saída, portas ou ancoragens anteriores")
    if set(standing) & (used | set(triggers)):
        raise ValueError("Um novo ator não pode substituir um evento")
    surface = _surface(map_, tilesets, frozenset(), dry_tags)
    if any(surface.get(point, ("unknown",))[0] != "dry" for point in (*anchors, *triggers, *standing)):
        raise ValueError("O roteiro da Rádio exige posições de piso seco autorizado")
    reachable = _graph(surface, anchors[0], {"dry"}, used | set(standing) | set(triggers))
    if not set(anchors) <= reachable:
        raise ValueError("Deixe a rua e todos os retornos caminháveis com os atores ativos")
    for point in (*triggers, *standing):
        if not any((point[0] - dx, point[1] - dy) in reachable
                   and not surface[(point[0] - dx, point[1] - dy)][1] & out
                   and not surface[point][1] & back for dx, dy, out, back in DIRECTIONS):
            raise ValueError("Uma porta/ator precisa ser alcançável a pé")


def _pbs(effective, mid, species, fronts):
    if (KIND not in fronts or not {mon for team in TEAMS for mon, _ in team} <= species
            or len({k.casefold() for k in effective}) != len(effective)):
        raise ValueError("São necessários retrato e espécies autorizados do recruta nativo")
    for path, blob in effective.items():
        if path.casefold() in (TEAM.casefold(), TYPE.casefold(), META.casefold()):
            raise ValueError("Já existe PBS próprio para o subsolo de Goldenrod")
        if FAMILY.fullmatch(path):
            for line in blob.decode("utf-8-sig").splitlines():
                match = HEADER.fullmatch(line)
                if match and match[1].strip().casefold() == KIND.casefold():
                    raise ValueError("O recruta já possui identidade em PBS anterior")
        if META_PATTERN.fullmatch(path):
            for line in blob.decode("utf-8-sig").splitlines():
                match = META_HEADER.fullmatch(line)
                if match and int(match[1]) == mid:
                    raise ValueError("O subsolo possui metadado anterior")
    rows = []
    for index, roster in enumerate(TEAMS):
        suffix = f",{index}" if index else ""
        rows.extend((f"[{KIND},Vigia da Radio{suffix}]", "LoseText = O saguão está perdido!"))
        rows.extend(f"Pokemon = {mon},{level}" for mon, level in roster)
        rows.append("")
    return {TYPE: (f"[{KIND}]\nName = Equipe Rocket\nGender = Male\nBaseMoney = 36\nSkillLevel = 48\n").encode("utf-8"),
            TEAM: ("\n".join(rows) + "\n").encode("utf-8"),
            META: (f"[{mid:03d}]\nName = Subsolo de Goldenrod - Camarim\nSnapEdges = true\nBicycle = false\n").encode("utf-8")}


def build(*, occupation: dict, city_endpoint: Endpoint, city_walk_anchors: tuple,
          silver_at: tuple[int, int], native_tilesets: list, reviewed_dry_tags: frozenset[int],
          approved_binding: dict[str, int], occupied_ids: frozenset[int], template, tileset,
          floor: int, wall: int, clerk_sprite: str, silver_sprite: str, uniform_sprite: str,
          approved_character_names: frozenset[str], effective_pbs: dict[str, bytes],
          registered_species: frozenset[str], approved_trainer_front_types: frozenset[str]) -> dict:
    if (occupation.get("ready") is not False or occupation.get("upper_floor_sealed") is not True
            or occupation.get("preserves_normal_quiz_and_exit") is not True):
        raise ValueError("Use a ocupação autêntica da Rádio, ainda não instalada")
    if set(approved_binding) != {UNDERGROUND}:
        raise ValueError("Use somente o símbolo aprovado do Subsolo de Goldenrod")
    ids, maps = occupation["logical_ids"], occupation["maps"]
    city_id, lobby = CITY_LEGACY_ID, ids[LOBBY]
    underground = approved_binding[UNDERGROUND]
    if (ids.get(CITY_KEY) != city_id or set(maps) != {city_id, lobby}
            or type(underground) is not int or not 1 <= underground <= 999 or underground in PROTECTED
            or underground in occupied_ids or underground in maps):
        raise ValueError("Preserve os dois mapas e use uma reserva livre/distinta no subsolo")
    if not isinstance(city_endpoint, Endpoint) or city_endpoint.facing not in (2, 4, 6, 8):
        raise ValueError("Forneça porta e retorno já revisados do camarim")
    if not reviewed_dry_tags or any(type(tag) is not int or tag < 0 for tag in reviewed_dry_tags):
        raise ValueError("Forneça as etiquetas nativas de piso seco revisadas")
    for asset in (clerk_sprite, silver_sprite, uniform_sprite):
        if not isinstance(asset, str) or ART_NAME.fullmatch(asset) is None or asset not in approved_character_names:
            raise ValueError("Autorização é necessária para todos os três sprites")
    city, radio = maps[city_id], maps[lobby]
    old_door, old_arrival = _transfer(city, "JH_GOLDENROD_RADIO_ENTER", lobby)
    old_exit, old_return = _transfer(radio, "JH_GOLDENROD_RADIO_EXIT", city_id)
    _floor(city, native_tilesets, city_endpoint.trigger)
    used = {(event.attrs["@x"], event.attrs["@y"]) for event in _attrs(city)["@events"].values()}
    if city_endpoint.trigger in used or city_endpoint.trigger == old_door:
        raise ValueError("A nova porta do camarim não pode substituir a anterior")
    if len(city_walk_anchors) < 2:
        raise ValueError("Preserve as rotas e a caminhada da cidade por pontos revisados")
    _walk(city, native_tilesets, reviewed_dry_tags,
          (old_return[:2], city_endpoint.landing, *city_walk_anchors), (old_door, city_endpoint.trigger))
    preserved = [old_exit]
    for key in (OCCUPATION + "UPPER_GUARD", "JH_GOLDENROD_RADIO_QUIZ",
                "JH_GOLDENROD_RADIO_TERMINAL", "JH_GOLDENROD_RADIO_RULES"):
        props = _map_event(radio, key).attrs
        preserved.append((props["@x"], props["@y"]))
    _walk(radio, native_tilesets, reviewed_dry_tags, (old_arrival[:2],), tuple(preserved), (silver_at,))
    files = _pbs(effective_pbs, underground, registered_species, approved_trainer_front_types)
    _material(template, tileset, floor, wall)
    town, hall, fitting = deepcopy(city), deepcopy(radio), _room(template, floor, wall)
    mark = _point("I")
    add_event(town, PREFIX + "DOOR", city_endpoint.trigger, event_page(
        script=f"BlueJohtoRadioDisguise.enter({city_id},{underground},{mark[0]},{mark[1]})", touch=True))
    add_event(fitting, PREFIX + "EXIT", _point("X"),
              _warp(city_id, city_endpoint.landing, city_endpoint.facing))
    clerk = add_event(fitting, PREFIX + "LOCKER", _point("C"), _page(
        f"BlueJohtoRadioDisguise.outfit({underground})", clerk_sprite))
    silver = add_event(hall, PREFIX + "SILVER", silver_at, _page())
    silver.attrs["@pages"].append(_page(f"BlueJohtoRadioDisguise.silver({lobby})", silver_sprite, "A"))
    gate = _map_event(hall, OCCUPATION + "UPPER_GUARD")
    gate_id = gate.attrs["@id"]
    pages = gate.attrs["@pages"]
    op = pages[1].attrs["@list"][0] if len(pages) == 2 else None
    expected = f"BlueJohtoRadioOccupation.talk({lobby},:UPPER_GUARD)".encode("ascii")
    if (gate_id != occupation["pending_registration"]["lobby_events"]["UPPER_GUARD"]
            or not op or op.attrs.get("@code") != 355 or op.attrs.get("@parameters") != [expected]):
        raise ValueError("A guarda original da Rádio não pode ser substituída ou duplicada")
    op.attrs["@parameters"] = [f"BlueJohtoRadioDisguise.guard({lobby},{gate_id})".encode("ascii")]
    gate.attrs["@pages"].append(_page(switch="B"))
    return {"maps": {city_id: town, lobby: hall, underground: fitting}, "files": files,
            "logical_ids": {CITY_KEY: city_id, LOBBY: lobby, UNDERGROUND: underground},
            "labels": {underground: "Subsolo de Goldenrod - Camarim"}, "room_parent_ids": {underground: city_id},
            "runtime": ("JohtoRadioOccupation.rb", "JohtoRadioDisguise.rb"),
            "pending_registration": {"method": "BlueJohtoRadioDisguise.register", "lobby": lobby,
                                     "locker": underground, "landing": list(mark), "city_door": list(city_endpoint.trigger),
                                     "uniform_sprite": uniform_sprite,
                                     "clerk": clerk.attrs["@id"], "silver": silver.attrs["@id"], "guard": gate_id},
            "upper_floor_still_sealed": True, "preserves_quiz": True, "ready": False}
