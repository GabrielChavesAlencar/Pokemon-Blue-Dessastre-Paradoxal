"""Original Kanto-tile traverse from Route 11 through Reflection Cave."""
from pathlib import Path

from build_johto_events import command, event_page, ruby
from kalos_opening_terrain import INDOOR, Terrain
from pbs import catalogue

RUNTIME = "KalosReflection.rb"
PBS_NAMES = ("PBS/trainer_types_kalos_reflection.txt", "PBS/trainers_kalos_reflection.txt",
             "PBS/encounters_kalos_reflection.txt")
LABELS = {
    "REFLEXOS_ENTRADA": "Caverna dos Reflexos - Galeria do Eco",
    "REFLEXOS_B1": "Caverna dos Reflexos - Subsolo",
    "REFLEXOS_B2": "Caverna dos Reflexos - Camara Profunda",
    "REFLEXOS_SAIDA": "Caverna dos Reflexos - Galeria Leste",
    "SHALOUR": "Shalour", "CENTRO_SHALOUR": "Centro Pokemon de Shalour",
}
META_LABELS = {
    "REFLEXOS_ENTRADA": ("Caverna dos Reflexos · Galeria do Eco", False),
    "REFLEXOS_B1": ("Caverna dos Reflexos · Subsolo", False),
    "REFLEXOS_B2": ("Caverna dos Reflexos · Câmara Profunda", False),
    "REFLEXOS_SAIDA": ("Caverna dos Reflexos · Galeria Leste", False),
    "SHALOUR": ("Shalour", True), "CENTRO_SHALOUR": ("Centro Pokémon de Shalour", False),
}
EDGES = (("R11", "REFLEXOS_ENTRADA"), ("REFLEXOS_ENTRADA", "REFLEXOS_B1"),
         ("REFLEXOS_B1", "REFLEXOS_B2"), ("REFLEXOS_B1", "REFLEXOS_SAIDA"),
         ("REFLEXOS_SAIDA", "SHALOUR"), ("SHALOUR", "CENTRO_SHALOUR"))
CAVE_AREAS = ("REFLEXOS_ENTRADA", "REFLEXOS_B1", "REFLEXOS_B2", "REFLEXOS_SAIDA")
CAVE_TABLE = (
    (20, "MRMIME", 22, 23), (10, "WOBBUFFET", 22, 22), (5, "SABLEYE", 22, 23),
    (15, "CHINGLING", 21, 22), (20, "ROGGENROLA", 21, 22),
    (20, "SOLOSIS", 22, 23), (10, "CARBINK", 23, 23),
)
TYPES = {
    "BLUE_KALOS_R11_BRAINS_BRAWN": ("Cérebro e Força", "Male", 0),
    "BLUE_KALOS_REFLECT_HIKER": ("Mochileiro", "Male", 40),
    "BLUE_KALOS_REFLECT_FIGHTER": ("Lutadora", "Female", 48),
    "BLUE_KALOS_REFLECT_ACE": ("Treinadora de Elite", "Female", 100),
    "BLUE_KALOS_REFLECT_BELT": ("Faixa-Preta", "Male", 48),
}
TRAINERS = (
    ("BLUE_KALOS_R11_BRAINS_BRAWN", "Frank & Sly", (("MRMIME", 26, "male"), ("MACHOKE", 28, "male"))),
    ("BLUE_KALOS_REFLECT_HIKER", "Lane", (("LINOONE", 26, "male"),)),
    ("BLUE_KALOS_REFLECT_FIGHTER", "Hedvig", (("THROH", 25, "male"), ("HAWLUCHA", 26, "female"))),
    ("BLUE_KALOS_REFLECT_ACE", "Monique", (("DODUO", 24, "female"), ("GRANBULL", 24, "female"),
                                          ("HELIOPTILE", 25, "female"))),
    ("BLUE_KALOS_REFLECT_BELT", "Igor", (("SAWK", 28, "male"),)),
)
NPCS = {
    "REFLEXOS_ENTRADA": (
        (1401, (6, 16), "KALOS_REFLECT_LANE", "battle(:lane)"),
        (1402, (13, 13), "KALOS_REFLECT_HEDVIG", "battle(:hedvig)"),
        (1403, (24, 10), "KALOS_REFLECT_MONIQUE", "battle(:monique)"),
        (1404, (10, 4), "KALOS_REFLECT_NESTBALL", "reward(:nest_ball)"),
        (1405, (21, 16), "KALOS_REFLECT_MOONSTONE", "reward(:moon_stone)"),
    ),
    "REFLEXOS_B1": (
        (1401, (14, 15), "KALOS_REFLECT_TIERNO", "tierno"),
        (1402, (20, 12), "KALOS_REFLECT_IGOR", "battle(:igor)"),
        (1403, (9, 5), "KALOS_REFLECT_BLACKBELT", "reward(:black_belt)"),
        (1404, (16, 9), "KALOS_REFLECT_GUIDE", "junction"),
    ),
    "REFLEXOS_B2": ((1401, (7, 4), "KALOS_REFLECT_GYROBALL", "reward(:gyro_ball)"),),
    "REFLEXOS_SAIDA": ((1401, (16, 6), "KALOS_REFLECT_SHALOUR_SIGN", "east_sign"),),
    "SHALOUR": ((1401, (21, 11), "KALOS_SHALOUR_SIGN", "town_sign"),),
    "CENTRO_SHALOUR": ((1401, (7, 4), "KALOS_SHALOUR_NURSE", "heal"),),
}


