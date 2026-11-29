"""Northern Menhir Trail, Geosenge and the real first Korrina battle."""
from pathlib import Path

from build_johto_events import command, event_page, ruby
from kalos_opening_terrain import INDOOR, OUTDOOR, Terrain
from pbs import catalogue

LABELS = {"GEOSENGE": "Geosenge", "CENTRO_GEOSENGE": "Centro Pokemon de Geosenge",
          "R11": "Rota 11 - Trilha dos Reflexos"}
META_LABELS = {"GEOSENGE": ("Geosenge", True),
               "CENTRO_GEOSENGE": ("Centro Pokémon de Geosenge", False),
               "R11": ("Rota 11 · Trilha dos Reflexos", True)}
EDGES = (("R10", "GEOSENGE"), ("GEOSENGE", "CENTRO_GEOSENGE"), ("GEOSENGE", "R11"))
GATES = {EDGES[0]: ("geo", "three Route 10 Flare wins"),
         EDGES[2]: ("r11", "geosenge_korrina_won")}
RUNTIME = "KalosGeosenge.rb"
PBS_NAMES = ("PBS/trainer_types_kalos_geosenge.txt", "PBS/trainers_kalos_geosenge.txt",
             "PBS/encounters_kalos_geosenge.txt")
TYPES = {
    "BLUE_KALOS_R10_FLARE_M": ("Recruta da Equipe Flare", "Male", 40),
    "BLUE_KALOS_R10_FLARE_F": ("Recruta da Equipe Flare", "Female", 40),
    "BLUE_KALOS_KORRINA_ROUTE": ("Líder", "Female", 160),
    "BLUE_KALOS_R11_PSYCHIC": ("Psíquico", "Male", 56),
    "BLUE_KALOS_R11_FIGHTER": ("Lutadora", "Female", 48),
}
LUCARIO_MOVES = "SWORDSDANCE,POWERUPPUNCH,METALSOUND,FEINT"
TRAINERS = (
    ("BLUE_KALOS_R10_FLARE_M", "Recruta", 1, (("HOUNDOUR", 21, "male"), ("GOLBAT", 23, "male"))),
    ("BLUE_KALOS_R10_FLARE_F", "Recruta", 2, (("ELECTRIKE", 23, "female"), ("CROAGUNK", 21, "female"))),
    ("BLUE_KALOS_R10_FLARE_F", "Recruta", 3, (("GULPIN", 24, "female"),)),
    ("BLUE_KALOS_R11_PSYCHIC", "Emanuel", 0, (("SOLOSIS", 24, "male"), ("SIGILYPH", 24, "male"))),
    ("BLUE_KALOS_R11_FIGHTER", "Gerardine", 0, (("MIENFOO", 28, "female"),)),
)
# Blend paired X/Y exclusives into one ordinary native grass table per route.
GRASS = {
    "R10": ((5, "EEVEE", 19, 21), (10, "SNUBBULL", 21, 21), (5, "HOUNDOUR", 21, 21),
            (5, "ELECTRIKE", 21, 21), (20, "SIGILYPH", 19, 21), (5, "EMOLGA", 19, 20),
            (30, "GOLETT", 19, 21), (20, "HAWLUCHA", 19, 20)),
    "R11": ((8, "NIDORINA", 21, 21), (7, "NIDORINO", 21, 21), (20, "HARIYAMA", 22, 23),
            (20, "STARAVIA", 22, 23), (10, "CHINGLING", 21, 21), (10, "STUNKY", 21, 21),
            (10, "THROH", 22, 23), (10, "SAWK", 22, 23), (5, "DEDENNE", 21, 22)),
}
GRASS_RECTS = {
    "R10": ((13, 3, 16, 4), (18, 6, 20, 7), (17, 21, 24, 23)),
    "R11": ((7, 11, 11, 13), (12, 6, 15, 8), (21, 10, 25, 12)),
}
NPCS = {
    "R10": ((1301, (16, 19), "KALOS_R10_FLARE_1", "battle(:flare_one)"),
            (1302, (13, 11), "KALOS_R10_FLARE_2", "battle(:flare_two)"),
            (1303, (18, 6), "KALOS_R10_FLARE_3", "battle(:flare_three)")),
    "GEOSENGE": ((1301, (9, 5), "KALOS_GEOSENGE_SCOUT", "scout"),
                 (1302, (25, 11), "KALOS_KORRINA_GEOSENGE", "battle(:korrina)")),
    "CENTRO_GEOSENGE": ((1301, (7, 4), "KALOS_GEOSENGE_NURSE", "heal"),),
    "R11": ((1301, (9, 12), "KALOS_R11_EMANUEL", "battle(:emanuel)"),
            (1302, (18, 8), "KALOS_R11_GERARDINE", "battle(:gerardine)"),
            (1303, (24, 9), "KALOS_R11_CAVE_SIGN", "r11_sign")),
}


