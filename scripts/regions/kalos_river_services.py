"""Optional playable services for the western Route 7 branch."""
from pathlib import Path

from build_johto_events import event_page, ruby
from kalos_opening_terrain import FACADE, INDOOR, OUTDOOR, Terrain

LABELS = {
    "CRECHE_R07": "Rota 7 - Creche de Kalos",
    "CAMPOS_BERRIES": "Rota 7 - Campos de Berries",
}
META_LABELS = {
    "CRECHE_R07": ("Creche de Kalos", False),
    "CAMPOS_BERRIES": ("Campos de Berries", True),
}
EDGES = (("R07_OESTE", "CRECHE_R07"), ("R07_OESTE", "CAMPOS_BERRIES"))
RUNTIME = "KalosRiverServices.rb"
PLOTS = tuple((4 + 2 * col, 5 + 2 * row) for row in range(6) for col in range(6))
NPCS = {
    "CRECHE_R07": ((1200, (8, 4), "KALOS_R07_DAYCARE_COUNTER", "counter"),),
    "CAMPOS_BERRIES": (
        (1200, (10, 18), "KALOS_R07_BERRY_CARETAKER", "caretaker"),
        *((1200 + n, point, f"KALOS_R07_PLOT_{n:02d}", f"plot({n})")
          for n, point in enumerate(PLOTS, 1)),
    ),
}


def layouts(previous):
    west = previous["R07_OESTE"]
    west["links"]["R07_LESTE"]["event"] = 1
    # Existing Chateau/Cave explicit events 2 and 3, if present, stay put.
    # We reserve neither slot in bundle modes where those gates are absent.
    rows = west["local_tile_slots"]
    for dy, line in enumerate(FACADE):
        for dx, tile in enumerate(line):
            rows[5 + dy][28 + dx] = (385, 1993 if (dx, dy) == (1, 3) else tile)
    for y in range(9, 12):
        rows[y][29] = OUTDOOR["path"]
    west["links"]["CRECHE_R07"] = {"trigger": [29, 8], "standing": [29, 9], "event": 4}
    for y in range(15, 23):
        for x in (11, 12, 13):
            rows[y][x] = OUTDOOR["path"]
    west["links"]["CAMPOS_BERRIES"] = {"trigger": [12, 22], "standing": [12, 21], "event": 5}
    west["landmarks"].update(creche=(29, 8), trilha_campos=(12, 21))

    childcare = Terrain(17, 13, indoor=True)
    childcare.fill(3, 3, 13, 3, INDOOR["wall"])
    childcare.fill(2, 6, 4, 7, INDOOR["wall"])
    childcare.fill(12, 6, 14, 7, INDOOR["wall"])
    childcare.port("R07_OESTE", 8, 12, 8, 11)

    orchard = Terrain(23, 23)
    orchard.path(9, 17, 13, 22)
    for y in range(4, 17):
        orchard.path(3, y, 15, y)
    for x, y in ((2, 2), (16, 2), (17, 8), (2, 17), (17, 17)):
        orchard.fill(x, y, x+3, y, "wall")
    for x, y in PLOTS:
        orchard.cells[y][x] = OUTDOOR["ground"]
    orchard.port("R07_OESTE", 11, 22, 11, 21)
    orchard.landmarks.update(canteiros=PLOTS, regador_comunitario=(10, 18))

    return {"CRECHE_R07": childcare.layout(), "CAMPOS_BERRIES": orchard.layout()}


def bind_events(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    claimed = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    claimed |= {tuple(port[key]) for port in ports for key in ("trigger", "standing")}
    definitions = NPCS.get(area, ())
    points = {point for _, point, _, _ in definitions}
    if points & claimed or not points <= walkable or len(points) != len(definitions):
        raise ValueError(f"Posições ocupadas nas instalações da Rota 7: {area}")
    output = []
    for event_id, point, name, method in definitions:
        x, y = point
        adjacent = {(x-1, y), (x+1, y), (x, y-1), (x, y+1)}
        if event_id in events or not adjacent & (walkable - claimed - points):
            raise ValueError(f"Acesso bloqueado nas instalações da Rota 7: {name}")
        page = event_page(script=f"BlueKalosRiverServices.{method}", sprite=marker)
        events[event_id] = ruby("RPG::Event", id=event_id, name=name.encode("ascii"),
                                x=x, y=y, pages=[page])
        output.append({"event": event_id, "name": name, "tile": point})
    return output


def runtime_source():
    return Path(__file__).with_name(RUNTIME).read_bytes()
