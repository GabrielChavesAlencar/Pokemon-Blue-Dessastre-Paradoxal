"""Cianwood Gym: authored dry/water-valve puzzle, native Chuck and Storm."""
from __future__ import annotations

import re
import struct
from copy import deepcopy

from build_johto_events import event_page
from johto_authored_well import ART_NAME, PROTECTED, _material, _warp
from johto_cianwood_pharmacy import CIANWOOD, NATIVE, PREFIX as PHARMACY_EVENT, SYMBOL as PHARMACY, _access
from johto_ecruteak_approach import _named_commands
from johto_ecruteak_composition import META_HEADER, META_PATTERN
from johto_opening import add_event
from server.ruby_marshal import RubyData, RubyObject

SYMBOL = "JOHTO_CIANWOOD_GYM_AUTHORED"
PREFIX = "JH_J12_CHUCK_GYM_"
LABEL = "Ginásio de Cianwood"
LEADER = "BLUE_JOHTO_LEADER_CHUCK_AUTHORED"
TYPE_PBS = "PBS/trainer_types_johto_chuck_gym.txt"
TEAM_PBS = "PBS/trainers_johto_chuck_gym.txt"
META = "PBS/map_metadata_johto_chuck_gym.txt"
TRAINER_FILE = re.compile(r"PBS/(?:trainer_types|trainers)(?:_[^/]+)?\.txt", re.I)
SECTION = re.compile(r"^\s*\[\s*([^\],]+)[^\]]*\]\s*(?:#.*)?$")
TM_SYMBOL = re.compile(r"TM[A-Z0-9_]{1,35}")
TEAMS = ((("PRIMEAPE", 26), ("POLIWRATH", 29)),
         (("HITMONTOP", 27), ("PRIMEAPE", 28), ("POLIWRATH", 31)))
LAYOUT = (
    "#################",
    "#.......C.......#",
    "#...............#",
    "########G########",
    "#.......A.......#",
    "#...L.......R...#",
    "#...............#",
    "#.......I.......#",
    "#.......X.......#",
    "#################",
)


def _point(mark):
    points = [(x, y) for y, row in enumerate(LAYOUT) for x, cell in enumerate(row) if cell == mark]
    if len(points) != 1:
        raise ValueError("Marco autoral do ginásio inválido: " + mark)
    return points[0]


def _room(template, floor, wall):
    width, height = len(LAYOUT[0]), len(LAYOUT)
    if any(len(row) != width for row in LAYOUT):
        raise ValueError("Planta do Ginásio de Cianwood inconsistente")
    cells = [wall if c == "#" else floor for row in LAYOUT for c in row]
    cells += [0] * (width * height * 2)
    grid = struct.pack("<5I", 3, width, height, 3, len(cells)) + struct.pack(f"<{len(cells)}H", *cells)
    result = deepcopy(template)
    result.attrs.update({"@width": width, "@height": height, "@data": RubyData("Table", grid),
                         "@events": {}, "@encounter_list": [], "@encounter_step": 30,
                         "@autoplay_bgm": False, "@autoplay_bgs": False})
    for field in ("@bgm", "@bgs"):
        audio = result.attrs.get(field)
        if isinstance(audio, RubyObject) and audio.name == "RPG::AudioFile":
            audio.attrs["@name"] = b""
    return result


def _reward(item, registered_items, registered_item_moves):
    if item is None:
        return "nil"
    if not isinstance(item, str) or item not in registered_items:
        raise ValueError("O prêmio de Chuck precisa existir na base aprovada")
    if item == "BLACKBELT":
        return ":BLACKBELT"
    if TM_SYMBOL.fullmatch(item) and registered_item_moves.get(item) == "DYNAMICPUNCH":
        return ":" + item
    raise ValueError("Escolha apenas uma TM real de Dynamic Punch ou o Black Belt nativo")


def _pbs(effective, mid, registered_species):
    if len({name.casefold() for name in effective}) != len(effective):
        raise ValueError("Nome PBS existente ambíguo")
    if not {species for team in TEAMS for species, _ in team} <= registered_species:
        raise ValueError("Os Pokémon de Chuck precisam constar do catálogo nativo")
    for name, blob in effective.items():
        if name.casefold() in (TYPE_PBS.casefold(), TEAM_PBS.casefold(), META.casefold()):
            raise ValueError("O Ginásio de Cianwood já possui PBS autoral")
        if META_PATTERN.fullmatch(name):
            for line in blob.decode("utf-8-sig").splitlines():
                h = META_HEADER.fullmatch(line)
                if h and int(h[1]) == mid:
                    raise ValueError("Há um map_metadata anterior no ID do ginásio")
        if TRAINER_FILE.fullmatch(name):
            for line in blob.decode("utf-8-sig").splitlines():
                h = SECTION.fullmatch(line)
                if h and h[1].strip().upper() == LEADER:
                    raise ValueError("Já existe uma equipe ou classe de Chuck com essa identidade")
    trainer_type = (f"[{LEADER}]\nName = Líder de Ginásio\nGender = Male\n"
                    "BaseMoney = 68\nSkillLevel = 58\n")
    trainers = []
    for version, roster in enumerate(TEAMS):
        suffix = f",{version}" if version else ""
        trainers.extend((f"[{LEADER},Chuck{suffix}]", "LoseText = Você encontrou o ritmo do combate!"))
        trainers.extend(f"Pokemon = {species},{lv}" for species, lv in roster)
        trainers.append("")
    metadata = (f"[{mid:03d}]\nName = {LABEL}\nSnapEdges = true\nBicycle = false\n")
    return {TYPE_PBS: trainer_type.encode("utf-8"),
            TEAM_PBS: ("\n".join(trainers) + "\n").encode("utf-8"), META: metadata.encode("utf-8")}


