"""Original local Friend Safari reception and closed-to-wild observation area."""
from pathlib import Path

from build_johto_events import command, event_page, ruby
from kalos_kiloude_train import CITY
from kalos_opening_terrain import INDOOR, OUTDOOR, Terrain

RUNTIME = "KalosFriendSafari.rb"
FRONT = "KILOUDE_SAFARI_RECEPCAO"
YARD = "KILOUDE_SAFARI_OBSERVACAO"
LABELS = {FRONT: "Kiloude - Recepcao do Safari", YARD: "Kiloude - Recinto de Observacao"}
META_LABELS = {FRONT: ("Kiloude · Recepção do Safari", False),
               YARD: ("Kiloude · Recinto de observação", True)}
GATE = (FRONT, YARD)
EDGES = ((CITY, FRONT), GATE)
STOPS = {FRONT: ((6901, (8, 6), "KALOS_SAFARI_RECEPTION", "briefing"),),
         YARD: ((6901, (12, 9), "KALOS_SAFARI_RULES", "site_notice"),)}


def layouts(previous):
    town = previous[CITY]
    # Explicit new number preserves terminal 1, Maison 2 and Rival 3.
    town["links"][FRONT] = {"trigger": [28, 11], "standing": [27, 11], "event": 4}
    town["local_tile_slots"][11][28] = OUTDOOR["path"]
    town["landmarks"]["safari_recepcao"] = (28, 11)

    lobby = Terrain(19, 13, indoor=True)
    for rc in ((3, 3, 6, 4), (12, 3, 15, 4), (4, 8, 6, 9), (12, 8, 14, 9)):
        lobby.fill(*rc, INDOOR["wall"])
    lobby.port(CITY, 9, 12, 9, 11)
    lobby.port(YARD, 9, 0, 9, 1)
    lobby.links[CITY]["event"] = 1
    lobby.links[YARD]["event"] = 2

    yard = Terrain(25, 17)
    yard.fill(1, 1, 23, 15, "wall")
    for rect in ((10, 12, 14, 15), (8, 9, 17, 13), (4, 7, 10, 10),
                 (8, 5, 17, 9), (15, 7, 20, 10), (10, 3, 14, 6)):
        yard.path(*rect)
    yard.port(FRONT, 12, 16, 12, 15)
    yard.landmarks["placa_sem_encontros"] = (12, 9)
    return {FRONT: lobby.layout(), YARD: yard.layout()}


def gate(page):
    old = page.attrs["@list"]
    transfer = old[0]
    transfer.attrs["@indent"] = 1
    blocked = command(355, b"BlueKalosFriendSafari.blocked")
    blocked.attrs["@indent"] = 1
    yes, no = command(0), command(0)
    yes.attrs["@indent"] = no.attrs["@indent"] = 1
    page.attrs["@list"] = [command(111, 12, b"BlueKalosFriendSafari.visit_allowed?"),
                          transfer, yes, command(411), blocked, no, command(412), old[1]]


def bind(obj, source, walkable, ports, marker):
    if source not in STOPS:
        return []
    events = obj.attrs["@events"]
    taken = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    taken |= {tuple(p[k]) for p in ports for k in ("trigger", "standing")}
    out = []
    for number, (x, y), name, callback in STOPS[source]:
        if (number in events or (x, y) in taken or (x, y) not in walkable
                or not {(x-1, y), (x+1, y), (x, y-1), (x, y+1)} & (walkable - taken)):
            raise ValueError(f"Interação inacessível no Safari isolado: {source}")
        events[number] = ruby("RPG::Event", id=number, x=x, y=y, name=name.encode("ascii"),
                              pages=[event_page(script=f"BlueKalosFriendSafari.{callback}", sprite=marker)])
        out.append({"event": number, "tile": (x, y), "name": name})
    return out


def fragments():
    return {RUNTIME: Path(__file__).with_name(RUNTIME).read_bytes()}
