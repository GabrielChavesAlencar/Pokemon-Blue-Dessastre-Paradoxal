"""Author the first traversable R15/R16 circuits; later stops stay sealed."""
from pathlib import Path

from build_johto_events import command, event_page, ruby
from kalos_opening_terrain import OUTDOOR, Terrain
from pbs import catalogue

RUNTIME = "KalosAutumnRoutes.rb"
PBS_NAMES = ("PBS/encounters_kalos_autumn_routes.txt", "PBS/trainer_types_kalos_autumn_routes.txt",
             "PBS/trainers_kalos_autumn_routes.txt")
LABELS = {"R15": "Rota 15 - Trilha das Folhas", "R16": "Rota 16 - Caminho Melancolia"}
META_LABELS = {"R15": ("Rota 15 · Trilha das Folhas", True), "R16": ("Rota 16 · Caminho Melancolia", True)}
EDGES = (("LAVERRE_CENTRO", "R15"), ("R15", "R16"))
GATED = frozenset(EDGES)
GRASS_RECTS = {"R15": ((4, 14, 9, 17), (12, 7, 17, 9), (26, 15, 31, 17)),
               "R16": ((17, 4, 21, 6), (8, 13, 13, 15), (11, 17, 16, 19))}
LAND = {
    "R15": ((25, "PUMPKABOO", 35, 36), (20, "PHANTUMP", 35, 36),
            (20, "FOONGUS", 34, 36), (15, "MURKROW", 35, 36), (10, "WATCHOG", 35, 36),
            (10, "PAWNIARD", 36, 37)),
    "R16": ((25, "PUMPKABOO", 35, 37), (20, "PHANTUMP", 35, 36),
            (20, "KLEFKI", 36, 37), (15, "FOONGUS", 35, 37), (10, "MURKROW", 36, 37),
            (10, "FLOATZEL", 36, 37)),
}
TYPES = {"BLUE_KALOS_AUTUMN_RANGER": ("Guarda-florestal", "Male", 80),
         "BLUE_KALOS_AUTUMN_WALKER": ("Caminhante", "Female", 52)}
TRAINERS = (
    ("RANGER", "Silas", (("QUAGSIRE", 38), ("BEARTIC", 39))),
    ("WALKER", "Nara", (("PHANTUMP", 38), ("FLOATZEL", 39))),
)
ACTIONS = {
    "R15": ((3501, (5, 12), "AUTUMN_R15_INFO", "route15_sign"),
            (3502, (12, 12), "AUTUMN_R15_SILAS", "battle(:silas)"),
            (3503, (34, 9), "AUTUMN_R15_FRONTIER", "north_frontier")),
    "R16": ((3501, (20, 3), "AUTUMN_R16_INFO", "route16_sign"),
            (3502, (14, 15), "AUTUMN_R16_NARA", "battle(:nara)"),
            (3503, (3, 14), "AUTUMN_R16_FRONTIER", "west_frontier")),
}


def layouts(previous):
    plaza = previous["LAVERRE_CENTRO"]
    for x in range(28, 35):
        plaza["local_tile_slots"][13][x] = OUTDOOR["path"]
    plaza["links"]["R15"] = {"trigger": [34, 13], "standing": [33, 13], "event": 6}
    plaza["landmarks"].pop("saida_leste_selada", None)
    plaza["landmarks"]["acesso_r15"] = (34, 13)

    r15 = Terrain(37, 27)
    r15.fill(1, 1, 35, 25, "wall")
    for rc in ((1, 11, 6, 15), (4, 12, 12, 18), (10, 10, 19, 14), (12, 6, 18, 11),
               (16, 10, 26, 13), (22, 7, 34, 10), (22, 9, 26, 18), (24, 14, 32, 18),
               (24, 17, 27, 25), (13, 15, 23, 18), (12, 12, 15, 16)):
        r15.path(*rc)
    r15.port("LAVERRE_CENTRO", 0, 13, 1, 13)
    r15.port("R16", 25, 26, 25, 25)
    r15.landmarks.update(fronteira_dendemille_fechada=(35, 9), ramal_sul=(25, 23))

    r16 = Terrain(29, 23)
    r16.fill(1, 1, 27, 21, "wall")
    for rc in ((18, 1, 22, 5), (16, 3, 23, 7), (12, 6, 20, 10), (11, 8, 15, 13),
               (5, 10, 13, 16), (2, 12, 7, 16), (10, 13, 18, 20),
               (15, 16, 22, 20), (19, 12, 23, 17), (16, 11, 21, 13)):
        r16.path(*rc)
    r16.port("R15", 20, 0, 20, 1)
    r16.landmarks.update(fronteira_oeste_fechada=(1, 14), margem=(21, 18))
    return {"R15": r15.layout(), "R16": r16.layout()}


