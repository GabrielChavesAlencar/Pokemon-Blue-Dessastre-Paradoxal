"""Original Coumarine gym passage, trellis paths and Ramos's canopy."""
from pathlib import Path

from build_johto_events import command, event_page, ruby
from kalos_opening_terrain import INDOOR, OUTDOOR, Terrain
from kalos_shalour_tower import STARTER_PARTIES
from pbs import catalogue

RUNTIME = "KalosCoumarineGym.rb"
PBS_NAMES = ("PBS/trainer_types_kalos_coumarine_gym.txt", "PBS/trainers_kalos_coumarine_gym.txt")
LABELS = {"GINASIO_COUMARINE": "Ginasio de Coumarine - Trilhas da Trelica",
          "COUMARINE_COPA": "Ginasio de Coumarine - Copa"}
META_LABELS = {"GINASIO_COUMARINE": ("Ginásio de Coumarine · Trilhas da Treliça", False),
               "COUMARINE_COPA": ("Ginásio de Coumarine · Copa", True)}
EDGES = (("COUMARINE_ALTA", "GINASIO_COUMARINE"), ("GINASIO_COUMARINE", "COUMARINE_COPA"))
GATES = {EDGES[0]: ("gym", "actual Coumarine rival victory"),
         EDGES[1]: ("canopy", "two independent trellis latches")}
RIVALS = (("BLUE_KALOS_COUMARINE_RIVAL_M", "Calem", "Treinador", "Male", "male", 0),
          ("BLUE_KALOS_COUMARINE_RIVAL_F", "Serena", "Treinadora", "Female", "female", 1))
TYPES = {"BLUE_KALOS_COUMARINE_RANGER_M": ("Guarda-florestal", "Male", 80),
         "BLUE_KALOS_COUMARINE_RANGER_F": ("Guarda-florestal", "Female", 80),
         "BLUE_KALOS_RAMOS_LEADER": ("Líder", "Male", 160)}
RANGERS = (
    ("BLUE_KALOS_COUMARINE_RANGER_M", "Chaise", (("SIMISAGE", 32, "male"),)),
    ("BLUE_KALOS_COUMARINE_RANGER_M", "Maurice", (("FERROSEED", 29, "male"), ("LOMBRE", 29, "male"),
                                                  ("CARNIVINE", 29, "male"))),
    ("BLUE_KALOS_COUMARINE_RANGER_F", "Brooke", (("ROSELIA", 30, "female"), ("WORMADAM", 30, "female"))),
    ("BLUE_KALOS_COUMARINE_RANGER_F", "Twiggy", (("GLOOM", 29, "female"), ("EXEGGUTOR", 31, "female"))),
)
RAMOS = (("JUMPLUFF", 30, "CHLOROPHYLL", "GRASSKNOT,ACROBATICS,LEECHSEED"),
         ("WEEPINBELL", 31, "CHLOROPHYLL", "GRASSKNOT,ACID,POISONPOWDER,GASTROACID"),
         ("GOGOAT", 34, "SAPSIPPER", "GRASSKNOT,BULLDOZE,TAKEDOWN"))
RIVAL_SHARED = (("MEOWSTIC", 31, "KEENEYE", "PSYBEAM,FAKEOUT,DISARMINGVOICE,LIGHTSCREEN"),
                ("ABSOL", 31, "SUPERLUCK", "SLASH,BITE,QUICKATTACK"))
ACTIONS = {
    "COUMARINE_ALTA": ((2101, (27, 10), "KALOS_COUMARINE_RIVAL", "rival"),),
    "GINASIO_COUMARINE": (
        (2101, (14, 20), "KALOS_RAMOS_GUIDE", "guide"),
        (2102, (7, 15), "KALOS_RAMOS_CHAISE", "ranger(:chaise)"),
        (2103, (22, 15), "KALOS_RAMOS_MAURICE", "ranger(:maurice)"),
        (2104, (8, 6), "KALOS_RAMOS_BROOKE", "ranger(:brooke)"),
        (2105, (20, 6), "KALOS_RAMOS_TWIGGY", "ranger(:twiggy)"),
        (2106, (6, 4), "KALOS_RAMOS_WEST_LATCH", "latch(:west)"),
        (2107, (23, 4), "KALOS_RAMOS_EAST_LATCH", "latch(:east)"),
    ),
    "COUMARINE_COPA": ((2101, (12, 5), "KALOS_LEADER_RAMOS", "ramos"),),
}


