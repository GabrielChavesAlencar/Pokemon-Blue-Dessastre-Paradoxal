"""Optional Sea Spirit's Den preview. No roamer producer or wild battle."""
from pathlib import Path

from build_johto_events import command, event_page, ruby
from kalos_opening_terrain import INDOOR, Terrain

RUNTIME = "KalosSeaSpiritsDen.rb"
BAY = "AZURE_BAIA"
STRAIT = "AZURE_ESTREITO"
DEN = "GRUTA_DO_ESPIRITO"
LABELS = {DEN: "Gruta do Espirito do Mar - Vestibulo"}
META_LABELS = {DEN: ("Gruta do Espírito do Mar · Vestíbulo", False)}
GATE = (BAY, DEN)
EDGES = (GATE,)
FERRIES = {
    BAY: (6201, (18, 9), (16, 17), DEN, STRAIT),
    STRAIT: (6201, (16, 4), (12, 16), BAY, "R12_LESTE"),
}


def layouts(previous):
    bay = previous[BAY]
    bay["links"][STRAIT]["event"] = 1
    bay["links"][DEN] = {"trigger": [18, 4], "standing": [18, 5], "event": 2}
    bay["landmarks"].pop("gruta_marinha_selada", None)
    bay["landmarks"]["gruta_marinha_vestibulo"] = (18, 4)
    shell = Terrain(25, 19, indoor=True)
    shell.fill(1, 1, 23, 17, "wall")
    for rc in ((10, 14, 14, 17), (7, 12, 17, 15), (6, 9, 18, 12),
               (8, 6, 16, 10), (10, 4, 14, 7), (4, 10, 8, 12)):
        shell.fill(*rc, INDOOR["floor"])
    shell.port(BAY, 12, 18, 12, 17)
    shell.landmarks.update(observacao=(12, 6), nicho_sem_acesso=(12, 3))
    return {DEN: dict(shell.layout(), kanto_map_role="36", automatic_cave_palette=True)}


def gate(page):
    previous = page.attrs["@list"]
    transfer = previous[0]
    transfer.attrs["@indent"] = 1
    blocked = command(355, b"BlueKalosSeaSpiritsDen.door_blocked")
    blocked.attrs["@indent"] = 1
    yes, no = command(0), command(0)
    yes.attrs["@indent"] = no.attrs["@indent"] = 1
    page.attrs["@list"] = [command(111, 12, b"BlueKalosSeaSpiritsDen.door_open?"),
                          transfer, yes, command(411), blocked, no, command(412), previous[1]]


def ferry_page(mid, landing, marker):
    page = event_page(script="BlueKalosSeaSpiritsDen.ferry_offer?", sprite=marker)
    step = event_page(warp=(mid, *landing)).attrs["@list"][0]
    tail = command(0)
    step.attrs["@indent"] = tail.attrs["@indent"] = 1
    page.attrs["@list"] = [command(111, 12, b"BlueKalosSeaSpiritsDen.ferry_offer?"),
                          step, tail, command(412), command(0)]
    return page


def neighbours(point):
    x, y = point
    return {(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)}


def bind(obj, area, walkable, ports, marker, ids, reachable):
    events = obj.attrs["@events"]
    occupied = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    triggers = {tuple(p["trigger"]) for p in ports}
    anchors = {p["target"]: tuple(p["standing"]) for p in ports}
    taken = occupied | triggers | set(anchors.values())
    if area in FERRIES:
        event, point, landing, remote, safe = FERRIES[area]
        dry = walkable - occupied - triggers - {point}
        from_remote = reachable(anchors[remote], dry)
        from_safe = reachable(anchors[safe], dry)
        if (event in events or point in taken or point not in walkable or landing in taken
                or landing not in from_safe or from_safe & from_remote
                or not neighbours(point) & from_remote):
            raise ValueError(f"Retorno seco do abrigo marinho inválido: {area}")
        result = [{"event": event, "tile": point, "name": "KALOS_SEA_DEN_FERRY_BACK",
                   "dry_return": landing}]
        events[event] = ruby("RPG::Event", id=event, x=point[0], y=point[1],
                             name=b"KALOS_SEA_DEN_FERRY_BACK",
                             pages=[ferry_page(ids[area], landing, marker)])
        if area == BAY:
            sign = events.get(2306)
            if sign is None or sign.attrs["@name"] != b"KALOS_AZURE_DEN_SIGN":
                raise ValueError("Placa original da gruta marinha não encontrada.")
            sign.attrs["@pages"] = [event_page(script="BlueKalosSeaSpiritsDen.bay_sign", sprite=marker)]
        return result
    if area != DEN:
        return []
    point, event = (12, 6), 6201
    if (event in events or point in taken or point not in walkable
            or not neighbours(point) & (walkable - taken - {point})):
        raise ValueError("O marco de observação na gruta marinha está obstruído.")
    events[event] = ruby("RPG::Event", id=event, x=point[0], y=point[1], name=b"KALOS_SEA_DEN_OBSERVATION",
                         pages=[event_page(script="BlueKalosSeaSpiritsDen.observe", sprite=marker)])
    return [{"event": event, "tile": point, "name": "KALOS_SEA_DEN_OBSERVATION"}]


def fragments():
    return {RUNTIME: Path(__file__).with_name(RUNTIME).read_bytes()}