def _unblocked_gate():
    page = event_page(script="nil", touch=True)
    page.attrs["@trigger"] = 0
    page.attrs["@condition"].attrs.update({"@self_switch_valid": True, "@self_switch_ch": b"A"})
    return page


def build(*, city_row: dict, pharmacy_overlay: dict, native_tilesets: list, city_endpoint,
          keep_clear: tuple[tuple[int, int], ...], reviewed_dry_tags: frozenset[int],
          effective_pbs: dict[str, bytes], template, room_tileset, floor: int, wall: int,
          reserved_binding: dict[str, int], occupied_ids: frozenset[int],
          approved_character_names: frozenset[str], approved_front_types: frozenset[str],
          registered_species: frozenset[str], registered_items: frozenset[str],
          registered_item_moves: dict[str, str], reward_item: str | None, chuck_sprite: str,
          valve_sprite: str, curtain_sprite: str, guide_sprite: str) -> dict:
    """Return a complete optional overlay and owned PBS, never installing it."""
    src, city_id = NATIVE
    if (city_row.get("symbol"), city_row.get("source_id"), city_row.get("destination_id")) != (
            CIANWOOD, src, city_id) or city_id not in occupied_ids:
        raise ValueError("O ginásio liga exclusivamente à identidade nativa de Cianwood")
    if set(reserved_binding) != {SYMBOL}:
        raise ValueError("Forneça a reserva oficial do Ginásio de Cianwood")
    mid = reserved_binding[SYMBOL]
    role_ids, previous_maps = pharmacy_overlay["logical_ids"], pharmacy_overlay["maps"]
    pharmacy_id = role_ids.get(PHARMACY)
    if (pharmacy_overlay.get("ready") is not False or role_ids.get(CIANWOOD) != city_id
            or type(pharmacy_id) is not int or city_id not in previous_maps or pharmacy_id not in previous_maps):
        raise ValueError("Preserve a montagem local não instalada da Farmácia de Cianwood")
    previous_city = previous_maps[city_id]
    prior_door = _named_commands(previous_city, PHARMACY_EVENT + "ENTER", 201)
    if len(prior_door) != 1 or prior_door[0][:2] != [0, pharmacy_id]:
        raise ValueError("A porta da farmácia não pode ser substituída pelo ginásio")
    if (type(mid) is not int or not 1 <= mid <= 999 or mid in PROTECTED
            or mid in occupied_ids or mid in previous_maps):
        raise ValueError("O ginásio exige um ID distinto, autorizado e livre")
    for sprite in (chuck_sprite, valve_sprite, curtain_sprite, guide_sprite):
        if not isinstance(sprite, str) or ART_NAME.fullmatch(sprite) is None or sprite not in approved_character_names:
            raise ValueError("O ginásio exige sprites nativos aprovados para líder, válvula, água e placa")
    if LEADER not in approved_front_types:
        raise ValueError("O retrato autorizado de Chuck ainda não está disponível")
    reward = _reward(reward_item, registered_items, registered_item_moves)
    pbs = _pbs(effective_pbs, mid, registered_species)
    _access(previous_city, native_tilesets, city_endpoint, keep_clear, reviewed_dry_tags)
    _material(template, room_tileset, floor, wall)
    city, room = deepcopy(previous_city), _room(template, floor, wall)
    # Row G seals every tile of its row except the one event cell. The first
    # page is a solid, visible water curtain; the self-switch page is blank
    # and passable, so the player reaches Chuck via actual walking.
    gate = add_event(room, PREFIX + "CURTAIN", _point("G"), event_page(
        script=f"BlueJohtoChuckGym.guide({mid})", sprite=curtain_sprite))
    gate.attrs["@pages"].append(_unblocked_gate())
    gate_id = gate.attrs["@id"]
    for mark, key in (("L", "west"), ("R", "east")):
        add_event(room, PREFIX + key.upper(), _point(mark), event_page(
            script=f"BlueJohtoChuckGym.valve({mid},{gate_id},:{key})", sprite=valve_sprite))
    add_event(room, PREFIX + "GUIDE", _point("A"), event_page(
        script=f"BlueJohtoChuckGym.guide({mid})", sprite=guide_sprite))
    add_event(room, PREFIX + "CHUCK", _point("C"), event_page(
        script=f"BlueJohtoChuckGym.battle({mid},{gate_id},{reward})", sprite=chuck_sprite))
    add_event(room, PREFIX + "EXIT", _point("X"), _warp(city_id, city_endpoint.landing, city_endpoint.facing))
    add_event(city, PREFIX + "ENTER", city_endpoint.trigger, _warp(mid, _point("I"), 8))
    return {"maps": {city_id: city, mid: room}, "logical_ids": {CIANWOOD: city_id, SYMBOL: mid},
            "labels": {mid: LABEL}, "room_parent_ids": {mid: city_id}, "files": pbs,
            "required_runtime": ("JohtoPilot.rb", "JohtoEcruteak.rb", "JohtoChuckGym.rb"),
            "required_trainer_keys": ((LEADER, "Chuck", 0), (LEADER, "Chuck", 1)),
            "required_front_types": (LEADER,), "required_reward_item": reward_item,
            "preserved_map_ids": (pharmacy_id,), "ready": False}
