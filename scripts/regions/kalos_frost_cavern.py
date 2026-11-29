"""Authored Frost Cavern and read-only selection of native Kanto ice tiles."""
from collections import Counter
from pathlib import Path
import re
import struct

from build_johto_events import command, event_page, ruby
from kalos_opening_terrain import INDOOR, OUTDOOR, Terrain
from pbs import catalogue
from server.ruby_marshal import loads

RUNTIME = "KalosFrostCavern.rb"
PBS_NAMES = ("PBS/encounters_kalos_frost_cavern.txt", "PBS/trainer_types_kalos_frost_cavern.txt",
             "PBS/trainers_kalos_frost_cavern.txt")
ICE_AREA = "FROST_GELO"
LABELS = {"FROST_ENTRADA": "Caverna do Gelo - Entrada", ICE_AREA: "Caverna do Gelo - Galeria Gelada",
          "FROST_REFUGIO": "Caverna do Gelo - Refugio"}
META_LABELS = {"FROST_ENTRADA": ("Caverna do Gelo · Entrada", False),
               ICE_AREA: ("Caverna do Gelo · Galeria Gelada", False),
               "FROST_REFUGIO": ("Caverna do Gelo · Refúgio", False)}
EDGES = (("DENDEMILLE", "FROST_ENTRADA"), ("FROST_ENTRADA", ICE_AREA), (ICE_AREA, "FROST_REFUGIO"))
GATE = EDGES[0]
ICE_RECTS = ((6, 11, 6, 15), (8, 10, 16, 10), (17, 5, 17, 9), (18, 4, 23, 4), (17, 12, 17, 15))
ICE_CELLS = {(x, y) for x0, y0, x1, y1 in ICE_RECTS for x in range(x0, x1+1) for y in range(y0, y1+1)}
ACTIONS = {
    "FROST_ENTRADA": ((3801, (8, 12), "FROST_GUIDE", "guide"),
                       (3802, (18, 8), "FROST_HIKER", "battle(:hiker)")),
    ICE_AREA: ((3801, (4, 18), "FROST_ICE_SIGN", "ice_sign"), (3802, (21, 16), "FROST_TM79", "frost_breath")),
    "FROST_REFUGIO": ((3801, (6, 10), "FROST_GRUNT_DOCK", "battle(:guard)"),
                      (3802, (17, 10), "FROST_GRUNT_HALL", "battle(:patrol)"),
                      (3803, (12, 7), "FROST_MABLE", "battle(:mable)"),
                      (3804, (12, 4), "FROST_ABOMASNOW", "abomasnow")),
}
TYPES = {"BLUE_KALOS_FROST_HIKER": ("Mochileiro", "Male", 40),
         "BLUE_KALOS_FROST_GRUNT": ("Recruta Flare", "Female", 40),
         "BLUE_KALOS_FROST_MABLE": ("Cientista Flare", "Female", 140)}
TRAINERS = (("HIKER", "Lino", (("PILOSWINE", 42),)),
            ("GRUNT", "Vigia", (("GOLBAT", 42), ("MANECTRIC", 42))),
            ("GRUNT", "Patrulha", (("MIGHTYENA", 42),)),
            ("MABLE", "Mable", (("HOUNDOOM", 48),)))
CAVE = {
    "FROST_ENTRADA": ((30, "BERGMITE", 38, 40), (25, "CUBCHOO", 38, 40), (20, "PILOSWINE", 39, 41),
                      (15, "CRYOGONAL", 39, 40), (10, "HAUNTER", 38, 40)),
    ICE_AREA: ((30, "BERGMITE", 39, 41), (25, "PILOSWINE", 39, 42), (20, "CUBCHOO", 38, 41),
               (15, "CRYOGONAL", 40, 42), (10, "JYNX", 39, 41)),
}


def cave(width, height, rooms):
    area = Terrain(width, height, indoor=True)
    area.fill(1, 1, width - 2, height - 2, "wall")
    for rc in rooms:
        area.fill(*rc, INDOOR["floor"])
    return area


