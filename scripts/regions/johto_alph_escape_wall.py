"""Local Escape Rope inscription and side chamber; no item handler or Hall change."""
from __future__ import annotations

import struct
from copy import deepcopy

from build_johto_events import command, event_page
from johto_authored_well import ART_NAME, PROTECTED, _material, _warp
from johto_ecruteak_composition import META_HEADER, META_PATTERN
from johto_national_park import _attrs, _floor
from johto_olivine_services import Material
from johto_opening import add_event
from johto_route42_surf import _graph, _surface
from johto_route44_ice_mouth import _reject_native_shortcuts
from johto_ruins_alph_kabuto import BACK, CONSOLE, FOYER, KABUTO, LAND, PADS, PREFIX
from johto_whirl_island_guard import _event, _exact_transfer
from server.ruby_marshal import RubyData, RubyObject, text
from stage import table_values

ROLE = "JOHTO_RUINS_OF_ALPH_KABUTO_HIDDEN_ROOM"
META = "PBS/map_metadata_johto_alph_escape_wall.txt"
WALL = (11, 5)  # Original Kabuto chamber geometry, not cartridge coordinates.
STAND = (11, 6)
LANDED = (5, 7)
DOOR_BACK = (5, 8)
TABLET = (5, 3)
NAME = "JH_J19_ALPH_ESCAPE_WALL"


def _new_room(mat, dry):
    if not isinstance(mat, Material):
        raise ValueError("A sala secreta precisa de material nativo autorizado")
    _material(mat.template, mat.tileset, mat.floor, mat.wall)
    _, tags = table_values(mat.tileset.attrs["@terrain_tags"].data, 1)
    if not 0 < mat.floor < len(tags) or tags[mat.floor] not in dry:
        raise ValueError("Toda a sala secreta usa piso seco revisado")
    w, h = 11, 10
    # Original dry walk, including both sides of two masonry pillars.
    floor = {(x, y) for x in range(2, 9) for y in range(2, 9)} - {(3, 5), (7, 5)}
    values = [mat.floor if (x, y) in floor else mat.wall for y in range(h) for x in range(w)]
    cells = values + [0] * (2 * w * h)
    raw = struct.pack("<5I", 3, w, h, 3, len(cells)) + struct.pack(f"<{len(cells)}H", *cells)
    room = deepcopy(mat.template)
    room.attrs.update({"@width": w, "@height": h, "@data": RubyData("Table", raw),
                       "@events": {}, "@encounter_list": [], "@encounter_step": 30,
                       "@autoplay_bgm": False, "@autoplay_bgs": False})
    for field in ("@bgm", "@bgs"):
        audio = room.attrs.get(field)
        if isinstance(audio, RubyObject) and audio.name == "RPG::AudioFile":
            audio.attrs["@name"] = b""
    return room


