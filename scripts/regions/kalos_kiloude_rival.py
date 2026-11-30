"""Kiloude north pond for the optional postgame rival; authored Kanto tiles."""
from pathlib import Path

from build_johto_events import command, event_page, ruby
from kalos_kiloude_train import CITY
from kalos_opening_terrain import OUTDOOR, Terrain

RUNTIME = "KalosKiloudeRival.rb"
POND = "KILOUDE_LAGO_NORTE"
LABELS = {POND: "Kiloude - Lagoa do Norte"}
META_LABELS = {POND: ("Kiloude · Lagoa do Norte", True)}
EDGE = (CITY, POND)
EDGES = (EDGE,)
# Native Kanto water is injected by the existing source-only compositor. The
# rival and both return/entry anchors are on dry land independently of Surf.
WATER = frozenset((x, y) for x in range(4, 12) for y in range(5, 11))
ACTIONS = ((6501, (16, 7), "KALOS_KILOUDE_RIVAL", "challenge"),
           (6502, (12, 13), "KALOS_KILOUDE_NORTH_POND", "notice"))


def layouts(previous):
    city = previous[CITY]
    city["local_tile_slots"][7][27] = OUTDOOR["path"]
    city["links"][POND] = {"trigger": [27, 7], "standing": [27, 8], "event": 3}
    city["landmarks"].pop("acesso_servicos_futuros_selado", None)
    city["landmarks"]["trilha_lagoa_norte"] = (27, 7)
    pond = Terrain(23, 18)
    pond.fill(1, 1, 21, 16, "wall")
    for rect in ((10, 13, 15, 16), (10, 11, 19, 14), (13, 5, 18, 12), (10, 4, 16, 8),
                 (4, 11, 11, 12), (4, 4, 11, 5), (3, 6, 4, 11)):
        pond.path(*rect)
    pond.port(CITY, 14, 17, 14, 16)
    pond.landmarks.update(terraco_rival=(16, 7), margem_seca=(12, 13))
    return {POND: pond.layout()}


def gate(page):
    base = page.attrs["@list"]
    transfer = base[0]
    transfer.attrs["@indent"] = 1
    blocked = command(355, b"BlueKalosKiloudeRival.door_blocked")
    blocked.attrs["@indent"] = 1
    yes, no = command(0), command(0)
    yes.attrs["@indent"] = no.attrs["@indent"] = 1
    page.attrs["@list"] = [command(111, 12, b"BlueKalosKiloudeRival.eligible?"),
                          transfer, yes, command(411), blocked, no, command(412), base[1]]


def bind(obj, source, walkable, ports, marker):
    if source != POND:
        return []
    events = obj.attrs["@events"]
    used = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    used |= {tuple(port[k]) for port in ports for k in ("trigger", "standing")}
    points = {point for _, point, _, _ in ACTIONS}
    if points & used or not points <= walkable:
        raise ValueError("Rival ou placa da Lagoa ocupa parede, portal ou água.")
    out = []
    for number, (x, y), name, callback in ACTIONS:
        if number in events or not ({(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)}
                                    & (walkable - used - points)):
            raise ValueError(f"Interação inacessível na Lagoa do Norte: {name}")
        events[number] = ruby("RPG::Event", id=number, x=x, y=y, name=name.encode("ascii"),
                              pages=[event_page(script=f"BlueKalosKiloudeRival.{callback}", sprite=marker)])
        out.append({"event": number, "tile": (x, y), "name": name})
    return out


def fragments():
    return {RUNTIME: Path(__file__).with_name(RUNTIME).read_bytes()}
