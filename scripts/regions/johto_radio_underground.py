"""Original Goldenrod Radio rescue: extend the approved fitting-room map in place."""
from __future__ import annotations

import struct
from copy import deepcopy

from build_johto_events import event_page
from johto_authored_well import ART_NAME, PROTECTED, _material, _warp
from johto_jasmine_residence import _map_event
from johto_olivine_services import Material
from johto_opening import add_event
from johto_radio_disguise import LAYOUT, PREFIX as DISGUISE, UNDERGROUND, _point
from johto_radio_lobby import SYMBOL as LOBBY
from johto_radio_occupation import _transfer
from johto_radio_tower_climb import FLOORS, HEADER, PBS
from johto_whitney_gym import CITY_KEY, CITY_LEGACY_ID
from server.ruby_marshal import RubyData

PREFIX = "JH_J15_RADIO_RESCUE_"
RIVAL = "BLUE_JOHTO_RADIO_SILVER_AUTHORED"
TYPE = "PBS/trainer_types_johto_radio_silver.txt"
TRAINERS = "PBS/trainers_johto_radio_silver.txt"
ITEMS = "PBS/items_johto_radio_card_key.txt"
KEY = "CARDKEY"
# The hostile wing uses only these original tile positions. The old fitting
# room, landing I, clerk C and city exit X keep all original coordinates.
EXTENSION = (
    "############D####",
    "############..Q##",
    "############S####",
    "##..............#",
    "##.R....G....B..#",
    "##.........E....#",
    "########.########",
    "########1########",
    "########..H######",
    "########2########",
    "########..J######",
    "########3########",
    "#...............#",
    "#..........P....#",
    "#...............#",
    "#.......X.......#",
    "#################",
)
SAFE_RETURN = (11, 7)
# Version order is the tracked BlueJohtoPilot::RIVAL_CHOICES contract.
STARTER_EVOS = ("QUILAVA", "CROCONAW", "BAYLEEF")
BASE_TEAM = (("GOLBAT", 33), ("HAUNTER", 34), ("SNEASEL", 35))


def _at(mark):
    points = [(x, y + 8) for y, row in enumerate(EXTENSION) for x, ch in enumerate(row) if ch == mark]
    if len(points) != 1:
        raise ValueError("Marco autoral do resgate inválido")
    return points[0]


