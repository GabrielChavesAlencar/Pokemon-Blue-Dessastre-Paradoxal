"""Original Mahogany Rocket HQ rooms, scoped event pages and native trainer PBS."""
from __future__ import annotations

import re
import struct
from copy import deepcopy

from build_johto_events import event_page
from johto_authored_well import ART_NAME, PROTECTED, _material, _warp
from johto_cianwood_pharmacy import _access
from johto_ecruteak_composition import META_HEADER, META_PATTERN
from johto_mahogany_corridor import IDS, MAHOGANY
from johto_olivine_services import Material
from johto_opening import add_event
from server.ruby_marshal import RubyData, RubyObject

SHOP = "JOHTO_MAHOGANY_ROCKET_SHOP"
B1 = "JOHTO_ROCKET_HQ_B1F"
B2 = "JOHTO_ROCKET_HQ_B2F"
B3 = "JOHTO_ROCKET_HQ_B3F"
KEYS = (SHOP, B1, B2, B3)
LABELS = ("Antiga loja de Mahogany", "Base Rocket - B1F", "Base Rocket - B2F", "Base Rocket - B3F")
PREFIX = "JH_J14_ROCKET_HQ_"
META = "PBS/map_metadata_johto_rocket_hq.txt"
TYPE_PBS = "PBS/trainer_types_johto_rocket_hq.txt"
TEAM_PBS = "PBS/trainers_johto_rocket_hq.txt"
FAMILY = re.compile(r"PBS/(?:trainer_types|trainers)(?:_[^/]+)?\.txt", re.I)
HEAD = re.compile(r"^\s*\[\s*([^\],]+)[^\]]*\]\s*(?:#.*)?$")
GRUNT = "BLUE_JOHTO_HQ_GRUNT_AUTH"
PETREL = "BLUE_JOHTO_HQ_PETREL_AUTH"
ARIANA = "BLUE_JOHTO_HQ_ARIANA_AUTH"
LANCE = "BLUE_JOHTO_HQ_LANCE_AUTH"
TEAM = {
    "west": (GRUNT, "Vigia do Oeste", (("RATICATE", 26), ("ZUBAT", 25)), (("GOLBAT", 27), ("RATICATE", 28))),
    "east": (GRUNT, "Vigia do Leste", (("GRIMER", 26), ("KOFFING", 27)), (("MUK", 28), ("WEEZING", 28))),
    "alarm": (GRUNT, "Patrulha", (("DROWZEE", 25), ("RATTATA", 24)), (("HYPNO", 27), ("RATICATE", 27))),
    "petrel": (PETREL, "Petrel", (("KOFFING", 27), ("RATICATE", 28), ("WEEZING", 30)),
               (("GOLBAT", 29), ("RATICATE", 30), ("MUK", 30), ("WEEZING", 32))),
    "ariana": (ARIANA, "Ariana", (("ARBOK", 29), ("GLOOM", 29), ("MURKROW", 31)),
               (("ARBOK", 31), ("VILEPLUME", 31), ("MURKROW", 32), ("MUK", 32))),
    "support": (GRUNT, "Reforco", (("HOUNDOUR", 28), ("KOFFING", 28)),
                (("HOUNDOOM", 30), ("WEEZING", 30))),
    "lance": (LANCE, "Lance", (("DRAGONITE", 36), ("AERODACTYL", 34)),
              (("DRAGONITE", 38), ("AERODACTYL", 36))),
}
# The B2 wall has a single center opening G, fitted with a solid door until
# the two interactive passwords. The other floors always have an exit to I/X.
LAYOUTS = {
    SHOP: (
        "#################", "#.......D.......#", "#...............#", "#.##.........##.#",
        "#....G..........#", "#...............#", "#.......I.......#", "#.......X.......#", "#################",
    ),
    B1: (
        "#################", "#.......D.......#", "#...............#", "#..###.....###..#",
        "#.L.....C.....R.#", "#...##..A..##...#", "#...............#", "#.......I.......#",
        "#.......X.......#", "#################",
    ),
    B2: (
        "#################", "#.......D.......#", "#..P.........L..#", "#...............#",
        "########G########", "#....C..........#", "#.##.........##.#", "#.......I.......#",
        "#.......X.......#", "#################",
    ),
    B3: (
        "#################", "#.......C.......#", "#..1....2....3..#", "#...............#",
        "#.####.....####.#", "#...L.......N...#", "#...............#", "#.......I.......#",
        "#.......X.......#", "#################",
    ),
}
SPRITES = frozenset(("guide", "grunt", "console", "gate", "petrel", "lance", "ariana", "electrode"))


def _point(role, mark):
    result = [(x, y) for y, row in enumerate(LAYOUTS[role]) for x, value in enumerate(row) if value == mark]
    if len(result) != 1:
        raise ValueError("Marca autoral inválida: " + role + "/" + mark)
    return result[0]


