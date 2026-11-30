"""Original two-wing Snowbelle orientation puzzle and Wulfric arena."""
from pathlib import Path

from build_johto_events import command, event_page, ruby
from kalos_opening_terrain import INDOOR, OUTDOOR, Terrain
from pbs import catalogue

RUNTIME = "KalosSnowbelleGym.rb"
PBS_NAMES = ("PBS/trainer_types_kalos_snowbelle_gym.txt", "PBS/trainers_kalos_snowbelle_gym.txt")
LABELS = {"SNOWBELLE_GINASIO": "Snowbelle - Ginasio das Plataformas",
          "SNOWBELLE_ALA_OESTE": "Snowbelle - Ala Oeste do Ginasio",
          "SNOWBELLE_ALA_LESTE": "Snowbelle - Ala Leste do Ginasio",
          "SNOWBELLE_WULFRIC": "Snowbelle - Arena de Wulfric"}
META_LABELS = {"SNOWBELLE_GINASIO": ("Snowbelle · Ginásio das Plataformas", False),
               "SNOWBELLE_ALA_OESTE": ("Snowbelle · Ala Oeste", False),
               "SNOWBELLE_ALA_LESTE": ("Snowbelle · Ala Leste", False),
               "SNOWBELLE_WULFRIC": ("Snowbelle · Arena de Wulfric", False)}
EDGES = (("SNOWBELLE", "SNOWBELLE_GINASIO"), ("SNOWBELLE_GINASIO", "SNOWBELLE_ALA_OESTE"),
         ("SNOWBELLE_GINASIO", "SNOWBELLE_ALA_LESTE"), ("SNOWBELLE_GINASIO", "SNOWBELLE_WULFRIC"))
GATES = {EDGES[0]: ("gym", "physical Wulfric village conversation and prior regional badge proofs"),
         EDGES[-1]: ("arena", "four native challenger wins and both correctly aligned consoles")}
TYPES = {"BLUE_KALOS_SNOWBELLE_ACE_F": ("Treinadora de Elite", "Female", 100),
         "BLUE_KALOS_SNOWBELLE_ACE_M": ("Treinador de Elite", "Male", 100),
         "BLUE_KALOS_WULFRIC_LEADER": ("Líder", "Male", 160)}
TRAINERS = (("ACE_F", "Imelda", (("SNEASEL", 54), ("CLOYSTER", 55))),
            ("ACE_M", "Viktor", (("DELIBIRD", 54), ("GLALIE", 55))),
            ("ACE_F", "Shannon", (("CRYOGONAL", 55),)),
            ("ACE_M", "Theo", (("PILOSWINE", 54), ("BEARTIC", 55))))
WULFRIC = (("ABOMASNOW", 56, "SNOWWARNING", "ICEBEAM,ICESHARD,ENERGYBALL,BLIZZARD"),
           ("CRYOGONAL", 55, "LEVITATE", "ICEBEAM,CONFUSERAY,FLASHCANNON,RECOVER"),
           ("AVALUGG", 59, "ICEBODY", "AVALANCHE,GYROBALL,CURSE,ICEBEAM"))
ACTIONS = {
    "SNOWBELLE_GINASIO": ((4801, (12, 15), "ICEBERG_GUIDE", "guide"),),
    "SNOWBELLE_ALA_OESTE": ((4801, (7, 10), "ICEBERG_IMELDA", "battle(:imelda)"),
                           (4802, (12, 8), "ICEBERG_VIKTOR", "battle(:viktor)"),
                           (4803, (7, 4), "ICEBERG_CONSOLE_W", "rotate(:west)")),
    "SNOWBELLE_ALA_LESTE": ((4801, (8, 12), "ICEBERG_SHANNON", "battle(:shannon)"),
                           (4802, (14, 9), "ICEBERG_THEO", "battle(:theo)"),
                           (4803, (13, 4), "ICEBERG_CONSOLE_E", "rotate(:east)")),
    "SNOWBELLE_WULFRIC": ((4801, (10, 4), "ICEBERG_WULFRIC", "wulfric"),),
}


def room(w, h, paths):
    result = Terrain(w, h, indoor=True)
    result.fill(1, 1, w - 2, h - 2, "wall")
    for rc in paths:
        result.fill(*rc, INDOOR["floor"])
    return result


