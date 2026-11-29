"""Original eastern Route 12, working ranch rewards, and Coumarine harbor."""
from pathlib import Path

from build_johto_events import event_page, ruby
from kalos_opening_terrain import INDOOR, OUTDOOR, Terrain
from pbs import catalogue

RUNTIME = "KalosCoumarineCoast.rb"
PBS_NAMES = ("PBS/trainer_types_kalos_coumarine_coast.txt", "PBS/trainers_kalos_coumarine_coast.txt",
             "PBS/encounters_kalos_coumarine_coast.txt")
LABELS = {"R12_LESTE": "Rota 12 - Pastagens", "RANCHO_BAA": "Rancho Baa de Mer",
          "RANCHO_BAA_SEDE": "Rancho Baa de Mer - Sede", "COUMARINE_MARINA": "Coumarine - Marina"}
META_LABELS = {"R12_LESTE": ("Rota 12 · Pastagens", True), "RANCHO_BAA": ("Rancho Baa de Mer", True),
               "RANCHO_BAA_SEDE": ("Rancho Baa de Mer · Sede", False),
               "COUMARINE_MARINA": ("Coumarine · Marina", True)}
EDGES = (("R12_OESTE", "R12_LESTE"), ("R12_LESTE", "RANCHO_BAA"),
         ("RANCHO_BAA", "RANCHO_BAA_SEDE"), ("R12_LESTE", "COUMARINE_MARINA"))
GRASS = ((30, "SLOWPOKE", 23, 25), (10, "EXEGGCUTE", 24, 24), (3, "PINSIR", 25, 25),
         (2, "HERACROSS", 25, 25), (10, "TAUROS", 25, 25), (10, "MILTANK", 25, 25),
         (5, "PACHIRISU", 23, 24), (30, "CHATOT", 23, 25))
GRASS_RECTS = {"R12_LESTE": ((6, 7, 12, 10), (17, 13, 22, 16), (26, 8, 29, 10))}
TYPES = {"BLUE_KALOS_R12_HIKER": ("Mochileiro", "Male", 40),
         "BLUE_KALOS_R12_BREEDER_F": ("Criadora", "Female", 64),
         "BLUE_KALOS_R12_YOUNGSTER": ("Garoto", "Male", 24),
         "BLUE_KALOS_R12_BREEDER_M": ("Criador", "Male", 64)}
TRAINERS = (
    ("BLUE_KALOS_R12_HIKER", "Joren", (("LINOONE", 28, "male"),)),
    ("BLUE_KALOS_R12_BREEDER_F", "Amala", (("SEVIPER", 27, "female"), ("MILTANK", 29, "female"))),
    ("BLUE_KALOS_R12_YOUNGSTER", "Aidan", (("YANMA", 27, "male"), ("MOTHIM", 27, "male"),
                                          ("WHIRLIPEDE", 27, "male"))),
    ("BLUE_KALOS_R12_BREEDER_M", "Foster", (("ZANGOOSE", 27, "male"), ("TAUROS", 29, "male"))),
)
EVENTS = {
    "R12_LESTE": ((1901, (5, 12), "KALOS_R12_JOREN", "battle(:joren)"),
                  (1902, (14, 10), "KALOS_R12_AMALA", "battle(:amala)"),
                  (1903, (23, 11), "KALOS_R12_AIDAN", "battle(:aidan)"),
                  (1904, (28, 14), "KALOS_R12_FOSTER", "battle(:foster)")),
    "RANCHO_BAA": ((1901, (13, 12), "KALOS_R12_RANCH_NOTICE", "ranch_notice"),),
    "RANCHO_BAA_SEDE": ((1901, (7, 4), "KALOS_R12_RANCH_TM45", "attract"),),
    "COUMARINE_MARINA": ((1901, (14, 11), "KALOS_COUMARINE_STATION", "marina"),),
}


