"""J18.5 author-owned regional Hall; no Indigo, global Hall or postgame wiring."""
from __future__ import annotations

import struct
from copy import deepcopy

from build_johto_events import event_page
from johto_authored_well import ART_NAME, PROTECTED, _material, _warp
from johto_ecruteak_composition import META_HEADER, META_PATTERN
from johto_elite_series import ACTOR, PREFIX as ELITE, ROLES, UPPER_EXIT
from johto_jasmine_residence import _map_event
from johto_national_park import Endpoint
from johto_olivine_services import Material
from johto_opening import add_event
from johto_route44_ice_mouth import _ensure_geometry, _reject_native_shortcuts
from server.ruby_marshal import RubyData, RubyObject
from stage import table_values

ROLE = "JOHTO_HALL_OF_FAME_ROOM"
PREFIX = "JH_J18_JOHTO_HALL_"
META = "PBS/map_metadata_johto_hall_of_fame.txt"
LANCE = ROLES[-1]
DOOR = Endpoint((8, 2), (8, 3), 2)
LAND = (7, 8, 8)
OUT = (7, 9)
RECORDER = (7, 3)


def _room(mat, dry_tags):
    if not isinstance(mat, Material):
        raise ValueError("Materiais nativos aprovados exigidos")
    _material(mat.template, mat.tileset, mat.floor, mat.wall)
    _, tags = table_values(mat.tileset.attrs["@terrain_tags"].data, 1)
    if mat.floor >= len(tags) or tags[mat.floor] not in dry_tags:
        raise ValueError("O registro e a saída exigem piso seco autorizado")
    w, h = 15, 11
    floor = {(x, y) for x in range(2, 13) for y in range(2, 10)} - {(4, 5), (10, 5), (5, 3), (9, 3)}
    tiles = [mat.floor if (x, y) in floor else mat.wall for y in range(h) for x in range(w)] + [0] * (w * h * 2)
    table = struct.pack("<5I", 3, w, h, 3, len(tiles)) + struct.pack(f"<{len(tiles)}H", *tiles)
    room = deepcopy(mat.template)
    room.attrs.update({"@width": w, "@height": h, "@data": RubyData("Table", table),
                       "@events": {}, "@encounter_list": [], "@encounter_step": 30,
                       "@autoplay_bgm": False, "@autoplay_bgs": False})
    for field in ("@bgm", "@bgs"):
        audio = room.attrs.get(field)
        if isinstance(audio, RubyObject) and audio.name == "RPG::AudioFile":
            audio.attrs["@name"] = b""
    return room


def build(*, series: dict, reservation: dict[str, int], approved: dict[str, int],
          effective_maps: dict[int, object], effective_pbs: dict[str, bytes], native_tilesets: list,
          material: Material, dry_tags: frozenset[int], recorder_sprite: str,
          approved_sprites: frozenset[str]) -> dict:
    if (series.get("ready") is not False or series.get("no_hall_or_indigo") is not True
            or series["pending_registration"]["method"] != "BlueJohtoEliteSeries.register"):
        raise ValueError("Use somente a sala autoral do Lance depois da série verdadeira")
    if set(reservation) != {ROLE} or reservation != approved:
        raise ValueError("Exige uma reserva já autorizada, sem novo número")
    mid = reservation[ROLE]
    lance = series["logical_ids"][LANCE]
    maps = {**effective_maps, **series["maps"]}
    if type(mid) is not int or not 1 <= mid <= 999 or mid in PROTECTED or mid in maps:
        raise ValueError("Não reutilize mapa existente ou faixa Kanto")
    if (not dry_tags or set(dry_tags) & {6, 7, 8, 9, 12} or any(type(t) is not int or t < 0 for t in dry_tags)
            or not isinstance(recorder_sprite, str) or not ART_NAME.fullmatch(recorder_sprite)
            or recorder_sprite not in approved_sprites):
        raise ValueError("Exige solo e ícone do registro autorizados")
    old = maps[lance]
    boss = _map_event(old, ELITE + "Lance").attrs
    old_exit = _map_event(old, ELITE + "RETREAT1").attrs
    if (boss["@id"] != series["pending_registration"]["actors"][-1]
            or (boss["@x"], boss["@y"]) != ACTOR or (old_exit["@x"], old_exit["@y"]) != UPPER_EXIT):
        raise ValueError("Preserve Lance, o corredor e o recuo anterior")
    _ensure_geometry(old, native_tilesets, dry_tags, ((8, 4),), (DOOR,))
    _reject_native_shortcuts(effective_pbs, maps, {mid}, {lance})
    for path, blob in effective_pbs.items():
        if path.casefold() == META.casefold():
            raise ValueError("O registro já tem metadados autorais")
        if META_PATTERN.fullmatch(path):
            for line in blob.decode("utf-8-sig").splitlines():
                h = META_HEADER.fullmatch(line)
                if h and int(h[1]) == mid:
                    raise ValueError("Já existe metadado no MapID revisado")
    source, room = deepcopy(old), _room(material, dry_tags)
    gate = add_event(source, PREFIX + "DOOR", DOOR.trigger, event_page(script="BlueJohtoRegionalHall.enter", touch=True))
    add_event(room, PREFIX + "RETURN", OUT, _warp(lance, DOOR.landing, DOOR.facing))
    machine = add_event(room, PREFIX + "RECORDER", RECORDER, event_page(
        script="BlueJohtoRegionalHall.record", sprite=recorder_sprite))
    return {"maps": {lance: source, mid: room}, "files": {META: (
                f"[{mid:03d}]\nName = Hall da Fama de Johto\nSnapEdges = true\nBicycle = false\n").encode("utf-8")},
            "logical_ids": {LANCE: lance, ROLE: mid}, "room_parent_ids": {mid: lance},
            "runtime": ("JohtoEliteSeries.rb", "JohtoRegionalHall.rb"),
            "pending_registration": {"method": "BlueJohtoRegionalHall.register", "lance": lance, "hall": mid,
                                     "gate": gate.attrs["@id"], "recorder": machine.attrs["@id"]},
            "no_global_hall_or_postgame": True, "ready": False}
