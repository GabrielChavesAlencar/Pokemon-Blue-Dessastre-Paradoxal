"""Detached R14 story interior. No calls from the current bundle, no MapIDs."""

from copy import deepcopy
from pathlib import Path

from build_johto_events import command, event_page, ruby
from kalos_opening_terrain import FACADE, INDOOR, OUTDOOR, Terrain

RUNTIME = "KalosR14ScaryHouse.rb"
ROOM = "R14_CASARAO"
LABELS = {ROOM: "Rota 14 - Casarao"}
META_LABELS = {ROOM: ("Rota 14 · Casarão", False)}
EDGES = (("R14", ROOM),)
GATE = EDGES[0]
HOST_NAME = "KALOS_R14_SCARY_HOST"
HOST_TILE = (8, 4)
DOOR = (11, 5)
OUTSIDE = (11, 6)


def layouts(previous):
    """Return an isolated replacement for R14 and the new symbolic room."""
    route = deepcopy(previous["R14"])
    if ROOM in route["links"] or set(route["links"]) != {"LUMIOSE_NORTE", "LAVERRE_ENTRADA"}:
        raise ValueError("A origem R14 precisa corresponder à trilha autoral e seus dois portões.")
    board = route["local_tile_slots"]
    if tuple(board[6][15]) != OUTDOOR["path"]:
        raise ValueError("A junção seca ao norte de R14 não corresponde à fonte.")
    # Western side branch from the existing dry lane; no peat, water or portals
    # touched. Building modules are the same native palette as other facades.
    for dy, row in enumerate(FACADE):
        for dx, tile in enumerate(row):
            board[2 + dy][10 + dx] = (385, 1993 if (dx, dy) == (1, 3) else tile)
    for x in range(11, 15):
        board[6][x] = OUTDOOR["path"]
    # ROOM sorts after the two earlier portal names, retaining their local order.
    route["links"][ROOM] = {"trigger": list(DOOR), "standing": list(OUTSIDE)}
    route["landmarks"]["casarao_do_norte"] = DOOR

    cabin = Terrain(17, 14, indoor=True)
    cabin.fill(1, 1, 15, 12, "wall")
    for rect in ((6, 10, 10, 13), (4, 6, 12, 11), (6, 3, 10, 7)):
        cabin.fill(*rect, INDOOR["floor"])
    cabin.port("R14", 8, 13, 8, 12)
    cabin.landmarks["contador_de_historias"] = HOST_TILE
    return {"R14": route, ROOM: cabin.layout()}


def gate(page):
    """Apply to R14->ROOM only. The ROOM->R14 transfer is always plain."""
    current = page.attrs["@list"]
    if [op.attrs["@code"] for op in current] != [201, 0]:
        raise ValueError("A entrada do casarão exige um portal nativo simples.")
    transfer = current[0]
    transfer.attrs["@indent"] = 1
    blocked = command(355, b"BlueKalosR14ScaryHouse.closed")
    blocked.attrs["@indent"] = 1
    yes, no = command(0), command(0)
    yes.attrs["@indent"] = no.attrs["@indent"] = 1
    page.attrs["@list"] = [
        command(111, 12, b"BlueKalosR14ScaryHouse.open?"),
        transfer, yes, command(411), blocked, no, command(412), current[1],
    ]


def bind(obj, area, walkable, ports, marker, *, room_slots):
    """The optional caller controls event numbering; this source assigns none."""
    if area != ROOM:
        return []
    events = obj.attrs["@events"]
    slot = room_slots.get(HOST_NAME)
    if type(slot) is not int or slot <= 0 or slot in events:
        raise ValueError("O integrador precisa fornecer um slot livre ao contador do casarão.")
    used = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    used |= {tuple(port[key]) for port in ports for key in ("trigger", "standing")}
    x, y = HOST_TILE
    neighbour = {(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)}
    if HOST_TILE in used or HOST_TILE not in walkable or not neighbour & (walkable - used):
        raise ValueError("O contador está bloqueado ou em cima da saída.")
    events[slot] = ruby("RPG::Event", id=slot, x=x, y=y, name=HOST_NAME.encode("ascii"),
                        pages=[event_page(script="BlueKalosR14ScaryHouse.host", sprite=marker)])
    return [{"event": slot, "name": HOST_NAME, "tile": HOST_TILE}]


def runtime_source():
    return Path(__file__).with_name(RUNTIME).read_bytes()