def layouts(previous):
    town = previous["DENDEMILLE"]
    for y in range(0, 5):
        town["local_tile_slots"][y][20] = OUTDOOR["path"]
    town["links"]["FROST_ENTRADA"] = {"trigger": [20, 0], "standing": [20, 1], "event": 4}
    town["landmarks"].pop("trilha_norte_selada", None)
    town["landmarks"]["trilha_frost_cavern"] = (20, 0)

    entry = cave(27, 21, ((3, 16, 10, 19), (5, 12, 12, 17), (7, 10, 14, 14),
                         (11, 8, 20, 12), (16, 5, 22, 10), (18, 2, 21, 6)))
    entry.port("DENDEMILLE", 6, 20, 6, 19)
    entry.port(ICE_AREA, 20, 2, 20, 3)
    entry.links["DENDEMILLE"]["event"] = 1
    entry.links[ICE_AREA]["event"] = 2

    ice = cave(29, 22, ((3, 16, 10, 20), (5, 9, 7, 10), (17, 10, 18, 11),
                       (16, 3, 17, 4), (24, 3, 25, 5), (16, 16, 22, 17), *ICE_RECTS))
    ice.port("FROST_ENTRADA", 6, 21, 6, 20)
    ice.port("FROST_REFUGIO", 24, 3, 24, 4)
    ice.landmarks.update(curva_baixa=(6, 10), curva_central=(17, 10), curva_alta=(17, 4),
                         ramal_tm=(17, 16))

    chamber = cave(25, 17, ((8, 12, 16, 15), (4, 9, 20, 13), (10, 6, 14, 10),
                           (7, 3, 17, 7), (4, 7, 7, 9), (17, 7, 20, 10)))
    chamber.port(ICE_AREA, 12, 16, 12, 15)
    return {"FROST_ENTRADA": dict(entry.layout(), kanto_map_role="36", automatic_cave_palette=True),
            ICE_AREA: ice.layout(),
            "FROST_REFUGIO": dict(chamber.layout(), kanto_map_role="36", automatic_cave_palette=True)}


def value(raw, tile):
    off = 20 + 2 * tile
    return struct.unpack_from("<H", raw, off)[0] if off + 2 <= len(raw) else None


def ice_layout(spec, base, roles, tilesets, read_inside, read_sheet):
    # Inspect existing Kanto sheets only. No retagging or new art.
    seen = set()
    for role, mid in sorted(roles.items()):
        if type(mid) is not int or not 1 <= mid <= 999:
            continue
        try:
            donor = loads(read_inside(base, f"Data/Map{mid:03d}.rxdata"))
            if donor.name != "RPG::Map":
                continue
            tile_index = donor.attrs["@tileset_id"]
            if tile_index in seen:
                continue
            native = tilesets[tile_index].attrs
            name = native["@tileset_name"].decode("utf-8")
            if not re.fullmatch(r"[A-Za-z0-9 _-]{1,100}", name):
                continue
            tags, priorities = native["@terrain_tags"].data, native["@priorities"].data
            passages = native["@passages"].data
            if not any(tag == 12 for (tag,) in struct.iter_unpack("<H", tags[20:])):
                seen.add(tile_index)
                continue
            for prefix in ("FRLG_Pilot_", "FRLG_Preview_"):
                if name.startswith(prefix):
                    name = name[len(prefix):]
                    break
            updated = dict(spec, kanto_map_role=role, sheet_role=name)
            sheet_id, passage, maximum, known, art_sha, tags_obj = read_sheet(base, roles, tilesets, updated)

            def exact(tile, mask, tag):
                bits = value(passages, tile)
                return bits is not None and (bits & 15) == mask and value(tags, tile) == tag and value(priorities, tile) == 0

            raw_map = donor.attrs["@data"].data
            _, width, height, layers, count = struct.unpack_from("<5i", raw_map)
            if not (width > 0 and height > 0 and layers > 0 and count == width*height*layers
                    and len(raw_map) == 20 + count * 2):
                continue
            lower = Counter(tile for (tile,) in struct.iter_unpack("<H", raw_map[20:20 + width*height*2]))
            available = sorted(known, key=lambda tile: (-lower[tile], tile))
            floor = next((t for t in available if 384 <= t < maximum and exact(t, 0, 0)), None)
            wall = next((t for t in available if 384 <= t < maximum and exact(t, 15, 0)), None)
            if floor is None or wall is None:
                continue
            ice = next((t for t in available if 384 <= t < maximum and exact(t, 0, 12)), None)
            if ice is None:
                for i, n in enumerate(native.get("@autotile_names") or (), start=1):
                    t = 48 * i
                    if i > 7 or not isinstance(n, bytes) or not exact(t, 0, 12):
                        continue
                    label = n.decode("utf-8")
                    if not re.fullmatch(r"[A-Za-z0-9 _-]{1,100}", label):
                        continue
                    png = read_inside(base, f"Graphics/Autotiles/{label}.png")
                    if png.startswith(b"\x89PNG\r\n\x1a\n") and png[12:16] == b"IHDR":
                        ice = t
                        break
            if ice is None:
                # Permit a native tagged tile not painted on this reference
                # only if its existing sheet slot is real and fully passable.
                ice = next((t for t in range(384, maximum) if exact(t, 0, 12)), None)
            if ice is None:
                continue
        except (AttributeError, IndexError, KeyError, OSError, UnicodeError, ValueError, struct.error):
            continue
        rows = [[(ice if (x, y) in ICE_CELLS else floor if tuple(cell) == INDOOR["floor"] else wall, 0)
                 for x, cell in enumerate(row)] for y, row in enumerate(spec["local_tile_slots"])]
        updated = dict(updated, local_tile_slots=rows, approved_autotiles={ice} if ice < 384 else set())
        return (updated, (sheet_id, passage, maximum, known | {ice}, art_sha, tags_obj),
                {"tile": ice, "terrain_tag": 12, "native_slide": True, "cells": len(ICE_CELLS)})
    raise ValueError("Frost Cavern precisa de chão, parede e gelo nativo (tag 12) em um tileset Kanto já instalado.")


