"""Authored Kalos Poké Ball Factory maps, story events and native trainers."""
from pathlib import Path

from build_johto_events import command, event_page, ruby
from kalos_opening_terrain import INDOOR, OUTDOOR, Terrain
from pbs import catalogue

RUNTIME = "KalosBallFactory.rb"
PBS_NAMES = ("PBS/trainer_types_kalos_ball_factory.txt", "PBS/trainers_kalos_ball_factory.txt")
LABELS = {"FABRICA_POKEBOLAS_PATIO": "Fabrica de Poke Bolas - Patio",
          "FABRICA_POKEBOLAS_PRODUCAO": "Fabrica de Poke Bolas - Producao",
          "FABRICA_POKEBOLAS_COMANDO": "Fabrica de Poke Bolas - Comando"}
META_LABELS = {
    "FABRICA_POKEBOLAS_PATIO": ("Fábrica de Poké Bolas · Pátio", True),
    "FABRICA_POKEBOLAS_PRODUCAO": ("Fábrica de Poké Bolas · Produção", False),
    "FABRICA_POKEBOLAS_COMANDO": ("Fábrica de Poké Bolas · Escritório", False),
}
EDGES = (("LAVERRE_CENTRO", "FABRICA_POKEBOLAS_PATIO"),
         ("FABRICA_POKEBOLAS_PATIO", "FABRICA_POKEBOLAS_PRODUCAO"),
         ("FABRICA_POKEBOLAS_PRODUCAO", "FABRICA_POKEBOLAS_COMANDO"))
GATES = {EDGES[0]: ("factory", "native Valerie win and local Fairy badge"),
         EDGES[1]: ("factory", "native Valerie win and local Fairy badge"),
         EDGES[2]: ("office", "four native factory grunt victories")}
FACTORY_ALLIES = (("BLUE_KALOS_FACTORY_ALLY_M", "Calem", "Male", 0),
                  ("BLUE_KALOS_FACTORY_ALLY_F", "Serena", "Female", 1))
ALLY_STARTERS = ("DELPHOX", "GRENINJA", "CHESNAUGHT")
ALLY_SPECIES = {"MEOWSTIC", "ABSOL", *ALLY_STARTERS}
TYPES = {"BLUE_KALOS_FACTORY_GRUNT_M": ("Recruta Flare", "Male", 40),
         "BLUE_KALOS_FACTORY_GRUNT_F": ("Recruta Flare", "Female", 40),
         "BLUE_KALOS_FACTORY_ADMIN": ("Administradora Flare", "Female", 80),
         "BLUE_KALOS_FACTORY_SCIENTIST": ("Cientista Flare", "Female", 140)}
TRAINERS = (
    ("GRUNT_M", "Doca", (("TOXICROAK", 37),)),
    ("GRUNT_M", "Esteira", (("MIGHTYENA", 36), ("GOLBAT", 36))),
    ("GRUNT_F", "Embalagem", (("SCRAGGY", 36), ("MIGHTYENA", 36))),
    ("GRUNT_F", "Expedicao", (("SWALOT", 37),)),
    ("ADMIN", "Comando", (("SCRAGGY", 37), ("HOUNDOOM", 38))),
    ("SCIENTIST", "Celosia", (("MANECTRIC", 41),)),
    ("SCIENTIST", "Bryony", (("LIEPARD", 41),)),
)
ACTIONS = {
    "FABRICA_POKEBOLAS_PATIO": ((3401, (11, 14), "PATIO_STATUS", "yard_status"),),
    "FABRICA_POKEBOLAS_PRODUCAO": (
        (3401, (6, 15), "FLARE_DOCA", "battle(:dock)"),
        (3402, (7, 8), "FLARE_ESTEIRA", "battle(:assembly)"),
        (3403, (24, 14), "FLARE_EMBALAGEM", "battle(:packing)"),
        (3404, (22, 7), "FLARE_EXPEDICAO", "battle(:dispatch)"),
        (3405, (13, 17), "PAINEL_PRODUCAO", "floor_status"),
    ),
    "FABRICA_POKEBOLAS_COMANDO": (
        (3401, (12, 10), "FLARE_COMANDO", "battle(:admin)"),
        (3402, (7, 6), "FLARE_CELOSIA", "battle(:celosia)"),
        (3403, (17, 6), "FLARE_BRYONY", "battle(:bryony)"),
        (3404, (12, 4), "PRESIDENCIA", "president"),
    ),
}


