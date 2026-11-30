"""J19.1 dry native retreat + isolated encounter hall after Kabuto.

Pinned factual references: pret/pokeheartgold 1bb969ba758933a0bc319bbf4017ea0a2ffda588
map_headers.h / ENCDATA_D24R0205, gs_enc_data.json D24R0205, and
src/field/encounter_check.c (Kabuto A–J, non-radio choice).
No cartridge map/asset or existing Hall global data is imported.
"""
from __future__ import annotations

import re
import struct
from copy import deepcopy

from build_johto_events import event_page
from johto_authored_well import PROTECTED, _material, _warp
from johto_ecruteak_composition import META_HEADER, META_PATTERN
from johto_jasmine_residence import _map_event
from johto_national_park import Endpoint
from johto_olivine_services import Material
from johto_opening import add_event
from johto_route44_ice_mouth import _ensure_geometry, _reject_native_shortcuts
from johto_ruins_alph_kabuto import BACK, KABUTO, PADS, PREFIX as PUZZLE
from server.ruby_marshal import RubyData, RubyObject
from stage import table_values

ROLE = "JOHTO_RUINS_OF_ALPH_UNDERGROUND_HALL"
PREFIX = "JH_J19_ALPH_UNOWN_"
META = "PBS/map_metadata_johto_alph_unown_hall.txt"
ENCOUNTER = re.compile(r"PBS/encounters(?:_[^/]+)?\.txt", re.I)
ENCOUNTER_HEADER = re.compile(r"^\s*\[(\d+)(?:\s*,\s*\d+)?\]\s*$")
SPRITE = re.compile(r"Graphics/Pokemon/(?:[A-Za-z0-9_ .()-]+/)*[A-Za-z0-9_ .()-]+")
FORMS = "ABCDEFGHIJ"
DOOR = Endpoint((7, 2), (7, 3), 2)
LAND = (7, 10, 8)
RETREAT = ((7, 11), (2, 8), (12, 8))


def _room(mat, dry_tags):
    if not isinstance(mat, Material):
        raise ValueError("O corredor e a sala requerem tilesets autorizados")
    _material(mat.template, mat.tileset, mat.floor, mat.wall)
    _, tags = table_values(mat.tileset.attrs["@terrain_tags"].data, 1)
    if mat.floor >= len(tags) or tags[mat.floor] not in dry_tags:
        raise ValueError("O salão requer chão seco conhecido")
    w, h = 15, 13
    floor = {(x, y) for x in range(2, 13) for y in range(2, 12)} - {
        (4, 3), (10, 3), (4, 5), (10, 5), (5, 7), (9, 7), (5, 9), (9, 9)}
    tiles = [mat.floor if (x, y) in floor else mat.wall for y in range(h) for x in range(w)] + [0] * (w * h * 2)
    raw = struct.pack("<5I", 3, w, h, 3, len(tiles)) + struct.pack(f"<{len(tiles)}H", *tiles)
    room = deepcopy(mat.template)
    room.attrs.update({"@width": w, "@height": h, "@data": RubyData("Table", raw),
                       "@events": {}, "@encounter_list": [], "@encounter_step": 30,
                       "@autoplay_bgm": False, "@autoplay_bgs": False})
    for field in ("@bgm", "@bgs"):
        audio = room.attrs.get(field)
        if isinstance(audio, RubyObject) and audio.name == "RPG::AudioFile":
            audio.attrs["@name"] = b""
    return room


