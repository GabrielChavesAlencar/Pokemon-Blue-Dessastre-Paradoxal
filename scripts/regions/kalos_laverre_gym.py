"""Original four-room Laverre door circuit and Valerie's native battle."""
from pathlib import Path

from build_johto_events import command, event_page, ruby
from kalos_opening_terrain import INDOOR, OUTDOOR, Terrain
from pbs import catalogue

RUNTIME = "KalosLaverreGym.rb"
PBS_NAMES = ("PBS/trainer_types_kalos_laverre_gym.txt", "PBS/trainers_kalos_laverre_gym.txt")
LABELS = {"LAVERRE_GINASIO": "Ginasio de Laverre - Vestibulo",
          "LAVERRE_ALA_OESTE": "Ginasio de Laverre - Ala Oeste",
          "LAVERRE_ALA_LESTE": "Ginasio de Laverre - Ala Leste",
          "LAVERRE_VALERIE": "Ginasio de Laverre - Sala de Valerie"}
META_LABELS = {"LAVERRE_GINASIO": ("Ginásio de Laverre · Vestíbulo", False),
               "LAVERRE_ALA_OESTE": ("Ginásio de Laverre · Ala Oeste", False),
               "LAVERRE_ALA_LESTE": ("Ginásio de Laverre · Ala Leste", False),
               "LAVERRE_VALERIE": ("Ginásio de Laverre · Sala de Valerie", False)}
EDGES = (("LAVERRE_CENTRO", "LAVERRE_GINASIO"), ("LAVERRE_GINASIO", "LAVERRE_ALA_OESTE"),
         ("LAVERRE_GINASIO", "LAVERRE_ALA_LESTE"), ("LAVERRE_ALA_OESTE", "LAVERRE_ALA_LESTE"),
         ("LAVERRE_ALA_LESTE", "LAVERRE_VALERIE"))
GATES = {EDGES[0]: ("gym", "persistent grid and true local Voltage"),
         EDGES[-1]: ("arena", "both door seals and four native challenger wins")}
TYPES = {"BLUE_KALOS_LAVERRE_FURISODE": ("Treinadora de quimono", "Female", 72),
         "BLUE_KALOS_VALERIE_LEADER": ("Líder", "Female", 160)}
TRAINERS = (("Kali", (("DEDENNE", 38), ("AZUMARILL", 38))),
            ("Linnea", (("AROMATISSE", 40),)),
            ("Blossom", (("KLEFKI", 37), ("KIRLIA", 37), ("GRANBULL", 37))),
            ("Katherine", (("SLURPUFF", 40),)))
VALERIE = (("MAWILE", 38, "female", "HYPERCUTTER", "FEINTATTACK,CRUNCH,IRONDEFENSE"),
           ("MRMIME", 39, "female", "SOUNDPROOF", "LIGHTSCREEN,REFLECT,PSYCHIC,DAZZLINGGLEAM"),
           ("SYLVEON", 42, "male", "CUTECHARM", "DAZZLINGGLEAM,QUICKATTACK,SWIFT,CHARM"))
ACTIONS = {
    "LAVERRE_GINASIO": ((3301, (10, 9), "KALOS_FAIRY_GUIDE", "guide"),),
    "LAVERRE_ALA_OESTE": ((3301, (7, 8), "KALOS_FAIRY_BLOSSOM", "battle(:blossom)"),
                         (3302, (14, 7), "KALOS_FAIRY_KALI", "battle(:kali)"),
                         (3303, (5, 5), "KALOS_FAIRY_WEST_SEAL", "seal(:west)")),
    "LAVERRE_ALA_LESTE": ((3301, (7, 8), "KALOS_FAIRY_LINNEA", "battle(:linnea)"),
                         (3302, (14, 7), "KALOS_FAIRY_KATHERINE", "battle(:katherine)"),
                         (3303, (16, 5), "KALOS_FAIRY_EAST_SEAL", "seal(:east)")),
    "LAVERRE_VALERIE": ((3301, (10, 4), "KALOS_FAIRY_VALERIE", "valerie"),),
}


