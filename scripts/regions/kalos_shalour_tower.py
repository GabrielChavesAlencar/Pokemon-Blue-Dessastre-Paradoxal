"""First Tower visit with independent promenade and ground floor coordinates."""
from pathlib import Path

from build_johto_events import event_page, ruby
from kalos_opening_terrain import INDOOR, OUTDOOR, Terrain
from pbs import catalogue

RUNTIME = "KalosShalourTower.rb"
PBS_NAMES = ("PBS/trainer_types_kalos_tower.txt", "PBS/trainers_kalos_tower.txt")
LABELS = {"SHALOUR_CALCADA_TORRE": "Shalour - Calcada da Torre",
          "TORRE_MESTRA_TERREO": "Torre Mestra - Sala do Conselho"}
META_LABELS = {"SHALOUR_CALCADA_TORRE": ("Shalour · Calçada da Torre", True),
               "TORRE_MESTRA_TERREO": ("Torre Mestra · Sala do Conselho", False)}
EDGES = (("SHALOUR", "SHALOUR_CALCADA_TORRE"), ("SHALOUR_CALCADA_TORRE", "TORRE_MESTRA_TERREO"))
RIVALS = (
    ("BLUE_KALOS_TOWER_RIVAL_M", "Calem", "Treinador", "Male", "male", 0),
    ("BLUE_KALOS_TOWER_RIVAL_F", "Serena", "Treinadora", "Female", "female", 1),
)
# All variants fight the matching evolved starter. The neutral visitor variant
# reuses the Frogadier roster without rewriting the player's starter data.
STARTER_PARTIES = (
    ("BRAIXEN", "BLAZE", "PSYBEAM,FIRESPIN"),
    ("FROGADIER", "TORRENT", "QUICKATTACK,WATERPULSE"),
    ("QUILLADIN", "OVERGROW", "BITE,NEEDLEARM"),
)
EVENTS = {
    "SHALOUR_CALCADA_TORRE": ((1601, (8, 11), "KALOS_TOWER_PROMENADE_SIGN", "promenade_sign"),),
    "TORRE_MESTRA_TERREO": (
        (1601, (14, 8), "KALOS_TOWER_GURKINN", "guru"),
        (1602, (11, 12), "KALOS_TOWER_RIVAL", "rival"),
        (1603, (18, 10), "KALOS_TOWER_KORRINA", "korrina"),
        (1604, (22, 5), "KALOS_TOWER_STAIR_SIGN", "upper_sign"),
    ),
}


def layouts(previous):
    town = previous["SHALOUR"]
    for x in (21, 22, 23):
        for y in range(0, 11):
            town["local_tile_slots"][y][x] = OUTDOOR["path"]
    town["links"]["SHALOUR_CALCADA_TORRE"] = {"trigger": [22, 0], "standing": [22, 1], "event": 4}
    town["landmarks"].pop("frente_norte_selada", None)
    town["landmarks"]["calcada_torre"] = (22, 0)

    plaza = Terrain(25, 21)
    for rect in ((11, 12, 13, 20), (8, 10, 17, 13), (9, 6, 15, 11),
                 (7, 15, 10, 17), (14, 15, 17, 17)):
        plaza.path(*rect)
    for rect in ((2, 2, 8, 7), (16, 2, 22, 7), (2, 11, 6, 18),
                 (18, 11, 22, 18), (8, 2, 16, 3), (10, 15, 10, 16), (14, 15, 14, 16)):
        plaza.fill(*rect, "wall")
    plaza.facade(11, 3, door=True)
    plaza.port("SHALOUR", 12, 20, 12, 19)
    plaza.port("TORRE_MESTRA_TERREO", 12, 6, 12, 7, facade=True)
    plaza.landmarks.update(largo=(12, 11), porta_torre=(12, 6))

    hall = Terrain(29, 24, indoor=True)
    hall.fill(1, 1, 27, 22, "wall")
    for rect in ((12, 16, 17, 22), (9, 13, 20, 17), (8, 8, 20, 14),
                 (11, 5, 17, 9), (19, 4, 24, 10), (18, 6, 21, 11),
                 (4, 8, 8, 12), (6, 10, 10, 11)):
        hall.fill(*rect, INDOOR["floor"])
    hall.fill(13, 5, 15, 6, INDOOR["wall"])
    hall.port("SHALOUR_CALCADA_TORRE", 14, 23, 14, 22)
    hall.landmarks.update(plataforma_conselho=(14, 8), escada_superior_selada=(24, 4))
    return {"SHALOUR_CALCADA_TORRE": plaza.layout(), "TORRE_MESTRA_TERREO": hall.layout()}


def bind(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    filled = {(event.attrs["@x"], event.attrs["@y"]) for event in events.values()}
    filled |= {tuple(port[k]) for port in ports for k in ("trigger", "standing")}
    rows = EVENTS.get(area, ())
    points = {point for _, point, _, _ in rows}
    if filled & points or not points <= walkable or len(points) != len(rows):
        raise ValueError(f"Posição inválida na Torre Mestra: {area}")
    result = []
    for number, point, name, callback in rows:
        x, y = point
        adjacent = {(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)}
        if number in events or not adjacent & (walkable - filled - points):
            raise ValueError(f"Evento inacessível na Torre Mestra: {name}")
        events[number] = ruby("RPG::Event", id=number, x=x, y=y, name=name.encode("ascii"),
                              pages=[event_page(script=f"BlueKalosShalourTower.{callback}", sprite=marker)])
        result.append({"event": number, "tile": point, "name": name})
    return result


def fragments(base):
    if {rival[0] for rival in RIVALS} & catalogue(base, "trainer_types"):
        raise ValueError("Tipos de rival da Torre Mestra já instalados.")
    shared = (("MEOWSTIC", 28, "KEENEYE", "FAKEOUT,LIGHTSCREEN,PSYBEAM,DISARMINGVOICE"),
              ("ABSOL", 28, "SUPERLUCK", "BITE,SLASH,QUICKATTACK"))
    parties = [shared + ((species, 30, ability, moves),) for species, ability, moves in STARTER_PARTIES]
    species, abilities, moves = set(), set(), set()
    for party in parties:
        for mon, _, ability, move_set in party:
            species.add(mon)
            abilities.add(ability)
            moves.update(move_set.split(","))
    missing = {"pokemon": species - catalogue(base, "pokemon"),
               "abilities": abilities - catalogue(base, "abilities"),
               "moves": moves - catalogue(base, "moves")}
    if any(missing.values()):
        raise ValueError(f"Catálogo Torre Mestra incompleto: { {k: sorted(v) for k, v in missing.items() if v} }")
    types, trainers = [], []
    for kind, name, role, title_gender, gender, form in RIVALS:
        types.extend((f"[{kind}]", f"Name = {role}", f"Gender = {title_gender}", "BaseMoney = 100", ""))
        for version, party in enumerate(parties):
            trainers.extend((f"[{kind},{name},{version}]", "LoseText = Você levou a melhor!"))
            for mon, level, ability, move_set in party:
                trainers.append(f"Pokemon = {mon},{level}")
                if mon == "MEOWSTIC":
                    trainers.append(f"    Form = {form}")
                trainers.extend((f"    Gender = {gender if level == 28 else 'male'}",
                                 f"    Ability = {ability}", f"    Moves = {move_set}"))
            trainers.append("")
    return {
        PBS_NAMES[0]: ("\n".join(types) + "\n").encode(),
        PBS_NAMES[1]: ("\n".join(trainers) + "\n").encode(),
        RUNTIME: Path(__file__).with_name(RUNTIME).read_bytes(),
    }
