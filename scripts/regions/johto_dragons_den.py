"""Original Dragon's Den, with optional reviewed native Waterfall geometry."""
from __future__ import annotations

import re
import struct
from copy import deepcopy

from build_johto_events import event_page
from johto_authored_well import ART_NAME, PROTECTED, _material, _warp
from johto_blackthorn_approach import CITY
from johto_blackthorn_gym import GYM, PREFIX as GYM_PREFIX
from johto_ecruteak_composition import META_HEADER, META_PATTERN
from johto_jasmine_residence import _map_event
from johto_olivine_services import Material
from johto_opening import add_event
from johto_route44_ice_mouth import _ensure_geometry, _reject_native_shortcuts
from server.ruby_marshal import RubyData, RubyObject
from stage import table_values

FOYER = "JOHTO_DRAGONS_DEN_ENTRANCE"
LAKE = "JOHTO_DRAGONS_DEN_MAIN"
SHRINE = "JOHTO_DRAGON_SHRINE"
ROLES = (FOYER, LAKE, SHRINE)
PREFIX = "JH_J16_DRAGONS_DEN_"
META = "PBS/map_metadata_johto_dragons_den.txt"
LAND = ((7, 10, 8), (3, 12, 8), (7, 9, 8))
EXIT = ((7, 11), (3, 13), (7, 10))
GATES = ((7, 2), (19, 8))
WHIRL = (11, 9)
FALL_ENTRY = (14, 8)
FALL_CREST = (14, 4)
TM = re.compile(r"TM[A-Z0-9_]{1,35}")


def _room(i, material, dry_tags, water, waterfall):
    if not isinstance(material, Material):
        raise ValueError("Materiais nativos dos três mapas são obrigatórios")
    _material(material.template, material.tileset, material.floor, material.wall)
    _, tags = table_values(material.tileset.attrs["@terrain_tags"].data, 1)
    _, passages = table_values(material.tileset.attrs["@passages"].data, 1)
    _, priorities = table_values(material.tileset.attrs["@priorities"].data, 1)
    if material.floor >= len(tags) or tags[material.floor] not in dry_tags:
        raise ValueError("Piso seco real é necessário nos três interiores")
    w, h = ((15, 13), (23, 16), (15, 12))[i]
    floor = {(x, y): material.floor for x in range(2, w - 2) for y in range(2, h - 1)}
    if i == 1:
        def tile(chip, accepted):
            if (type(chip) is not int or not 0 < chip < min(len(tags), len(priorities), len(passages))
                    or tags[chip] not in accepted or priorities[chip] != 0 or (passages[chip] & 15) != 15):
                raise ValueError("Use os tiles nativos do lago e da cachoeira, fechados ao passo comum")
            return chip
        water = tile(water, {6, 7})
        floor = {(x, y): material.floor for x in (*range(2, 5), *range(17, 21)) for y in range(8, 14)}
        floor.update({(x, 9): water for x in range(5, 17)})
        if waterfall is not None:
            shaft, crest = tile(waterfall[0], {8}), tile(waterfall[1], {9})
            floor[FALL_ENTRY] = water
            for y in range(5, 8):
                floor[14, y] = shaft
            floor[FALL_CREST] = crest
            floor[14, 3] = water
            floor[14, 2] = floor[15, 2] = material.floor
    else:
        for p in ((4, 4), (10, 4), (4, 7), (10, 7)):
            floor.pop(p, None)
    all_tiles = [floor.get((x, y), material.wall) for y in range(h) for x in range(w)] + [0] * (w * h * 2)
    data = struct.pack("<5I", 3, w, h, 3, len(all_tiles)) + struct.pack(f"<{len(all_tiles)}H", *all_tiles)
    room = deepcopy(material.template)
    room.attrs.update({"@width": w, "@height": h, "@data": RubyData("Table", data),
                       "@events": {}, "@encounter_list": [], "@encounter_step": 30,
                       "@autoplay_bgm": False, "@autoplay_bgs": False})
    for field in ("@bgm", "@bgs"):
        audio = room.attrs.get(field)
        if isinstance(audio, RubyObject) and audio.name == "RPG::AudioFile":
            audio.attrs["@name"] = b""
    return room


def _show_on(page, letter=b"A"):
    page.attrs["@condition"].attrs.update({"@self_switch_valid": True, "@self_switch_ch": letter})
    return page