def gate(page):
    original = page.attrs["@list"]
    transfer = original[0]
    transfer.attrs["@indent"] = 1
    blocked = command(355, b"BlueKalosAutumnRoutes.blocked")
    blocked.attrs["@indent"] = 1
    true_end, false_end = command(0), command(0)
    true_end.attrs["@indent"] = false_end.attrs["@indent"] = 1
    page.attrs["@list"] = [command(111, 12, b"BlueKalosAutumnRoutes.open?"), transfer, true_end,
                          command(411), blocked, false_end, command(412), original[1]]


def bind(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    if area == "LAVERRE_CENTRO":
        sign = events.get(3202)
        if sign is None or sign.attrs["@name"] != b"KALOS_LAVERRE_DISTRICT_SIGN":
            raise ValueError("Letreiro de Laverre não encontrado para a saída leste.")
        sign.attrs["@pages"] = [event_page(script="BlueKalosAutumnRoutes.district_sign", sprite=marker)]
    occupied = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    occupied |= {tuple(port[k]) for k in ("trigger", "standing") for port in ports}
    rows = ACTIONS.get(area, ())
    points = {point for _, point, _, _ in rows}
    if occupied & points or not points <= walkable or len(points) != len(rows):
        raise ValueError(f"Interação em parede ou portal no caminho de outono: {area}")
    result = []
    for number, (x, y), name, handler in rows:
        if number in events or not ({(x-1, y), (x+1, y), (x, y-1), (x, y+1)}
                                    & (walkable - points - occupied)):
            raise ValueError(f"Interação inacessível no caminho de outono: {name}")
        events[number] = ruby("RPG::Event", id=number, x=x, y=y, name=name.encode("ascii"),
                              pages=[event_page(script=f"BlueKalosAutumnRoutes.{handler}", sprite=marker)])
        result.append({"event": number, "tile": (x, y), "name": name})
    return result


def fragments(base, ids):
    names = set(TYPES)
    if names & catalogue(base, "trainer_types"):
        raise ValueError("Tipos do caminho de outono já instalados.")
    species = {mon for table in LAND.values() for _, mon, _, _ in table}
    species |= {mon for _, _, team in TRAINERS for mon, _ in team}
    missing = species - catalogue(base, "pokemon")
    if missing:
        raise ValueError(f"Espécies das rotas 15/16 ausentes: {sorted(missing)}")
    encounters, types, trainers = [], [], []
    for area, table in LAND.items():
        encounters.extend((f"[{ids[area]:03d}]", "Land,25"))
        encounters.extend(f"    {weight},{mon},{lo},{hi}" for weight, mon, lo, hi in table)
        encounters.append("")
    for kind, (name, gender, money) in TYPES.items():
        types.extend((f"[{kind}]", f"Name = {name}", f"Gender = {gender}", f"BaseMoney = {money}", ""))
    for kind, name, team in TRAINERS:
        trainers.extend((f"[BLUE_KALOS_AUTUMN_{kind},{name},0]", "LoseText = Boa caminhada!"))
        trainers.extend(f"Pokemon = {mon},{level}" for mon, level in team)
        trainers.append("")
    files = {path: ("\n".join(lines) + "\n").encode()
             for path, lines in zip(PBS_NAMES, (encounters, types, trainers))}
    files[RUNTIME] = Path(__file__).with_name(RUNTIME).read_bytes()
    return files