def _pbs(effective, known_items, pockets, species, front_types):
    if (RIVAL not in front_types or not (set(STARTER_EVOS) | {mon for mon, _ in BASE_TEAM}) <= species
            or len({k.casefold() for k in effective}) != len(effective)):
        raise ValueError("Use retrato e espécies de Silver aprovados e PBS distintos")
    registered_keys = []
    for name, blob in effective.items():
        if name.casefold() in {TYPE.casefold(), TRAINERS.casefold(), ITEMS.casefold()}:
            raise ValueError("Não substitua PBS previamente criado do resgate")
        family = PBS.fullmatch(name)
        if not family:
            continue
        entry = None
        for row in blob.decode("utf-8-sig").splitlines():
            line = row.partition("#")[0].strip()
            match = HEADER.fullmatch(line)
            if match:
                entry = None
                symbol = match[1].split(",", 1)[0].strip()
                if family[1].casefold() != "items" and symbol.casefold() == RIVAL.casefold():
                    raise ValueError("O treinador de Silver já existe")
                if family[1].casefold() == "items" and symbol.casefold() == KEY.casefold():
                    if match[1] != KEY:
                        raise ValueError("Identidade nativa da Card Key ambígua")
                    entry = {}
                    registered_keys.append(entry)
            elif entry is not None and line:
                field, sep, value = line.partition("=")
                field = field.strip().casefold()
                if not sep or field in entry:
                    raise ValueError("Item nativo com propriedades ambíguas")
                entry[field] = value.strip().casefold()
    if len(registered_keys) > 1:
        raise ValueError("A Card Key está duplicada nos PBS efetivos")
    files = {}
    if registered_keys:
        key = registered_keys[0]
        flags = {token.strip() for token in key.get("flags", "").split(",")}
        if (KEY not in known_items or key.get("pocket") != "keyitems" or key.get("price") != "0"
                or key.get("sellprice", "0") != "0" or "keyitem" not in flags or "move" in key
                or any(key.get(field, "") not in ("", "0", "none") for field in ("fielduse", "battleuse"))):
            raise ValueError("Reuse somente a Card Key nativa inerte e não comercial")
    elif KEY not in known_items and "KeyItems" in pockets:
        files[ITEMS] = ("[CARDKEY]\nName = Cartão de Acesso\nNamePlural = Cartões de Acesso\n"
                        "Pocket = KeyItems\nPrice = 0\nFlags = KeyItem\n"
                        "Description = Credencial legítima do diretor da Rádio de Goldenrod.\n").encode("utf-8")
    else:
        raise ValueError("Não sobreponha registro nativo ou bolso não verificado")
    files[TYPE] = (f"[{RIVAL}]\nName = Rival\nGender = Male\nBaseMoney = 60\nSkillLevel = 60\n").encode("utf-8")
    rows = []
    for mode in range(2):
        for version, evo in enumerate(STARTER_EVOS):
            v = version + 3 * mode
            rows.extend([f"[{RIVAL},Silver{',' + str(v) if v else ''}]",
                         "LoseText = Não pense que essa ajuda muda nossa rivalidade."])
            rows += [f"Pokemon = {mon},{level + 3 * mode}" for mon, level in (*BASE_TEAM, (evo, 36))]
            rows.append("")
    files[TRAINERS] = ("\n".join(rows) + "\n").encode("utf-8")
    return files


def _extend(old, material):
    if not isinstance(material, Material):
        raise ValueError("Use somente o material aprovado do próprio camarim")
    _material(material.template, material.tileset, material.floor, material.wall)
    w, original_h = len(LAYOUT[0]), len(LAYOUT)
    h = original_h - 1 + len(EXTENSION)
    if (old.attrs.get("@width"), old.attrs.get("@height"), old.attrs.get("@tileset_id")) != (
            w, original_h, material.template.attrs.get("@tileset_id")):
        raise ValueError("Preserve a geometria e o tileset do camarim original")
    table = old.attrs.get("@data")
    if not isinstance(table, RubyData) or table.name != "Table":
        raise ValueError("Camarim sem tabela nativa")
    src = [material.wall if ch == "#" else material.floor for row in LAYOUT for ch in row]
    src += [0] * (2 * w * original_h)
    expected = struct.pack("<5I", 3, w, original_h, 3, len(src)) + struct.pack(f"<{len(src)}H", *src)
    if (table.data != expected or any(len(row) != w for row in EXTENSION)
            or (old.attrs.get("@encounter_list"), old.attrs.get("@autoplay_bgm"), old.attrs.get("@autoplay_bgs"))
            != ([], False, False)):
        raise ValueError("Não substitua mapas de subsolo ou conteúdo legado")
    cells = src[:w * (original_h - 1)]
    cells += [material.wall if ch == "#" else material.floor for row in EXTENSION for ch in row]
    cells += [0] * (2 * w * h)
    result = deepcopy(old)
    result.attrs["@height"] = h
    result.attrs["@data"] = RubyData(
        "Table", struct.pack("<5I", 3, w, h, 3, len(cells)) + struct.pack(f"<{len(cells)}H", *cells))
    return result


def _gate(map_, name, point, script, sprite):
    closed = event_page(script=script, sprite=sprite)
    opened = event_page(script="nil", touch=True)
    opened.attrs["@condition"].attrs.update({"@self_switch_valid": True, "@self_switch_ch": b"A"})
    actor = add_event(map_, PREFIX + name, point, closed)
    actor.attrs["@pages"].append(opened)
    return actor.attrs["@id"]


