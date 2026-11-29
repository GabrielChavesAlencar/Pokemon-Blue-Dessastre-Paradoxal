"""Source-only complete six-floor Olivine Lighthouse composition."""
from __future__ import annotations

import csv
import io
import re
import struct
from copy import deepcopy

import johto_olivine_lighthouse as base
from build_johto_events import event_page
from johto_authored_well import ART_NAME, PROTECTED, _material, _warp
from johto_ecruteak_composition import META_HEADER, META_PATTERN
from johto_national_park import _attrs
from johto_olivine_approach import OLIVINE, PINNED
from johto_opening import add_event
from server.ruby_marshal import RubyData, RubyObject, text

FLOORS = {
    2: "JOHTO_OLIVINE_LIGHTHOUSE_FLOOR_2_AUTHORED",
    3: "JOHTO_OLIVINE_LIGHTHOUSE_FLOOR_3_AUTHORED",
    4: "JOHTO_OLIVINE_LIGHTHOUSE_FLOOR_4_AUTHORED",
    5: "JOHTO_OLIVINE_LIGHTHOUSE_FLOOR_5_AUTHORED",
}
PBS_TRAINERS = "PBS/trainers_johto_lighthouse_climb.txt"
PBS_META = "PBS/map_metadata_johto_lighthouse_climb.txt"
TRAINER_FAMILY = re.compile(r"PBS/trainers(?:_[^/]+)?\.txt", re.I)
SECTION = re.compile(r"^\s*\[\s*(.+?)\s*\]\s*(?:#.*)?$")
PREFIX = "JH_J12_LIGHTHOUSE_CLIMB_"
# Existing native trainer classes, but unique teams and names authored for
# Blue. No trainer placement or team copied from another game or map.
TRAINERS = {
    2: ("SAILOR", "Bento do Cais", (("POLIWAG", 18), ("MACHOP", 19))),
    3: ("BIRDKEEPER", "Lia do Convés", (("SPEAROW", 19), ("NOCTOWL", 20))),
    4: ("LASS", "Nina da Vigia", (("FLAAFFY", 20), ("SKIPLOOM", 21))),
    5: ("GENTLEMAN", "Raul do Farol", (("GROWLITHE", 21), ("LANTURN", 22))),
}
LAYOUTS = {
    2: (
        "#################",
        "#.............U.#",
        "#.............P.#",
        "#..######.......#",
        "#.....T.........#",
        "#.....######....#",
        "#...............#",
        "#.I.............#",
        "#.D.............#",
        "#################",
    ),
    3: (
        "#################",
        "#.U.............#",
        "#.P.............#",
        "#........##.....#",
        "#...###....T....#",
        "#...###......##.#",
        "#...............#",
        "#.............I.#",
        "#.............D.#",
        "#################",
    ),
    4: (
        "#################",
        "#.......U.......#",
        "#.......P.......#",
        "#.###.......###.#",
        "#....###.###....#",
        "#......T........#",
        "#.###.......###.#",
        "#.......I.......#",
        "#.......D.......#",
        "#################",
    ),
    5: (
        "#################",
        "#............U..#",
        "#............P..#",
        "#.....####......#",
        "#...............#",
        "#.....T.........#",
        "#.##...###..###.#",
        "#...I...........#",
        "#...D...........#",
        "#################",
    ),
}


def _point(floor, mark):
    found = [(x, y) for y, row in enumerate(LAYOUTS[floor]) for x, cell in enumerate(row) if cell == mark]
    if len(found) != 1:
        raise ValueError("Marco do andar intermediário ausente ou duplicado")
    return found[0]


def _room(template, level, floor, wall):
    rows = LAYOUTS[level]
    width, height = len(rows[0]), len(rows)
    if any(len(row) != width for row in rows):
        raise ValueError("Planta do farol possui linha de tamanho incompatível")
    cells = [wall if c == "#" else floor for row in rows for c in row]
    cells += [0] * (2 * width * height)
    data = struct.pack("<5I", 3, width, height, 3, len(cells)) + struct.pack(f"<{len(cells)}H", *cells)
    room = deepcopy(template)
    room.attrs.update({"@width": width, "@height": height, "@data": RubyData("Table", data),
                       "@events": {}, "@encounter_list": [], "@encounter_step": 30,
                       "@autoplay_bgm": False, "@autoplay_bgs": False})
    for field in ("@bgm", "@bgs"):
        audio = room.attrs.get(field)
        if isinstance(audio, RubyObject) and audio.name == "RPG::AudioFile":
            audio.attrs["@name"] = b""
    return room


