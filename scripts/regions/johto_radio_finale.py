"""J15.5 original broadcast annex using the already authorized fifth floor."""
from __future__ import annotations

import struct
from copy import deepcopy

from build_johto_events import event_page
from johto_authored_well import ART_NAME, PROTECTED, _material, _warp
from johto_jasmine_residence import _map_event
from johto_olivine_services import Material
from johto_opening import add_event
from johto_radio_lobby import SYMBOL as LOBBY
from johto_radio_tower_climb import FLOORS, HEADER, LAYOUTS, PBS, PREFIX as CLIMB, _point
from server.ruby_marshal import RubyData

PREFIX = "JH_J15_RADIO_FINALE_"
TYPE = "PBS/trainer_types_johto_radio_finale.txt"
TRAINERS = "PBS/trainers_johto_radio_finale.txt"
EXECUTIVES = (
    ("PROTON", "Proton", "BLUE_JOHTO_RADIO_PROTON_AUTHORED", "Male",
     (("GOLBAT", 35), ("WEEZING", 37)),
     (("GOLBAT", 38), ("MUK", 38), ("WEEZING", 40))),
    ("ARIANA", "Ariana", "BLUE_JOHTO_RADIO_ARIANA_AUTHORED", "Female",
     (("ARBOK", 36), ("VILEPLUME", 37), ("MURKROW", 38)),
     (("ARBOK", 39), ("VILEPLUME", 40), ("MURKROW", 40), ("HONCHKROW", 41))),
    ("ARCHER", "Archer", "BLUE_JOHTO_RADIO_ARCHER_AUTHORED", "Male",
     (("HOUNDOUR", 37), ("KOFFING", 38), ("HOUNDOOM", 40)),
     (("HOUNDOUR", 40), ("KOFFING", 40), ("WEEZING", 41), ("HOUNDOOM", 43))),
)
# Same original coordinates on the existing 5F, only the bottom wall opens
# at the reader. Each serial battle room has an independent native return.
ANNEX = (
    "############K####",
    "############.W###",
    "############P####",
    "#...............#",
    "#....X..........#",
    "########.########",
    "########A########",
    "#...............#",
    "#..........Y....#",
    "########.########",
    "########B########",
    "#...............#",
    "#.......Z.......#",
    "#################",
)
RETURN = (12, 7)


def _at(mark):
    positions = [(x, len(LAYOUTS[-1]) - 1 + y) for y, row in enumerate(ANNEX)
                 for x, c in enumerate(row) if c == mark]
    if len(positions) != 1:
        raise ValueError("Marco do anexo da Rádio inválido")
    return positions[0]


def _table(width, height, cells):
    all_cells = cells + [0] * (2 * width * height)
    return struct.pack("<5I", 3, width, height, 3, len(all_cells)) + struct.pack(
        f"<{len(all_cells)}H", *all_cells)


def _extend(room, material):
    if not isinstance(material, Material):
        raise ValueError("Material aprovado do quinto piso é obrigatório")
    _material(material.template, material.tileset, material.floor, material.wall)
    layout = LAYOUTS[-1]
    width, old_height = len(layout[0]), len(layout)
    if (room.attrs.get("@width"), room.attrs.get("@height"), room.attrs.get("@tileset_id")) != (
            width, old_height, material.template.attrs.get("@tileset_id")):
        raise ValueError("O quinto piso não corresponde à montagem autoral anterior")
    if any(len(row) != width for row in ANNEX) or layout[RETURN[1]][RETURN[0]] != ".":
        raise ValueError("O pouso de retorno precisa continuar no piso original")
    table = room.attrs.get("@data")
    old = [material.wall if c == "#" else material.floor for row in layout for c in row]
    if not isinstance(table, RubyData) or table.name != "Table" or table.data != _table(width, old_height, old):
        raise ValueError("Não substitua geometria externa ou um piso nativo que já mudou")
    cells = old[:width * (old_height - 1)] + [
        material.wall if c == "#" else material.floor for row in ANNEX for c in row]
    result = deepcopy(room)
    height = old_height - 1 + len(ANNEX)
    result.attrs["@height"] = height
    result.attrs["@data"] = RubyData("Table", _table(width, height, cells))
    return result


