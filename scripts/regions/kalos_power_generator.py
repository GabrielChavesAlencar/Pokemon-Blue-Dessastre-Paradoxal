"""Original generator and command wings, ending at the local grid console."""
from pathlib import Path

from build_johto_events import command, event_page, ruby
from kalos_opening_terrain import INDOOR, Terrain
from pbs import catalogue

RUNTIME = "KalosPowerGenerator.rb"
PBS_NAMES = ("PBS/trainer_types_kalos_power_generator.txt", "PBS/trainers_kalos_power_generator.txt")
LABELS = {"USINA_GERADOR": "Usina Eletrica de Kalos - Galeria do Gerador",
          "USINA_COMANDO": "Usina Eletrica de Kalos - Comando"}
META_LABELS = {"USINA_GERADOR": ("Usina Elétrica de Kalos · Galeria do Gerador", False),
               "USINA_COMANDO": ("Usina Elétrica de Kalos · Comando", False)}
EDGES = (("USINA_CORREDOR", "USINA_GERADOR"), ("USINA_GERADOR", "USINA_COMANDO"))
GATES = {EDGES[0]: ("generator", "native access-wing Flare win"),
         EDGES[1]: ("command", "six native generator-wing Flare wins")}
TYPES = {"BLUE_KALOS_POWER_GEN_M": ("Recruta da Equipe Flare", "Male", 40),
         "BLUE_KALOS_POWER_GEN_F": ("Recruta da Equipe Flare", "Female", 40),
         "BLUE_KALOS_POWER_ADMIN": ("Administrador da Equipe Flare", "Male", 80),
         "BLUE_KALOS_POWER_ALIANA": ("Cientista da Equipe Flare", "Female", 140)}
TRAINERS = (
    ("BLUE_KALOS_POWER_GEN_M", "Recruta", 1, (("MIGHTYENA", 34, "male"),)),
    ("BLUE_KALOS_POWER_GEN_M", "Recruta", 2, (("SCRAGGY", 32, "male"), ("GOLBAT", 32, "male"))),
    ("BLUE_KALOS_POWER_GEN_M", "Recruta", 3, (("GOLBAT", 32, "male"), ("MIGHTYENA", 32, "male"))),
    ("BLUE_KALOS_POWER_GEN_F", "Recruta", 4, (("SWALOT", 34, "female"),)),
    ("BLUE_KALOS_POWER_GEN_F", "Recruta", 5, (("LIEPARD", 31, "female"), ("SWALOT", 33, "female"))),
    ("BLUE_KALOS_POWER_GEN_F", "Recruta", 6, (("CROAGUNK", 31, "female"), ("SCRAGGY", 31, "female"),
                                            ("LIEPARD", 31, "female"))),
    ("BLUE_KALOS_POWER_ADMIN", "Administrador", 0, (("HOUNDOOM", 36, "male"),)),
)
ALIANA_SPECIES = "MIGHTYENA"
ALIANA_MOVES = "ROAR,SWAGGER,ASSURANCE,SCARYFACE"
ACTIONS = {
    "USINA_GERADOR": ((2701, (8, 18), "KALOS_POWER_GENERATOR_1", "battle(:one)"),
                      (2702, (20, 19), "KALOS_POWER_GENERATOR_2", "battle(:two)"),
                      (2703, (25, 15), "KALOS_POWER_GENERATOR_3", "battle(:three)"),
                      (2704, (22, 8), "KALOS_POWER_GENERATOR_4", "battle(:four)"),
                      (2705, (7, 10), "KALOS_POWER_GENERATOR_5", "battle(:five)"),
                      (2706, (10, 5), "KALOS_POWER_GENERATOR_6", "battle(:six)")),
    "USINA_COMANDO": ((2701, (9, 13), "KALOS_POWER_ADMIN", "battle(:admin)"),
                      (2702, (15, 10), "KALOS_POWER_ALIANA", "battle(:aliana)"),
                      (2703, (13, 6), "KALOS_POWER_GRID_CONTROL", "restore_grid")),
}


