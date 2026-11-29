"""Independently laid out Shalour circuit and Korrina's final platform."""
from pathlib import Path

from build_johto_events import command, event_page, ruby
from kalos_opening_terrain import INDOOR, OUTDOOR, Terrain
from pbs import catalogue

RUNTIME = "KalosShalourGym.rb"
PBS_NAMES = ("PBS/trainer_types_kalos_shalour.txt", "PBS/trainers_kalos_shalour.txt")
LABELS = {"GINASIO_SHALOUR": "Ginasio de Shalour - Pista",
          "ARENA_SHALOUR": "Ginasio de Shalour - Arena"}
META_LABELS = {"GINASIO_SHALOUR": ("Ginásio de Shalour · Pista", False),
               "ARENA_SHALOUR": ("Ginásio de Shalour · Arena", False)}
EDGES = (("SHALOUR", "GINASIO_SHALOUR"), ("GINASIO_SHALOUR", "ARENA_SHALOUR"))
GATES = {EDGES[0]: ("gym", "actual Tower rival victory"),
         EDGES[1]: ("arena", "four native Shalour Gym trainer victories")}
TYPES = {"BLUE_KALOS_SHALOUR_SKATER_M": ("Patinador", "Male", 32),
         "BLUE_KALOS_SHALOUR_SKATER_F": ("Patinadora", "Female", 32),
         "BLUE_KALOS_SHALOUR_LEADER": ("Líder", "Female", 160)}
TRAINERS = (
    ("BLUE_KALOS_SHALOUR_SKATER_M", "Shun", (("PANCHAM", 27, "male"), ("THROH", 27, "male"),
                                            ("MACHOKE", 27, "male"))),
    ("BLUE_KALOS_SHALOUR_SKATER_M", "Dash", (("HERACROSS", 30, "male"),)),
    ("BLUE_KALOS_SHALOUR_SKATER_F", "Rolanda", (("SAWK", 27, "male"), ("HARIYAMA", 29, "male"))),
    ("BLUE_KALOS_SHALOUR_SKATER_F", "Kate", (("MEDITITE", 28, "female"), ("MIENFOO", 28, "female"))),
)
LEADER_PARTY = (
    ("MIENFOO", 29, "female", "INNERFOCUS", "POWERUPPUNCH,FAKEOUT,DOUBLESLAP"),
    ("MACHOKE", 28, "male", "GUTS", "POWERUPPUNCH,ROCKTOMB,LEER"),
    ("HAWLUCHA", 32, "female", "UNBURDEN", "FLYINGPRESS,HONECLAWS,POWERUPPUNCH"),
)
EVENTS = {
    "SHALOUR": ((1501, (11, 10), "KALOS_SHALOUR_GYM_SIGN", "town_sign"),),
    "GINASIO_SHALOUR": (
        (1501, (14, 20), "KALOS_SHALOUR_CIRCUIT_GUIDE", "guide"),
        (1502, (6, 16), "KALOS_SHALOUR_SHUN", "trainer(:shun)"),
        (1503, (22, 16), "KALOS_SHALOUR_DASH", "trainer(:dash)"),
        (1504, (8, 6), "KALOS_SHALOUR_ROLANDA", "trainer(:rolanda)"),
        (1505, (21, 7), "KALOS_SHALOUR_KATE", "trainer(:kate)"),
    ),
    "ARENA_SHALOUR": ((1501, (9, 4), "KALOS_SHALOUR_KORRINA", "korrina"),),
}


def layouts(previous):
    town = previous["SHALOUR"]
    town["links"]["CENTRO_SHALOUR"]["event"] = 1
    town["links"]["REFLEXOS_SAIDA"]["event"] = 2
    town["links"]["GINASIO_SHALOUR"] = {"trigger": [13, 8], "standing": [13, 9], "event": 3}
    # Only the arena door and approach change; park signs remain elsewhere.
    town["local_tile_slots"][8][13] = (385, 1993)
    town["local_tile_slots"][9][13] = OUTDOOR["path"]
    town["landmarks"]["ginasio"] = (13, 8)

    rink = Terrain(29, 24, indoor=True)
    rink.fill(1, 1, 27, 22, "wall")
    # Walkable east/west loops, two transverse lanes and a short inner inlet.
    # No special rollerskate/rail mechanics are claimed.
    for rect in ((12, 17, 16, 22), (4, 15, 24, 18), (5, 5, 8, 16),
                 (20, 5, 23, 16), (7, 5, 22, 8), (13, 2, 15, 7),
                 (8, 10, 20, 12), (12, 11, 16, 14)):
        rink.fill(*rect, INDOOR["floor"])
    rink.port("SHALOUR", 14, 23, 14, 22)
    rink.port("ARENA_SHALOUR", 14, 2, 14, 3)
    rink.links["SHALOUR"]["event"] = 1
    rink.links["ARENA_SHALOUR"]["event"] = 2
    rink.landmarks.update(circuito_oeste=(7, 11), circuito_leste=(21, 11), placa_ponte=(14, 19))

    arena = Terrain(19, 15, indoor=True)
    arena.fill(1, 1, 17, 13, "wall")
    for rect in ((7, 10, 11, 14), (5, 7, 13, 11), (3, 3, 15, 7)):
        arena.fill(*rect, INDOOR["floor"])
    arena.port("GINASIO_SHALOUR", 9, 14, 9, 13)
    arena.landmarks["plataforma_korrina"] = (9, 4)
    return {"GINASIO_SHALOUR": rink.layout(), "ARENA_SHALOUR": arena.layout()}


