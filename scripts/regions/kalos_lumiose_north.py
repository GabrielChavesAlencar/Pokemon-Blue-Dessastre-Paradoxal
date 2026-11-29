"""Original North Boulevard and a power-gated, two-stop Lumi Cab."""
from pathlib import Path

from build_johto_events import command, event_page, ruby
from kalos_opening_terrain import INDOOR, OUTDOOR, Terrain

RUNTIME = "KalosLumioseNorth.rb"
BINDINGS = "KalosLumioseCabBindings.rb"
UNMOUNTED = (BINDINGS, RUNTIME)
LABELS = {"LUMIOSE_NORTE": "Lumiose - Avenida Norte",
          "CENTRO_LUMIOSE_NORTE": "Centro Pokemon de Lumiose Norte"}
META_LABELS = {"LUMIOSE_NORTE": ("Lumiose · Avenida Norte", True),
               "CENTRO_LUMIOSE_NORTE": ("Centro Pokémon de Lumiose Norte", False)}
EDGES = (("R13_SUL", "LUMIOSE_NORTE"), ("LUMIOSE_SUL", "LUMIOSE_NORTE"),
         ("LUMIOSE_NORTE", "CENTRO_LUMIOSE_NORTE"))
GATED = frozenset(EDGES[:2])
CAB_LINES = (("north", "LUMIOSE_SUL", "LUMIOSE_NORTE"),
             ("south", "LUMIOSE_NORTE", "LUMIOSE_SUL"))
ACTIONS = {
    "LUMIOSE_SUL": ((2801, (23, 9), "KALOS_LUMIOSE_SOUTH_CAB", "taxi(:north)"),),
    "LUMIOSE_NORTE": ((2801, (16, 15), "KALOS_LUMIOSE_NORTH_CAB", "taxi(:south)"),
                     (2802, (20, 10), "KALOS_LUMIOSE_NORTH_SIGN", "boulevard")),
    "CENTRO_LUMIOSE_NORTE": ((2801, (7, 4), "KALOS_LUMIOSE_NORTH_NURSE", "heal"),),
}


def layouts(previous):
    south = previous["LUMIOSE_SUL"]
    for name, number in (("LAB_SYCAMORE", 1), ("R04", 2), ("R05", 3)):
        south["links"][name]["event"] = number
    for y in range(0, 10):
        south["local_tile_slots"][y][21] = OUTDOOR["path"]
    south["links"]["LUMIOSE_NORTE"] = {"trigger": [21, 0], "standing": [21, 1], "event": 4}
    south["landmarks"].pop("fronteira_torre", None)
    south["landmarks"]["via_norte"] = (21, 0)

    badlands = previous["R13_SUL"]
    for name, number in (("R13_NORTE", 1), ("USINA_ENTRADA", 2)):
        badlands["links"][name]["event"] = number
    for y in range(16, 23):
        badlands["local_tile_slots"][y][27] = OUTDOOR["path"]
    badlands["links"]["LUMIOSE_NORTE"] = {"trigger": [27, 22], "standing": [27, 21], "event": 3}
    badlands["landmarks"].pop("acesso_lumiose_selado", None)
    badlands["landmarks"]["portao_lumiose"] = (27, 22)

    north = Terrain(41, 29)
    for rect in ((8, 10, 14, 18), (2, 10, 35, 13), (19, 11, 24, 28),
                 (11, 15, 32, 18), (29, 10, 33, 18), (3, 0, 5, 11)):
        north.path(*rect)
    for rect in ((1, 2, 2, 7), (8, 2, 14, 4), (30, 2, 37, 4),
                 (2, 20, 15, 23), (28, 20, 37, 25), (34, 14, 38, 17)):
        north.fill(*rect, "wall")
    north.facade(29, 5, door=True)
    north.facade(12, 5)
    north.facade(17, 5)
    north.facade(23, 5)
    north.facade(9, 22)
    north.port("R13_SUL", 4, 0, 4, 1)
    north.port("LUMIOSE_SUL", 21, 28, 21, 27)
    north.port("CENTRO_LUMIOSE_NORTE", 30, 8, 30, 9, facade=True)
    north.links["R13_SUL"]["event"] = 1
    north.links["LUMIOSE_SUL"]["event"] = 2
    north.links["CENTRO_LUMIOSE_NORTE"]["event"] = 3
    north.landmarks.update(torre_selada=(18, 8), r14_selada=(25, 1), r16_selada=(39, 11))

    center = Terrain(15, 11, indoor=True)
    center.fill(3, 3, 11, 3, INDOOR["wall"])
    center.port("LUMIOSE_NORTE", 7, 10, 7, 9)
    return {"LUMIOSE_NORTE": north.layout(), "CENTRO_LUMIOSE_NORTE": center.layout()}


def gate(page):
    original = page.attrs["@list"]
    transfer = original[0]
    transfer.attrs["@indent"] = 1
    blocked = command(355, b"BlueKalosLumioseNorth.blackout")
    blocked.attrs["@indent"] = 1
    true_end, false_end = command(0), command(0)
    true_end.attrs["@indent"] = false_end.attrs["@indent"] = 1
    page.attrs["@list"] = [command(111, 12, b"BlueKalosLumioseNorth.north_open?"),
                          transfer, true_end, command(411), blocked, false_end, command(412), original[1]]


def bind(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    if area == "R13_SUL":
        sign = events.get(2603)
        if not sign or sign.attrs["@name"] != b"KALOS_POWER_BLACKOUT_GATE":
            raise ValueError("Letreiro anterior da interrupção elétrica não encontrado.")
        sign.attrs["@pages"] = [event_page(script="BlueKalosLumioseNorth.road_sign", sprite=marker)]
    taken = {(event.attrs["@x"], event.attrs["@y"]) for event in events.values()}
    taken |= {tuple(port[k]) for port in ports for k in ("trigger", "standing")}
    rows = ACTIONS.get(area, ())
    spots = {point for _, point, _, _ in rows}
    if taken & spots or not spots <= walkable or len(spots) != len(rows):
        raise ValueError(f"Posições indisponíveis na Avenida Norte: {area}")
    out = []
    for number, (x, y), name, callback in rows:
        neighbours = {(x-1, y), (x+1, y), (x, y-1), (x, y+1)}
        if number in events or not neighbours & (walkable - taken - spots):
            raise ValueError(f"Interação inacessível em Lumiose: {name}")
        events[number] = ruby("RPG::Event", id=number, x=x, y=y, name=name.encode("ascii"),
                              pages=[event_page(script=f"BlueKalosLumioseNorth.{callback}", sprite=marker)])
        out.append({"event": number, "tile": (x, y), "name": name})
    return out


def fragments(layouts, ids):
    rows = []
    for direction, source, destination in CAB_LINES:
        x, y = layouts[destination]["links"][source]["standing"]
        # Native map anchors and map IDs are supplied by the exact official
        # reservation only, never chosen by the cab driver.
        rows.append(f"    {direction}: [{ids[source]}, {ids[destination]}, {x}, {y}].freeze")
    script = ("# Generated from the approved registry and dry walking anchors.\n"
              "module BlueKalosLumioseCabBindings\n  LINES = {\n" + ",\n".join(rows) +
              "\n  }.freeze\nend\n")
    return {BINDINGS: script.encode("ascii"), RUNTIME: Path(__file__).with_name(RUNTIME).read_bytes()}
