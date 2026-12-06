"""Original Prism Tower foyer, four quiz stations and Clemont's arena."""
from pathlib import Path

from build_johto_events import command, event_page, ruby
from kalos_opening_terrain import INDOOR, Terrain
from pbs import catalogue

RUNTIME = "KalosPrismTower.rb"
PBS_NAMES = ("PBS/trainer_types_kalos_prism.txt", "PBS/trainers_kalos_prism.txt")
LABELS = {"TORRE_PRISMA_ENTRADA": "Torre Prisma - Recepcao",
          "TORRE_PRISMA_QUIZ": "Torre Prisma - Estacoes do Quiz",
          "TORRE_PRISMA_ARENA": "Torre Prisma - Arena de Clemont"}
META_LABELS = {"TORRE_PRISMA_ENTRADA": ("Torre Prisma · Recepção", False),
               "TORRE_PRISMA_QUIZ": ("Torre Prisma · Estações do Quiz", False),
               "TORRE_PRISMA_ARENA": ("Torre Prisma · Arena de Clemont", False)}
EDGES = (("LUMIOSE_NORTE", "TORRE_PRISMA_ENTRADA"),
         ("TORRE_PRISMA_ENTRADA", "TORRE_PRISMA_QUIZ"),
         ("TORRE_PRISMA_QUIZ", "TORRE_PRISMA_ARENA"))
GATES = {EDGES[0]: ("entry", "persistent restored power grid"),
         EDGES[1]: ("entry", "persistent restored power grid"),
         EDGES[2]: ("arena", "power grid and all four native quiz wins")}
TYPES = {"BLUE_KALOS_PRISM_STUDENT": ("Estudante", "Male", 32),
         "BLUE_KALOS_PRISM_STAR": ("Estrela em ascensão", "Female", 60),
         "BLUE_KALOS_PRISM_ACE": ("Treinador de Elite", "Male", 100),
         "BLUE_KALOS_PRISM_FAN": ("Fã de Pokémon", "Female", 80),
         "BLUE_KALOS_PRISM_LEADER": ("Líder", "Male", 160)}
TRAINERS = (
    ("BLUE_KALOS_PRISM_STUDENT", "Arno", "PACHIRISU", 34, "male"),
    ("BLUE_KALOS_PRISM_STUDENT", "Sherlock", "STUNFISK", 34, "male"),
    ("BLUE_KALOS_PRISM_STUDENT", "Finnian", "DEDENNE", 34, "male"),
    ("BLUE_KALOS_PRISM_STAR", "Estel", "RAICHU", 35, "female"),
    ("BLUE_KALOS_PRISM_STAR", "Nelly", "MAGNETON", 35, None),
    ("BLUE_KALOS_PRISM_STAR", "Helene", "MANECTRIC", 35, "female"),
    ("BLUE_KALOS_PRISM_ACE", "Mathis", "LANTURN", 36, "male"),
    ("BLUE_KALOS_PRISM_ACE", "Maxim", "ELECTRODE", 36, None),
    ("BLUE_KALOS_PRISM_ACE", "Rico", "AMPHAROS", 36, "male"),
    ("BLUE_KALOS_PRISM_FAN", "Abigail", "MINUN", 34, "female"),
    ("BLUE_KALOS_PRISM_FAN", "Lydie", "PLUSLE", 34, "female"),
    ("BLUE_KALOS_PRISM_FAN", "Tara", "PIKACHU", 34, "female"),
)
CLEMONT = (("EMOLGA", 35, "male", "STATIC", "VOLTSWITCH,QUICKATTACK,AERIALACE"),
           ("MAGNETON", 35, None, "STURDY", "THUNDERBOLT,ELECTRICTERRAIN,MIRRORSHOT"),
           ("HELIOLISK", 37, "male", "DRYSKIN", "THUNDERBOLT,QUICKATTACK,GRASSKNOT"))
ACTIONS = {
    "TORRE_PRISMA_ENTRADA": ((2901, (7, 6), "KALOS_PRISM_GUIDE", "guide"),),
    "TORRE_PRISMA_QUIZ": (
        (2901, (7, 18), "KALOS_PRISM_BONNIE_ONE", "quiz(0)"),
        (2902, (22, 15), "KALOS_PRISM_BONNIE_TWO", "quiz(1)"),
        (2903, (8, 9), "KALOS_PRISM_BONNIE_THREE", "quiz(2)"),
        (2904, (22, 5), "KALOS_PRISM_BONNIE_FOUR", "quiz(3)"),
    ),
    "TORRE_PRISMA_ARENA": ((2901, (10, 4), "KALOS_LEADER_CLEMONT", "clemont"),),
}


