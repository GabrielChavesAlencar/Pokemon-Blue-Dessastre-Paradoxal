"""Shalour's east exit and a native Surf crossing on an original western Route 12."""
from pathlib import Path
import re
import struct

from build_johto_events import command, event_page, ruby
from kalos_opening_terrain import OUTDOOR, Terrain
from pbs import catalogue

RUNTIME = "KalosRoute12Surf.rb"
PBS_NAMES = ("PBS/encounters_kalos_r12_surf.txt",)
LABELS = {"R12_OESTE": "Rota 12 - Enseada Oeste"}
META_LABELS = {"R12_OESTE": ("Rota 12 · Enseada Oeste", True)}
EDGES = (("SHALOUR", "R12_OESTE"),)
GATE = EDGES[0]
# Ordinary Essentials 21.1 StillWater/Water, no diving, waterfall or jumps.
WATER_TAGS = {6, 7}
WATER_RECTS = ((11, 2, 18, 20), (9, 5, 10, 10), (19, 12, 21, 17))
WATER = ((84, "TENTACOOL", 25, 27), (15, "MANTYKE", 27, 27), (1, "LAPRAS", 27, 27))
GOOD_ROD = ((65, "REMORAID", 25, 25), (35, "CLAMPERL", 25, 25))
EVENTS = {
    "SHALOUR": ((1701, (32, 12), "KALOS_R12_RIVAL_SURF", "give_hm"),),
    "R12_OESTE": (
        (1701, (4, 12), "KALOS_R12_BREEDER", "lapras"),
        (1702, (7, 10), "KALOS_R12_WEST_SHORE", "west_sign"),
        (1703, (25, 12), "KALOS_R12_EAST_SHORE", "east_sign"),
    ),
}


def layouts(previous):
    town = previous["SHALOUR"]
    for x in range(30, 37):
        town["local_tile_slots"][13][x] = OUTDOOR["path"]
    town["links"]["R12_OESTE"] = {"trigger": [36, 13], "standing": [35, 13], "event": 5}
    town["landmarks"].pop("estrada_leste_selada", None)
    town["landmarks"]["entrada_rota12"] = (36, 13)

    route = Terrain(31, 23)
    # Make water a true topological divider. The thin outer strips are rock,
    # with no walk-around or overland portal onto the opposite bank.
    route.fill(1, 1, 29, 21, "wall")
    for rect in ((1, 10, 7, 16), (4, 6, 8, 16), (7, 11, 10, 14),
                 (7, 15, 10, 18), (19, 6, 26, 11), (22, 10, 28, 15),
                 (19, 7, 23, 10), (24, 15, 27, 17)):
        route.path(*rect)
    # The installed tileset supplies exact water art during generation.
    # In source, the route remains independently laid out as rectangles.
    route.port("SHALOUR", 0, 13, 1, 13)
    route.landmarks.update(margem_oeste=(10, 13), margem_leste=(19, 9),
                           costa_leste_sem_saida=(28, 13))
    return {"R12_OESTE": route.layout()}


def water_cells():
    return {(x, y) for left, top, right, bottom in WATER_RECTS
            for y in range(top, bottom + 1) for x in range(left, right + 1)}


