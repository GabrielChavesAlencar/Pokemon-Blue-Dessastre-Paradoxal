"""R04 / Lumiose Sul / Sycamore source. Authored layouts, installed Kanto tiles."""
from pathlib import Path

from build_johto_events import command, event_page, ruby
from kalos_opening_terrain import INDOOR, OUTDOOR, Terrain
from pbs import catalogue

LABELS = {
    "R04": "Rota 4 - Caminho dos Jardins",
    "LUMIOSE_SUL": "Lumiose - Avenida Sul",
    "LAB_SYCAMORE": "Laboratorio do Professor Sycamore",
}
META_LABELS = {
    "R04": ("Rota 4 · Caminho dos Jardins", True),
    "LUMIOSE_SUL": ("Lumiose · Avenida Sul", True),
    "LAB_SYCAMORE": ("Laboratório do Professor Sycamore", False),
}
EDGES = (("SANTALUNE", "R04"), ("R04", "LUMIOSE_SUL"),
         ("LUMIOSE_SUL", "LAB_SYCAMORE"))
RUNTIME = "KalosPostViola.rb"
NPCS = {
    "R04": ((301, (12, 4), "KALOS_SINA", "sina"),
            (302, (18, 4), "KALOS_DEXIO", "dexio")),
    "LAB_SYCAMORE": ((301, (8, 13), "KALOS_LAB_RECEPTION", "reception"),
                     (302, (10, 3), "KALOS_PROF_SYCAMORE", "sycamore")),
}
ROSTER = (
    ("BULBASAUR", ("TACKLE", "GROWL", "LEECHSEED", "VINEWHIP")),
    ("CHARMANDER", ("SCRATCH", "GROWL", "EMBER", "SMOKESCREEN")),
    ("SQUIRTLE", ("TACKLE", "TAILWHIP", "WATERGUN", "WITHDRAW")),
)
PBS_NAMES = (
    "PBS/trainers_kalos_post_viola.txt", "PBS/trainer_types_kalos_post_viola.txt",
    "PBS/encounters_kalos_post_viola.txt",
)


# Average the red/yellow flower distributions into one shared land table;
# visual form colors are not promised in this no-new-assets adaptation.
ENCOUNTERS = (
    (20, "LEDYBA", 6, 8), (5, "RALTS", 8, 8), (10, "SKITTY", 8, 8),
    (10, "BUDEW", 8, 8), (20, "COMBEE", 6, 8), (35, "FLABEBE", 6, 8),
)


def layouts(opening):
    # Add R04 after the existing three Santalune links in alphabetic event
    # order. Keep R22 a non-portal frontier. This edits only the in-memory
    # copy of the opening terrain, not its saved symbolic geometry.
    santalune = opening["SANTALUNE"]
    santalune["local_tile_slots"][0][15] = OUTDOOR["path"]
    santalune["local_tile_slots"][1][15] = OUTDOOR["path"]
    santalune["links"]["R04"] = {"trigger": [15, 0], "standing": [15, 1]}
    santalune["landmarks"].pop("frontier_r04", None)

    # Three garden terraces, a central fountain outline, hedge mazes on
    # the north side and a broad path from the south to the northern gate.
    r04 = Terrain(31, 33)
    r04.path(13, 0, 17, 32)
    r04.path(7, 12, 23, 20)
    for rect in ((1, 3, 10, 3), (1, 3, 1, 10), (1, 10, 8, 10),
                 (10, 3, 10, 8), (4, 5, 8, 5), (4, 5, 4, 8),
                 (5, 8, 7, 8), (20, 3, 29, 3), (29, 3, 29, 10),
                 (22, 10, 29, 10), (20, 3, 20, 8), (22, 5, 26, 5),
                 (26, 5, 26, 8), (23, 8, 25, 8),
                 (5, 24, 10, 25), (20, 24, 25, 25),
                 (4, 28, 9, 28), (21, 28, 26, 28)):
        r04.fill(*rect, "wall")
    r04.fill(14, 15, 16, 17, "wall")
    r04.path(11, 14, 13, 18)
    r04.path(17, 14, 19, 18)
    r04.port("SANTALUNE", 15, 32, 15, 31)
    r04.port("LUMIOSE_SUL", 15, 0, 15, 1)
    r04.landmarks.update(fonte_perle=(15, 16), jardim_oeste=(5, 7),
                         jardim_leste=(25, 7), portao_lumiose=(15, 0))

    # Broad avenue with a radial junction and three neighborhood lanes.
    # The tower, north sector, and road to R05 intentionally get no ports.
    city = Terrain(43, 31)
    city.path(19, 18, 23, 30)
    city.path(3, 17, 39, 20)
    city.path(17, 11, 25, 22)
    for step in range(8):
        city.path(16 - step, 12 + step, 17 - step, 13 + step)
        city.path(25 + step, 12 + step, 26 + step, 13 + step)
    city.path(23, 19, 31, 22)
    city.path(26, 12, 31, 18)
    city.path(19, 8, 23, 12)
    for x, y in ((7, 8), (13, 6), (25, 7), (33, 8), (4, 22),
                 (11, 23), (32, 23)):
        city.facade(x, y)
    city.facade(27, 13, door=True)
    city.facade(32, 13)
    city.fill(18, 5, 24, 6, "wall")
    city.port("R04", 21, 30, 21, 29)
    city.port("LAB_SYCAMORE", 28, 16, 28, 17, facade=True)
    city.landmarks.update(laboratorio=(28, 16), vert_distrito=(25, 19),
                          avenida=(15, 18), fronteira_torre=(21, 7),
                          fronteira_r05=(1, 18))

    # One necessary laboratory, not a MapID for each floor or office.
    # A connected central spine adapts the reception and research room.
    lab = Terrain(21, 17, indoor=True)
    for rect in ((1, 7, 6, 7), (14, 7, 19, 7),
                 (2, 3, 5, 4), (15, 3, 18, 4),
                 (2, 10, 5, 10), (15, 10, 18, 10)):
        lab.fill(*rect, INDOOR["wall"])
    lab.fill(7, 9, 13, 9, INDOOR["wall"])
    lab.fill(9, 9, 11, 9, INDOOR["floor"])
    lab.port("LUMIOSE_SUL", 10, 16, 10, 15)
    lab.landmarks.update(recepcao=(8, 13), corredor=(10, 8),
                         sala_pesquisa=(10, 3))
    return {"R04": r04.layout(), "LUMIOSE_SUL": city.layout(),
            "LAB_SYCAMORE": lab.layout()}