def _room(role, mat):
    if not isinstance(mat, Material):
        raise ValueError("Cada piso precisa de material existente e autorizado")
    _material(mat.template, mat.tileset, mat.floor, mat.wall)
    layout = LAYOUTS[role]
    w, h = len(layout[0]), len(layout)
    if any(len(row) != w for row in layout):
        raise ValueError("Planta autoral tem dimensão inválida")
    cells = [mat.wall if ch == "#" else mat.floor for row in layout for ch in row]
    cells += [0] * (2 * w * h)
    table = struct.pack("<5I", 3, w, h, 3, len(cells)) + struct.pack(f"<{len(cells)}H", *cells)
    room = deepcopy(mat.template)
    room.attrs.update({"@width": w, "@height": h, "@data": RubyData("Table", table),
                       "@events": {}, "@encounter_list": [], "@encounter_step": 30,
                       "@autoplay_bgm": False, "@autoplay_bgs": False})
    for field in ("@bgm", "@bgs"):
        sound = room.attrs.get(field)
        if isinstance(sound, RubyObject) and sound.name == "RPG::AudioFile":
            sound.attrs["@name"] = b""
    return room


def _hidden():
    page = event_page(script="nil", touch=True)
    page.attrs["@trigger"] = 0
    page.attrs["@condition"].attrs.update({"@self_switch_valid": True, "@self_switch_ch": b"A"})
    return page


def _files(effective, slots, species, fronts):
    types = {t for t, _, _, _ in TEAM.values()}
    needed = {"ELECTRODE"} | {mon for _, _, one, two in TEAM.values() for mon, _ in (*one, *two)}
    if not needed <= species or not types <= fronts:
        raise ValueError("São necessários todos os Pokémon e retratos autorizados do HQ")
    if len({path.casefold() for path in effective}) != len(effective):
        raise ValueError("PBS efetivo contém nomes repetidos")
    for path, data in effective.items():
        if path.casefold() in (META.casefold(), TEAM_PBS.casefold(), TYPE_PBS.casefold()):
            raise ValueError("Já existe PBS próprio do HQ")
        for line in data.decode("utf-8-sig").splitlines() if FAMILY.fullmatch(path) or META_PATTERN.fullmatch(path) else ():
            if FAMILY.fullmatch(path):
                match = HEAD.fullmatch(line)
                if match and match[1].strip().upper() in types:
                    raise ValueError("Classe do HQ em conflito com treinador existente")
            if META_PATTERN.fullmatch(path):
                match = META_HEADER.fullmatch(line)
                if match and int(match[1]) in slots:
                    raise ValueError("Um piso já ocupa metadado anterior")
    type_text = []
    for kind in sorted(types):
        label = "Equipe Rocket" if kind != LANCE else "Aliado Lance"
        gender = "Female" if kind == ARIANA else "Male"
        type_text += [f"[{kind}]", f"Name = {label}", f"Gender = {gender}", "BaseMoney = 32", "SkillLevel = 42", ""]
    body = []
    for kind, name, regular, master in TEAM.values():
        for version, team in enumerate((regular, master)):
            suffix = f",{version}" if version else ""
            body += [f"[{kind},{name}{suffix}]", "LoseText = O sinal saiu de controle!"]
            body.extend(f"Pokemon = {mon},{level}" for mon, level in team)
            body.append("")
    return {TYPE_PBS: ("\n".join(type_text) + "\n").encode("utf-8"),
            TEAM_PBS: ("\n".join(body) + "\n").encode("utf-8")}