def cave(width, height, rooms):
    area = Terrain(width, height, indoor=True)
    area.fill(1, 1, width - 2, height - 2, "wall")
    for rect in rooms:
        area.fill(*rect, INDOOR["floor"])
    return area


def cave_spec(area):
    # The helper selects only compatible already-installed Kanto tile indices.
    return dict(area.layout(), kanto_map_role="36", automatic_cave_palette=True)


def layouts(previous):
    trail = previous["R11"]
    # Retain the prior Geosenge transfer even if the new label order changes.
    trail["links"]["GEOSENGE"]["event"] = 1
    for x in range(28, 31):
        trail["local_tile_slots"][9][x] = trail["local_tile_slots"][9][27]
    trail["links"]["REFLEXOS_ENTRADA"] = {"trigger": [30, 9], "standing": [29, 9], "event": 2}
    trail["landmarks"].pop("entrada_reflexos_selada", None)
    trail["landmarks"]["entrada_reflexos"] = (30, 9)

    entry = cave(31, 23, (
        (2, 15, 11, 19), (6, 11, 16, 17), (12, 11, 18, 14), (16, 9, 23, 12),
        (20, 5, 27, 10), (23, 2, 25, 6), (4, 8, 8, 14), (5, 3, 12, 8),
        (11, 6, 14, 12), (19, 11, 25, 14), (20, 14, 23, 17),
    ))
    entry.port("R11", 3, 22, 3, 21)
    entry.fill(3, 19, 4, 21, INDOOR["floor"])
    entry.port("REFLEXOS_B1", 24, 2, 24, 3)
    entry.landmarks.update(arco_do_eco=(13, 12), escada_descendo=(24, 2))

    branch = cave(32, 23, (
        (4, 16, 13, 20), (7, 10, 12, 18), (7, 4, 11, 11), (10, 7, 20, 11),
        (12, 12, 21, 17), (15, 8, 17, 13), (19, 9, 26, 14), (24, 3, 29, 10),
        (20, 14, 25, 17), (23, 16, 28, 20), (12, 17, 15, 19),
    ))
    branch.port("REFLEXOS_ENTRADA", 4, 22, 4, 21)
    branch.fill(4, 20, 5, 21, INDOOR["floor"])
    branch.port("REFLEXOS_B2", 27, 20, 27, 19)
    branch.port("REFLEXOS_SAIDA", 28, 3, 28, 4)
    branch.landmarks.update(bifurcacao=(17, 9), escada_profunda=(27, 20), escada_leste=(28, 3))

    deep = cave(25, 19, (
        (17, 13, 21, 16), (15, 7, 19, 15), (7, 6, 16, 9),
        (5, 3, 9, 7), (5, 8, 8, 15), (7, 13, 16, 16),
    ))
    deep.port("REFLEXOS_B1", 20, 18, 20, 17)
    deep.fill(20, 16, 21, 17, INDOOR["floor"])
    deep.landmarks["camara_giro"] = (7, 4)

    eastern = cave(25, 17, (
        (2, 11, 8, 15), (6, 7, 11, 12), (9, 6, 17, 9), (15, 4, 22, 8),
        (20, 5, 23, 7), (8, 3, 13, 6),
    ))
    eastern.port("REFLEXOS_B1", 3, 16, 3, 15)
    eastern.port("SHALOUR", 24, 6, 23, 6)

    town = Terrain(37, 25)
    for rect in ((0, 17, 11, 19), (8, 13, 15, 19), (12, 10, 29, 14),
                 (25, 6, 28, 11), (27, 12, 33, 15), (16, 15, 19, 21)):
        town.path(*rect)
    for rect in ((2, 3, 10, 5), (2, 8, 5, 14), (2, 20, 11, 22), (21, 18, 28, 22),
                 (31, 3, 35, 7), (34, 15, 35, 21), (14, 1, 27, 3)):
        town.fill(*rect, "wall")
    town.facade(25, 3, door=True)
    town.facade(12, 5)
    town.facade(17, 5)
    town.facade(12, 19)
    town.facade(28, 16)
    town.port("REFLEXOS_SAIDA", 0, 18, 1, 18)
    town.port("CENTRO_SHALOUR", 26, 6, 26, 7, facade=True)
    town.landmarks.update(praca=(20, 12), frente_norte_selada=(22, 4), estrada_leste_selada=(35, 13))

    center = Terrain(15, 11, indoor=True)
    center.fill(3, 3, 11, 3, INDOOR["wall"])
    center.port("SHALOUR", 7, 10, 7, 9)
    return {"REFLEXOS_ENTRADA": cave_spec(entry), "REFLEXOS_B1": cave_spec(branch),
            "REFLEXOS_B2": cave_spec(deep), "REFLEXOS_SAIDA": cave_spec(eastern),
            "SHALOUR": town.layout(), "CENTRO_SHALOUR": center.layout()}