def gate(page):
    old = page.attrs["@list"]
    transfer = old[0]
    transfer.attrs["@indent"] = 1
    blocked = command(355, b"BlueKalosFrostCavern.blocked")
    blocked.attrs["@indent"] = 1
    yes, no = command(0), command(0)
    yes.attrs["@indent"] = no.attrs["@indent"] = 1
    page.attrs["@list"] = [command(111, 12, b"BlueKalosFrostCavern.open?"), transfer, yes,
                          command(411), blocked, no, command(412), old[1]]


def bind(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    if area == "DENDEMILLE":
        sign = events.get(3703)
        if sign is None or sign.attrs["@name"] != b"DENDEMILLE_NORTH_WATCH":
            raise ValueError("Posto norte de Dendemille não encontrado.")
        sign.attrs["@pages"] = [event_page(script="BlueKalosFrostCavern.north_post", sprite=marker)]
    taken = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    taken |= {tuple(port[k]) for k in ("trigger", "standing") for port in ports}
    rows = ACTIONS.get(area, ())
    points = {point for _, point, _, _ in rows}
    ice = ICE_CELLS if area == ICE_AREA else set()
    if taken & points or (points | taken) & ice or not points <= walkable or len(points) != len(rows):
        raise ValueError(f"Evento sobre parede, gelo ou portal em Frost Cavern: {area}")
    out = []
    for number, (x, y), name, callback in rows:
        if number in events or not ({(x-1, y), (x+1, y), (x, y-1), (x, y+1)}
                                   & (walkable - points - taken - ice)):
            raise ValueError(f"Evento inacessível em Frost Cavern: {name}")
        events[number] = ruby("RPG::Event", id=number, x=x, y=y, name=name.encode("ascii"),
                              pages=[event_page(script=f"BlueKalosFrostCavern.{callback}", sprite=marker)])
        out.append({"event": number, "tile": (x, y), "name": name})
    return out


def fragments(base, ids):
    if set(TYPES) & catalogue(base, "trainer_types"):
        raise ValueError("Tipos de Frost Cavern já instalados.")
    species = {mon for table in CAVE.values() for _, mon, _, _ in table} | {"ABOMASNOW"}
    species |= {mon for _, _, team in TRAINERS for mon, _ in team}
    missing = species - catalogue(base, "pokemon")
    if missing:
        raise ValueError(f"Espécies de Frost Cavern ausentes: {sorted(missing)}")
    types, trainers, encounters = [], [], []
    for kind, (name, gender, money) in TYPES.items():
        types.extend((f"[{kind}]", f"Name = {name}", f"Gender = {gender}", f"BaseMoney = {money}", ""))
    for kind, name, team in TRAINERS:
        trainers.extend((f"[BLUE_KALOS_FROST_{kind},{name},0]", "LoseText = A passagem é sua."))
        trainers.extend(f"Pokemon = {mon},{level}" for mon, level in team)
        trainers.append("")
    for area, table in CAVE.items():
        encounters.extend((f"[{ids[area]:03d}]", "Cave,14"))
        encounters.extend(f"    {weight},{mon},{lo},{hi}" for weight, mon, lo, hi in table)
        encounters.append("")
    files = {path: ("\n".join(lines) + "\n").encode()
             for path, lines in zip(PBS_NAMES, (encounters, types, trainers))}
    files[RUNTIME] = Path(__file__).with_name(RUNTIME).read_bytes()
    return files
