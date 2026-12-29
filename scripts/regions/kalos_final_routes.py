"""Isolated R21/R22 approaches, with a native Waterfall side branch on R22."""
from pathlib import Path
import re
import struct

from build_johto_events import command, event_page, ruby
from kalos_opening_terrain import OUTDOOR, Terrain
from kalos_route12_surf import water_layout
from pbs import catalogue

RUNTIME = "KalosFinalRoutes.rb"
PBS_NAMES = ("PBS/encounters_kalos_final_routes.txt",)
WATERFALL_AREA = "R22"
LABELS = {"R21": "Rota 21 - Trilha dos Marcos", "PORTICO_R21_R22": "Portico das Rotas 21 e 22",
          "R22": "Rota 22 - Margens da Cascata"}
META_LABELS = {"R21": ("Rota 21 · Trilha dos Marcos", True),
               "PORTICO_R21_R22": ("Pórtico das Rotas 21 e 22", True),
               "R22": ("Rota 22 · Margens da Cascata", True)}
EDGES = (("SNOWBELLE", "R21"), ("R21", "PORTICO_R21_R22"), ("PORTICO_R21_R22", "R22"))
INBOUND_GATES = frozenset((EDGES[0], EDGES[-1]))
GRASS_RECTS = {"R21": ((24, 11, 29, 13), (11, 9, 15, 11), (8, 14, 13, 16)),
               "R22": ((5, 14, 10, 16), (14, 17, 18, 19))}
LAND = {
    "R21": ((25, "ALTARIA", 49, 51), (25, "URSARING", 50, 52), (20, "SPINDA", 49, 51),
            (20, "SCYTHER", 50, 52), (10, "SWABLU", 49, 50)),
    "R22": ((25, "BIDOOF", 6, 8), (25, "BUNNELBY", 6, 8), (20, "LITLEO", 6, 9),
            (20, "PSYDUCK", 7, 9), (10, "RIOLU", 6, 8)),
}
POOLS = {(x, y) for x in range(20, 25) for y in (6, 7, 13, 14, 15)}
BODY = {(22, y) for y in range(9, 13)}
CREST = (22, 8)
ASCENT = (22, 12)
UPPER_EXIT = (23, 4)
LOWER_LANDING = (17, 16)
ACTIONS = {
    "SNOWBELLE": ((4901, (6, 14), "FINAL_WATERFALL_HM_GUIDE", "give_waterfall"),),
    "R21": ((4901, (30, 11), "FINAL_R21_EAST_POST", "r21_post"),
            (4902, (11, 5), "FINAL_R21_PORTICO_POST", "portico_post")),
    "PORTICO_R21_R22": ((4901, (11, 4), "FINAL_PORTICO_CLOSED", "sealed_league"),),
    "R22": ((4902, (19, 16), "FINAL_R22_WATERFALL_NOTICE", "waterfall_post"),),
}