def layouts(previous):
    wing = previous["USINA_CORREDOR"]
    wing["links"]["USINA_ENTRADA"]["event"] = 1
    wing["links"]["USINA_GERADOR"] = {"trigger": [21, 3], "standing": [21, 4], "event": 2}
    wing["landmarks"].pop("gerador_selado", None)
    wing["landmarks"]["porta_gerador"] = (21, 3)

    generator = Terrain(33, 24, indoor=True)
    generator.fill(1, 1, 31, 22, "wall")
    for rect in ((14, 18, 18, 22), (6, 17, 25, 20), (5, 8, 9, 18),
                 (23, 7, 27, 19), (7, 7, 25, 10), (8, 4, 14, 8),
                 (13, 4, 20, 7), (16, 1, 18, 5), (11, 13, 21, 16),
                 (9, 14, 11, 15), (21, 14, 24, 15)):
        generator.fill(*rect, INDOOR["floor"])
    generator.port("USINA_CORREDOR", 16, 23, 16, 22)
    generator.port("USINA_COMANDO", 17, 1, 17, 2)
    generator.links["USINA_CORREDOR"]["event"] = 1
    generator.links["USINA_COMANDO"]["event"] = 2
    generator.landmarks.update(anel_gerador=(16, 14), porta_comando=(17, 1))

    command_room = Terrain(25, 20, indoor=True)
    command_room.fill(1, 1, 23, 18, "wall")
    for rect in ((10, 14, 15, 18), (7, 12, 18, 14), (8, 9, 18, 13),
                 (10, 6, 16, 10), (11, 5, 15, 7), (4, 10, 8, 12), (17, 7, 20, 10)):
        command_room.fill(*rect, INDOOR["floor"])
    command_room.port("USINA_GERADOR", 12, 19, 12, 18)
    command_room.landmarks["console_rede"] = (13, 6)
    return {"USINA_GERADOR": generator.layout(), "USINA_COMANDO": command_room.layout()}


def gate(page, key):
    original = page.attrs["@list"]
    transfer = original[0]
    transfer.attrs["@indent"] = 1
    stopped = command(355, f"BlueKalosPowerGenerator.{key}_blocked".encode("ascii"))
    stopped.attrs["@indent"] = 1
    true_end, false_end = command(0), command(0)
    true_end.attrs["@indent"] = false_end.attrs["@indent"] = 1
    page.attrs["@list"] = [command(111, 12, f"BlueKalosPowerGenerator.{key}_open?".encode("ascii")),
                          transfer, true_end, command(411), stopped, false_end, command(412), original[1]]


def bind(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    updates = {"USINA_CORREDOR": (2602, b"KALOS_POWER_STATUS_PANEL", "wing_status"),
               "R13_SUL": (2603, b"KALOS_POWER_BLACKOUT_GATE", "road_status")}
    if row := updates.get(area):
        number, expected, script = row
        event = events.get(number)
        if not event or event.attrs["@name"] != expected:
            raise ValueError(f"Evento prévio da crise ausente: {area}")
        event.attrs["@pages"] = [event_page(script=f"BlueKalosPowerGenerator.{script}", sprite=marker)]
    taken = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    taken |= {tuple(port[k]) for port in ports for k in ("trigger", "standing")}
    rows = ACTIONS.get(area, ())
    spots = {point for _, point, _, _ in rows}
    if taken & spots or not spots <= walkable or len(spots) != len(rows):
        raise ValueError(f"Posições inválidas na ala do gerador: {area}")
    result = []
    for number, (x, y), name, callback in rows:
        neighbours = {(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)}
        if number in events or not neighbours & (walkable - taken - spots):
            raise ValueError(f"Interação inacessível: {name}")
        events[number] = ruby("RPG::Event", id=number, x=x, y=y, name=name.encode("ascii"),
                              pages=[event_page(script=f"BlueKalosPowerGenerator.{callback}", sprite=marker)])
        result.append({"event": number, "tile": (x, y), "name": name})
    return result


def fragments(base):
    if set(TYPES) & catalogue(base, "trainer_types"):
        raise ValueError("Tipos da equipe do gerador já instalados.")
    species = {mon for _, _, _, party in TRAINERS for mon, _, _ in party} | {ALIANA_SPECIES}
    missing = {"pokemon": species - catalogue(base, "pokemon"),
               "moves": set(ALIANA_MOVES.split(",")) - catalogue(base, "moves"),
               "abilities": {"INTIMIDATE"} - catalogue(base, "abilities")}
    if any(missing.values()):
        raise ValueError(f"Catálogos de Flare/Aliana incompletos: {missing}")
    types, trainers = [], []
    for key, (name, gender, money) in TYPES.items():
        types.extend((f"[{key}]", f"Name = {name}", f"Gender = {gender}", f"BaseMoney = {money}", ""))
    for kind, name, version, party in TRAINERS:
        trainers.extend((f"[{kind},{name},{version}]", "LoseText = Você chegou longe demais!"))
        for species, level, gender in party:
            trainers.extend((f"Pokemon = {species},{level}", f"    Gender = {gender}"))
        trainers.append("")
    trainers.extend(("[BLUE_KALOS_POWER_ALIANA,Aliana,0]", "LoseText = Isso ainda não acabou.",
                     f"Pokemon = {ALIANA_SPECIES},38", "    Gender = female", "    Ability = INTIMIDATE",
                     f"    Moves = {ALIANA_MOVES}"))
    return {PBS_NAMES[0]: ("\n".join(types) + "\n").encode(),
            PBS_NAMES[1]: ("\n".join(trainers) + "\n").encode(),
            RUNTIME: Path(__file__).with_name(RUNTIME).read_bytes()}