def _pbs(effective, species, fronts):
    kinds = {kind for _, _, kind, _, _, _ in EXECUTIVES}
    roster = {mon for _, _, _, _, normal, master in EXECUTIVES for mon, _ in (*normal, *master)}
    if not kinds <= fronts or not roster <= species or len({name.casefold() for name in effective}) != len(effective):
        raise ValueError("São necessários os retratos nativos e todas as espécies autorizadas")
    identities = {kind.casefold() for kind in kinds}
    for name, data in effective.items():
        if name.casefold() in (TYPE.casefold(), TRAINERS.casefold()):
            raise ValueError("Não substitua PBS autoral anterior dos executivos")
        family = PBS.fullmatch(name)
        if not family or family[1].casefold() == "items":
            continue
        for row in data.decode("utf-8-sig").splitlines():
            entry = HEADER.fullmatch(row.partition("#")[0].strip())
            if entry and entry[1].split(",", 1)[0].strip().casefold() in identities:
                raise ValueError("As novas identidades não podem substituir registros existentes")
    types, teams = [], []
    for _, name, kind, gender, normal, master in EXECUTIVES:
        types.extend([f"[{kind}]", "Name = Executivo Rocket", f"Gender = {gender}",
                      "BaseMoney = 70", "SkillLevel = 70", ""])
        for mode, party in enumerate((normal, master)):
            teams.extend([f"[{kind},{name}{',' + str(mode) if mode else ''}]",
                          "LoseText = A transmissão não saiu como esperado."])
            teams.extend(f"Pokemon = {mon},{level}" for mon, level in party)
            teams.append("")
    return {TYPE: ("\n".join(types) + "\n").encode("utf-8"),
            TRAINERS: ("\n".join(teams) + "\n").encode("utf-8")}


def _event(room, mid, name, mark, sprite):
    blocked = event_page(script=f"BlueJohtoRadioFinale.interact({mid},:{name})", sprite=sprite)
    passed = event_page(script="nil", touch=True)
    passed.attrs["@condition"].attrs.update({"@self_switch_valid": True, "@self_switch_ch": b"A"})
    actor = add_event(room, PREFIX + name, _at(mark), blocked)
    actor.attrs["@pages"].append(passed)
    return actor.attrs["@id"]


def build(*, tower: dict, underground: dict, material: Material, sprites: dict[str, str],
          approved_character_names: frozenset[str], effective_pbs: dict[str, bytes],
          registered_species: frozenset[str], approved_trainer_front_types: frozenset[str]) -> dict:
    if (tower.get("ready") is not False or tower.get("no_director_or_completion") is not True
            or underground.get("ready") is not False or underground.get("no_final_or_restoration") is not True
            or underground.get("preserves_old_city_exit") is not True
            or set(tower["logical_ids"]) != {LOBBY, *FLOORS}
            or underground["pending_registration"]["method"] != "BlueJohtoRadioUnderground.register"):
        raise ValueError("Prolongue somente o Subsolo e a Torre autorais, ainda não ativados")
    reg = tower["pending_registration"]
    floors = [tower["logical_ids"][role] for role in FLOORS]
    mid = floors[-1]
    if (type(mid) is not int or not 1 <= mid <= 999 or mid in PROTECTED
            or reg.get("floors") != floors or mid == underground["pending_registration"]["mid"]
            or mid not in tower["maps"]):
        raise ValueError("O anexo reusa exclusivamente o quinto piso autoral")
    if set(sprites) != {"READER", "PROTON", "ARIANA", "ARCHER"}:
        raise ValueError("Informe leitor e três sprites autorizados")
    if any(not isinstance(s, str) or not ART_NAME.fullmatch(s) or s not in approved_character_names
           for s in sprites.values()):
        raise ValueError("As quatro apresentações precisam de aprovação")
    old = tower["maps"][mid]
    for name, mark in (("PETREL", "P"), ("EXIT", "X"), ("SIGN", "S")):
        event = _map_event(old, CLIMB + name)
        if (event.attrs.get("@x"), event.attrs.get("@y")) != _point(3, mark):
            raise ValueError("Preserve Petrel, saída e placa originais")
        if name == "PETREL" and event.attrs.get("@id") != reg.get("petrel"):
            raise ValueError("Não troque o verdadeiro encontro prévio com Petrel")
    if len(old.attrs.get("@events", {})) != 3:
        raise ValueError("Não sobrescreva acréscimos prévios no quinto piso")
    room = _extend(old, material)
    actors = {name: _event(room, mid, name, mark, sprites[name])
              for name, mark in (("READER", "K"), ("PROTON", "P"), ("ARIANA", "A"), ("ARCHER", "B"))}
    for mark, suffix in (("W", "READER_EXIT"), ("X", "PROTON_EXIT"),
                         ("Y", "ARIANA_EXIT"), ("Z", "ARCHER_EXIT")):
        add_event(room, PREFIX + suffix, _at(mark), _warp(mid, RETURN, 2))
    return {"maps": {mid: room}, "files": _pbs(effective_pbs, registered_species, approved_trainer_front_types),
            "logical_ids": {FLOORS[-1]: mid}, "runtime": ("JohtoRadioUnderground.rb", "JohtoRadioFinale.rb"),
            "pending_registration": {"method": "BlueJohtoRadioFinale.register", "mid": mid, "events": actors},
            "preserves_lobby_and_quiz": True, "no_wings_or_lugia": True, "ready": False}