def build(*, kabuto: dict, reserved: dict[str, int], approved: dict[str, int],
          effective_maps: dict[int, object], effective_pbs: dict[str, bytes], native_tilesets: list,
          mat: Material, dry_tags: frozenset[int], native_methods: frozenset[str],
          native_forms: dict[str, tuple[int, tuple[str, ...]]], approved_bitmaps: frozenset[str]) -> dict:
    if (kabuto.get("ready") is not False or kabuto.get("no_unown_encounters_or_report") is not True
            or kabuto["pending_registration"]["method"] != "BlueJohtoAlphKabuto.register"):
        raise ValueError("Use a primeira câmara nativa/autoral de Kabuto")
    if set(reserved) != {ROLE} or reserved != approved:
        raise ValueError("O salão só aceita o símbolo já reservado e aprovado")
    mid = reserved[ROLE]
    all_maps = {**effective_maps, **kabuto["maps"]}
    if type(mid) is not int or not 1 <= mid <= 999 or mid in PROTECTED or mid in all_maps:
        raise ValueError("Nenhum número novo, nenhum reaproveitamento de mapa")
    if "Cave" not in native_methods or set(native_forms) != set(FORMS):
        raise ValueError("Método Cave e formas nativas A–J exigem revisão prévia")
    # For each form: front, back, icon (normal) then front, back, icon (shiny).
    sheets = []
    for index, letter in enumerate(FORMS):
        value = native_forms[letter]
        if (not isinstance(value, tuple) or len(value) != 2 or type(value[0]) is not int or value[0] != index
                or not isinstance(value[1], tuple) or len(value[1]) != 6 or
                any(not isinstance(s, str) or not SPRITE.fullmatch(s) or s not in approved_bitmaps for s in value[1])):
            raise ValueError("Use as seis resoluções gráficas nativas verificadas de cada letra")
        sheets.append(list(value[1]))
    if any(len({row[col] for row in sheets}) != len(FORMS) for col in range(6)):
        raise ValueError("Um recurso genérico não comprova arte distinta de uma forma")
    if not dry_tags or set(dry_tags) & {6, 7, 8, 9, 12} or any(type(t) is not int or t < 0 for t in dry_tags):
        raise ValueError("As saídas devem continuar secas e abertas")
    entry = kabuto["logical_ids"][KABUTO]
    old = all_maps[entry]
    retreat = _map_event(old, PUZZLE + "BACK1").attrs
    if (retreat["@x"], retreat["@y"]) != BACK[1]:
        raise ValueError("Preserve o retorno da câmara original")
    for i, pt in enumerate(PADS):
        e = _map_event(old, PUZZLE + f"PAD{i}").attrs
        if e["@id"] != kabuto["pending_registration"]["pads"][i] or (e["@x"], e["@y"]) != pt:
            raise ValueError("Preserve as quatro peças anteriores")
    _ensure_geometry(old, native_tilesets, dry_tags, ((7, 12),), (DOOR,))
    _reject_native_shortcuts(effective_pbs, all_maps, {mid}, {entry})
    for path, data in effective_pbs.items():
        if path.casefold() == META.casefold():
            raise ValueError("O salão já tem metadado autoral")
        if not META_PATTERN.fullmatch(path) and not ENCOUNTER.fullmatch(path):
            continue
        patt = META_HEADER if META_PATTERN.fullmatch(path) else ENCOUNTER_HEADER
        for line in data.decode("utf-8-sig").splitlines():
            h = patt.fullmatch(line.partition("#")[0].strip())
            if h and int(h[1]) == mid:
                raise ValueError("O salão não deve ter encontro PBS/metadata já instalado")
    room, chamber = _room(mat, dry_tags), deepcopy(old)
    door = add_event(chamber, PREFIX + "OPEN", DOOR.trigger, event_page(
        script="BlueJohtoAlphUnownHall.enter", touch=True))
    for i, at in enumerate(RETREAT):
        add_event(room, PREFIX + f"RETREAT{i}", at, _warp(entry, DOOR.landing, DOOR.facing))
    # No static encounter file. Runtime only registers the native table once
    # the APIs, forms, sprites, approved maps and authored solution are wired.
    info = f"[{mid:03d}]\nName = Ruínas de Alph - Salão dos Unown\nSnapEdges = true\nBicycle = false\n"
    return {"maps": {entry: chamber, mid: room}, "files": {META: info.encode("utf-8")},
            "logical_ids": {KABUTO: entry, ROLE: mid}, "room_parent_ids": {mid: entry},
            "runtime": ("JohtoAlphKabuto.rb", "JohtoAlphUnownHall.rb"),
            "pending_registration": {"method": "BlueJohtoAlphUnownHall.register", "chamber": entry,
                                     "mid": mid, "door": door.attrs["@id"], "glyphs": sheets},
            "unown_base_a_to_j_only": True, "no_report_or_other_forms": True, "ready": False}
