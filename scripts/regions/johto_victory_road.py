"""J18.3 authored Victory Road caves and Silver without any League outlet."""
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
from johto_route26_approach import GATE, PREFIX as RECEPTION
from johto_route44_ice_mouth import _ensure_geometry, _reject_native_shortcuts
from server.ruby_marshal import RubyData, RubyObject
from build_johto_elm_lab_v1 import table_values

WEST = "JOHTO_VICTORY_ROAD"
INNER = "JOHTO_VICTORY_ROAD_INTERIOR"
PREFIX = "JH_J18_VICTORY_ROAD_"
RIVAL = "BLUE_JOHTO_VICTORY_ROAD_SILVER_AUTHORED"
TYPE = "PBS/trainer_types_johto_victory_road_silver.txt"
TRAINERS = "PBS/trainers_johto_victory_road_silver.txt"
META = "PBS/map_metadata_johto_victory_road.txt"
# Owned authored geometry only; no metadata from legacy Kanto is reused.
RECEPTION_DOOR = Endpoint((1, 1), (1, 2), 2)
INTO = (14, 4)
LAND = ((3, 12, 8), (8, 13, 8))
RETURN = ((3, 13), (8, 14))
SILVER_AT = (8, 6)
UPPER_RESCUE = (11, 3)
# Author-owned balance. Variant order exactly follows BlueJohtoPilot.rival_version.
STARTER = ("TYPHLOSION", "FERALIGATR", "MEGANIUM")
BASE = (("SNEASEL", 42), ("GOLBAT", 43), ("MAGNETON", 43), ("HAUNTER", 44), ("KADABRA", 44))


def _room(index, material, dry_tags):
    if not isinstance(material, Material):
        raise ValueError("Os dois pisos exigem materiais RMXP autorizados")
    _material(material.template, material.tileset, material.floor, material.wall)
    _, tags = table_values(material.tileset.attrs["@terrain_tags"].data, 1)
    if material.floor >= len(tags) or tags[material.floor] not in dry_tags:
        raise ValueError("A trilha de Victory Road exige passagem seca revisada")
    w, h = ((19, 15), (17, 16))[index]
    if index == 0:
        floor = {(x, y) for x in range(2, 10) for y in range(11, 14)}
        floor |= {(x, y) for x in range(7, 10) for y in range(5, 13)}
        floor |= {(x, y) for x in range(8, 16) for y in range(4, 8)}
        floor -= {(13, 6), (13, 7), (12, 4)}
        floor |= {(x, 13) for x in range(10, 15)}
    else:
        floor = {(x, y) for x in range(3, 14) for y in range(11, 15)}
        floor |= {(x, y) for x in range(6, 11) for y in range(7, 12)}
        floor |= {(x, y) for x in range(3, 14) for y in range(2, 6)}
        floor -= {(5, 9), (7, 9), (9, 8), (11, 4), (5, 3)}
        # Sole physical transition onward: solid Silver until authentic win.
        floor.add(SILVER_AT)
    cells = [material.floor if (x, y) in floor else material.wall for y in range(h) for x in range(w)]
    values = cells + [0] * (2 * w * h)
    packed = struct.pack("<5I", 3, w, h, 3, len(values)) + struct.pack(f"<{len(values)}H", *values)
    room = deepcopy(material.template)
    room.attrs.update({"@width": w, "@height": h, "@data": RubyData("Table", packed),
                       "@events": {}, "@encounter_list": [], "@encounter_step": 30,
                       "@autoplay_bgm": False, "@autoplay_bgs": False})
    for field in ("@bgm", "@bgs"):
        audio = room.attrs.get(field)
        if isinstance(audio, RubyObject) and audio.name == "RPG::AudioFile":
            audio.attrs["@name"] = b""
    return room


def _pbs(effective, ids, species, fronts):
    if (RIVAL not in fronts or not ({mon for mon, _ in BASE} | set(STARTER)) <= species
            or len({p.casefold() for p in effective}) != len(effective)):
        raise ValueError("Confira catálogo nativo e retrato autorizado das seis equipes de Silver")
    for path, text in effective.items():
        if path.casefold() in (TYPE.casefold(), TRAINERS.casefold(), META.casefold()):
            raise ValueError("Victory Road já possui PBS autoral")
        kind = PBS.fullmatch(path)
        is_meta = META_PATTERN.fullmatch(path)
        if not kind and not is_meta:
            continue
        for line in text.decode("utf-8-sig").splitlines():
            if is_meta:
                h = META_HEADER.fullmatch(line)
                if h and int(h[1]) in ids:
                    raise ValueError("Há metadado presente em caverna reservada")
                continue
            if kind[1].casefold() == "items":
                continue
            h = HEADER.fullmatch(line.split("#", 1)[0].strip())
            if h and h[1].split(",", 1)[0].strip().casefold() == RIVAL.casefold():
                raise ValueError("Identidade autoral de Silver já registrada")
    rows = []
    for mode in range(2):
        for initial, final in enumerate(STARTER):
            native = initial + 3 * mode
            rows += [f"[{RIVAL},Silver{',' + str(native) if native else ''}]",
                     "LoseText = Ainda preciso aprender a lutar do lado da minha equipe."]
            rows += [f"Pokemon = {mon},{lv + 3 * mode}" for mon, lv in (*BASE, (final, 46))]
            rows.append("")
    return {TYPE: (f"[{RIVAL}]\nName = Rival\nGender = Male\nBaseMoney = 75\n"
                   "SkillLevel = 84\n").encode("utf-8"),
            TRAINERS: ("\n".join(rows) + "\n").encode("utf-8")}


