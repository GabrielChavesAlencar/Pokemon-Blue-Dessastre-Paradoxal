"""Isolated local TMV source: station, terminus and Kiloude plaza."""
from pathlib import Path

from build_johto_events import command, event_page, ruby
from kalos_opening_terrain import INDOOR, Terrain

RUNTIME = "KalosKiloudeTrain.rb"
STATION = "ESTACAO_LUMIOSE_TMV_ISOLADA"
TERMINUS = "ESTACAO_KILOUDE_TMV"
CITY = "KILOUDE_PRACA"
LABELS = {
    STATION: "Estacao de Lumiose - TMV Isolado",
    TERMINUS: "Estacao de Kiloude - Terminal",
    CITY: "Kiloude - Praca da Estacao",
}
META_LABELS = {
    STATION: ("Estação de Lumiose · TMV isolado", False),
    TERMINUS: ("Estação de Kiloude · Terminal", False),
    CITY: ("Kiloude · Praça da Estação", True),
}
EDGES = ((STATION, TERMINUS), (TERMINUS, CITY))
GATE = EDGES[0]
ACTIONS = {
    STATION: ((6301, (9, 9), "KALOS_TMV_SYCAMORE", "offer_pass"),
              (6302, (16, 13), "KALOS_TMV_CLOSED_CITY_SIDE", "station_notice")),
    TERMINUS: ((6301, (12, 9), "KALOS_TMV_RETURN_ADVICE", "return_notice"),),
    CITY: ((6301, (16, 14), "KALOS_KILOUDE_WELCOME", "city_notice"),
           (6302, (13, 6), "KALOS_KILOUDE_MAISON_WAIT", "north_notice")),
}


def room(w, h, rectangles):
    r = Terrain(w, h, indoor=True)
    r.fill(1, 1, w - 2, h - 2, "wall")
    for rc in rectangles:
        r.fill(*rc, INDOOR["floor"])
    return r


def layouts():
    station = room(27, 18, ((10, 13, 17, 16), (6, 8, 20, 14), (9, 5, 23, 9),
                             (19, 3, 23, 6), (5, 10, 9, 12)))
    station.port(TERMINUS, 21, 3, 21, 4)
    station.links[TERMINUS]["event"] = 1
    station.landmarks.update(acesso_lumiose_externo_selado=(13, 17), balcao_passe=(9, 9),
                             embarque_tmv=(21, 3))

    terminal = room(25, 17, ((5, 2, 9, 6), (6, 5, 16, 9), (10, 8, 20, 12),
                              (15, 10, 21, 15), (18, 14, 20, 15)))
    terminal.port(STATION, 7, 2, 7, 3)
    terminal.port(CITY, 19, 16, 19, 15)
    terminal.links[STATION]["event"] = 1
    terminal.links[CITY]["event"] = 2
    terminal.landmarks.update(trem_retorno=(7, 2), saida_praca=(19, 16))

    city = Terrain(33, 24)
    city.fill(1, 1, 31, 22, "wall")
    for rc in ((14, 17, 20, 22), (10, 13, 23, 18), (9, 9, 18, 14), (11, 5, 15, 10),
               (18, 10, 26, 14), (23, 8, 28, 11), (12, 10, 21, 15)):
        city.path(*rc)
    city.port(TERMINUS, 17, 23, 17, 22)
    city.links[TERMINUS]["event"] = 1
    city.landmarks.update(entrada_praca=(17, 21), acesso_maison_selado=(13, 4),
                          acesso_servicos_futuros_selado=(27, 7))
    return {STATION: station.layout(), TERMINUS: terminal.layout(), CITY: city.layout()}


def gate(page):
    previous = page.attrs["@list"]
    transfer = previous[0]
    transfer.attrs["@indent"] = 1
    blocked = command(355, b"BlueKalosKiloudeTrain.board_blocked")
    blocked.attrs["@indent"] = 1
    yes, no = command(0), command(0)
    yes.attrs["@indent"] = no.attrs["@indent"] = 1
    page.attrs["@list"] = [command(111, 12, b"BlueKalosKiloudeTrain.board_confirm?"),
                          transfer, yes, command(411), blocked, no, command(412), previous[1]]


def bind(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    used = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    used |= {tuple(port[k]) for port in ports for k in ("trigger", "standing")}
    rows = ACTIONS.get(area, ())
    points = {point for _, point, _, _ in rows}
    if used & points or not points <= walkable or len(points) != len(rows):
        raise ValueError(f"Interação em portal ou parede na estação TMV: {area}")
    out = []
    for number, (x, y), name, callback in rows:
        neighbours = {(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)}
        if number in events or not neighbours & (walkable - points - used):
            raise ValueError(f"Interação inacessível na estação TMV: {name}")
        events[number] = ruby("RPG::Event", id=number, x=x, y=y, name=name.encode("ascii"),
                              pages=[event_page(script=f"BlueKalosKiloudeTrain.{callback}", sprite=marker)])
        out.append({"event": number, "tile": (x, y), "name": name})
    return out


def fragments():
    return {RUNTIME: Path(__file__).with_name(RUNTIME).read_bytes()}
