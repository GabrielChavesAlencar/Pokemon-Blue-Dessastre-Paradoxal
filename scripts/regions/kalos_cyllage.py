"""Cyllage dry coastal approach, healing room and original 2D rock gym."""
from pathlib import Path

from build_johto_events import command, event_page, ruby
from kalos_opening_terrain import INDOOR, OUTDOOR, Terrain
from pbs import catalogue

LABELS = {
    "CYLLAGE": "Cyllage", "CENTRO_CYLLAGE": "Centro Pokemon de Cyllage",
    "GINASIO_CYLLAGE": "Ginasio de Cyllage",
}
META_LABELS = {
    "CYLLAGE": ("Cyllage", True), "CENTRO_CYLLAGE": ("Centro Pokémon de Cyllage", False),
    "GINASIO_CYLLAGE": ("Ginásio de Cyllage", False),
}
EDGES = (("R08_BAIXA", "CYLLAGE"), ("CYLLAGE", "CENTRO_CYLLAGE"),
         ("CYLLAGE", "GINASIO_CYLLAGE"))
GATE = EDGES[0]
RUNTIME = "KalosCyllage.rb"
PBS_NAMES = ("PBS/trainer_types_kalos_cyllage.txt", "PBS/trainers_kalos_cyllage.txt")
TYPES = {
    "BLUE_KALOS_GRANT": ("Líder", "Male", 160),
    "BLUE_KALOS_CYLLAGE_ACE_M": ("Treinador de Elite", "Male", 60),
    "BLUE_KALOS_CYLLAGE_ACE_F": ("Treinadora de Elite", "Female", 60),
    "BLUE_KALOS_CYLLAGE_HIKER": ("Montanhista", "Male", 56),
}
TRAINERS = (
    ("BLUE_KALOS_CYLLAGE_ACE_M", "Didier", (("DWEBBLE", 21, "male"), ("RELICANTH", 23, "male"))),
    ("BLUE_KALOS_CYLLAGE_ACE_F", "Manon", (("SOLROCK", 22, None), ("LUNATONE", 22, None))),
    ("BLUE_KALOS_CYLLAGE_HIKER", "Craig", (("ROGGENROLA", 24, "male"),)),
    ("BLUE_KALOS_CYLLAGE_HIKER", "Bernard", (("RHYHORN", 21, "male"), ("NOSEPASS", 21, "male"),
                                           ("ONIX", 21, "male"))),
)
ROSTER = (
    ("AMAURA", ("AURORABEAM", "ROCKTOMB", "THUNDERWAVE", "TAKEDOWN")),
    ("TYRUNT", ("ROCKTOMB", "BITE", "STOMP")),
)
NPCS = {
    "CYLLAGE": ((901, (12, 15), "KALOS_CYLLAGE_GUIDE", "town_guide"),),
    "CENTRO_CYLLAGE": ((901, (7, 4), "KALOS_CYLLAGE_NURSE", "center"),),
    "GINASIO_CYLLAGE": (
        (901, (6, 16), "KALOS_CYLLAGE_DIDIER", "trainer(:Didier)"),
        (902, (18, 16), "KALOS_CYLLAGE_MANON", "trainer(:Manon)"),
        (903, (7, 9), "KALOS_CYLLAGE_CRAIG", "trainer(:Craig)"),
        (904, (17, 9), "KALOS_CYLLAGE_BERNARD", "trainer(:Bernard)"),
        (905, (12, 3), "KALOS_LEADER_GRANT", "grant"),
    ),
}


def layouts(previous):
    coast = previous["R08_BAIXA"]
    for y in range(0, 4):
        coast["local_tile_slots"][y][10] = OUTDOOR["path"]
    coast["links"]["AQUARIO_AMBRETTE"]["event"] = 1
    coast["links"]["CYLLAGE"] = {"trigger": [10, 0], "standing": [10, 1], "event": 2}
    coast["landmarks"].pop("fronteira_cyllage", None)

    town = Terrain(37, 27)
    town.path(14, 16, 18, 26)
    town.path(5, 15, 30, 19)
    town.path(24, 7, 28, 17)
    town.path(15, 9, 26, 12)
    town.path(15, 5, 19, 9)
    town.path(8, 12, 11, 16)
    town.fill(2, 4, 6, 22, "wall")
    town.fill(31, 6, 35, 10, "wall")
    for x, y in ((8, 5), (15, 6), (28, 4), (23, 20), (8, 21)):
        town.facade(x, y)
    town.facade(8, 9, door=True)
    town.facade(23, 3, door=True)
    town.port("R08_BAIXA", 16, 26, 16, 25)
    town.port("CENTRO_CYLLAGE", 9, 12, 9, 13, facade=True)
    town.port("GINASIO_CYLLAGE", 24, 6, 24, 7, facade=True)
    town.landmarks.update(encosta_bicicletas=(27, 10), litoral=(3, 17),
                          fronteira_r10=(17, 1), caverna_norte_fechada=(34, 7))

    center = Terrain(15, 11, indoor=True)
    center.fill(3, 3, 11, 3, INDOOR["wall"])
    center.port("CYLLAGE", 7, 10, 7, 9)

    gym = Terrain(25, 23, indoor=True)
    gym.fill(1, 1, 23, 21, "wall")
    for rect in ((11, 19, 13, 22), (6, 17, 18, 20), (5, 13, 8, 18),
                 (16, 13, 19, 18), (6, 8, 9, 14), (15, 8, 18, 14),
                 (7, 6, 17, 10), (10, 2, 14, 8)):
        gym.fill(*rect, INDOOR["floor"])
    gym.port("CYLLAGE", 12, 22, 12, 21)
    gym.landmarks.update(cume=(12, 3), curva_esquerda=(7, 12),
                         curva_direita=(17, 12))
    gym_spec = gym.layout()
    gym_spec["kanto_map_role"] = "36"
    gym_spec["automatic_cave_palette"] = True

    return {"CYLLAGE": town.layout(), "CENTRO_CYLLAGE": center.layout(),
            "GINASIO_CYLLAGE": gym_spec}


