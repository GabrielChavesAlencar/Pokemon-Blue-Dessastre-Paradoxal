"""Ambrette between the two levels of Route 8, with functional interiors."""
from pathlib import Path

from build_johto_events import event_page, ruby
from kalos_opening_terrain import INDOOR, OUTDOOR, Terrain

LABELS = {
    "AMBRETTE": "Ambrette", "LAB_FOSSEIS": "Ambrette - Laboratorio de Fosseis",
    "AQUARIO_AMBRETTE": "Ambrette - Aquario", "R08_BAIXA": "Rota 8 - Caminho Costeiro",
}
META_LABELS = {
    "AMBRETTE": ("Ambrette", True),
    "LAB_FOSSEIS": ("Laboratório de Fósseis de Ambrette", False),
    "AQUARIO_AMBRETTE": ("Aquário de Ambrette", False),
    "R08_BAIXA": ("Rota 8 · Caminho costeiro", True),
}
EDGES = (
    ("R08_ALTA", "AMBRETTE"), ("AMBRETTE", "LAB_FOSSEIS"),
    ("AMBRETTE", "AQUARIO_AMBRETTE"), ("AQUARIO_AMBRETTE", "R08_BAIXA"),
)
RUNTIME = "KalosAmbrette.rb"
NPCS = {
    "AMBRETTE": ((701, (18, 13), "KALOS_AMBRETTE_GUIDE", "town_guide"),),
    "LAB_FOSSEIS": ((701, (8, 4), "KALOS_FOSSIL_ASSISTANT", "lab_restore"),),
    "AQUARIO_AMBRETTE": ((701, (8, 11), "KALOS_AMBRETTE_FISHERMAN", "old_rod"),),
    "R08_BAIXA": ((701, (9, 5), "KALOS_R08_COAST_SIGN", "coast_sign"),),
}


def layouts(previous):
    cliff = previous["R08_ALTA"]
    # Add the southern path through the existing bluff wall. Its cave
    # transfer was event 1 before AMBRETTE, which sorts earlier.
    for y in range(12, 19):
        for x in range(10, 13):
            cliff["local_tile_slots"][y][x] = OUTDOOR["path"]
    cliff["links"]["CAVERNA_CONEXAO"]["event"] = 1
    cliff["links"]["AMBRETTE"] = {"trigger": [11, 18], "standing": [11, 17], "event": 2}
    cliff["landmarks"].pop("fronteira_ambrette", None)

    town = Terrain(35, 23)
    town.path(24, 0, 28, 16)
    town.path(3, 11, 32, 15)
    town.path(9, 6, 12, 13)
    town.path(17, 6, 21, 15)
    town.fill(2, 2, 22, 3, "wall")
    town.fill(2, 19, 32, 20, "wall")
    town.facade(8, 4, door=True)
    town.facade(17, 4, door=True)
    for x, y in ((3, 5), (24, 5), (27, 16), (4, 15), (14, 15)):
        town.facade(x, y)
    town.port("R08_ALTA", 26, 0, 26, 1)
    town.port("AQUARIO_AMBRETTE", 9, 7, 9, 8, facade=True)
    town.port("LAB_FOSSEIS", 18, 7, 18, 8, facade=True)
    town.landmarks.update(falesia=(12, 19), fronteira_r09=(33, 14))

    lab = Terrain(17, 13, indoor=True)
    lab.fill(3, 3, 13, 3, INDOOR["wall"])
    lab.fill(2, 6, 4, 7, INDOOR["wall"])
    lab.fill(12, 6, 14, 7, INDOOR["wall"])
    lab.port("AMBRETTE", 8, 12, 8, 11)
    lab.landmarks.update(restauro=(8, 4))

    aquarium = Terrain(21, 15, indoor=True)
    aquarium.fill(1, 6, 7, 8, INDOOR["wall"])
    aquarium.fill(13, 6, 19, 8, INDOOR["wall"])
    aquarium.fill(3, 3, 7, 3, INDOOR["wall"])
    aquarium.fill(13, 3, 17, 3, INDOOR["wall"])
    aquarium.fill(3, 11, 5, 11, INDOOR["wall"])
    aquarium.fill(15, 11, 17, 11, INDOOR["wall"])
    aquarium.port("AMBRETTE", 10, 14, 10, 13)
    aquarium.port("R08_BAIXA", 10, 0, 10, 1)
    aquarium.landmarks.update(sala_alta=(10, 11), escadas_praia=(10, 7),
                              sala_baixa=(10, 4))

    # The dry playable stripe is complete. Ocean, Surf ledges, trainers,
    # and the northward destination do not receive fabricated exits.
    coast = Terrain(23, 25)
    coast.fill(1, 1, 5, 22, "wall")
    coast.fill(17, 1, 21, 8, "wall")
    coast.fill(16, 15, 21, 18, "wall")
    coast.fill(7, 1, 15, 2, "wall")
    coast.path(10, 17, 14, 24)
    coast.path(8, 8, 14, 19)
    coast.path(8, 3, 11, 8)
    coast.path(7, 10, 17, 12)
    coast.port("AQUARIO_AMBRETTE", 12, 24, 12, 23)
    coast.landmarks.update(trilha_seca=(11, 10), margem_costeira=(6, 13),
                           fronteira_cyllage=(10, 2))

    return {"AMBRETTE": town.layout(), "LAB_FOSSEIS": lab.layout(),
            "AQUARIO_AMBRETTE": aquarium.layout(), "R08_BAIXA": coast.layout()}


def bind_events(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    if area == "R08_ALTA":
        sign = events.get(601)
        if not sign or sign.attrs["@name"] != b"KALOS_R08_CLIFF_SIGN":
            raise ValueError("Letreiro anterior da Rota 8 não encontrado.")
        sign.attrs["@pages"] = [event_page(script="BlueKalosAmbrette.cliff_sign", sprite=marker)]
    reserved = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    reserved |= {tuple(port[k]) for port in ports for k in ("trigger", "standing")}
    definitions = NPCS.get(area, ())
    positions = {point for _, point, _, _ in definitions}
    if positions & reserved or not positions <= walkable or len(positions) != len(definitions):
        raise ValueError(f"Posições ocupadas no lote Ambrette: {area}")
    records = []
    for event_id, point, name, callback in definitions:
        x, y = point
        adjacent = {(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)}
        if event_id in events or not adjacent & (walkable - reserved - positions):
            raise ValueError(f"Interação inacessível em Ambrette: {name}")
        events[event_id] = ruby("RPG::Event", id=event_id, name=name.encode("ascii"), x=x, y=y,
                                pages=[event_page(script=f"BlueKalosAmbrette.{callback}", sprite=marker)])
        records.append({"event": event_id, "name": name, "tile": point})
    return records


def runtime_source():
    return Path(__file__).with_name(RUNTIME).read_bytes()