def layouts(previous):
    district = previous["LAVERRE_CENTRO"]
    district["links"]["LAVERRE_GINASIO"] = {"trigger": [17, 5], "standing": [17, 6], "event": 4}
    district["local_tile_slots"][5][17] = (385, 1993)
    for y in range(6, 10):
        district["local_tile_slots"][y][17] = OUTDOOR["path"]
    district["landmarks"].pop("ginasio_selado", None)
    district["landmarks"]["ginasio_valerie"] = (17, 5)

    lobby = Terrain(21, 16, indoor=True)
    lobby.fill(4, 4, 6, 8, INDOOR["wall"])
    lobby.fill(14, 4, 16, 8, INDOOR["wall"])
    lobby.fill(8, 2, 12, 4, INDOOR["wall"])
    lobby.port("LAVERRE_CENTRO", 10, 15, 10, 14)
    lobby.port("LAVERRE_ALA_OESTE", 2, 6, 3, 6)
    lobby.port("LAVERRE_ALA_LESTE", 18, 6, 17, 6)
    # Doors use separate approach tiles, never landing on a new teleport.
    lobby.links["LAVERRE_CENTRO"]["event"] = 1
    lobby.links["LAVERRE_ALA_OESTE"]["event"] = 2
    lobby.links["LAVERRE_ALA_LESTE"]["event"] = 3

    west = Terrain(21, 17, indoor=True)
    west.fill(1, 1, 19, 15, "wall")
    for rect in ((3, 4, 8, 10), (6, 7, 16, 10), (12, 5, 17, 9),
                 (4, 10, 7, 15), (15, 9, 18, 14), (17, 10, 19, 12)):
        west.fill(*rect, INDOOR["floor"])
    west.port("LAVERRE_GINASIO", 5, 16, 5, 15)
    west.port("LAVERRE_ALA_LESTE", 19, 11, 18, 11)
 
    east = Terrain(21, 17, indoor=True)
    east.fill(1, 1, 19, 15, "wall")
    for rect in ((12, 12, 16, 15), (5, 10, 17, 13), (4, 6, 8, 11),
                 (7, 6, 16, 8), (13, 4, 18, 8), (9, 2, 11, 7), (2, 10, 6, 12)):
        east.fill(*rect, INDOOR["floor"])
    east.port("LAVERRE_GINASIO", 14, 16, 14, 15)
    east.port("LAVERRE_ALA_OESTE", 2, 11, 3, 11)
    east.port("LAVERRE_VALERIE", 10, 2, 10, 3)

    arena = Terrain(21, 16, indoor=True)
    arena.fill(1, 1, 19, 14, "wall")
    for rect in ((8, 10, 12, 14), (5, 7, 15, 11), (4, 3, 16, 8)):
        arena.fill(*rect, INDOOR["floor"])
    arena.port("LAVERRE_ALA_LESTE", 10, 15, 10, 14)
    return {"LAVERRE_GINASIO": lobby.layout(), "LAVERRE_ALA_OESTE": west.layout(),
            "LAVERRE_ALA_LESTE": east.layout(), "LAVERRE_VALERIE": arena.layout()}


def gate(page, key):
    original = page.attrs["@list"]
    transfer = original[0]
    transfer.attrs["@indent"] = 1
    blocked = command(355, f"BlueKalosLaverreGym.{key}_blocked".encode("ascii"))
    blocked.attrs["@indent"] = 1
    true_end, false_end = command(0), command(0)
    true_end.attrs["@indent"] = false_end.attrs["@indent"] = 1
    page.attrs["@list"] = [command(111, 12, f"BlueKalosLaverreGym.{key}_open?".encode("ascii")),
                          transfer, true_end, command(411), blocked, false_end, command(412), original[1]]


def bind(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    occupied = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    occupied |= {tuple(port[k]) for port in ports for k in ("trigger", "standing")}
    rows = ACTIONS.get(area, ())
    points = {point for _, point, _, _ in rows}
    if occupied & points or not points <= walkable or len(points) != len(rows):
        raise ValueError(f"Interações ocupam portais ou paredes no Ginásio de Laverre: {area}")
    result = []
    for number, (x, y), name, handler in rows:
        neighbours = {(x-1, y), (x+1, y), (x, y-1), (x, y+1)}
        if number in events or not neighbours & (walkable - points - occupied):
            raise ValueError(f"Interação inacessível em Laverre: {name}")
        events[number] = ruby("RPG::Event", id=number, x=x, y=y, name=name.encode("ascii"),
                              pages=[event_page(script=f"BlueKalosLaverreGym.{handler}", sprite=marker)])
        result.append({"event": number, "tile": (x, y), "name": name})
    return result


def fragments(base):
    if set(TYPES) & catalogue(base, "trainer_types"):
        raise ValueError("Tipos do ginásio de Laverre já instalados.")
    species = {mon for _, team in TRAINERS for mon, _ in team} | {mon for mon, *_ in VALERIE}
    moves = {move for *_, combo in VALERIE for move in combo.split(",")}
    abilities = {ability for _, _, _, ability, _ in VALERIE}
    missing = {"pokemon": species - catalogue(base, "pokemon"), "moves": moves - catalogue(base, "moves"),
               "abilities": abilities - catalogue(base, "abilities")}
    if any(missing.values()):
        raise ValueError(f"Catálogos de Valerie incompletos: {missing}")
    types, trainers = [], []
    for kind, (name, gender, money) in TYPES.items():
        types.extend((f"[{kind}]", f"Name = {name}", f"Gender = {gender}", f"BaseMoney = {money}", ""))
    for name, team in TRAINERS:
        trainers.extend((f"[BLUE_KALOS_LAVERRE_FURISODE,{name},0]", "LoseText = Com licença!"))
        for mon, level in team:
            trainers.extend((f"Pokemon = {mon},{level}", "    Gender = female"))
        trainers.append("")
    trainers.extend(("[BLUE_KALOS_VALERIE_LEADER,Valerie,0]", "LoseText = Que bela batalha!"))
    for mon, level, gender, ability, combo in VALERIE:
        trainers.extend((f"Pokemon = {mon},{level}", f"    Gender = {gender}", f"    Ability = {ability}",
                         f"    Moves = {combo}"))
    return {PBS_NAMES[0]: ("\n".join(types) + "\n").encode(),
            PBS_NAMES[1]: ("\n".join(trainers) + "\n").encode(),
            RUNTIME: Path(__file__).with_name(RUNTIME).read_bytes()}
