"""Route 19 and Snowbelle, joined only to the isolated Couriway source."""
from pathlib import Path

from build_johto_events import event_page, ruby
from kalos_opening_terrain import INDOOR, OUTDOOR, Terrain
from pbs import catalogue

RUNTIME = "KalosSnowbelleApproach.rb"
PBS_NAMES = ("PBS/encounters_kalos_snowbelle_approach.txt", "PBS/trainer_types_kalos_snowbelle_approach.txt",
             "PBS/trainers_kalos_snowbelle_approach.txt")
LABELS = {"R19": "Rota 19 - Grande Vale", "SNOWBELLE": "Snowbelle - Praca de Inverno",
          "CENTRO_POKEMON_SNOWBELLE": "Centro Pokemon de Snowbelle"}
META_LABELS = {"R19": ("Rota 19 · Grande Vale", True), "SNOWBELLE": ("Snowbelle · Praça de Inverno", True),
               "CENTRO_POKEMON_SNOWBELLE": ("Centro Pokémon de Snowbelle", False)}
EDGES = (("COURIWAY", "R19"), ("R19", "SNOWBELLE"), ("SNOWBELLE", "CENTRO_POKEMON_SNOWBELLE"))
GRASS_RECTS = {"R19": ((4, 11, 7, 13), (29, 10, 32, 13), (6, 19, 8, 21))}
WATER_RECTS = ((10, 9, 26, 13), (10, 17, 26, 21))
LAND = ((25, "QUAGSIRE", 46, 48), (20, "SLIGGOO", 47, 48), (20, "DRAPION", 46, 48),
        (15, "WEEPINBELL", 46, 47), (10, "HAUNTER", 47, 48), (10, "CARNIVINE", 46, 48))
TYPE = "BLUE_KALOS_R19_RANGER"
TRAINERS = (("Rosa", (("SWALOT", 47), ("QUAGSIRE", 48))), ("Lina", (("SLIGGOO", 47), ("CARNIVINE", 48))))
# Version is the real player's recorded Kalos starter, not the Pokémon in slot 1.
BRIDGE_TYPES = ("BLUE_KALOS_R19_FRIEND_F", "BLUE_KALOS_R19_FRIEND_M")
BRIDGE_TRAINERS = (
    (BRIDGE_TYPES[0], "Shauna", 0, (("DELCATTY", 49), ("GOODRA", 49), ("GRENINJA", 51))),
    (BRIDGE_TYPES[0], "Shauna", 1, (("DELCATTY", 49), ("GOODRA", 49), ("CHESNAUGHT", 51))),
    (BRIDGE_TYPES[0], "Shauna", 2, (("DELCATTY", 49), ("GOODRA", 49), ("DELPHOX", 51))),
    (BRIDGE_TYPES[1], "Tierno", 0, (("TALONFLAME", 48), ("ROSERADE", 49), ("CRAWDAUNT", 52))),
    (BRIDGE_TYPES[1], "Trevor", 0, (("RAICHU", 49), ("AERODACTYL", 49), ("FLORGES", 51))),
)
ACTIONS = {
    "R19": ((4601, (29, 8), "R19_MARSH_SIGN", "marsh"),
            (4602, (31, 15), "R19_RANGER_ROSA", "battle(:rosa)"),
            (4603, (6, 19), "R19_RANGER_LINA", "battle(:lina)"),
            (4604, (17, 16), "R19_BRIDGE_SIGN", "bridge")),
    "SNOWBELLE": ((4601, (28, 12), "SNOWBELLE_SQUARE_SIGN", "square"),
                  (4602, (14, 11), "SNOWBELLE_BULK_UP", "bulk_up"),
                  (4603, (15, 20), "SNOWBELLE_SOUTH_CLOSED", "closed"),
                  (4604, (5, 15), "SNOWBELLE_WEST_CLOSED", "closed")),
    "CENTRO_POKEMON_SNOWBELLE": ((4601, (9, 4), "SNOWBELLE_NURSE", "heal"),
                                (4602, (5, 5), "SNOWBELLE_PC", "pc"),
                                (4603, (14, 5), "SNOWBELLE_MART", "mart")),
}


def water_cells(area):
    return ({(x, y) for a, b, c, d in WATER_RECTS for x in range(a, c + 1) for y in range(b, d + 1)}
            if area == "R19" else set())