def layouts(previous):
    district = previous["LAVERRE_CENTRO"]
    district["links"]["FABRICA_POKEBOLAS_PATIO"] = {
        "trigger": [21, 0], "standing": [21, 1], "event": 5}
    for y in range(0, 11):
        district["local_tile_slots"][y][21] = OUTDOOR["path"]
    district["landmarks"].pop("fabrica_selada", None)
    district["landmarks"]["acesso_fabrica"] = (21, 0)

    yard = Terrain(29, 20)
    yard.path(12, 9, 16, 18)
    yard.path(6, 13, 22, 15)
    for rect in ((2, 2, 4, 13), (24, 2, 26, 13), (5, 5, 8, 11), (20, 5, 23, 11),
                 (11, 3, 18, 5), (3, 16, 7, 17), (21, 16, 25, 17)):
        yard.fill(*rect, "wall")
    yard.facade(13, 6, door=True)
    yard.port("LAVERRE_CENTRO", 14, 19, 14, 18)
    yard.port("FABRICA_POKEBOLAS_PRODUCAO", 14, 9, 14, 10, facade=True)

    floor = Terrain(31, 21, indoor=True)
    for rect in ((3, 5, 4, 13), (8, 6, 12, 7), (8, 10, 13, 13), (18, 6, 21, 9),
                 (17, 12, 22, 13), (26, 7, 27, 16), (11, 2, 12, 4), (18, 2, 19, 4)):
        floor.fill(*rect, "wall")
    floor.port("FABRICA_POKEBOLAS_PATIO", 15, 20, 15, 19)
    floor.port("FABRICA_POKEBOLAS_COMANDO", 15, 0, 15, 1)

    office = Terrain(25, 15, indoor=True)
    for rect in ((3, 3, 5, 4), (19, 3, 21, 4), (8, 7, 9, 9), (15, 7, 16, 9),
                 (10, 3, 14, 3)):
        office.fill(*rect, "wall")
    office.port("FABRICA_POKEBOLAS_PRODUCAO", 12, 14, 12, 13)
    return {"FABRICA_POKEBOLAS_PATIO": yard.layout(), "FABRICA_POKEBOLAS_PRODUCAO": floor.layout(),
            "FABRICA_POKEBOLAS_COMANDO": office.layout()}


def gate(page, key):
    original = page.attrs["@list"]
    transfer = original[0]
    transfer.attrs["@indent"] = 1
    blocked = command(355, f"BlueKalosBallFactory.{key}_blocked".encode("ascii"))
    blocked.attrs["@indent"] = 1
    true_end, false_end = command(0), command(0)
    true_end.attrs["@indent"] = false_end.attrs["@indent"] = 1
    page.attrs["@list"] = [command(111, 12, f"BlueKalosBallFactory.{key}_open?".encode("ascii")),
                          transfer, true_end, command(411), blocked, false_end, command(412), original[1]]


def bind(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    if area == "LAVERRE_CENTRO":
        sign = events.get(3202)
        if sign is None or sign.attrs["@name"] != b"KALOS_LAVERRE_DISTRICT_SIGN":
            raise ValueError("Letreiro de Laverre não encontrado.")
        sign.attrs["@pages"] = [event_page(script="BlueKalosBallFactory.district_sign", sprite=marker)]
    occupied = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    occupied |= {tuple(port[key]) for key in ("trigger", "standing") for port in ports}
    rows = ACTIONS.get(area, ())
    points = {point for _, point, _, _ in rows}
    if occupied & points or not points <= walkable or len(points) != len(rows):
        raise ValueError(f"Interação sobre portal ou parede na fábrica: {area}")
    result = []
    for number, (x, y), suffix, handler in rows:
        neighbours = {(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)}
        if number in events or not neighbours & (walkable - points - occupied):
            raise ValueError(f"Interação inacessível na fábrica: {suffix}")
        name = f"KALOS_FACTORY_{suffix}"
        events[number] = ruby("RPG::Event", id=number, x=x, y=y, name=name.encode("ascii"),
                              pages=[event_page(script=f"BlueKalosBallFactory.{handler}", sprite=marker)])
        result.append({"event": number, "tile": (x, y), "name": name})
    return result


def fragments(base):
    if (set(TYPES) | {kind for kind, *_ in FACTORY_ALLIES}) & catalogue(base, "trainer_types"):
        raise ValueError("Tipos da Fábrica de Poké Bolas já instalados.")
    species = {mon for _, _, team in TRAINERS for mon, _ in team}
    missing = {"pokemon": species - catalogue(base, "pokemon"),
               "items": {"MASTERBALL", "BIGNUGGET"} - catalogue(base, "items")}
    if any(missing.values()):
        raise ValueError(f"Catálogos incompletos para a fábrica: {missing}")
    types, trainers = [], []
    for kind, (name, gender, money) in TYPES.items():
        types.extend((f"[{kind}]", f"Name = {name}", f"Gender = {gender}", f"BaseMoney = {money}", ""))
    for kind, name, team in TRAINERS:
        trainers.extend((f"[BLUE_KALOS_FACTORY_{kind},{name},0]", "LoseText = A operação falhou."))
        for mon, level in team:
            trainers.append(f"Pokemon = {mon},{level}")
        trainers.append("")
    if (ALLY_SPECIES <= catalogue(base, "pokemon")
            and "MEOWSTIC,1" in catalogue(base, "pokemon_forms")):
        for kind, name, gender, form in FACTORY_ALLIES:
            types.extend((f"[{kind}]", "Name = Treinador de Kalos", f"Gender = {gender}",
                          "BaseMoney = 0", ""))
            for version, starter in enumerate(ALLY_STARTERS):
                trainers.extend((f"[{kind},{name},{version}]", "Pokemon = MEOWSTIC,37",
                                 f"    Form = {form}", f"    Gender = {gender}",
                                 "Pokemon = ABSOL,37", f"Pokemon = {starter},39", ""))
    return {PBS_NAMES[0]: ("\n".join(types) + "\n").encode(),
            PBS_NAMES[1]: ("\n".join(trainers) + "\n").encode(),
            RUNTIME: Path(__file__).with_name(RUNTIME).read_bytes()}