def layouts(previous):
    town = previous["SNOWBELLE"]
    town["local_tile_slots"][8][21] = (385, 1993)
    town["local_tile_slots"][9][21] = OUTDOOR["path"]
    town["links"]["SNOWBELLE_GINASIO"] = {"trigger": [21, 8], "standing": [21, 9], "event": 4}
    town["landmarks"]["ginasio_snowbelle"] = (21, 8)

    hub = room(27, 20, ((10, 13, 16, 18), (5, 9, 21, 14), (3, 8, 6, 10), (20, 8, 23, 10),
                        (11, 6, 15, 11), (12, 2, 14, 7)))
    hub.port("SNOWBELLE", 13, 19, 13, 18)
    hub.port("SNOWBELLE_ALA_OESTE", 3, 9, 4, 9)
    hub.port("SNOWBELLE_ALA_LESTE", 23, 9, 22, 9)
    hub.port("SNOWBELLE_WULFRIC", 13, 2, 13, 3)
    for number, name in enumerate(("SNOWBELLE", "SNOWBELLE_ALA_OESTE", "SNOWBELLE_ALA_LESTE",
                                   "SNOWBELLE_WULFRIC"), start=1):
        hub.links[name]["event"] = number

    west = room(21, 17, ((8, 13, 12, 15), (6, 10, 15, 13), (10, 7, 15, 11),
                         (5, 6, 11, 9), (5, 4, 9, 7)))
    west.port("SNOWBELLE_GINASIO", 10, 16, 10, 15)
    east = room(21, 17, ((8, 13, 12, 15), (6, 11, 12, 13), (9, 9, 15, 12),
                         (12, 4, 16, 10), (8, 5, 13, 8)))
    east.port("SNOWBELLE_GINASIO", 10, 16, 10, 15)
    arena = room(21, 16, ((8, 10, 12, 14), (5, 7, 15, 11), (4, 3, 16, 8)))
    arena.port("SNOWBELLE_GINASIO", 10, 15, 10, 14)
    return {"SNOWBELLE_GINASIO": hub.layout(), "SNOWBELLE_ALA_OESTE": west.layout(),
            "SNOWBELLE_ALA_LESTE": east.layout(), "SNOWBELLE_WULFRIC": arena.layout()}


def gate(page, key):
    old = page.attrs["@list"]
    transfer = old[0]
    transfer.attrs["@indent"] = 1
    blocked = command(355, f"BlueKalosSnowbelleGym.{key}_blocked".encode("ascii"))
    blocked.attrs["@indent"] = 1
    yes, no = command(0), command(0)
    yes.attrs["@indent"] = no.attrs["@indent"] = 1
    page.attrs["@list"] = [command(111, 12, f"BlueKalosSnowbelleGym.{key}_open?".encode("ascii")),
                          transfer, yes, command(411), blocked, no, command(412), old[1]]


def bind(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    taken = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    taken |= {tuple(port[key]) for key in ("trigger", "standing") for port in ports}
    rows = ACTIONS.get(area, ())
    points = {point for _, point, _, _ in rows}
    if taken & points or not points <= walkable or len(points) != len(rows):
        raise ValueError(f"Interação do ginásio de Snowbelle em parede ou portal: {area}")
    out = []
    for number, (x, y), name, callback in rows:
        if number in events or not ({(x-1, y), (x+1, y), (x, y-1), (x, y+1)}
                                    & (walkable - points - taken)):
            raise ValueError(f"Interação inacessível no ginásio de Snowbelle: {name}")
        events[number] = ruby("RPG::Event", id=number, x=x, y=y, name=name.encode("ascii"),
                              pages=[event_page(script=f"BlueKalosSnowbelleGym.{callback}", sprite=marker)])
        out.append({"event": number, "tile": (x, y), "name": name})
    return out


def fragments(base):
    if set(TYPES) & catalogue(base, "trainer_types"):
        raise ValueError("Tipos do ginásio de Snowbelle já instalados.")
    species = {mon for _, _, team in TRAINERS for mon, _ in team} | {mon for mon, *_ in WULFRIC}
    moves = {move for *_, combo in WULFRIC for move in combo.split(",")}
    abilities = {ability for _, _, ability, _ in WULFRIC}
    missing = {"pokemon": species - catalogue(base, "pokemon"), "moves": moves - catalogue(base, "moves"),
               "abilities": abilities - catalogue(base, "abilities")}
    if any(missing.values()):
        raise ValueError(f"Catálogos de Snowbelle incompletos: {missing}")
    types, trainers = [], []
    for kind, (name, gender, money) in TYPES.items():
        types.extend((f"[{kind}]", f"Name = {name}", f"Gender = {gender}", f"BaseMoney = {money}", ""))
    for kind, name, team in TRAINERS:
        trainers.extend((f"[BLUE_KALOS_SNOWBELLE_{kind},{name},0]", "LoseText = Você tem firmeza no gelo."))
        trainers.extend(f"Pokemon = {mon},{level}" for mon, level in team)
        trainers.append("")
    trainers.extend(("[BLUE_KALOS_WULFRIC_LEADER,Wulfric,0]", "LoseText = Você mereceu chegar até aqui."))
    for mon, level, ability, combo in WULFRIC:
        trainers.extend((f"Pokemon = {mon},{level}", f"    Ability = {ability}", f"    Moves = {combo}"))
    files = {path: ("\n".join(lines) + "\n").encode() for path, lines in zip(PBS_NAMES, (types, trainers))}
    files[RUNTIME] = Path(__file__).with_name(RUNTIME).read_bytes()
    return files