def _trainer_pbs(files, slots, registered_types, registered_species):
    keys = {(kind, name.casefold(), 0) for kind, name, _ in TRAINERS.values()}
    if not {kind for kind, _, _ in TRAINERS.values()} <= registered_types:
        raise ValueError("Instale ou revise as classes nativas de treinador referidas pelo farol")
    if not {mon for _, _, team in TRAINERS.values() for mon, _ in team} <= registered_species:
        raise ValueError("Uma espécie do farol não consta do catálogo nativo aprovado")
    for path, blob in files.items():
        if path.casefold() in (PBS_TRAINERS.casefold(), PBS_META.casefold()):
            raise ValueError("Já existe um PBS dos quatro andares; não o sobrescreva")
        if META_PATTERN.fullmatch(path):
            for line in blob.decode("utf-8-sig").splitlines():
                head = META_HEADER.fullmatch(line)
                if head and int(head[1]) in slots:
                    raise ValueError("Um dos andares já aparece no map_metadata")
        if not TRAINER_FAMILY.fullmatch(path):
            continue
        for line in blob.decode("utf-8-sig").splitlines():
            head = SECTION.fullmatch(line)
            if not head:
                continue
            parts = next(csv.reader(io.StringIO(head[1]), skipinitialspace=True), [])
            if len(parts) not in (2, 3):
                continue
            normalized = (parts[0].strip().upper(), parts[1].strip().casefold())
            if not any(normalized == key[:2] for key in keys):
                continue
            if len(parts) == 2 or not parts[2].strip().isdecimal() or int(parts[2].strip()) == 0:
                raise ValueError("Treinador do farol em conflito com cadastro anterior")
    lines = ["# Equipes autorais dos quatro andares intermediários do Farol de Olivine."]
    for kind, name, team in TRAINERS.values():
        lines.extend([f"[{kind},{name}]", "LoseText = A escada está livre."])
        lines.extend(f"Pokemon = {mon},{lv}" for mon, lv in team)
        lines.append("")
    return {PBS_TRAINERS: ("\n".join(lines) + "\n").encode("utf-8")}


def _reroute(room, name, before, after_page):
    """Retarget only the two known backward-compatible lot22 stairs."""
    matches = [event for event in _attrs(room)["@events"].values()
               if text(event.attrs.get("@name")) == name]
    if len(matches) != 1:
        raise ValueError("Escada anterior do farol ausente ou duplicada: " + name)
    pages = matches[0].attrs["@pages"]
    if len(pages) != 1:
        raise ValueError("A escada anterior não é a página simples da base")
    props = pages[0].attrs
    ops = props["@list"]
    if (props.get("@trigger") != after_page.attrs.get("@trigger") or len(ops) != 2
            or ops[0].attrs.get("@code") != 201 or ops[0].attrs.get("@parameters", [])[:5] != before
            or ops[1].attrs.get("@code") != 0):
        raise ValueError("A escada antes existente mudou; preserve seus eventos")
    matches[0].attrs["@pages"] = [after_page]


