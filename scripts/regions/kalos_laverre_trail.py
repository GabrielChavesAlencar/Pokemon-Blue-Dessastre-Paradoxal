"""Original Route 14 wetlands and a bounded first entrance to Laverre."""
from pathlib import Path

from build_johto_events import command, event_page, ruby
from kalos_opening_terrain import OUTDOOR, Terrain
from pbs import catalogue

RUNTIME = "KalosLaverreTrail.rb"
PBS_NAMES = ("PBS/encounters_kalos_laverre_trail.txt", "PBS/trainer_types_kalos_laverre_trail.txt",
             "PBS/trainers_kalos_laverre_trail.txt")
LABELS = {"R14": "Rota 14 - Trilha de Laverre", "LAVERRE_ENTRADA": "Laverre - Entrada Sul"}
META_LABELS = {"R14": ("Rota 14 · Trilha de Laverre", True), "LAVERRE_ENTRADA": ("Laverre · Entrada Sul", True)}
EDGES = (("LUMIOSE_NORTE", "R14"), ("R14", "LAVERRE_ENTRADA"))
GATE = EDGES[0]
PONDS = ((5, 12, 10, 17), (21, 16, 28, 20), (24, 4, 31, 9))
GRASS_RECTS = {"R14": ((13, 20, 17, 22), (15, 9, 17, 11), (20, 6, 22, 8))}
GRASS = ((20, "WEEPINBELL", 31, 32), (5, "HAUNTER", 31, 31), (10, "QUAGSIRE", 30, 30),
         (20, "SKORUPI", 30, 31), (15, "CARNIVINE", 30, 32), (10, "KARRABLAST", 30, 30),
         (10, "SHELMET", 30, 30), (10, "GOOMY", 30, 30))
SURF = ((50, "QUAGSIRE", 30, 30), (35, "STUNFISK", 30, 32), (15, "GOOMY", 31, 31))
RODS = (("OldRod", ((100, "POLIWAG", 15, 15),)),
        ("GoodRod", ((65, "BARBOACH", 25, 25), (35, "POLIWHIRL", 35, 35))))
RIVAL_TYPES = (("BLUE_KALOS_R14_RIVAL_M", "Calem", "Male", 0),
               ("BLUE_KALOS_R14_RIVAL_F", "Serena", "Female", 1))
RIVAL_STARTERS = ("DELPHOX", "GRENINJA", "CHESNAUGHT")
RIVAL_SPECIES = {"MEOWSTIC", "ABSOL", *RIVAL_STARTERS}
TYPES = {"BLUE_KALOS_R14_RANGER": ("Guarda-florestal", "Male", 80),
         "BLUE_KALOS_R14_HEX": ("Médium", "Female", 32)}
TRAINERS = (("BLUE_KALOS_R14_RANGER", "Nash", (("GOOMY", 38, "male"),)),
            ("BLUE_KALOS_R14_HEX", "Anina", (("LITWICK", 34, "female"), ("HAUNTER", 34, "female"))))
ACTIONS = {"R14": (
    (3101, (16, 22), "KALOS_R14_TRAIL_SIGN", "trail_sign"),
    (3102, (15, 16), "KALOS_R14_NASH", "battle(:nash)"),
    (3103, (24, 12), "KALOS_R14_ANINA", "battle(:anina)"),
    (3104, (21, 4), "KALOS_R14_HEX_GIFT", "toxic"),
), "LAVERRE_ENTRADA": ((3101, (12, 9), "KALOS_LAVERRE_FRONTIER_SIGN", "frontier"),)}


def water_cells(area):
    return ({(x, y) for left, top, right, bottom in PONDS
             for y in range(top, bottom + 1) for x in range(left, right + 1)}
            if area == "R14" else set())


def layouts(previous):
    north = previous["LUMIOSE_NORTE"]
    tiles = north["local_tile_slots"]
    for y in range(0, 5):
        tiles[y][25] = OUTDOOR["path"]
    for x in range(25, 29):
        tiles[4][x] = OUTDOOR["path"]
    for y in range(4, 12):
        tiles[y][28] = OUTDOOR["path"]
    # R14's distinct approach preserves all four existing street/Prism IDs.
    north["links"]["R14"] = {"trigger": [25, 0], "standing": [25, 1], "event": 5}
    north["landmarks"].pop("r14_selada", None)
    north["landmarks"]["portao_rota14"] = (25, 0)

    marsh = Terrain(37, 29)
    marsh.fill(1, 1, 35, 27, "wall")
    for rect in ((15, 19, 19, 28), (11, 19, 18, 23), (13, 14, 17, 20), (9, 17, 14, 21),
                 (12, 10, 16, 18), (14, 7, 19, 13), (17, 10, 28, 14), (21, 11, 30, 15),
                 (18, 4, 23, 11), (15, 0, 19, 8), (20, 3, 25, 5),
                 (29, 12, 32, 17), (25, 20, 30, 22), (17, 20, 23, 23)):
        marsh.path(*rect)
    # These causeways are explicitly not bridge-tagged tiles; foot access
    # always remains one continuous dry component between both portals.
    marsh.port("LUMIOSE_NORTE", 17, 28, 17, 27)
    marsh.port("LAVERRE_ENTRADA", 17, 0, 17, 1)
    marsh.landmarks.update(passarela=(15, 18), lago_do_norte=(24, 7), caminho_laverre=(17, 1))

    entrance = Terrain(25, 18)
    for rect in ((10, 8, 14, 17), (5, 8, 19, 11), (10, 5, 14, 10)):
        entrance.path(*rect)
    for rect in ((2, 2, 9, 4), (15, 2, 22, 4), (2, 12, 7, 15), (17, 12, 22, 15), (10, 3, 14, 4)):
        entrance.fill(*rect, "wall")
    entrance.facade(4, 4)
    entrance.facade(16, 4)
    entrance.port("R14", 12, 17, 12, 16)
    entrance.landmarks.update(praca_de_chegada=(12, 10), bairro_interno_selado=(12, 4))
    return {"R14": marsh.layout(), "LAVERRE_ENTRADA": entrance.layout()}