def layouts(previous):
    upper = previous["COUMARINE_ALTA"]
    upper["links"]["GINASIO_COUMARINE"] = {"trigger": [28, 8], "standing": [28, 9], "event": 3}
    upper["local_tile_slots"][8][28] = (385, 1993)
    upper["local_tile_slots"][9][28] = OUTDOOR["path"]
    upper["landmarks"].pop("ginasio_futuro", None)
    upper["landmarks"]["ginasio_ramos"] = (28, 8)

    gym = Terrain(29, 24, indoor=True)
    gym.fill(1, 1, 27, 22, "wall")
    for rect in ((12, 16, 16, 22), (5, 15, 23, 17), (5, 4, 9, 16),
                 (19, 4, 24, 16), (8, 9, 20, 11), (7, 6, 21, 8),
                 (13, 2, 15, 8), (12, 10, 15, 13)):
        gym.fill(*rect, INDOOR["floor"])
    gym.port("COUMARINE_ALTA", 14, 23, 14, 22)
    gym.port("COUMARINE_COPA", 14, 2, 14, 3)
    gym.links["COUMARINE_ALTA"]["event"] = 1
    gym.links["COUMARINE_COPA"]["event"] = 2
    gym.landmarks.update(travo_oeste=(6, 4), travo_leste=(23, 4))

    canopy = Terrain(25, 17)
    for rect in ((10, 8, 14, 16), (6, 7, 18, 11), (9, 4, 15, 8)):
        canopy.path(*rect)
    for rect in ((2, 3, 5, 11), (19, 3, 22, 11), (3, 12, 9, 14), (15, 12, 21, 14),
                 (7, 2, 17, 3)):
        canopy.fill(*rect, "wall")
    canopy.port("GINASIO_COUMARINE", 12, 16, 12, 15)
    canopy.landmarks["ramos"] = (12, 5)
    return {"GINASIO_COUMARINE": gym.layout(), "COUMARINE_COPA": canopy.layout()}


def gate(page, key):
    original = page.attrs["@list"]
    transfer = original[0]
    transfer.attrs["@indent"] = 1
    blocked = command(355, f"BlueKalosCoumarineGym.{key}_blocked".encode("ascii"))
    blocked.attrs["@indent"] = 1
    true_end, false_end = command(0), command(0)
    true_end.attrs["@indent"] = false_end.attrs["@indent"] = 1
    page.attrs["@list"] = [
        command(111, 12, f"BlueKalosCoumarineGym.{key}_open?".encode("ascii")),
        transfer, true_end, command(411), blocked, false_end, command(412), original[1],
    ]


def bind(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    filled = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    filled |= {tuple(port[k]) for port in ports for k in ("trigger", "standing")}
    rows = ACTIONS.get(area, ())
    points = {point for _, point, _, _ in rows}
    if filled & points or not points <= walkable or len(rows) != len(points):
        raise ValueError(f"Interação ocupa portal/parede em Coumarine: {area}")
    result = []
    for number, (x, y), name, script in rows:
        adjacent = {(x-1, y), (x+1, y), (x, y-1), (x, y+1)}
        if number in events or not adjacent & (walkable - points - filled):
            raise ValueError(f"Interação inacessível em Coumarine: {name}")
        events[number] = ruby("RPG::Event", id=number, name=name.encode("ascii"), x=x, y=y,
                              pages=[event_page(script=f"BlueKalosCoumarineGym.{script}", sprite=marker)])
        result.append({"event": number, "tile": (x, y), "name": name})
    return result


def fragments(base):
    types = dict(TYPES)
    for kind, _, title, gender, _, _ in RIVALS:
        types[kind] = (title, gender, 100)
    if types.keys() & catalogue(base, "trainer_types"):
        raise ValueError("Tipos do ginásio/rival de Coumarine já instalados.")
    parties = [RIVAL_SHARED + ((mon, 33, ability, moves),) for mon, ability, moves in STARTER_PARTIES]
    specialized = RAMOS + tuple(mon for party in parties for mon in party)
    species = {mon for mon, *_ in specialized} | {mon for _, _, party in RANGERS for mon, _, _ in party}
    moves = {move for *_, combo in specialized for move in combo.split(",")}
    abilities = {ability for _, _, ability, _ in specialized}
    missing = {"pokemon": species - catalogue(base, "pokemon"),
               "moves": moves - catalogue(base, "moves"),
               "abilities": abilities - catalogue(base, "abilities")}
    if any(missing.values()):
        raise ValueError(f"Catálogos de Coumarine incompletos: { {k: sorted(v) for k, v in missing.items() if v} }")
    type_lines, trainer_lines = [], []
    for kind, (title, gender, money) in types.items():
        type_lines.extend((f"[{kind}]", f"Name = {title}", f"Gender = {gender}", f"BaseMoney = {money}", ""))
    for kind, name, party in RANGERS:
        trainer_lines.extend((f"[{kind},{name},0]", "LoseText = Boa caminhada!"))
        for mon, level, gender in party:
            trainer_lines.extend((f"Pokemon = {mon},{level}", f"    Gender = {gender}"))
        trainer_lines.append("")
    for kind, name, _, _, gender, form in RIVALS:
        for version, party in enumerate(parties):
            trainer_lines.extend((f"[{kind},{name},{version}]", "LoseText = Até a próxima!"))
            for mon, level, ability, combo in party:
                trainer_lines.append(f"Pokemon = {mon},{level}")
                if mon == "MEOWSTIC":
                    trainer_lines.extend((f"    Form = {form}", f"    Gender = {gender}"))
                else:
                    trainer_lines.append("    Gender = male")
                trainer_lines.extend((f"    Ability = {ability}", f"    Moves = {combo}"))
            trainer_lines.append("")
    trainer_lines.extend(("[BLUE_KALOS_RAMOS_LEADER,Ramos,0]", "LoseText = Sua equipe floresceu!"))
    for mon, level, ability, combo in RAMOS:
        trainer_lines.extend((f"Pokemon = {mon},{level}", "    Gender = male",
                              f"    Ability = {ability}", f"    Moves = {combo}"))
    return {PBS_NAMES[0]: ("\n".join(type_lines) + "\n").encode(),
            PBS_NAMES[1]: ("\n".join(trainer_lines) + "\n").encode(),
            RUNTIME: Path(__file__).with_name(RUNTIME).read_bytes()}