def build(*, lighthouse: dict, floor_bindings: dict[str, int], trainer_sprites: dict[int, str],
          approved_character_names: frozenset[str], approved_trainer_front_types: frozenset[str],
          registered_types: frozenset[str], registered_species: frozenset[str]) -> dict:
    """Compose all six floors by calling the existing two-room source builder.

    'lighthouse' is base.build's original keyword dict, with approved exterior
    points, exactly the two old bindings, templates, resources and effective PBS.
    The four additional approved IDs stay symbolic until this explicit call.
    """
    if set(floor_bindings) != set(FLOORS.values()) or set(trainer_sprites) != set(FLOORS):
        raise ValueError("São necessários quatro símbolos e quatro sprites de treinador")
    old = base.build(**lighthouse)
    ids = old["logical_ids"]
    city_id, fmid, amid = PINNED[OLIVINE][1], ids[base.FOYER], ids[base.LANTERN]
    if old["ready"] is not False or ids.get(OLIVINE) != city_id or set(old["maps"]) != {city_id, fmid, amid}:
        raise ValueError("Use a base autoral de Olivine sem instalação")
    middle = {floor: floor_bindings[role] for floor, role in FLOORS.items()}
    slots = set(middle.values())
    if (len(slots) != 4 or slots & set(old["maps"]) or slots & lighthouse["occupied_ids"] or slots & PROTECTED
            or any(type(mid) is not int or not 1 <= mid <= 999 for mid in slots)):
        raise ValueError("Cada andar intermediário precisa de reserva própria livre e autorizada")
    for sprite in trainer_sprites.values():
        if not isinstance(sprite, str) or ART_NAME.fullmatch(sprite) is None or sprite not in approved_character_names:
            raise ValueError("Cada treinador do farol exige sprite nativo aprovado")
    if not {kind for kind, _, _ in TRAINERS.values()} <= approved_trainer_front_types:
        raise ValueError("Todos os retratos nativos de batalha precisam de revisão e aprovação")
    pbs = lighthouse["effective_pbs"]
    if len({path.casefold() for path in pbs}) != len(pbs):
        raise ValueError("PBS efetivo ambíguo")
    extras = _trainer_pbs(pbs, slots, registered_types, registered_species)
    template, material, floor, wall = (lighthouse[key] for key in ("template", "room_tileset", "floor", "wall"))
    _material(template, material, floor, wall)

    maps = old["maps"].copy()
    # Replace only the stairs that previously jumped directly to the lantern
    # in the two-room slice. All guide, Jasmine, patient, diary and city event
    # objects already present are kept, as are both exterior entry and exit.
    _reroute(maps[fmid], base.PREFIX + "UP", [0, amid, *base._point(base.LANTERN, "I"), 8],
             _warp(middle[2], _point(2, "I"), 8))
    _reroute(maps[amid], base.PREFIX + "DOWN", [0, fmid, *base._point(base.FOYER, "U"), 2],
             _warp(middle[5], _point(5, "P"), 2))
    labels = old["labels"].copy()
    parents = old["room_parent_ids"].copy()
    parents[amid] = middle[5]
    for level, mid in middle.items():
        room = _room(template, level, floor, wall)
        if level == 2:
            prev_id, prev_point = fmid, base._point(base.FOYER, "U")
        else:
            prev_id, prev_point = middle[level - 1], _point(level - 1, "P")
        if level == 5:
            next_id, next_point = amid, base._point(base.LANTERN, "I")
        else:
            next_id, next_point = middle[level + 1], _point(level + 1, "I")
        x, y = next_point
        add_event(room, f"{PREFIX}{level}_DOWN", _point(level, "D"), _warp(prev_id, prev_point, 2))
        add_event(room, f"{PREFIX}{level}_UP", _point(level, "U"), event_page(
            script=f"BlueJohtoLighthouseClimb.ascend({mid},{level},{next_id},{x},{y})", touch=True))
        add_event(room, f"{PREFIX}{level}_TRAINER", _point(level, "T"), event_page(
            script=f"BlueJohtoLighthouseClimb.battle({mid},{level})", sprite=trainer_sprites[level]))
        maps[mid] = room
        labels[mid] = f"Farol de Olivine - {level}º andar"
        parents[mid] = prev_id
    extras[PBS_META] = "".join(
        f"[{mid:03d}]\nName = {labels[mid]}\nSnapEdges = true\nBicycle = false\n\n"
        for level, mid in sorted(middle.items())).encode("utf-8")
    return {**old, "maps": maps, "logical_ids": {**ids, **floor_bindings},
            "labels": labels, "room_parent_ids": parents, "files": {**old["files"], **extras},
            "runtime": (*old["runtime"], "JohtoLighthouseClimb.rb"),
            "required_trainer_keys": tuple((kind, name, 0) for kind, name, _ in TRAINERS.values()),
            "required_native_front_types": tuple(sorted({kind for kind, _, _ in TRAINERS.values()})),
            "ready": False}
