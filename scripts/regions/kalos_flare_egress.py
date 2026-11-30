"""Add a physical HQ emergency egress without resolving the Flare arc."""
from pathlib import Path

from build_johto_events import command, event_page, ruby
from kalos_opening_terrain import INDOOR, OUTDOOR, Terrain

RUNTIME = "KalosFlareEgress.rb"
LABELS = {"HQ_FLARE_SAIDA_SERVICO": "Quartel Flare - Saida de Servico"}
META_LABELS = {"HQ_FLARE_SAIDA_SERVICO": ("Quartel Flare · Saída de Serviço", False)}
EDGES = (("HQ_FLARE_PERIMETRO", "HQ_FLARE_SAIDA_SERVICO"),
         ("HQ_FLARE_SAIDA_SERVICO", "GEOSENGE"))
# Do not gate either outward direction. No inbound shortcut around guards.
REENTRY_GATES = frozenset((target, source) for source, target in EDGES)
ACTIONS = {
    "GEOSENGE": ((4401, (4, 5), "HQ_SERVICE_EXTERIOR_POST", "town_post"),),
    "HQ_FLARE_PERIMETRO": ((4401, (19, 14), "HQ_SERVICE_ANNEX_POST", "perimeter_post"),),
    "HQ_FLARE_SAIDA_SERVICO": ((4401, (10, 9), "HQ_SERVICE_DIRECTION", "service_post"),),
}


def layouts(previous):
    perimeter = previous["HQ_FLARE_PERIMETRO"]
    for x in range(19, 22):
        perimeter["local_tile_slots"][13][x] = INDOOR["floor"]
    perimeter["links"]["HQ_FLARE_SAIDA_SERVICO"] = {
        "trigger": [21, 13], "standing": [20, 13], "event": 2,
    }
    perimeter["landmarks"]["saida_servico"] = (21, 13)
    # Keep the deep seal and the original reception route untouched.

    town = previous["GEOSENGE"]
    town["local_tile_slots"][3][6] = OUTDOOR["path"]
    town["local_tile_slots"][4][6] = OUTDOOR["path"]
    # The notice stands on the wider path, not the menhir wall.
    town["links"]["HQ_FLARE_SAIDA_SERVICO"] = {
        "trigger": [6, 3], "standing": [6, 4], "event": 5,
    }
    town["landmarks"]["escotilha_servico"] = (6, 3)

    corridor = Terrain(21, 15, indoor=True)
    corridor.fill(1, 1, 19, 13, "wall")
    for rc in ((4, 11, 8, 13), (4, 7, 8, 12), (6, 7, 16, 10),
               (13, 5, 17, 8), (13, 2, 17, 5), (12, 4, 14, 6)):
        corridor.fill(*rc, INDOOR["floor"])
    corridor.port("HQ_FLARE_PERIMETRO", 6, 14, 6, 13)
    corridor.port("GEOSENGE", 15, 1, 15, 2)
    corridor.links["HQ_FLARE_PERIMETRO"]["event"] = 1
    corridor.links["GEOSENGE"]["event"] = 2
    corridor.landmarks.update(descida_quartel=(6, 14), escada_geosenge=(15, 1))
    return {"HQ_FLARE_SAIDA_SERVICO": corridor.layout()}


def gate(page):
    old = page.attrs["@list"]
    transfer = old[0]
    transfer.attrs["@indent"] = 1
    blocked = command(355, b"BlueKalosFlareEgress.reentry_blocked")
    blocked.attrs["@indent"] = 1
    yes, no = command(0), command(0)
    yes.attrs["@indent"] = no.attrs["@indent"] = 1
    page.attrs["@list"] = [command(111, 12, b"BlueKalosFlareEgress.reentry_open?"),
                          transfer, yes, command(411), blocked, no, command(412), old[1]]


def bind(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    taken = {(event.attrs["@x"], event.attrs["@y"]) for event in events.values()}
    taken |= {tuple(port[k]) for port in ports for k in ("trigger", "standing")}
    rows = ACTIONS.get(area, ())
    points = {point for _, point, _, _ in rows}
    if taken & points or not points <= walkable or len(points) != len(rows):
        raise ValueError(f"Aviso em parede ou portal na saída de serviço: {area}")
    result = []
    for number, (x, y), name, callback in rows:
        if number in events or not ({(x-1, y), (x+1, y), (x, y-1), (x, y+1)}
                                    & (walkable - points - taken)):
            raise ValueError(f"Aviso inacessível na saída de serviço: {name}")
        events[number] = ruby("RPG::Event", id=number, x=x, y=y, name=name.encode("ascii"),
                              pages=[event_page(script=f"BlueKalosFlareEgress.{callback}", sprite=marker)])
        result.append({"event": number, "tile": (x, y), "name": name})
    return result


def runtime_source():
    return Path(__file__).with_name(RUNTIME).read_bytes()
