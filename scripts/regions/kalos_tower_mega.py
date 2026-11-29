"""Original Tower upper arc and native one-on-one Mega tutorial."""
from pathlib import Path

from build_johto_events import command, event_page, ruby
from kalos_opening_terrain import INDOOR, Terrain
from pbs import catalogue

RUNTIME = "KalosTowerMega.rb"
PBS_NAMES = ("PBS/trainer_types_kalos_tower_mega.txt", "PBS/trainers_kalos_tower_mega.txt")
LABELS = {"TORRE_MESTRA_SUPERIOR": "Torre Mestra - Galeria Alta",
          "TORRE_MESTRA_TERRACO": "Torre Mestra - Terraco"}
META_LABELS = {"TORRE_MESTRA_SUPERIOR": ("Torre Mestra · Galeria Alta", False),
               "TORRE_MESTRA_TERRACO": ("Torre Mestra · Terraço", True)}
EDGES = (("TORRE_MESTRA_TERREO", "TORRE_MESTRA_SUPERIOR"),
         ("TORRE_MESTRA_SUPERIOR", "TORRE_MESTRA_TERRACO"))
GATE = EDGES[0]
MOVES = ("SWORDSDANCE", "POWERUPPUNCH", "METALSOUND", "BONERUSH")
EVENTS = {
    "TORRE_MESTRA_SUPERIOR": ((1801, (13, 8), "KALOS_MEGA_UPPER_GUIDE", "low_sweep"),),
    "TORRE_MESTRA_TERRACO": ((1801, (12, 5), "KALOS_MEGA_KORRINA", "korrina"),),
}


def layouts(previous):
    ground = previous["TORRE_MESTRA_TERREO"]
    ground["links"]["SHALOUR_CALCADA_TORRE"]["event"] = 1
    ground["links"]["TORRE_MESTRA_SUPERIOR"] = {"trigger": [24, 4], "standing": [24, 5], "event": 2}
    ground["landmarks"].pop("escada_superior_selada", None)
    ground["landmarks"]["escada_superior"] = (24, 4)
    upper = Terrain(25, 20, indoor=True)
    upper.fill(1, 1, 23, 18, "wall")
    for rect in ((4, 13, 8, 18), (5, 11, 20, 14), (17, 6, 21, 13),
                 (9, 6, 18, 9), (7, 3, 11, 9), (7, 1, 9, 4)):
        upper.fill(*rect, INDOOR["floor"])
    upper.port("TORRE_MESTRA_TERREO", 6, 19, 6, 18)
    upper.port("TORRE_MESTRA_TERRACO", 8, 1, 8, 2)
    terrace = Terrain(25, 17)
    for rect in ((11, 9, 13, 16), (6, 6, 19, 11), (9, 4, 16, 8)):
        terrace.path(*rect)
    for rect in ((2, 2, 22, 3), (2, 4, 5, 13), (20, 4, 22, 13),
                 (3, 13, 10, 14), (14, 13, 21, 14)):
        terrace.fill(*rect, "wall")
    terrace.port("TORRE_MESTRA_SUPERIOR", 12, 16, 12, 15)
    terrace.landmarks["area_do_duelo"] = (12, 5)
    return {"TORRE_MESTRA_SUPERIOR": upper.layout(), "TORRE_MESTRA_TERRACO": terrace.layout()}


def gate(page):
    original = page.attrs["@list"]
    transfer = original[0]
    transfer.attrs["@indent"] = 1
    blocked = command(355, b"BlueKalosTowerMega.stairs_blocked")
    blocked.attrs["@indent"] = 1
    true_end, false_end = command(0), command(0)
    true_end.attrs["@indent"] = false_end.attrs["@indent"] = 1
    page.attrs["@list"] = [
        command(111, 12, b"BlueKalosTowerMega.stairs_open?"),
        transfer, true_end, command(411), blocked, false_end, command(412), original[1],
    ]


def bind(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    if area == "TORRE_MESTRA_TERREO":
        sign = events.get(1604)
        if not sign or sign.attrs["@name"] != b"KALOS_TOWER_STAIR_SIGN":
            raise ValueError("Letreiro anterior da Torre Mestra não encontrado.")
        sign.attrs["@pages"] = [event_page(script="BlueKalosTowerMega.stair_sign", sprite=marker)]
    taken = {(event.attrs["@x"], event.attrs["@y"]) for event in events.values()}
    taken |= {tuple(port[k]) for port in ports for k in ("trigger", "standing")}
    rows = EVENTS.get(area, ())
    points = {point for _, point, _, _ in rows}
    if taken & points or not points <= walkable or len(points) != len(rows):
        raise ValueError(f"Posição inválida no alto da Torre Mestra: {area}")
    result = []
    for number, (x, y), name, callback in rows:
        neighbours = {(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)}
        if number in events or not neighbours & (walkable - taken - points):
            raise ValueError(f"Evento inacessível no alto da Torre Mestra: {name}")
        events[number] = ruby("RPG::Event", id=number, x=x, y=y, name=name.encode("ascii"),
                              pages=[event_page(script=f"BlueKalosTowerMega.{callback}", sprite=marker)])
        result.append({"event": number, "tile": (x, y), "name": name})
    return result


def fragments(base):
    required = {"pokemon": {"LUCARIO"}, "moves": set(MOVES),
                "items": {"LUCARIONITE", "MEGARING"}, "abilities": {"STEADFAST"}}
    if "BLUE_KALOS_TOWER_SUCCESSOR" in catalogue(base, "trainer_types"):
        raise ValueError("Tipo de sucessora da Torre já instalado.")
    missing = {kind: sorted(ids - catalogue(base, kind)) for kind, ids in required.items()}
    if any(missing.values()):
        raise ValueError(f"Catálogo incompleto para o duelo Mega: {missing}")
    types = "[BLUE_KALOS_TOWER_SUCCESSOR]\nName = Sucessora\nGender = Female\nBaseMoney = 160\n"
    pbs = ["[BLUE_KALOS_TOWER_SUCCESSOR,Korrina,0]", "Items = MEGARING",
           "LoseText = Agora você já conhece a Mega Evolução!", "Pokemon = LUCARIO,32",
           "    Gender = male", "    Ability = STEADFAST", "    Item = LUCARIONITE",
           "    Moves = " + ",".join(MOVES)]
    return {PBS_NAMES[0]: types.encode(), PBS_NAMES[1]: ("\n".join(pbs) + "\n").encode(),
            RUNTIME: Path(__file__).with_name(RUNTIME).read_bytes()}
