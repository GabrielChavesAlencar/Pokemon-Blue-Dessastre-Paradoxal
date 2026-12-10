"""Original Route 17 approach; no active crossing of the deep snow."""
from pathlib import Path

from build_johto_events import command, event_page, ruby
from kalos_opening_terrain import OUTDOOR, Terrain
from pbs import catalogue

RUNTIME = "KalosRoute17Trail.rb"
PBS_NAMES = ("PBS/encounters_kalos_route17_approach.txt",)
LABELS = {"R17_PORTAO": "Rota 17 - Posto de Montanha", "R17_TRILHA_BAIXA": "Rota 17 - Trilha Baixa"}
META_LABELS = {"R17_PORTAO": ("Rota 17 · Posto de Montanha", True),
               "R17_TRILHA_BAIXA": ("Rota 17 · Trilha Baixa", True)}
EDGES = (("DENDEMILLE", "R17_PORTAO"), ("R17_PORTAO", "R17_TRILHA_BAIXA"))
GATE = EDGES[0]
GRASS_RECTS = {"R17_TRILHA_BAIXA": ((7, 7, 10, 9), (16, 13, 20, 15), (24, 15, 27, 16))}
LAND = ((40, "DELIBIRD", 38, 40), (30, "SNOVER", 38, 39),
        (29, "SNEASEL", 38, 40), (1, "ABOMASNOW", 40, 40))
ACTIONS = {
    "R17_PORTAO": ((3901, (11, 11), "R17_OUTPOST", "station"),
                   (3902, (14, 5), "R17_NORTH_MARKER", "ridge")),
    "R17_TRILHA_BAIXA": ((3901, (21, 14), "R17_SNOW_WARNING", "snowbank"),
                         (3902, (8, 4), "R17_RIDGELINE_FIND", "rare_candy")),
}


def layouts(previous):
    town = previous["DENDEMILLE"]
    town["local_tile_slots"][17][34] = OUTDOOR["path"]
    town["local_tile_slots"][17][33] = OUTDOOR["path"]
    town["links"]["R17_PORTAO"] = {"trigger": [34, 17], "standing": [33, 17], "event": 5}
    town["landmarks"].pop("estrada_leste_selada", None)
    town["landmarks"]["saida_r17"] = (34, 17)

    gate = Terrain(25, 19)
    gate.fill(1, 1, 23, 17, "wall")
    for rc in ((1, 10, 9, 15), (6, 9, 17, 13), (10, 6, 16, 10), (12, 4, 15, 7),
               (14, 11, 21, 16), (18, 14, 23, 16)):
        gate.path(*rc)
    gate.port("DENDEMILLE", 0, 13, 1, 13)
    gate.port("R17_TRILHA_BAIXA", 24, 15, 23, 15)
    gate.links["DENDEMILLE"]["event"] = 1
    gate.links["R17_TRILHA_BAIXA"]["event"] = 2
    gate.landmarks.update(posto=(11, 11), costao=(14, 5))

    trail = Terrain(35, 23)
    trail.fill(1, 1, 33, 21, "wall")
    for rc in ((1, 14, 12, 17), (6, 8, 10, 16), (7, 4, 10, 9), (11, 12, 17, 15),
               (16, 11, 21, 15), (16, 14, 25, 17), (24, 15, 29, 17), (27, 16, 29, 19)):
        trail.path(*rc)
    trail.port("R17_PORTAO", 0, 15, 1, 15)
    # The deep field is a hard boundary. No warp, mount flag or teleporter.
    # The adjacent dry plateau is the safe anchor for a separately approved mount.
    trail.landmarks.update(frente_neve_profunda=(30, 17), plato_seco=(29, 17))
    return {"R17_PORTAO": gate.layout(), "R17_TRILHA_BAIXA": trail.layout()}


def gate(page):
    old = page.attrs["@list"]
    transfer = old[0]
    transfer.attrs["@indent"] = 1
    blocked = command(355, b"BlueKalosRoute17Trail.blocked")
    blocked.attrs["@indent"] = 1
    yes, no = command(0), command(0)
    yes.attrs["@indent"] = no.attrs["@indent"] = 1
    page.attrs["@list"] = [command(111, 12, b"BlueKalosRoute17Trail.open?"), transfer, yes,
                          command(411), blocked, no, command(412), old[1]]


def bind(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    if area == "DENDEMILLE":
        post = events.get(3704)
        if post is None or post.attrs["@name"] != b"DENDEMILLE_EAST_WATCH":
            raise ValueError("Posto leste de Dendemille não encontrado.")
        post.attrs["@pages"] = [event_page(script="BlueKalosRoute17Trail.east_post", sprite=marker)]
    taken = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    taken |= {tuple(port[k]) for k in ("trigger", "standing") for port in ports}
    rows = ACTIONS.get(area, ())
    points = {point for _, point, _, _ in rows}
    if taken & points or not points <= walkable or len(points) != len(rows):
        raise ValueError(f"Interação da Rota 17 em parede ou portal: {area}")
    out = []
    for number, (x, y), name, callback in rows:
        if number in events or not ({(x-1, y), (x+1, y), (x, y-1), (x, y+1)}
                                    & (walkable - points - taken)):
            raise ValueError(f"Interação inacessível na Rota 17: {name}")
        events[number] = ruby("RPG::Event", id=number, x=x, y=y, name=name.encode("ascii"),
                              pages=[event_page(script=f"BlueKalosRoute17Trail.{callback}", sprite=marker)])
        out.append({"event": number, "tile": (x, y), "name": name})
    return out


def fragments(base, ids):
    missing = {mon for _, mon, _, _ in LAND} - catalogue(base, "pokemon")
    if missing:
        raise ValueError(f"Espécies da trilha baixa da Rota 17 ausentes: {sorted(missing)}")
    lines = [f"[{ids['R17_TRILHA_BAIXA']:03d}]", "Land,22"]
    lines.extend(f"    {weight},{mon},{lo},{hi}" for weight, mon, lo, hi in LAND)
    return {PBS_NAMES[0]: ("\n".join(lines) + "\n").encode(),
            RUNTIME: Path(__file__).with_name(RUNTIME).read_bytes()}