def layouts(previous):
    town = previous["SNOWBELLE"]
    for x in range(0, 5):
        town["local_tile_slots"][15][x] = OUTDOOR["path"]
    town["links"]["R21"] = {"trigger": [0, 15], "standing": [1, 15], "event": 5}
    town["landmarks"].pop("futuro_r21", None)
    town["landmarks"]["ligacao_r21"] = (0, 15)

    route = Terrain(35, 23)
    route.fill(1, 1, 33, 21, "wall")
    for rc in ((24, 9, 33, 14), (19, 10, 27, 15), (14, 12, 23, 16),
               (10, 9, 17, 15), (7, 12, 13, 17), (9, 1, 13, 10), (13, 6, 17, 10)):
        route.path(*rc)
    route.port("SNOWBELLE", 34, 11, 33, 11)
    route.port("PORTICO_R21_R22", 11, 0, 11, 1)
    route.links["SNOWBELLE"]["event"] = 1
    route.links["PORTICO_R21_R22"]["event"] = 2

    court = Terrain(23, 17)
    court.fill(1, 1, 21, 15, "wall")
    for rc in ((9, 11, 13, 15), (7, 7, 15, 12), (9, 4, 13, 8), (13, 8, 21, 10)):
        court.path(*rc)
    court.port("R21", 11, 16, 11, 15)
    court.port("R22", 22, 9, 21, 9)
    court.links["R21"]["event"] = 1
    court.links["R22"]["event"] = 2
    court.landmarks["entrada_liga_selada"] = (11, 3)

    r22 = Terrain(33, 25)
    r22.fill(1, 1, 31, 23, "wall")
    for rc in ((1, 12, 14, 17), (11, 14, 19, 18), (14, 16, 26, 21), (24, 17, 29, 18),
               (20, 3, 26, 5)):
        r22.path(*rc)
    # Pools and column stay as solid rock in the authored fail-closed version.
    r22.port("PORTICO_R21_R22", 0, 14, 1, 14)
    r22.landmarks.update(poco_inferior=(22, 13), muro_cascata=ASCENT, retorno_inferior=LOWER_LANDING,
                         borda_santalune_sem_saida=(30, 18))
    return {"R21": route.layout(), "PORTICO_R21_R22": court.layout(), "R22": r22.layout()}


def table_at(raw, tile):
    offset = 20 + 2 * tile
    return struct.unpack_from("<H", raw, offset)[0] if offset + 2 <= len(raw) else None


def waterfall_layout(spec, sheet, tilesets, base, read_inside):
    """Use only real installed waterfall/water slots; leave the cliff sealed otherwise."""
    sheet_id, passages, maximum, known, _, tags_obj = sheet
    attrs = tilesets[sheet_id].attrs
    priorities = attrs.get("@priorities")
    if tags_obj is None or priorities is None:
        return spec, sheet, {"status": "SEALED_NO_NATIVE_TERRAIN"}
    tags, priority = tags_obj.data, priorities.data

    def matches(tile, tag):
        mask = table_at(passages, tile)
        return (mask is not None and (mask & 15) == 15 and
                table_at(tags, tile) == tag and table_at(priority, tile) == 0)

    def find(tag):
        candidates = [tile for tile in range(384, maximum) if matches(tile, tag)]
        for i, entry in enumerate(attrs.get("@autotile_names") or (), start=1):
            tile = i * 48
            if i > 7 or not isinstance(entry, bytes) or not matches(tile, tag):
                continue
            name = entry.decode("utf-8", errors="replace")
            if not re.fullmatch(r"[A-Za-z0-9 _-]{1,100}", name):
                continue
            try:
                png = read_inside(base, f"Graphics/Autotiles/{name}.png")
            except (OSError, ValueError):
                continue
            if png.startswith(b"\x89PNG\r\n\x1a\n") and png[12:16] == b"IHDR":
                candidates.append(tile)
        return min(candidates, key=lambda tile: (tile not in known, tile)) if candidates else None

    body, crest = find(8), find(9)
    if body is None or crest is None:
        return spec, sheet, {"status": "SEALED_NO_NATIVE_WATERFALL_TAGS"}
    try:
        pools, new_sheet, pool_info = water_layout(spec, sheet, tilesets, base, read_inside, cells=POOLS)
    except ValueError:
        return spec, sheet, {"status": "SEALED_NO_NATIVE_POOL"}
    rows = [list(row) for row in pools["local_tile_slots"]]
    for x, y in BODY:
        rows[y][x] = (body, 0)
    rows[CREST[1]][CREST[0]] = (crest, 0)
    approved = set(pools.get("approved_autotiles", ())) | {t for t in (body, crest) if t < 384}
    updated = dict(pools, local_tile_slots=rows, approved_autotiles=approved)
    idx, mask, count, used, sha, ntags = new_sheet
    return (updated, (idx, mask, count, used | {body, crest}, sha, ntags),
            {"status": "NATIVE_WATERFALL", "body_terrain_tag": 8, "crest_terrain_tag": 9,
             "body_tile": body, "crest_tile": crest, "pool": pool_info, "safe_return": list(LOWER_LANDING)})