def build(*, kabuto: dict, existing_maps: dict, effective_pbs: dict[str, bytes], native_tilesets: list,
          approved_binding: dict[str, int], room_binding: dict[str, int], mat: Material,
          dry_tags: frozenset[int], inscription_sprite: str, open_sprite: str,
          approved_sprites: frozenset[str]) -> dict:
    sealed = {"status": "SEALED_PENDING_ALPH_ESCAPE_ROOM_RESERVATION", "ready": False, "maps": {}, "files": {}}
    if not room_binding:
        return sealed
    registration = kabuto.get("pending_registration", {})
    if (kabuto.get("ready") is not False or kabuto.get("no_unown_encounters_or_report") is not True
            or registration.get("method") != "BlueJohtoAlphKabuto.register"):
        raise ValueError("Use a montagem condicional original da câmara de Kabuto, não uma prévia legada")
    if set(room_binding) != {ROLE} or room_binding != approved_binding:
        raise ValueError("A sala lateral exige apenas a identidade simbólica autorizada previamente")
    room_id = room_binding[ROLE]
    maps = {**kabuto["maps"], **existing_maps}
    if type(room_id) is not int or not 1 <= room_id <= 999 or room_id in PROTECTED or room_id in maps:
        raise ValueError("Sem definir número de mapa nem substituir mapa existente")
    if (type(dry_tags) is not frozenset or not dry_tags or dry_tags & {5, 6, 7, 8, 9, 12}
            or any(type(n) is not int or n < 0 for n in dry_tags)
            or inscription_sprite == open_sprite
            or any(type(name) is not str or ART_NAME.fullmatch(name) is None or name not in approved_sprites
                   for name in (inscription_sprite, open_sprite))):
        raise ValueError("Faltam piso seco e duas imagens nativas da parede/abertura previamente aprovadas")
    chamber_id, foyer_id = (kabuto["logical_ids"][k] for k in (KABUTO, FOYER))
    room0 = maps[chamber_id]   # retain any existing separate Hall stage
    if _exact_transfer(room0, PREFIX + "BACK1", (foyer_id, 7, 3, 2)) != BACK[1]:
        raise ValueError("A volta original para o vestíbulo deve permanecer livre")
    for i, xy in enumerate(PADS):
        pad = _event(room0, PREFIX + f"PAD{i}", registration["pads"][i]).attrs
        if (pad["@x"], pad["@y"]) != xy:
            raise ValueError("Não altere o mosaico anterior")
    c = _event(room0, PREFIX + "CONSOLE", registration["console"]).attrs
    if (c["@x"], c["@y"]) != CONSOLE:
        raise ValueError("Não substitua o controle anterior")
    used = set()
    for evt in _attrs(room0)["@events"].values():
        if text(evt.attrs["@name"]).startswith("JH_J19_ALPH_ESCAPE_"):
            raise ValueError("A passagem de ESCAPE já está presente")
        used.add((evt.attrs["@x"], evt.attrs["@y"]))
    for xy in (WALL, STAND, BACK[1], LAND[1][:2]):
        _floor(room0, native_tilesets, xy)
    if used & {WALL, STAND, LAND[1][:2]}:
        raise ValueError("Preserve todos os eventos e vias anteriores")
    floors = _surface(room0, native_tilesets, frozenset(), dry_tags)
    if any(floors.get(p, ("unknown",))[0] != "dry" for p in (WALL, STAND, BACK[1], LAND[1][:2])):
        raise ValueError("O recuo exige piso seco")
    if (STAND not in _graph(floors, LAND[1][:2], {"dry"}, used | {WALL})
            or BACK[1] not in _graph(floors, STAND, {"dry"}, (used | {WALL}) - {BACK[1]})):
        raise ValueError("A passagem opcional não pode cortar a circulação antiga")
    _reject_native_shortcuts(effective_pbs, maps, {room_id}, {chamber_id})
    for name, blob in effective_pbs.items():
        if name.casefold() == META.casefold():
            raise ValueError("Já existe metadado da sala lateral")
        if META_PATTERN.fullmatch(name):
            for line in blob.decode("utf-8-sig").splitlines():
                match = META_HEADER.fullmatch(line)
                if match and int(match[1]) == room_id:
                    raise ValueError("O identificador da sala já tem metadados")
    chamber, room = deepcopy(room0), _new_room(mat, dry_tags)
    wall_page = event_page(script="nil", sprite=inscription_sprite)
    wall = add_event(chamber, NAME, WALL, wall_page)
    wall_call = f"BlueJohtoAlphEscapeWall.interact({chamber_id},{wall.attrs['@id']},{WALL[0]},{WALL[1]},{room_id})"
    wall_page.attrs["@list"][0] = command(355, wall_call.encode("ascii"))
    open_page = event_page(script=wall_call, sprite=open_sprite)
    open_page.attrs["@condition"].attrs.update({"@self_switch_valid": True, "@self_switch_ch": b"A"})
    wall.attrs["@pages"].append(open_page)
    add_event(room, "JH_J19_ALPH_ESCAPE_BACK", DOOR_BACK, _warp(chamber_id, STAND, 2))
    tablet_page = event_page(script="nil", sprite=inscription_sprite)
    tablet = add_event(room, "JH_J19_ALPH_ESCAPE_TABLET", TABLET, tablet_page)
    tablet_page.attrs["@list"][0] = command(355, (
        f"BlueJohtoAlphEscapeWall.inscription({room_id},{tablet.attrs['@id']})"
    ).encode("ascii"))
    meta = f"[{room_id:03d}]\nName = Ruínas de Alph - Sala da Inscrição\nSnapEdges = true\nBicycle = false\n\n"
    return {"status": "SOURCE_ONLY_ALPH_ESCAPE_WALL_NOT_INSTALLED", "ready": False,
            "maps": {chamber_id: chamber, room_id: room}, "files": {META: meta.encode("utf-8")},
            "logical_ids": {KABUTO: chamber_id, ROLE: room_id}, "room_parent_ids": {room_id: chamber_id},
            "runtime": ("JohtoAlphKabuto.rb", "JohtoAlphEscapeWall.rb")}