def seal_r11_entrance(events, ports):
    matches = [port for port in ports if port["target"] == "REFLEXOS_ENTRADA"]
    if (len(matches) != 1 or tuple(matches[0]["trigger"]) != (30, 9)
            or matches[0]["event"] != 2):
        raise ValueError("É preciso manter o portal original de R11 para a caverna.")
    event = events.get(matches[0]["event"])
    if (not event or event.attrs["@name"] != b"Kalos Portal REFLEXOS_ENTRADA"
            or (event.attrs["@x"], event.attrs["@y"]) != (30, 9)):
        raise ValueError("Porta física da Caverna dos Reflexos não encontrada.")
    pages = event.attrs["@pages"]
    original = pages[0].attrs["@list"] if len(pages) == 1 else ()
    if [op.attrs["@code"] for op in original] != [201, 0]:
        raise ValueError("A entrada de R11 deve usar a transferência nativa original.")
    transfer = original[0]
    transfer.attrs["@indent"] = 1
    blocked = command(355, b"BlueKalosReflection.cave_blocked")
    blocked.attrs["@indent"] = 1
    yes, no = command(0), command(0)
    yes.attrs["@indent"] = no.attrs["@indent"] = 1
    pages[0].attrs["@list"] = [
        command(111, 12, b"BlueKalosReflection.cave_open?"), transfer, yes,
        command(411), blocked, no, command(412), original[1],
    ]


def bind(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    if area == "R11":
        seal_r11_entrance(events, ports)
        sign = events.get(1303)
        if not sign or sign.attrs["@name"] != b"KALOS_R11_CAVE_SIGN":
            raise ValueError("Letreiro antigo da Rota 11 não encontrado.")
        sign.attrs["@pages"] = [event_page(script="BlueKalosReflection.route_sign", sprite=marker)]
    forbidden = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    forbidden |= {tuple(port[k]) for port in ports for k in ("trigger", "standing")}
    rows = NPCS.get(area, ())
    points = {point for _, point, _, _ in rows}
    if forbidden & points or not points <= walkable or len(points) != len(rows):
        raise ValueError(f"Posições ocupadas na Caverna dos Reflexos/Shalour: {area}")
    result = []
    for event_id, point, name, method in rows:
        x, y = point
        adjacent = {(x-1,y), (x+1,y), (x,y-1), (x,y+1)}
        if event_id in events or not adjacent & (walkable - forbidden - points):
            raise ValueError(f"Evento inacessível na Caverna dos Reflexos/Shalour: {name}")
        page = event_page(script=f"BlueKalosReflection.{method}", sprite=marker)
        events[event_id] = ruby("RPG::Event", id=event_id, name=name.encode("ascii"),
                                x=x, y=y, pages=[page])
        result.append({"event": event_id, "name": name, "tile": point})
    return result


def fragments(base, ids):
    if set(TYPES) & catalogue(base, "trainer_types"):
        raise ValueError("Tipos da Caverna dos Reflexos já instalados.")
    species = {species for _, species, _, _ in CAVE_TABLE}
    species |= {species for _, _, party in TRAINERS for species, _, _ in party}
    if missing := species - catalogue(base, "pokemon"):
        raise ValueError(f"Espécies da Caverna dos Reflexos ausentes: {sorted(missing)}")
    types, trainers, encounters = [], [], []
    for kind, (title, gender, money) in TYPES.items():
        types.extend((f"[{kind}]", f"Name = {title}", f"Gender = {gender}", f"BaseMoney = {money}", ""))
    for kind, name, party in TRAINERS:
        trainers.extend((f"[{kind},{name},0]", "LoseText = Boa batalha!"))
        for species, level, gender in party:
            trainers.extend((f"Pokemon = {species},{level}", f"    Gender = {gender}"))
        trainers.append("")
    for area in CAVE_AREAS:
        encounters.extend((f"[{ids[area]:03d}]", "Cave,15"))
        encounters.extend("    " + ",".join(map(str, row)) for row in CAVE_TABLE)
        encounters.append("")
    return {
        PBS_NAMES[0]: ("\n".join(types) + "\n").encode(),
        PBS_NAMES[1]: ("\n".join(trainers) + "\n").encode(),
        PBS_NAMES[2]: ("\n".join(encounters) + "\n").encode(),
        RUNTIME: Path(__file__).with_name(RUNTIME).read_bytes(),
    }