def build(*, disguise: dict, tower: dict, material: Material, sprites: dict[str, str],
          approved_character_names: frozenset[str], effective_pbs: dict[str, bytes],
          known_items: frozenset[str], bag_pockets: frozenset[str],
          registered_species: frozenset[str], approved_trainer_front_types: frozenset[str]) -> dict:
    if (disguise.get("ready") is not False or disguise.get("preserves_quiz") is not True
            or tower.get("ready") is not False or tower.get("no_director_or_completion") is not True
            or set(disguise["logical_ids"]) != {CITY_KEY, LOBBY, UNDERGROUND}
            or set(tower["logical_ids"]) != {LOBBY, *FLOORS}
            or disguise["logical_ids"][CITY_KEY] != CITY_LEGACY_ID
            or disguise["logical_ids"][LOBBY] != tower["logical_ids"][LOBBY]
            or disguise["pending_registration"]["guard"] != tower["pending_registration"]["guard"]):
        raise ValueError("Exige a cadeia autoral Camarim, guarda e Petrel sem reescrever a Torre")
    mid = disguise["logical_ids"][UNDERGROUND]
    if (type(mid) is not int or not 1 <= mid <= 999 or mid in PROTECTED or mid in tower["maps"]
            or disguise["pending_registration"]["locker"] != mid):
        raise ValueError("Use somente o Subsolo de Goldenrod já revisado, sem nova reserva")
    if set(sprites) != {"door", "silver", "console", "director"}:
        raise ValueError("Quatro apresentações nativas são necessárias")
    if any(not isinstance(s, str) or not ART_NAME.fullmatch(s) or s not in approved_character_names
           for s in sprites.values()):
        raise ValueError("Todos os sprites precisam estar aprovados")
    old = disguise["maps"][mid]
    exit_at, _ = _transfer(old, DISGUISE + "EXIT", CITY_LEGACY_ID)
    locker = _map_event(old, DISGUISE + "LOCKER")
    if (exit_at != _point("X") or locker.attrs.get("@id") != disguise["pending_registration"]["clerk"]
            or (locker.attrs.get("@x"), locker.attrs.get("@y")) != _point("C")
            or len(old.attrs.get("@events", {})) != 2):
        raise ValueError("Preserve o retorno original e a pessoa no camarim")
    room = _extend(old, material)
    actors = {}
    for name, mark, sprite in [("DOOR", "D", "door"), ("SILVER", "S", "silver"),
                               ("GATE1", "1", "door"), ("GATE2", "2", "door"),
                               ("GATE3", "3", "door")]:
        actors[name] = _gate(room, name, _at(mark),
                             f"BlueJohtoRadioUnderground.interact({mid},:{name})", sprites[sprite])
    for name, mark, sprite in [("RED", "R", "console"), ("GREEN", "G", "console"),
                              ("BLUE", "B", "console"), ("DIRECTOR", "P", "director")]:
        actors[name] = add_event(room, PREFIX + name, _at(mark), event_page(
            script=f"BlueJohtoRadioUnderground.interact({mid},:{name})",
            sprite=sprites[sprite])).attrs["@id"]
    for mark, kind in (("Q", "FRONT_RETURN"), ("E", "ESCAPE"), ("H", "FIRST_RETURN"),
                       ("J", "SECOND_RETURN"), ("X", "DIRECTOR_EXIT")):
        add_event(room, PREFIX + kind, _at(mark), _warp(mid, SAFE_RETURN, 8))
    files = _pbs(effective_pbs, known_items, bag_pockets, registered_species, approved_trainer_front_types)
    return {"maps": {mid: room}, "files": files, "logical_ids": {UNDERGROUND: mid},
            "runtime": ("JohtoRadioTowerClimb.rb", "JohtoRadioUnderground.rb"),
            "pending_registration": {"method": "BlueJohtoRadioUnderground.register",
                                     "mid": mid, "events": actors},
            "preserves_old_city_exit": True, "no_final_or_restoration": True, "ready": False}
