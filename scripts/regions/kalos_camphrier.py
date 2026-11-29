"""West of Lumiose: source-only authoring with installed Kanto tile roles."""
from pathlib import Path

from build_johto_events import command, event_page, ruby
from kalos_opening_terrain import INDOOR, OUTDOOR, Terrain

LABELS = {
    "R05": "Rota 5 - Caminho da Encosta",
    "CAMPHRIER": "Camphrier",
    "SHABBONEAU": "Castelo Shabboneau",
    "R07_LESTE": "Rota 7 - Acesso Leste",
    "R06": "Rota 6 - Alameda do Palacio",
    "PARFUM_JARDIM": "Palacio Parfum - Jardins",
}
META_LABELS = {
    "R05": ("Rota 5 · Caminho da Encosta", True),
    "CAMPHRIER": ("Camphrier", True),
    "SHABBONEAU": ("Castelo Shabboneau", False),
    "R07_LESTE": ("Rota 7 · Acesso Leste", True),
    "R06": ("Rota 6 · Alameda do Palácio", True),
    "PARFUM_JARDIM": ("Palácio Parfum · Jardins", True),
}
EDGES = (
    ("LUMIOSE_SUL", "R05"), ("R05", "CAMPHRIER"),
    ("CAMPHRIER", "SHABBONEAU"), ("CAMPHRIER", "R07_LESTE"),
    ("R07_LESTE", "R06"), ("R06", "PARFUM_JARDIM"),
)
RUNTIME = "KalosCamphrier.rb"
GATES = {
    ("LUMIOSE_SUL", "R05"): ("r05", "sycamore_partner"),
    ("R07_LESTE", "R06"): ("r06", "shabboneau_briefed"),
}
NPCS = {
    "CAMPHRIER": ((401, (15, 12), "KALOS_CASTLE_GUIDE", "find_castle"),),
    "SHABBONEAU": ((401, (9, 4), "KALOS_SHABBONEAU_KEEPER", "keeper"),),
    "R07_LESTE": ((401, (6, 8), "KALOS_CLOSED_BRIDGE_SIGN", "bridge_sign"),),
    "PARFUM_JARDIM": (
        (401, (17, 26), "KALOS_PARFUM_BUTLER", "butler"),
        (402, (7, 14), "KALOS_SHAUNA_WEST", "shauna(:west)"),
        (403, (23, 14), "KALOS_SHAUNA_EAST", "shauna(:east)"),
        (404, (10, 9), "KALOS_TRACKS_WEST", "tracks(:west)"),
        (405, (20, 9), "KALOS_TRACKS_EAST", "tracks(:east)"),
    ),
}