def build(*, gym: dict, existing_city_entry, city_walk: tuple, dry_tags: frozenset[int], native_tilesets: list,
          reserved: dict[str, int], approved: dict[str, int], effective_maps: dict[int, object],
          effective_pbs: dict[str, bytes], materials: dict[str, Material], sprites: dict[str, str],
          approved_sprites: frozenset[str], water, waterfall: tuple[int, int] | None,
          whirlpool_hm: str, native_items: dict[str, tuple[str, str]], tm: str) -> dict:
    if (gym.get("ready") is not False or gym.get("no_dragons_den") is not True
            or gym.get("no_rising_or_field_moves") is not True
            or gym["pending_registration"]["method"] != "BlueJohtoClairGym.register"):
        raise ValueError("O acesso depende do ginásio autoral de Clair")
    if set(reserved) != set(ROLES) or reserved != approved or set(materials) != set(ROLES):
        raise ValueError("Use somente os três símbolos oficiais e reservas já autorizadas")
    city = gym["logical_ids"][CITY]
    mids = [reserved[key] for key in ROLES]
    if (len(set(mids)) != 3 or any(type(j) is not int or not 1 <= j <= 999 or j in PROTECTED
            or j in effective_maps or j in gym["maps"] for j in mids)):
        raise ValueError("Não atribua ou substitua MapIDs")
    if (not dry_tags or set(dry_tags) & {6, 7, 8, 9, 12} or any(type(t) is not int or t < 0 for t in dry_tags)
            or waterfall is not None and (not isinstance(waterfall, tuple) or len(waterfall) != 2)):
        raise ValueError("Separe solo seco, água, coluna e crista da cachoeira")
    if (set(sprites) != {"whirlpool", "master", "clair"} or
            any(not isinstance(s, str) or not ART_NAME.fullmatch(s) or s not in approved_sprites
                for s in sprites.values())):
        raise ValueError("Sprites nativos do redemoinho, Mestre e Clair exigem autorização")
    if (whirlpool_hm not in ("HM06", "HMWHIRLPOOL") or native_items.get(whirlpool_hm) != ("HM", "WHIRLPOOL")
            or not isinstance(tm, str) or not TM.fullmatch(tm) or native_items.get(tm) != ("TM", "DRAGONPULSE")
            or sum(native_items.get(key) == ("HM", "WHIRLPOOL") for key in ("HM06", "HMWHIRLPOOL")) != 1):
        raise ValueError("Use uma HM Whirlpool inequívoca e TM real de Dragon Pulse")
    maps = {**effective_maps, **gym["maps"]}
    door = _map_event(maps[city], GYM_PREFIX + "ENTER").attrs
    old_id, old_at = gym["pending_registration"]["door"]
    if door["@id"] != old_id or [door["@x"], door["@y"]] != old_at or not city_walk:
        raise ValueError("Preserve a porta do ginásio e a via pública já revisada")
    _ensure_geometry(maps[city], native_tilesets, dry_tags, city_walk, (existing_city_entry,))
    _reject_native_shortcuts(effective_pbs, maps, set(mids), {city})
    for path, blob in effective_pbs.items():
        if path.casefold() == META.casefold():
            raise ValueError("Não substitua metadados já escritos")
        if META_PATTERN.fullmatch(path):
            for row in blob.decode("utf-8-sig").splitlines():
                mark = META_HEADER.fullmatch(row)
                if mark and int(mark[1]) in mids:
                    raise ValueError("Já existe metadado nesses MapIDs")
    output = {city: deepcopy(maps[city])}
    output.update({mid: _room(i, materials[ROLES[i]], dry_tags, water, waterfall) for i, mid in enumerate(mids)})
    foyer, lake, shrine = mids
    starts = ((city, existing_city_entry.trigger),
              (foyer, GATES[0]), (lake, GATES[1]))
    backs = ((city, existing_city_entry.landing, existing_city_entry.facing),
             (foyer, (7, 3), 2), (lake, (19, 9), 2))
    gates = []
    for i, (origin, pos) in enumerate(starts):
        dest = mids[i]
        entry = add_event(output[origin], PREFIX + f"GO{i}", pos, event_page(
            script=f"BlueJohtoDragonsDen.enter({i})", touch=True))
        gates.append([origin, entry.attrs["@id"], list(pos), [dest, *LAND[i]]])
        a, b, c = backs[i]
        add_event(output[dest], PREFIX + f"BACK{i}", EXIT[i], _warp(a, b, c))
    block = add_event(output[lake], PREFIX + "WHIRL", WHIRL, event_page(
        script="BlueJohtoDragonsDen.whirlpool", sprite=sprites["whirlpool"]))
    block.attrs["@pages"].append(_show_on(event_page(script="nil", touch=True)))
    add_event(output[lake], PREFIX + "SAFE_SHORE", (19, 13), _warp(lake, LAND[1][:2], 8))
    if waterfall is not None:
        add_event(output[lake], PREFIX + "SAFE_CREST", (15, 2), _warp(lake, LAND[1][:2], 8))
    master = add_event(output[shrine], PREFIX + "MASTER", (7, 3), event_page(
        script="BlueJohtoDragonsDen.trial", sprite=sprites["master"]))
    clair = add_event(output[shrine], PREFIX + "CLAIR", (10, 5), event_page(script="nil", touch=True))
    clair.attrs["@pages"].append(_show_on(event_page(script="BlueJohtoDragonsDen.reward", sprite=sprites["clair"])))
    labels = ("Dragon's Den - Entrada", "Dragon's Den - Lago", "Santuário do Mestre Dragão")
    meta = "".join(f"[{mid:03d}]\nName = {label}\nSnapEdges = true\nBicycle = false\n\n"
                   for mid, label in zip(mids, labels)).encode("utf-8")
    return {"maps": output, "files": {META: meta}, "logical_ids": {CITY: city, **dict(zip(ROLES, mids))},
            "room_parent_ids": {foyer: city, lake: foyer, shrine: lake},
            "runtime": ("JohtoClairGym.rb", "JohtoDragonsDen.rb", "JohtoDragonsDenWaterfall.rb"),
            "pending_registration": {"method": "BlueJohtoDragonsDen.register", "gates": gates,
                                     "actors": [block.attrs["@id"], master.attrs["@id"], clair.attrs["@id"]],
                                     "whirlpool_hm": whirlpool_hm, "tm": tm},
            "pending_waterfall_registration": None if waterfall is None else
            {"method": "BlueJohtoDragonsDenWaterfall.register", "lake": lake},
            "no_wings_or_lugia": True, "waterfall_effect_staged": waterfall is not None, "ready": False}
