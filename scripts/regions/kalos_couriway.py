"""Isolated Route 18/Couriway cluster; no external campaign transfers."""
from pathlib import Path

from build_johto_events import event_page, ruby
from kalos_opening_terrain import INDOOR, Terrain
from pbs import catalogue

RUNTIME = "KalosCouriway.rb"
PBS_NAMES = ("PBS/encounters_kalos_couriway.txt", "PBS/trainer_types_kalos_couriway.txt",
             "PBS/trainers_kalos_couriway.txt")
LABELS = {"R18": "Rota 18 - Vale do Carvao", "COURIWAY": "Couriway - Praca da Estacao",
          "CENTRO_POKEMON_COURIWAY": "Centro Pokemon de Couriway"}
META_LABELS = {"R18": ("Rota 18 · Vale do Carvão", True),
               "COURIWAY": ("Couriway · Praça da Estação", True),
               "CENTRO_POKEMON_COURIWAY": ("Centro Pokémon de Couriway", False)}
EDGES = (("R18", "COURIWAY"), ("COURIWAY", "CENTRO_POKEMON_COURIWAY"))
GRASS_RECTS = {"R18": ((8, 7, 12, 9), (14, 13, 18, 16), (23, 18, 28, 21))}
WATER_RECTS = {"R18": ((30, 3, 33, 15), (30, 16, 33, 22)),
               "COURIWAY": ((25, 13, 29, 20), (24, 19, 29, 22))}
LAND = ((25, "GURDURR", 44, 46), (20, "TORKOAL", 43, 45), (20, "GRAVELER", 44, 46),
        (20, "SANDSLASH", 44, 46), (10, "DURANT", 44, 46), (5, "HEATMOR", 44, 46))
TYPES = {"BLUE_KALOS_R18_HIKER": ("Mochileiro", "Male", 40),
         "BLUE_KALOS_R18_WALKER": ("Caminhante", "Female", 52)}
TRAINERS = (("HIKER", "Davi", (("GRAVELER", 46), ("GURDURR", 47))),
            ("WALKER", "Lia", (("TORKOAL", 46), ("DURANT", 47))))
ACTIONS = {
    "R18": ((4501, (10, 4), "R18_GORGE_SIGN", "route_sign"),
            (4502, (15, 12), "R18_DAVI", "battle(:davi)"),
            (4503, (26, 16), "R18_LIA", "battle(:lia)"),
            (4504, (23, 6), "R18_MINE_CLOSED", "mine")),
    "COURIWAY": ((4501, (25, 8), "COURIWAY_STATION_ATTENDANT", "station"),
                 (4502, (23, 18), "COURIWAY_RIVER_SIGN", "river"),
                 (4503, (16, 20), "COURIWAY_SOUTH_POST", "south_post")),
    "CENTRO_POKEMON_COURIWAY": ((4501, (9, 4), "COURIWAY_NURSE", "heal"),
                               (4502, (5, 5), "COURIWAY_PC", "pc"),
                               (4503, (14, 5), "COURIWAY_MART", "mart")),
}


def water_cells(area):
    return {(x, y) for a, b, c, d in WATER_RECTS.get(area, ())
            for x in range(a, c + 1) for y in range(b, d + 1)}


def layouts():
    route = Terrain(37, 27)
    route.fill(1, 1, 35, 25, "wall")
    for rc in ((10, 1, 14, 8), (7, 6, 14, 10), (10, 9, 19, 13), (14, 11, 21, 17),
               (19, 14, 25, 18), (23, 16, 28, 22), (22, 20, 27, 25),
               (17, 8, 23, 11), (21, 5, 24, 8), (27, 18, 29, 21)):
        route.path(*rc)
    route.port("COURIWAY", 25, 26, 25, 25)
    route.landmarks.update(ancora_futura_anistar=(12, 1), fronteira_anistar_selada=(12, 0),
                           boca_mina_selada=(23, 4), rio_margem_leste=(30, 17))

    town = Terrain(35, 25)
    for rc in ((11, 1, 15, 16), (7, 10, 24, 14), (8, 8, 13, 11), (20, 6, 27, 11),
               (17, 9, 23, 18), (13, 16, 18, 23), (20, 17, 24, 19), (21, 8, 30, 9)):
        town.path(*rc)
    for rc in ((2, 3, 6, 7), (16, 2, 19, 6), (27, 3, 31, 5), (4, 15, 8, 20), (27, 10, 32, 12)):
        town.fill(*rc, "wall")
    town.facade(8, 5, door=True)
    town.port("R18", 13, 0, 13, 1)
    town.port("CENTRO_POKEMON_COURIWAY", 9, 8, 9, 9, facade=True)
    town.links["R18"]["event"] = 1
    town.links["CENTRO_POKEMON_COURIWAY"]["event"] = 2
    town.landmarks.update(plataforma=(25, 8), margem=(23, 18), fronteira_r19_selada=(16, 24),
                          ancora_futura_r19=(16, 23), ferrovia_sem_transferencia=(30, 8))

    clinic = Terrain(19, 12, indoor=True)
    clinic.fill(3, 3, 15, 3, INDOOR["wall"])
    clinic.port("COURIWAY", 9, 11, 9, 10)
    return {"R18": route.layout(), "COURIWAY": town.layout(), "CENTRO_POKEMON_COURIWAY": clinic.layout()}


def bind(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    taken = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    taken |= {tuple(port[k]) for k in ("trigger", "standing") for port in ports}
    rows = ACTIONS.get(area, ())
    points = {point for _, point, _, _ in rows}
    if taken & points or not points <= walkable or len(points) != len(rows):
        raise ValueError(f"Interação em parede, água ou portal em R18/Couriway: {area}")
    out = []
    for number, (x, y), name, callback in rows:
        if number in events or not ({(x-1, y), (x+1, y), (x, y-1), (x, y+1)}
                                    & (walkable - points - taken)):
            raise ValueError(f"Interação inacessível em R18/Couriway: {name}")
        events[number] = ruby("RPG::Event", id=number, x=x, y=y, name=name.encode("ascii"),
                              pages=[event_page(script=f"BlueKalosCouriway.{callback}", sprite=marker)])
        out.append({"event": number, "tile": (x, y), "name": name})
    return out


def fragments(base, ids):
    if set(TYPES) & catalogue(base, "trainer_types"):
        raise ValueError("Tipos de R18 já instalados.")
    species = {mon for _, mon, _, _ in LAND} | {mon for _, _, team in TRAINERS for mon, _ in team}
    missing = species - catalogue(base, "pokemon")
    if missing:
        raise ValueError(f"Espécies de R18 ausentes: {sorted(missing)}")
    encounters = [f"[{ids['R18']:03d}]", "Land,24"]
    encounters.extend(f"    {weight},{mon},{lo},{hi}" for weight, mon, lo, hi in LAND)
    types, trainers = [], []
    for kind, (name, gender, money) in TYPES.items():
        types.extend((f"[{kind}]", f"Name = {name}", f"Gender = {gender}", f"BaseMoney = {money}", ""))
    for kind, name, team in TRAINERS:
        trainers.extend((f"[BLUE_KALOS_R18_{kind},{name},0]", "LoseText = Pode seguir pelo vale."))
        trainers.extend(f"Pokemon = {mon},{level}" for mon, level in team)
        trainers.append("")
    files = {path: ("\n".join(lines) + "\n").encode()
             for path, lines in zip(PBS_NAMES, (encounters, types, trainers))}
    files[RUNTIME] = Path(__file__).with_name(RUNTIME).read_bytes()
    return files