def layouts(opening):
    lumiose = opening["LUMIOSE_SUL"]
    lumiose["local_tile_slots"][18][0] = OUTDOOR["path"]
    lumiose["local_tile_slots"][18][1] = OUTDOOR["path"]
    lumiose["links"]["R05"] = {"trigger": [0, 18], "standing": [1, 18]}
    lumiose["landmarks"].pop("fronteira_r05", None)

    # Eastern park bowl and switchback trail towards the town in the west.
    r05 = Terrain(35, 24)
    r05.path(27, 14, 34, 17)
    r05.path(23, 14, 30, 17)
    r05.path(23, 8, 26, 15)
    r05.path(12, 8, 26, 11)
    r05.path(12, 8, 15, 16)
    r05.path(0, 13, 15, 16)
    for rect in ((2, 3, 9, 4), (4, 5, 6, 9), (9, 9, 11, 12),
                 (16, 4, 21, 6), (16, 12, 22, 12), (27, 6, 31, 7),
                 (31, 9, 32, 12), (27, 11, 28, 13), (17, 17, 24, 19),
                 (5, 18, 11, 20), (26, 19, 32, 21)):
        r05.fill(*rect, "wall")
    r05.path(26, 18, 33, 18)
    r05.landmarks.update(parque_patins=(29, 18), encosta=(17, 10))
    r05.port("LUMIOSE_SUL", 34, 15, 33, 15)
    r05.port("CAMPHRIER", 0, 14, 1, 14)

    town = Terrain(33, 22)
    town.path(0, 13, 32, 16)
    town.path(13, 7, 17, 15)
    town.fill(3, 3, 11, 4, "wall")
    town.fill(21, 3, 29, 4, "wall")
    town.facade(14, 3, door=True)
    for x, y in ((2, 7), (7, 8), (23, 7), (27, 17), (4, 17), (11, 17)):
        town.facade(x, y)
    town.port("R05", 32, 14, 31, 14)
    town.port("R07_LESTE", 0, 14, 1, 14)
    town.port("SHABBONEAU", 15, 6, 15, 7, facade=True)
    town.landmarks.update(muralha_castelo=(15, 3), praca=(14, 15))

    castle = Terrain(19, 13, indoor=True)
    for rect in ((2, 2, 5, 3), (13, 2, 16, 3), (2, 7, 5, 8), (13, 7, 16, 8)):
        castle.fill(*rect, INDOOR["wall"])
    castle.port("CAMPHRIER", 9, 12, 9, 11)
    castle.landmarks.update(guardiao=(9, 4))

    # Only the completed eastern fork. The obstacle toward the future
    # bridge has no portal, encounter, permit, or battle metadata.
    fork = Terrain(21, 17)
    fork.path(5, 8, 20, 11)
    fork.path(9, 0, 12, 9)
    fork.fill(1, 6, 4, 12, "wall")
    fork.port("CAMPHRIER", 20, 9, 19, 9)
    fork.port("R06", 10, 0, 10, 1)
    fork.landmarks.update(fronteira_ponte=(4, 9))

    way = Terrain(19, 24)
    way.path(7, 0, 11, 23)
    for rect in ((2, 2, 5, 10), (2, 14, 5, 21),
                 (13, 2, 16, 10), (13, 14, 16, 21)):
        way.fill(*rect, "wall")
    way.port("R07_LESTE", 9, 23, 9, 22)
    way.port("PARFUM_JARDIM", 9, 0, 9, 1)

    garden = Terrain(31, 29)
    garden.fill(2, 2, 28, 20, "wall")
    for rect in ((5, 4, 26, 6), (5, 5, 8, 23), (22, 5, 25, 23),
                 (7, 12, 23, 15), (9, 8, 12, 12), (18, 8, 21, 12),
                 (7, 22, 23, 27), (13, 17, 17, 26), (12, 10, 19, 12)):
        garden.path(*rect)
    garden.facade(12, 1)
    garden.facade(17, 1)
    garden.port("R06", 15, 28, 15, 27)
    garden.landmarks.update(labirinto_furfrou=(15, 12), posto_oeste=(7, 14),
                            posto_leste=(23, 14), fachada_palacio=(15, 1))
    return {"R05": r05.layout(), "CAMPHRIER": town.layout(),
            "SHABBONEAU": castle.layout(), "R07_LESTE": fork.layout(),
            "R06": way.layout(), "PARFUM_JARDIM": garden.layout()}


def apply_gate(page, gate):
    original = page.attrs["@list"]
    transfer = original[0]
    transfer.attrs["@indent"] = 1
    denial = command(355, f"BlueKalosCamphrier.{gate}_blocked".encode("ascii"))
    denial.attrs["@indent"] = 1
    yes_end, no_end = command(0), command(0)
    yes_end.attrs["@indent"] = no_end.attrs["@indent"] = 1
    page.attrs["@list"] = [
        command(111, 12, f"BlueKalosCamphrier.{gate}_open?".encode("ascii")),
        transfer, yes_end, command(411), denial, no_end, command(412), original[1],
    ]


def bind_events(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    taken = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    taken |= {tuple(port[k]) for port in ports for k in ("trigger", "standing")}
    definitions = NPCS.get(area, ())
    positions = {pos for _, pos, _, _ in definitions}
    if positions & taken or not positions <= walkable or len(positions) != len(definitions):
        raise ValueError(f"Posições ocupadas na extensão Camphrier: {area}")
    records = []
    for event_id, point, name, callback in definitions:
        x, y = point
        adjacent = {(x+1, y), (x-1, y), (x, y+1), (x, y-1)}
        if event_id in events or not adjacent & (walkable - taken - positions):
            raise ValueError(f"Evento inacessível em Camphrier: {name}")
        script = f"BlueKalosCamphrier.{callback}"
        events[event_id] = ruby("RPG::Event", id=event_id, name=name.encode("ascii"), x=x, y=y,
                                pages=[event_page(script=script, sprite=marker)])
        records.append({"event": event_id, "name": name, "tile": point})
    return records


def runtime_source():
    return Path(__file__).with_name(RUNTIME).read_bytes()