def build(*, approach: dict, reservations: dict[str, int], approved_reservations: dict[str, int],
          effective_maps: dict[int, object], effective_pbs: dict[str, bytes],
          native_tilesets: list, dry_tags: frozenset[int], materials: dict[str, Material],
          silver_sprite: str, approved_sprites: frozenset[str], registered_species: frozenset[str],
          approved_front_types: frozenset[str]) -> dict:
    if (approach.get("ready") is not False or approach.get("beyond_gate_still_sealed") is not True
            or approach.get("preserves_tohjo_exits") is not True
            or approach["pending_registration"]["method"] != "BlueJohtoRoute26Approach.register"):
        raise ValueError("Preserve a recepção e toda a aproximação física da Rota 26")
    if set(reservations) != {WEST, INNER} or reservations != approved_reservations or set(materials) != {WEST, INNER}:
        raise ValueError("Somente os dois símbolos autorizados da caverna")
    west, inner = [reservations[key] for key in (WEST, INNER)]
    maps = {**effective_maps, **approach["maps"]}
    if (west == inner or any(type(mid) is not int or not 1 <= mid <= 999 or mid in PROTECTED or mid in maps
                            for mid in (west, inner))):
        raise ValueError("Não crie IDs ou substitua mapas")
    if (not dry_tags or set(dry_tags) & {6, 7, 8, 9, 12} or any(type(tag) is not int or tag < 0 for tag in dry_tags)
            or not isinstance(silver_sprite, str) or not ART_NAME.fullmatch(silver_sprite)
            or silver_sprite not in approved_sprites):
        raise ValueError("Piso e Silver exigem prova de material nativo autorizado")
    reception = approach["logical_ids"][GATE]
    reg = approach["pending_registration"]
    old = maps[reception]
    guard = _map_event(old, RECEPTION + "GUARD").attrs
    old_exit = _map_event(old, RECEPTION + "RETURN2").attrs
    if (guard["@id"] != reg["guard"] or [guard["@x"], guard["@y"]] != [6, 2]
            or [old_exit["@x"], old_exit["@y"]] != [7, 6]
            or reg["links"][2][3] != [reception, 7, 5, 8]):
        raise ValueError("Não altere o guarda ou retorno autoral anterior")
    _ensure_geometry(old, native_tilesets, dry_tags, ((7, 5),), (RECEPTION_DOOR,))
    _reject_native_shortcuts(effective_pbs, maps, {west, inner}, {reception})
    output = {reception: deepcopy(old), west: _room(0, materials[WEST], dry_tags),
              inner: _room(1, materials[INNER], dry_tags)}
    gates = []
    for i, (origin, trigger, target) in enumerate(((reception, RECEPTION_DOOR.trigger, west), (west, INTO, inner))):
        event = add_event(output[origin], PREFIX + f"GO{i}", trigger, event_page(
            script=f"BlueJohtoVictoryRoad.enter({i})", touch=True))
        gates.append([origin, event.attrs["@id"], list(trigger), [target, *LAND[i]]])
        retreat = RECEPTION_DOOR.landing if i == 0 else (14, 5)
        add_event(output[target], PREFIX + f"BACK{i}", RETURN[i], _warp(origin, retreat, 2))
    add_event(output[inner], PREFIX + "UPPER_RETREAT", UPPER_RESCUE, _warp(west, (14, 5), 2))
    silver = add_event(output[inner], PREFIX + "SILVER", SILVER_AT,
                      event_page(script="BlueJohtoVictoryRoad.challenge", sprite=silver_sprite))
    cleared = event_page(script="nil", touch=True)
    cleared.attrs["@condition"].attrs.update({"@self_switch_valid": True, "@self_switch_ch": b"A"})
    silver.attrs["@pages"].append(cleared)
    files = _pbs(effective_pbs, {west, inner}, registered_species, approved_front_types)
    files[META] = (f"[{west:03d}]\nName = Victory Road de Johto - Galeria\nSnapEdges = true\nBicycle = false\n\n"
                   f"[{inner:03d}]\nName = Victory Road de Johto - Travessia\nSnapEdges = true\nBicycle = false\n").encode("utf-8")
    return {"maps": output, "files": files, "logical_ids": {GATE: reception, WEST: west, INNER: inner},
            "runtime": ("JohtoRoute26Approach.rb", "JohtoVictoryRoad.rb"),
            "room_parent_ids": {west: reception, inner: west},
            "pending_registration": {"method": "BlueJohtoVictoryRoad.register", "gates": gates,
                                     "silver": silver.attrs["@id"]},
            "league_exit_still_sealed": True, "no_guardian_or_campaign_change": True, "ready": False}