def layouts(previous):
    west = previous["R12_OESTE"]
    west["links"]["SHALOUR"]["event"] = 1
    west["links"]["R12_LESTE"] = {"trigger": [30, 13], "standing": [29, 13], "event": 2}
    for x in (29, 30):
        west["local_tile_slots"][13][x] = OUTDOOR["path"]
    west["landmarks"].pop("costa_leste_sem_saida", None)
    west["landmarks"]["saida_terrestre"] = (30, 13)

    east = Terrain(35, 22)
    for rect in ((0, 11, 12, 13), (10, 10, 21, 12), (19, 10, 30, 13),
                 (26, 11, 34, 13), (13, 0, 15, 11), (14, 12, 19, 16)):
        east.path(*rect)
    for rect in ((2, 2, 5, 5), (6, 2, 11, 4), (17, 2, 24, 5), (28, 2, 32, 5),
                 (2, 16, 10, 19), (13, 18, 19, 19), (25, 17, 32, 19)):
        east.fill(*rect, "wall")
    east.port("R12_OESTE", 0, 12, 1, 12)
    east.port("RANCHO_BAA", 14, 0, 14, 1)
    east.port("COUMARINE_MARINA", 34, 12, 33, 12)
    east.landmarks.update(prado=(18, 15), caminho_marina=(29, 12))

    ranch = Terrain(27, 20)
    for rect in ((11, 9, 15, 19), (4, 10, 22, 13), (12, 6, 14, 11)):
        ranch.path(*rect)
    for rect in ((3, 3, 9, 3), (3, 4, 3, 8), (9, 4, 9, 8), (4, 8, 6, 8),
                 (17, 3, 23, 3), (17, 4, 17, 8), (23, 4, 23, 8), (20, 8, 22, 8),
                 (3, 15, 9, 15), (17, 15, 23, 15)):
        ranch.fill(*rect, "wall")
    ranch.facade(12, 3, door=True)
    ranch.port("R12_LESTE", 13, 19, 13, 18)
    ranch.port("RANCHO_BAA_SEDE", 13, 6, 13, 7, facade=True)
    ranch.landmarks.update(curral_oeste=(6, 5), curral_leste=(20, 5))

    lodge = Terrain(15, 11, indoor=True)
    lodge.fill(3, 3, 11, 3, INDOOR["wall"])
    lodge.port("RANCHO_BAA", 7, 10, 7, 9)

    harbor = Terrain(31, 21)
    for rect in ((0, 12, 15, 14), (13, 7, 17, 14), (14, 10, 28, 13), (21, 7, 25, 10)):
        harbor.path(*rect)
    for rect in ((2, 2, 8, 6), (10, 2, 19, 4), (25, 2, 28, 6),
                 (3, 16, 28, 18), (25, 15, 28, 15)):
        harbor.fill(*rect, "wall")
    harbor.facade(12, 4)
    harbor.facade(22, 4)
    harbor.port("R12_LESTE", 0, 13, 1, 13)
    harbor.landmarks.update(estacao_selada=(23, 7), praca_marina=(17, 12))
    return {"R12_LESTE": east.layout(), "RANCHO_BAA": ranch.layout(),
            "RANCHO_BAA_SEDE": lodge.layout(), "COUMARINE_MARINA": harbor.layout()}


def bind(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    if area == "R12_OESTE":
        sign = events.get(1703)
        if not sign or sign.attrs["@name"] != b"KALOS_R12_EAST_SHORE":
            raise ValueError("Letreiro da margem leste ausente.")
        sign.attrs["@pages"] = [event_page(script="BlueKalosCoumarineCoast.crossing", sprite=marker)]
    filled = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    filled |= {tuple(port[k]) for port in ports for k in ("trigger", "standing")}
    rows = EVENTS.get(area, ())
    points = {point for _, point, _, _ in rows}
    if filled & points or not points <= walkable or len(points) != len(rows):
        raise ValueError(f"Posições da costa/Rancho em conflito: {area}")
    records = []
    for number, (x, y), name, callback in rows:
        adjacent = {(x-1, y), (x+1, y), (x, y-1), (x, y+1)}
        if number in events or not adjacent & (walkable - filled - points):
            raise ValueError(f"Interação sem acesso: {name}")
        events[number] = ruby("RPG::Event", id=number, name=name.encode("ascii"), x=x, y=y,
                              pages=[event_page(script=f"BlueKalosCoumarineCoast.{callback}", sprite=marker)])
        records.append({"event": number, "tile": (x, y), "name": name})
    return records


def fragments(base, ids):
    if set(TYPES) & catalogue(base, "trainer_types"):
        raise ValueError("Tipos da costa de Coumarine já instalados.")
    required = {species for _, species, _, _ in GRASS}
    required.update(species for _, _, party in TRAINERS for species, _, _ in party)
    if missing := required - catalogue(base, "pokemon"):
        raise ValueError(f"Catálogo da Rota 12 leste incompleto: {sorted(missing)}")
    types, trainers = [], []
    for kind, (title, gender, money) in TYPES.items():
        types.extend((f"[{kind}]", f"Name = {title}", f"Gender = {gender}", f"BaseMoney = {money}", ""))
    for kind, name, party in TRAINERS:
        trainers.extend((f"[{kind},{name},0]", "LoseText = Boa batalha!"))
        for species, level, gender in party:
            trainers.extend((f"Pokemon = {species},{level}", f"    Gender = {gender}"))
        trainers.append("")
    encounters = [f"[{ids['R12_LESTE']:03d}]", "Land,25"]
    encounters.extend("    " + ",".join(map(str, row)) for row in GRASS)
    return {PBS_NAMES[0]: ("\n".join(types) + "\n").encode(),
            PBS_NAMES[1]: ("\n".join(trainers) + "\n").encode(),
            PBS_NAMES[2]: ("\n".join(encounters) + "\n").encode(),
            RUNTIME: Path(__file__).with_name(RUNTIME).read_bytes()}