def layouts(previous):
    town = previous["LUMIOSE_NORTE"]
    town["links"]["TORRE_PRISMA_ENTRADA"] = {"trigger": [18, 8], "standing": [18, 9], "event": 4}
    town["local_tile_slots"][8][18] = (385, 1993)
    town["landmarks"].pop("torre_selada", None)
    town["landmarks"]["torre_prisma"] = (18, 8)

    lobby = Terrain(19, 15, indoor=True)
    lobby.fill(3, 2, 15, 3, INDOOR["wall"])
    lobby.fill(2, 6, 5, 8, INDOOR["wall"])
    lobby.fill(13, 6, 16, 8, INDOOR["wall"])
    lobby.port("LUMIOSE_NORTE", 9, 14, 9, 13)
    lobby.port("TORRE_PRISMA_QUIZ", 9, 4, 9, 5)
    lobby.links["LUMIOSE_NORTE"]["event"] = 1
    lobby.links["TORRE_PRISMA_QUIZ"]["event"] = 2

    quiz = Terrain(30, 25, indoor=True)
    quiz.fill(1, 1, 28, 23, "wall")
    for rect in ((12, 19, 17, 23), (5, 16, 18, 20), (13, 13, 24, 17), (20, 11, 24, 16),
                 (7, 10, 22, 13), (6, 6, 10, 12), (8, 6, 20, 8), (17, 4, 24, 7),
                 (13, 2, 18, 6)):
        quiz.fill(*rect, INDOOR["floor"])
    quiz.port("TORRE_PRISMA_ENTRADA", 14, 24, 14, 23)
    quiz.port("TORRE_PRISMA_ARENA", 15, 2, 15, 3)
    quiz.links["TORRE_PRISMA_ENTRADA"]["event"] = 1
    quiz.links["TORRE_PRISMA_ARENA"]["event"] = 2

    arena = Terrain(21, 17, indoor=True)
    arena.fill(1, 1, 19, 15, "wall")
    for rect in ((8, 11, 12, 15), (5, 8, 15, 12), (4, 4, 16, 9), (8, 2, 12, 6)):
        arena.fill(*rect, INDOOR["floor"])
    arena.port("TORRE_PRISMA_QUIZ", 10, 16, 10, 15)
    arena.landmarks["clemont"] = (10, 4)
    return {"TORRE_PRISMA_ENTRADA": lobby.layout(), "TORRE_PRISMA_QUIZ": quiz.layout(),
            "TORRE_PRISMA_ARENA": arena.layout()}


def gate(page, key):
    original = page.attrs["@list"]
    transfer = original[0]
    transfer.attrs["@indent"] = 1
    blocked = command(355, f"BlueKalosPrismTower.{key}_blocked".encode("ascii"))
    blocked.attrs["@indent"] = 1
    true_end, false_end = command(0), command(0)
    true_end.attrs["@indent"] = false_end.attrs["@indent"] = 1
    page.attrs["@list"] = [command(111, 12, f"BlueKalosPrismTower.{key}_open?".encode("ascii")),
                          transfer, true_end, command(411), blocked, false_end, command(412), original[1]]


def bind(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    occupied = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    occupied |= {tuple(port[k]) for port in ports for k in ("trigger", "standing")}
    rows = ACTIONS.get(area, ())
    points = {point for _, point, _, _ in rows}
    if occupied & points or not points <= walkable or len(points) != len(rows):
        raise ValueError(f"Posições indisponíveis na Torre Prisma: {area}")
    result = []
    for number, (x, y), name, script in rows:
        neighbours = {(x-1, y), (x+1, y), (x, y-1), (x, y+1)}
        if number in events or not neighbours & (walkable - points - occupied):
            raise ValueError(f"Interação inacessível na Torre Prisma: {name}")
        events[number] = ruby("RPG::Event", id=number, x=x, y=y, name=name.encode("ascii"),
                              pages=[event_page(script=f"BlueKalosPrismTower.{script}", sprite=marker)])
        result.append({"event": number, "tile": (x, y), "name": name})
    return result


def fragments(base):
    if set(TYPES) & catalogue(base, "trainer_types"):
        raise ValueError("Tipos da Torre Prisma já instalados.")
    species = {mon for _, _, mon, _, _ in TRAINERS} | {mon for mon, *_ in CLEMONT}
    moves = {move for *_, combo in CLEMONT for move in combo.split(",")}
    abilities = {ability for _, _, _, ability, _ in CLEMONT}
    missing = {"pokemon": species - catalogue(base, "pokemon"),
               "moves": moves - catalogue(base, "moves"),
               "abilities": abilities - catalogue(base, "abilities")}
    if any(missing.values()):
        raise ValueError(f"Catálogos da Torre Prisma incompletos: {missing}")
    types, trainers = [], []
    for kind, (name, gender, money) in TYPES.items():
        types.extend((f"[{kind}]", f"Name = {name}", f"Gender = {gender}", f"BaseMoney = {money}", ""))
    for kind, name, mon, level, gender in TRAINERS:
        trainers.extend((f"[{kind},{name},0]", "LoseText = Boa resposta!", f"Pokemon = {mon},{level}"))
        if gender:
            trainers.append(f"    Gender = {gender}")
        trainers.append("")
    trainers.extend(("[BLUE_KALOS_PRISM_LEADER,Clemont,0]", "LoseText = Sua equipe está bem preparada!"))
    for mon, level, gender, ability, moves in CLEMONT:
        trainers.append(f"Pokemon = {mon},{level}")
        if gender:
            trainers.append(f"    Gender = {gender}")
        trainers.extend((f"    Ability = {ability}", f"    Moves = {moves}"))
    return {PBS_NAMES[0]: ("\n".join(types) + "\n").encode(), PBS_NAMES[1]: ("\n".join(trainers) + "\n").encode(),
            RUNTIME: Path(__file__).with_name(RUNTIME).read_bytes()}