def build(*, city, city_row: dict, corridor: dict, lake_story: dict, native_tilesets: list,
          city_endpoint, keep_clear: tuple[tuple[int, int], ...], reviewed_dry_tags: frozenset[int],
          room_materials: dict[str, Material], reserved_bindings: dict[str, int],
          occupied_ids: frozenset[int], sprites: dict[str, str], effective_pbs: dict[str, bytes],
          approved_character_names: frozenset[str], approved_trainer_front_types: frozenset[str],
          registered_species: frozenset[str]) -> dict:
    """Stage the guarded authored hideout and all return stairs, not install."""
    src, city_id = IDS[MAHOGANY]
    if ((city_row.get("symbol"), city_row.get("source_id"), city_row.get("destination_id")) !=
            (MAHOGANY, src, city_id) or city_id not in occupied_ids
            or corridor.get("ready") is not False or corridor.get("no_story_or_battles") is not True
            or corridor["logical_ids"].get(MAHOGANY) != city_id
            or lake_story.get("ready") is not False or lake_story.get("no_hq_or_field_unlock") is not True):
        raise ValueError("Preserve o corredor e o encontro original do lago")
    if set(room_materials) != set(KEYS) or set(reserved_bindings) != set(KEYS):
        raise ValueError("Forneça fachada e os três subsolos do HQ")
    slots = set(reserved_bindings.values())
    if (len(slots) != 4 or slots & (occupied_ids | PROTECTED)
            or any(type(mid) is not int or not 1 <= mid <= 999 for mid in slots)):
        raise ValueError("Só é permitido usar quatro reservas oficiais desocupadas do HQ")
    if set(sprites) != SPRITES or any(not isinstance(name, str) or not ART_NAME.fullmatch(name)
                                     or name not in approved_character_names for name in sprites.values()):
        raise ValueError("Use sprites nativos aprovados do HQ")
    if not any(x == 0 for x, _ in keep_clear) or not any(y == 0 for _, y in keep_clear):
        raise ValueError("Inclua os acessos revisados por R42 e R43 para preservar Mahogany")
    _access(city, native_tilesets, city_endpoint, keep_clear, reviewed_dry_tags)
    files = _files(effective_pbs, slots, registered_species, approved_trainer_front_types)
    regions = {role: _room(role, room_materials[role]) for role in KEYS}
    outer = deepcopy(city)
    add_event(outer, PREFIX + "FACADE", city_endpoint.trigger, _warp(
        reserved_bindings[SHOP], _point(SHOP, "I"), 8))
    add_event(regions[SHOP], PREFIX + "EXIT", _point(SHOP, "X"),
              _warp(city_id, city_endpoint.landing, city_endpoint.facing))
    event_ids = {}
    for index, role in enumerate(KEYS):
        mid = reserved_bindings[role]
        if index + 1 < len(KEYS):
            next_map, landing = reserved_bindings[KEYS[index + 1]], _point(KEYS[index + 1], "I")
            add_event(regions[role], PREFIX + "DOWN", _point(role, "D"), event_page(
                script=f"BlueJohtoRocketHQ.down({mid},{index},{next_map},{landing[0]},{landing[1]})", touch=True))
        if index:
            prev = KEYS[index - 1]
            # Return just south of the previous downward trigger, not on it.
            sx, sy = _point(prev, "D")
            arrival = (sx, sy + 1)
            if LAYOUTS[prev][arrival[1]][arrival[0]] != ".":
                raise ValueError("Uma subida autoral não volta a piso livre")
            add_event(regions[role], PREFIX + "UP", _point(role, "X"), _warp(reserved_bindings[prev], arrival, 2))

    def install(role, mark, key, method, art=None, arg=None, trigger=False, hide=False):
        mid = reserved_bindings[role]
        args = f"{mid}" if arg is None else f"{mid},{arg}"
        page = event_page(script=f"BlueJohtoRocketHQ.{method}({args})",
                          sprite=sprites[art] if art else "", touch=trigger)
        event = add_event(regions[role], PREFIX + key.upper(), _point(role, mark), page)
        event_id = event.attrs["@id"]
        if hide:
            event.attrs["@pages"].append(_hidden())
        event_ids[key] = event_id

    install(SHOP, "G", "guide", "guide", "guide")
    install(B1, "L", "west", "trainer", "grunt", ":west")
    install(B1, "R", "east", "trainer", "grunt", ":east")
    install(B1, "A", "alarm", "alarm", trigger=True, hide=True)
    install(B1, "C", "security", "security", "console")
    install(B2, "G", "gate", "gate", "gate", hide=True)
    install(B2, "C", "passwords", "passwords", "console")
    install(B2, "P", "petrel", "trainer", "petrel", ":petrel")
    install(B2, "L", "lance", "lance", "lance")
    install(B3, "N", "ariana", "ariana", "ariana")
    install(B3, "L", "bank", "lance_bank", "lance")
    install(B3, "C", "generator", "generator", "console")
    for count in range(1, 4):
        install(B3, str(count), f"electrode{count}", "electrode", "electrode", str(count), hide=True)
    labels = {reserved_bindings[role]: label for role, label in zip(KEYS, LABELS)}
    parents = {reserved_bindings[role]: (city_id if i == 0 else reserved_bindings[KEYS[i-1]])
               for i, role in enumerate(KEYS)}
    files[META] = "".join(f"[{mid:03d}]\nName = {label}\nSnapEdges = true\nBicycle = false\n\n"
                          for mid, label in sorted(labels.items())).encode("utf-8")
    return {"maps": {city_id: outer, **{reserved_bindings[role]: room for role, room in regions.items()}},
            "files": files, "labels": labels, "room_parent_ids": parents,
            "logical_ids": {MAHOGANY: city_id, **reserved_bindings},
            "required_runtime": ("JohtoRedGyarados.rb", "JohtoRocketHQ.rb"),
            "pending_registration": {"method": "BlueJohtoRocketHQ.register",
                                     "rooms": [reserved_bindings[role] for role in KEYS],
                                     "native_events": event_ids,
                                     "landings": [list(_point(role, "I")) for role in KEYS]},
            "no_hm_presentation": True, "ready": False}