def layouts(previous):
    couriway = previous["COURIWAY"]
    couriway["local_tile_slots"][24][16] = OUTDOOR["path"]
    couriway["links"]["R19"] = {"trigger": [16, 24], "standing": [16, 23], "event": 3}
    couriway["landmarks"].pop("fronteira_r19_selada", None)
    couriway["landmarks"]["passagem_r19"] = (16, 24)

    route = Terrain(37, 27)
    route.fill(1, 1, 35, 25, "wall")
    for rc in ((23, 1, 27, 8), (25, 5, 33, 8), (27, 8, 33, 18), (8, 14, 28, 16),
               (1, 14, 9, 18), (4, 10, 8, 14), (5, 17, 9, 22), (27, 17, 31, 21)):
        route.path(*rc)
    route.port("COURIWAY", 25, 0, 25, 1)
    route.port("SNOWBELLE", 0, 16, 1, 16)
    route.links["COURIWAY"]["event"] = 1
    route.links["SNOWBELLE"]["event"] = 2
    route.landmarks.update(passarela=(18, 15), margem_leste=(28, 15), margem_oeste=(8, 15))

    town = Terrain(37, 25)
    for rc in ((24, 11, 35, 16), (10, 11, 28, 17), (8, 10, 14, 15), (4, 13, 11, 16),
               (13, 15, 17, 22), (18, 8, 25, 13), (21, 13, 25, 18)):
        town.path(*rc)
    for rc in ((2, 2, 6, 7), (15, 2, 20, 5), (24, 3, 30, 5), (2, 18, 7, 22),
               (23, 19, 31, 22), (30, 8, 34, 9), (2, 12, 3, 17)):
        town.fill(*rc, "wall")
    town.facade(9, 6, door=True)
    town.facade(20, 5)  # External landmark only; no gym/services disguised as door.
    town.facade(27, 16)
    town.port("R19", 36, 13, 35, 13)
    town.port("CENTRO_POKEMON_SNOWBELLE", 10, 9, 10, 10, facade=True)
    town.links["R19"]["event"] = 1
    town.links["CENTRO_POKEMON_SNOWBELLE"]["event"] = 2
    town.landmarks.update(praca=(16, 14), futuro_r20=(15, 23), futuro_r21=(3, 15))

    clinic = Terrain(19, 12, indoor=True)
    clinic.fill(3, 3, 15, 3, INDOOR["wall"])
    clinic.port("SNOWBELLE", 9, 11, 9, 10)
    return {"R19": route.layout(), "SNOWBELLE": town.layout(), "CENTRO_POKEMON_SNOWBELLE": clinic.layout()}


def bind(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    if area == "COURIWAY":
        sign = events.get(4503)
        if sign is None or sign.attrs["@name"] != b"COURIWAY_SOUTH_POST":
            raise ValueError("Aviso sul de Couriway não encontrado.")
        sign.attrs["@pages"] = [event_page(script="BlueKalosSnowbelleApproach.couriway_post", sprite=marker)]
    taken = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    taken |= {tuple(port[k]) for k in ("trigger", "standing") for port in ports}
    rows = ACTIONS.get(area, ())
    points = {point for _, point, _, _ in rows}
    if taken & points or not points <= walkable or len(points) != len(rows):
        raise ValueError(f"Interação em parede, água ou portal em R19/Snowbelle: {area}")
    out = []
    for number, (x, y), name, callback in rows:
        if number in events or not ({(x-1, y), (x+1, y), (x, y-1), (x, y+1)}
                                    & (walkable - points - taken)):
            raise ValueError(f"Interação inacessível em R19/Snowbelle: {name}")
        events[number] = ruby("RPG::Event", id=number, x=x, y=y, name=name.encode("ascii"),
                              pages=[event_page(script=f"BlueKalosSnowbelleApproach.{callback}", sprite=marker)])
        out.append({"event": number, "tile": (x, y), "name": name})
    return out


def fragments(base, ids):
    if TYPE in catalogue(base, "trainer_types"):
        raise ValueError("Tipo de treinador de R19 já instalado.")
    species = {mon for _, mon, _, _ in LAND} | {mon for _, team in TRAINERS for mon, _ in team}
    missing = species - catalogue(base, "pokemon")
    if missing:
        raise ValueError(f"Espécies de R19 ausentes: {sorted(missing)}")
    types = [f"[{TYPE}]", "Name = Guarda-florestal", "Gender = Female", "BaseMoney = 80", ""]
    trainers = []
    for name, team in TRAINERS:
        trainers.extend((f"[{TYPE},{name},0]", "LoseText = Bom caminho pela passarela."))
        trainers.extend(f"Pokemon = {mon},{level}" for mon, level in team)
        trainers.append("")
    if set(BRIDGE_TYPES) & catalogue(base, "trainer_types"):
        raise ValueError("Tipo de amigo da ponte R19 já instalado.")
    bridge_species = {mon for _, _, _, team in BRIDGE_TRAINERS for mon, _ in team}
    if bridge_species <= catalogue(base, "pokemon"):
        for trainer_type, gender in zip(BRIDGE_TYPES, ("Female", "Male")):
            types.extend((f"[{trainer_type}]", "Name = Treinador de Kalos",
                          f"Gender = {gender}", "BaseMoney = 0", ""))
        for trainer_type, name, version, team in BRIDGE_TRAINERS:
            trainers.extend((f"[{trainer_type},{name},{version}]", "LoseText = Foi uma boa batalha!"))
            trainers.extend(f"Pokemon = {mon},{level}" for mon, level in team)
            trainers.append("")
    encounters = [f"[{ids['R19']:03d}]", "Land,24"]
    encounters.extend(f"    {weight},{mon},{lo},{hi}" for weight, mon, lo, hi in LAND)
    files = {path: ("\n".join(lines) + "\n").encode()
             for path, lines in zip(PBS_NAMES, (encounters, types, trainers))}
    files[RUNTIME] = Path(__file__).with_name(RUNTIME).read_bytes()
    return files