def gate(page):
    old = page.attrs["@list"]
    transfer = old[0]
    transfer.attrs["@indent"] = 1
    blocked = command(355, b"BlueKalosFinalRoutes.blocked")
    blocked.attrs["@indent"] = 1
    yes, no = command(0), command(0)
    yes.attrs["@indent"] = no.attrs["@indent"] = 1
    page.attrs["@list"] = [command(111, 12, b"BlueKalosFinalRoutes.open?"),
                          transfer, yes, command(411), blocked, no, command(412), old[1]]


def bind(obj, area, walkable, ports, marker, map_id, fall):
    events = obj.attrs["@events"]
    if area == "SNOWBELLE":
        sign = events.get(4604)
        if sign is None or sign.attrs["@name"] != b"SNOWBELLE_WEST_CLOSED":
            raise ValueError("Aviso da saída oeste de Snowbelle não encontrado.")
        sign.attrs["@pages"] = [event_page(script="BlueKalosFinalRoutes.west_post", sprite=marker)]
    used = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    used |= {tuple(port[k]) for k in ("trigger", "standing") for port in ports}
    rows = ACTIONS.get(area, ())
    points = {point for _, point, _, _ in rows}
    if used & points or not points <= walkable or len(points) != len(rows):
        raise ValueError(f"Interação em parede ou portal das rotas finais: {area}")
    out = []
    active_fall = area == WATERFALL_AREA and fall and fall.get("status") == "NATIVE_WATERFALL"
    for number, (x, y), name, handler in rows:
        if number in events or not ({(x-1, y), (x+1, y), (x, y-1), (x, y+1)}
                                    & (walkable - points - used)):
            raise ValueError(f"Interação inacessível nas rotas finais: {name}")
        if handler == "waterfall_post":
            handler += "(true)" if active_fall else "(false)"
        events[number] = ruby("RPG::Event", id=number, x=x, y=y, name=name.encode("ascii"),
                              pages=[event_page(script=f"BlueKalosFinalRoutes.{handler}", sprite=marker)])
        out.append({"event": number, "tile": (x, y), "name": name})
    if active_fall:
        occupied = used | points
        if (occupied & {ASCENT, UPPER_EXIT, LOWER_LANDING}
                or not {UPPER_EXIT, LOWER_LANDING} <= walkable or ASCENT in walkable
                or 4901 in events or 4903 in events):
            raise ValueError("A cascata precisa de ponto de subida e retorno seco livres.")
        x, y = ASCENT
        events[4901] = ruby("RPG::Event", id=4901, x=x, y=y, name=b"R22_NATIVE_WATERFALL_BEACON",
                            pages=[event_page(script="BlueKalosFinalRoutes.ascend_here(get_self)", sprite=marker)])
        x, y = UPPER_EXIT
        page = event_page(warp=(map_id, *LOWER_LANDING), touch=True)
        page.attrs["@list"][0].attrs["@parameters"][4] = 2
        events[4903] = ruby("RPG::Event", id=4903, x=x, y=y, name=b"R22_SAFE_UPPER_RETURN", pages=[page])
        out.extend(({"event": 4901, "tile": ASCENT, "name": "R22_NATIVE_WATERFALL_BEACON"},
                    {"event": 4903, "tile": UPPER_EXIT, "name": "R22_SAFE_UPPER_RETURN"}))
    return out


def fragments(base, ids):
    missing = {mon for table in LAND.values() for _, mon, _, _ in table} - catalogue(base, "pokemon")
    if missing:
        raise ValueError(f"Espécies das rotas finais ausentes: {sorted(missing)}")
    lines = []
    for area, table in LAND.items():
        lines.extend((f"[{ids[area]:03d}]", "Land,22"))
        lines.extend(f"    {weight},{mon},{lo},{hi}" for weight, mon, lo, hi in table)
        lines.append("")
    return {PBS_NAMES[0]: ("\n".join(lines) + "\n").encode(),
            RUNTIME: Path(__file__).with_name(RUNTIME).read_bytes()}