def gate_r04(page):
    original = page.attrs["@list"]
    transfer = original[0]
    transfer.attrs["@indent"] = 1
    closed_message = command(355, b"BlueKalosPostViola.r04_blocked")
    closed_message.attrs["@indent"] = 1
    yes_end, no_end = command(0), command(0)
    yes_end.attrs["@indent"] = no_end.attrs["@indent"] = 1
    page.attrs["@list"] = [
        command(111, 12, b"BlueKalosPostViola.r04_open?"),
        transfer, yes_end, command(411), closed_message, no_end, command(412), original[1],
    ]


def bind_events(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    taken = {(event.attrs["@x"], event.attrs["@y"]) for event in events.values()}
    taken |= {tuple(port[k]) for port in ports for k in ("trigger", "standing")}
    rows = NPCS.get(area, ())
    positions = {pos for _, pos, _, _ in rows}
    if taken & positions or not positions <= walkable or len(rows) != len(positions):
        raise ValueError(f"Posições dos eventos pós-Viola não são seguras: {area}")
    records = []
    for event_id, pos, name, method in rows:
        x, y = pos
        adjacent = {(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)}
        if event_id in events or not adjacent & (walkable - taken - positions):
            raise ValueError(f"Evento pós-Viola inacessível: {name}")
        events[event_id] = ruby("RPG::Event", id=event_id, name=name.encode("ascii"), x=x, y=y,
                                pages=[event_page(script=f"BlueKalosPostViola.{method}", sprite=marker)])
        records.append({"event": event_id, "name": name, "tile": pos})
    return records


def draft_pbs(base, ids):
    trainer_type = "BLUE_KALOS_SYCAMORE"
    if trainer_type in catalogue(base, "trainer_types"):
        raise ValueError("O tipo Sycamore já pertence a uma instalação.")
    species = ({ident for ident, _ in ROSTER} |
               {ident for _, ident, _, _ in ENCOUNTERS}) - catalogue(base, "pokemon")
    missing_moves = {move for _, moves in ROSTER for move in moves} - catalogue(base, "moves")
    if species or missing_moves:
        raise ValueError(f"PBS Sycamore incompleto: espécies {sorted(species)}; golpes {sorted(missing_moves)}")
    trainer = [f"[{trainer_type},Sycamore,0]", "LoseText = Impressionante!"]
    for ident, moves in ROSTER:
        trainer.extend((f"Pokemon = {ident},10", "    Gender = male",
                        "    AbilityIndex = 0", "    Moves = " + ",".join(moves)))
    types = (f"[{trainer_type}]\nName = Professor\nBaseMoney = 140\n"
             "Gender = Male\nSkillLevel = 40\n")
    if sum(weight for weight, *_ in ENCOUNTERS) != 100:
        raise ValueError("Pesos incorretos para a Rota 4.")
    grass = [f"[{ids['R04']:03d}]", "Land,25"]
    grass.extend("    " + ",".join(map(str, row)) for row in ENCOUNTERS)
    return {
        PBS_NAMES[2]: ("\n".join(grass) + "\n").encode("utf-8"),
        PBS_NAMES[0]: ("\n".join(trainer) + "\n").encode("utf-8"),
        PBS_NAMES[1]: types.encode("utf-8"),
        RUNTIME: Path(__file__).with_name(RUNTIME).read_bytes(),
    }