def gate(page, key):
    original = page.attrs["@list"]
    transfer = original[0]
    transfer.attrs["@indent"] = 1
    blocked = command(355, f"BlueKalosShalourGym.{key}_blocked".encode("ascii"))
    blocked.attrs["@indent"] = 1
    true_end, false_end = command(0), command(0)
    true_end.attrs["@indent"] = false_end.attrs["@indent"] = 1
    page.attrs["@list"] = [
        command(111, 12, f"BlueKalosShalourGym.{key}_open?".encode("ascii")),
        transfer, true_end, command(411), blocked, false_end, command(412), original[1],
    ]


def bind(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    filled = {(event.attrs["@x"], event.attrs["@y"]) for event in events.values()}
    filled |= {tuple(port[k]) for port in ports for k in ("trigger", "standing")}
    rows = EVENTS.get(area, ())
    positions = {point for _, point, _, _ in rows}
    if filled & positions or not positions <= walkable or len(positions) != len(rows):
        raise ValueError(f"Posições de evento inválidas no Ginásio de Shalour: {area}")
    result = []
    for number, point, sign, method in rows:
        x, y = point
        adjacent = {(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)}
        if number in events or not adjacent & (walkable - filled - positions):
            raise ValueError(f"Interação inacessível no Ginásio de Shalour: {sign}")
        page = event_page(script=f"BlueKalosShalourGym.{method}", sprite=marker)
        events[number] = ruby("RPG::Event", id=number, name=sign.encode("ascii"),
                              x=x, y=y, pages=[page])
        result.append({"event": number, "name": sign, "tile": point})
    return result


def fragments(base):
    if set(TYPES) & catalogue(base, "trainer_types"):
        raise ValueError("Tipos do Ginásio de Shalour já instalados.")
    species = {species for _, _, party in TRAINERS for species, _, _ in party}
    species |= {species for species, *_ in LEADER_PARTY}
    moves = {move for *_, move_set in LEADER_PARTY for move in move_set.split(",")}
    missing_species = species - catalogue(base, "pokemon")
    missing_moves = moves - catalogue(base, "moves")
    missing_abilities = {ability for _, _, _, ability, _ in LEADER_PARTY} - catalogue(base, "abilities")
    if missing_species or missing_moves or missing_abilities:
        raise ValueError(f"Catálogos de Shalour incompletos: espécies {sorted(missing_species)}, "
                         f"golpes {sorted(missing_moves)}, habilidades {sorted(missing_abilities)}")
    types, trainers = [], []
    for kind, (name, gender, money) in TYPES.items():
        types.extend((f"[{kind}]", f"Name = {name}", f"Gender = {gender}", f"BaseMoney = {money}", ""))
    for kind, name, party in TRAINERS:
        trainers.extend((f"[{kind},{name},0]", "LoseText = Ótima batalha!"))
        for species, level, gender in party:
            trainers.extend((f"Pokemon = {species},{level}", f"    Gender = {gender}"))
        trainers.append("")
    trainers.extend(("[BLUE_KALOS_SHALOUR_LEADER,Korrina,0]", "LoseText = Você venceu o desafio da pista!"))
    for species, level, gender, ability, moves in LEADER_PARTY:
        trainers.extend((f"Pokemon = {species},{level}", f"    Gender = {gender}",
                         f"    Ability = {ability}", f"    Moves = {moves}"))
    return {
        PBS_NAMES[0]: ("\n".join(types) + "\n").encode(),
        PBS_NAMES[1]: ("\n".join(trainers) + "\n").encode(),
        RUNTIME: Path(__file__).with_name(RUNTIME).read_bytes(),
    }