def layouts(previous):
    menhir = previous["R10"]
    for y in range(0, 5):
        menhir["local_tile_slots"][y][17] = OUTDOOR["path"]
    menhir["links"]["CYLLAGE"]["event"] = 1
    menhir["links"]["GEOSENGE"] = {"trigger": [17, 0], "standing": [17, 1], "event": 2}
    menhir["landmarks"].pop("fronteira_geosenge", None)

    town = Terrain(33, 23)
    town.path(13, 14, 17, 22)
    town.path(5, 10, 32, 14)
    town.path(8, 4, 11, 12)
    town.path(13, 6, 17, 12)
    for rect in ((2, 2, 7, 3), (9, 2, 13, 3), (17, 2, 20, 3), (7, 5, 7, 7),
                 (12, 5, 12, 7), (15, 4, 15, 5), (20, 15, 22, 17)):
        town.fill(*rect, "wall")
    town.facade(14, 5, door=True)
    town.facade(21, 5)
    town.facade(4, 14)
    town.facade(24, 16)
    town.port("R10", 15, 22, 15, 21)
    town.port("CENTRO_GEOSENGE", 15, 8, 15, 9, facade=True)
    town.port("R11", 32, 12, 31, 12)
    town.landmarks.update(monumentos=(10, 3), rochas_noroeste_seladas=(3, 3))

    center = Terrain(15, 11, indoor=True)
    center.fill(3, 3, 11, 3, INDOOR["wall"])
    center.port("GEOSENGE", 7, 10, 7, 9)

    route = Terrain(31, 21)
    for rect in ((0, 13, 10, 15), (7, 10, 12, 15), (8, 8, 16, 11),
                 (12, 6, 18, 10), (17, 7, 22, 10), (20, 9, 26, 12),
                 (23, 8, 28, 11)):
        route.path(*rect)
    for rect in ((3, 5, 6, 7), (6, 7, 7, 9), (12, 2, 14, 4),
                 (18, 3, 21, 5), (25, 3, 29, 5), (28, 6, 29, 7),
                 (13, 13, 22, 16), (2, 17, 9, 18), (27, 13, 29, 17)):
        route.fill(*rect, "wall")
    route.port("GEOSENGE", 0, 14, 1, 14)
    route.landmarks.update(cristais=(25, 5), entrada_reflexos_selada=(29, 9))
    return {"GEOSENGE": town.layout(), "CENTRO_GEOSENGE": center.layout(), "R11": route.layout()}


def gate(page, key):
    original = page.attrs["@list"]
    transfer = original[0]
    transfer.attrs["@indent"] = 1
    blocked = command(355, f"BlueKalosGeosenge.{key}_blocked".encode("ascii"))
    blocked.attrs["@indent"] = 1
    true_end, false_end = command(0), command(0)
    true_end.attrs["@indent"] = false_end.attrs["@indent"] = 1
    page.attrs["@list"] = [
        command(111, 12, f"BlueKalosGeosenge.{key}_open?".encode("ascii")),
        transfer, true_end, command(411), blocked, false_end, command(412), original[1],
    ]


def bind(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    if area == "R10":
        sign = events.get(1003)
        if not sign or sign.attrs["@name"] != b"KALOS_R10_SIGN":
            raise ValueError("Letreiro da Trilha Menir não encontrado.")
        sign.attrs["@pages"] = [event_page(script="BlueKalosGeosenge.menhir_sign", sprite=marker)]
    forbidden = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    forbidden |= {tuple(port[k]) for port in ports for k in ("trigger", "standing")}
    rows = NPCS.get(area, ())
    points = {point for _, point, _, _ in rows}
    if forbidden & points or not points <= walkable or len(points) != len(rows):
        raise ValueError(f"Posições ocupadas em Geosenge/R10/R11: {area}")
    result = []
    for event_id, point, name, method in rows:
        x, y = point
        adjacent = {(x-1,y), (x+1,y), (x,y-1), (x,y+1)}
        if event_id in events or not adjacent & (walkable - forbidden - points):
            raise ValueError(f"Evento inacessível em Geosenge/R10/R11: {name}")
        page = event_page(script=f"BlueKalosGeosenge.{method}", sprite=marker)
        events[event_id] = ruby("RPG::Event", id=event_id, name=name.encode("ascii"),
                                x=x, y=y, pages=[page])
        result.append({"event": event_id, "name": name, "tile": point})
    return result


def fragments(base, ids):
    if set(TYPES) & catalogue(base, "trainer_types"):
        raise ValueError("Tipos de Geosenge já instalados.")
    needed = {p for _, _, _, party in TRAINERS for p, _, _ in party} | {"LUCARIO"}
    needed.update(p for encounter in GRASS.values() for _, p, _, _ in encounter)
    missing = needed - catalogue(base, "pokemon")
    moves = set(LUCARIO_MOVES.split(",")) - catalogue(base, "moves")
    if missing or moves:
        raise ValueError(f"Catálogo Geosenge incompleto: espécies {sorted(missing)}, golpes {sorted(moves)}")
    types = []
    for key, (name, gender, money) in TYPES.items():
        types.extend((f"[{key}]", f"Name = {name}", f"Gender = {gender}", f"BaseMoney = {money}", ""))
    trainers = []
    for kind, name, version, pokemon in TRAINERS:
        trainers.extend((f"[{kind},{name},{version}]", "LoseText = Boa batalha!"))
        for species, level, gender in pokemon:
            trainers.extend((f"Pokemon = {species},{level}", f"    Gender = {gender}"))
        trainers.append("")
    trainers.extend(("[BLUE_KALOS_KORRINA_ROUTE,Korrina,0]", "LoseText = Incrível!"))
    for _ in range(2):
        trainers.extend(("Pokemon = LUCARIO,25", "    Gender = male",
                         "    AbilityIndex = 0", "    Moves = " + LUCARIO_MOVES))
    encounters = []
    for area, table in GRASS.items():
        if sum(weight for weight, *_ in table) != 100:
            raise ValueError(f"Pesos incorretos na rota {area}")
        encounters.extend((f"[{ids[area]:03d}]", "Land,25"))
        encounters.extend("    " + ",".join(map(str, row)) for row in table)
        encounters.append("")
    return {
        PBS_NAMES[0]: ("\n".join(types) + "\n").encode(),
        PBS_NAMES[1]: ("\n".join(trainers) + "\n").encode(),
        PBS_NAMES[2]: ("\n".join(encounters) + "\n").encode(),
        RUNTIME: Path(__file__).with_name(RUNTIME).read_bytes(),
    }