def apply_gate(page):
    parts = page.attrs["@list"]
    transfer = parts[0]
    transfer.attrs["@indent"] = 1
    denial = command(355, b"BlueKalosCyllage.coast_blocked")
    denial.attrs["@indent"] = 1
    true_end, false_end = command(0), command(0)
    true_end.attrs["@indent"] = false_end.attrs["@indent"] = 1
    page.attrs["@list"] = [
        command(111, 12, b"BlueKalosCyllage.coast_open?"),
        transfer, true_end, command(411), denial, false_end, command(412), parts[1],
    ]


def bind_events(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    if area == "R08_BAIXA":
        sign = events.get(701)
        if not sign or sign.attrs["@name"] != b"KALOS_R08_COAST_SIGN":
            raise ValueError("Letreiro anterior da costa não encontrado.")
        sign.attrs["@pages"] = [event_page(script="BlueKalosCyllage.coast_sign", sprite=marker)]
    taken = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    taken |= {tuple(port[k]) for port in ports for k in ("trigger", "standing")}
    rows = NPCS.get(area, ())
    points = {point for _, point, _, _ in rows}
    if taken & points or not points <= walkable or len(points) != len(rows):
        raise ValueError(f"Posições ocupadas no lote Cyllage: {area}")
    records = []
    for event_id, pos, name, callback in rows:
        x, y = pos
        adj = {(x-1, y), (x+1, y), (x, y-1), (x, y+1)}
        if event_id in events or not adj & (walkable - taken - points):
            raise ValueError(f"Interação inacessível em Cyllage: {name}")
        page = event_page(script=f"BlueKalosCyllage.{callback}", sprite=marker)
        events[event_id] = ruby("RPG::Event", id=event_id, name=name.encode("ascii"),
                                x=x, y=y, pages=[page])
        records.append({"event": event_id, "name": name, "tile": pos})
    return records


def source_fragments(base):
    if set(TYPES) & catalogue(base, "trainer_types"):
        raise ValueError("Uma classe de Cyllage já está instalada.")
    species = {p for _, _, party in TRAINERS for p, _, _ in party} | {p for p, _ in ROSTER}
    moves = {m for _, move_list in ROSTER for m in move_list}
    if (species - catalogue(base, "pokemon")) or (moves - catalogue(base, "moves")):
        raise ValueError("O PBS desta instalação não contém o elenco e os movimentos de Cyllage.")
    types = []
    for klass, (name, gender, base_money) in TYPES.items():
        types.extend((f"[{klass}]", f"Name = {name}", f"BaseMoney = {base_money}",
                      f"Gender = {gender}", ""))
    trainers = []
    for klass, name, party in TRAINERS:
        trainers.extend((f"[{klass},{name},0]", "LoseText = Boa escalada!"))
        for ident, level, gender in party:
            trainers.append(f"Pokemon = {ident},{level}")
            if gender:
                trainers.append(f"    Gender = {gender}")
        trainers.append("")
    trainers.extend(("[BLUE_KALOS_GRANT,Grant,0]", "LoseText = Você chegou ao cume!"))
    for ident, move_list in ROSTER:
        trainers.extend((f"Pokemon = {ident},25", "    Gender = male", "    AbilityIndex = 0",
                         "    Moves = " + ",".join(move_list)))
    return {
        PBS_NAMES[0]: ("\n".join(types) + "\n").encode(),
        PBS_NAMES[1]: ("\n".join(trainers) + "\n").encode(),
        RUNTIME: Path(__file__).with_name(RUNTIME).read_bytes(),
    }