def water_layout(spec, sheet, tilesets, base, read_inside, *, cells=None):
    tile_set_id, passage, maximum, used, asset_sha, tags_obj = sheet
    installed = tilesets[tile_set_id].attrs
    priorities_obj = installed.get("@priorities")
    if tags_obj is None or priorities_obj is None:
        raise ValueError("O tileset externo instalado de Kanto não possui tags/tabelas nativas.")
    tags, priorities = tags_obj.data, priorities_obj.data

    def value(raw, index):
        offset = 20 + (2 * index)
        return struct.unpack_from("<H", raw, offset)[0] if offset + 2 <= len(raw) else None

    def native_water(tile):
        mask = value(passage, tile)
        return (value(tags, tile) in WATER_TAGS and value(priorities, tile) == 0
                and mask is not None and (mask & 15) == 15)

    candidates = [tile for tile in range(384, maximum) if native_water(tile)]
    if not candidates:
        # Native RMXP autotiles occupy seven 48-tile groups before slot 384.
        # The first shape fills a connected interior. Require genuine water
        # physics on that exact slot and an existing lake image for the group.
        for i, raw in enumerate(installed.get("@autotile_names") or [], start=1):
            tile = 48 * i
            if i > 7 or not isinstance(raw, bytes) or not native_water(tile):
                continue
            name = raw.decode("utf-8", errors="replace")
            if not re.fullmatch(r"[A-Za-z0-9 _-]{1,100}", name):
                continue
            try:
                png = read_inside(base, f"Graphics/Autotiles/{name}.png")
            except ValueError:
                continue
            if png.startswith(b"\x89PNG\r\n\x1a\n") and png[12:16] == b"IHDR":
                candidates.append(tile)
    if not candidates:
        raise ValueError("Rota 12 requer água nativa (tag 6/7, bloqueada a pé) no mesmo tileset de Kanto.")
    tile = min(candidates, key=lambda n: (n not in used, n))
    rows = [list(row) for row in spec["local_tile_slots"]]
    for x, y in (water_cells() if cells is None else cells):
        rows[y][x] = (tile, 0)
    return (dict(spec, local_tile_slots=rows, approved_autotiles={tile} if tile < 384 else set()),
            (tile_set_id, passage, maximum, used | {tile}, asset_sha, tags_obj),
            {"tile": tile, "terrain_tag": value(tags, tile), "required_native_vehicle": "SURF"})


def mega_literal(mega_required):
    if type(mega_required) is not bool:
        raise ValueError("A composição precisa declarar se a Torre Mestra inteira é obrigatória.")
    return "true" if mega_required else "false"


def gate(page, *, mega_required=True):
    requirement = mega_literal(mega_required)
    original = page.attrs["@list"]
    transfer = original[0]
    transfer.attrs["@indent"] = 1
    blocked = command(355, f"BlueKalosRoute12Surf.route_blocked({requirement})".encode("ascii"))
    blocked.attrs["@indent"] = 1
    true_end, false_end = command(0), command(0)
    true_end.attrs["@indent"] = false_end.attrs["@indent"] = 1
    page.attrs["@list"] = [
        command(111, 12, f"BlueKalosRoute12Surf.route_open?({requirement})".encode("ascii")),
        transfer, true_end, command(411), blocked, false_end, command(412), original[1],
    ]


def bind(obj, area, walkable, ports, marker, *, mega_required=True):
    requirement = mega_literal(mega_required)
    events = obj.attrs["@events"]
    occupied = {(event.attrs["@x"], event.attrs["@y"]) for event in events.values()}
    occupied |= {tuple(port[k]) for port in ports for k in ("trigger", "standing")}
    rows = EVENTS.get(area, ())
    positions = {point for _, point, _, _ in rows}
    if occupied & positions or not positions <= walkable or len(positions) != len(rows):
        raise ValueError(f"Posições inválidas na enseada da Rota 12: {area}")
    result = []
    for number, point, name, callback in rows:
        x, y = point
        neighbours = {(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)}
        if number in events or not neighbours & (walkable - occupied - positions):
            raise ValueError(f"Evento inacessível na enseada da Rota 12: {name}")
        if callback in {"give_hm", "lapras"}:
            callback = f"{callback}({requirement})"
        events[number] = ruby("RPG::Event", id=number, name=name.encode("ascii"), x=x, y=y,
                              pages=[event_page(script=f"BlueKalosRoute12Surf.{callback}", sprite=marker)])
        result.append({"event": number, "tile": point, "name": name})
    return result


def fragments(base, ids, *, good_rod=False):
    required = {species for _, species, _, _ in WATER + (GOOD_ROD if good_rod else ())}
    if missing := required - catalogue(base, "pokemon"):
        raise ValueError(f"Encontros de água da Rota 12 sem espécies: {sorted(missing)}")
    lines = [f"[{ids['R12_OESTE']:03d}]", "Water,10"]
    lines.extend("    " + ",".join(map(str, row)) for row in WATER)
    if good_rod:
        lines.append("GoodRod,100")
        lines.extend("    " + ",".join(map(str, row)) for row in GOOD_ROD)
    return {PBS_NAMES[0]: ("\n".join(lines) + "\n").encode(),
            RUNTIME: Path(__file__).with_name(RUNTIME).read_bytes()}