def gate(page):
    original = page.attrs["@list"]
    transfer = original[0]
    transfer.attrs["@indent"] = 1
    stopped = command(355, b"BlueKalosLaverreTrail.route_blocked")
    stopped.attrs["@indent"] = 1
    true_end, false_end = command(0), command(0)
    true_end.attrs["@indent"] = false_end.attrs["@indent"] = 1
    page.attrs["@list"] = [command(111, 12, b"BlueKalosLaverreTrail.route_open?"),
                          transfer, true_end, command(411), stopped, false_end, command(412), original[1]]


def bind(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    taken = {(entry.attrs["@x"], entry.attrs["@y"]) for entry in events.values()}
    taken |= {tuple(port[key]) for port in ports for key in ("trigger", "standing")}
    rows = ACTIONS.get(area, ())
    points = {point for _, point, _, _ in rows}
    if taken & points or not points <= walkable or len(rows) != len(points):
        raise ValueError(f"Posição inválida na Trilha de Laverre: {area}")
    result = []
    for number, (x, y), name, callback in rows:
        neighbours = {(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)}
        if number in events or not neighbours & (walkable - points - taken):
            raise ValueError(f"Interação inacessível na Trilha de Laverre: {name}")
        events[number] = ruby("RPG::Event", id=number, x=x, y=y, name=name.encode("ascii"),
                              pages=[event_page(script=f"BlueKalosLaverreTrail.{callback}", sprite=marker)])
        result.append({"event": number, "tile": (x, y), "name": name})
    return result


def fragments(base, ids):
    tables = (("Land", GRASS, 25), ("Water", SURF, 10)) + tuple((name, table, 100) for name, table in RODS)
    species = {mon for _, table, _ in tables for _, mon, _, _ in table}
    species.update(mon for _, _, team in TRAINERS for mon, _, _ in team)
    if missing := species - catalogue(base, "pokemon"):
        raise ValueError(f"Catálogo da Trilha de Laverre incompleto: {sorted(missing)}")
    if (set(TYPES) | {kind for kind, *_ in RIVAL_TYPES}) & catalogue(base, "trainer_types"):
        raise ValueError("Tipos da Trilha de Laverre já instalados.")
    encounters = [f"[{ids['R14']:03d}]"]
    for method, table, frequency in tables:
        encounters.append(f"{method},{frequency}")
        encounters.extend("    " + ",".join(map(str, row)) for row in table)
    types, trainers = [], []
    for kind, (label, gender, amount) in TYPES.items():
        types.extend((f"[{kind}]", f"Name = {label}", f"Gender = {gender}", f"BaseMoney = {amount}", ""))
    for kind, name, team in TRAINERS:
        trainers.extend((f"[{kind},{name},0]", "LoseText = Você conhece bem esta trilha!"))
        for mon, level, gender in team:
            trainers.extend((f"Pokemon = {mon},{level}", f"    Gender = {gender}"))
        trainers.append("")
    if (RIVAL_SPECIES <= catalogue(base, "pokemon")
            and "MEOWSTIC,1" in catalogue(base, "pokemon_forms")):
        for kind, name, gender, form in RIVAL_TYPES:
            types.extend((f"[{kind}]", "Name = Treinador de Kalos", f"Gender = {gender}",
                          "BaseMoney = 0", ""))
            for version, starter in enumerate(RIVAL_STARTERS):
                trainers.extend((f"[{kind},{name},{version}]", "LoseText = Sua equipe cresceu bastante!",
                                 "Pokemon = MEOWSTIC,35", f"    Form = {form}", f"    Gender = {gender}",
                                 "Pokemon = ABSOL,35", f"Pokemon = {starter},37", ""))
    return {PBS_NAMES[0]: ("\n".join(encounters) + "\n").encode(),
            PBS_NAMES[1]: ("\n".join(types) + "\n").encode(),
            PBS_NAMES[2]: ("\n".join(trainers) + "\n").encode(),
            RUNTIME: Path(__file__).with_name(RUNTIME).read_bytes()}
