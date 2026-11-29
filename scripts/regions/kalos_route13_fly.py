"""Original northern badlands and two symbol-bound local Fly landing points."""
from pathlib import Path

from build_johto_events import command, event_page, ruby
from kalos_opening_terrain import OUTDOOR, Terrain

RUNTIME = "KalosRoute13Fly.rb"
BINDINGS = "KalosFlyBindings.rb"
LABELS = {"R13_NORTE": "Rota 13 - Terras Aridas Norte"}
META_LABELS = {"R13_NORTE": ("Rota 13 · Terras Áridas Norte", True)}
EDGES = (("COUMARINE_ALTA", "R13_NORTE"),)
GATE = EDGES[0]
DESTINATIONS = (("SHALOUR", "CENTRO_SHALOUR", "Shalour"),
                ("COUMARINE_ALTA", "COUMARINE_CENTRO", "Coumarine"))
VISIT_EVENTS = {"CENTRO_SHALOUR": (1401, b"KALOS_SHALOUR_NURSE", "SHALOUR", "BlueKalosReflection.heal"),
                "COUMARINE_CENTRO": (2001, b"KALOS_COUMARINE_NURSE", "COUMARINE_ALTA",
                                    "BlueKalosCoumarineRail.heal")}
ACTIONS = {
    "SHALOUR": ((2201, (24, 11), "KALOS_FLY_SHALOUR_BOARD", None),),
    "COUMARINE_ALTA": ((2201, (20, 13), "KALOS_FLY_COUMARINE_BOARD", None),),
    "R13_NORTE": ((2201, (12, 5), "KALOS_R13_FLY_BOARD", None),
                  (2202, (18, 12), "KALOS_R13_POWER_SIGN", "trail_sign"),
                  (2203, (6, 14), "KALOS_R13_BURN_HEAL", "burn_heal")),
}


def layouts(previous):
    hill = previous["COUMARINE_ALTA"]
    for y in (22, 23):
        hill["local_tile_slots"][y][18] = OUTDOOR["path"]
    hill["links"]["R13_NORTE"] = {"trigger": [18, 23], "standing": [18, 22], "event": 4}
    hill["landmarks"].pop("rota13_selada", None)
    hill["landmarks"]["entrada_rota13"] = (18, 23)

    dunes = Terrain(31, 23)
    dunes.fill(1, 1, 29, 21, "wall")
    for rect in ((11, 0, 15, 7), (7, 4, 20, 8), (8, 7, 12, 13), (17, 7, 21, 14),
                 (10, 11, 20, 15), (5, 11, 9, 15), (16, 14, 23, 18),
                 (21, 9, 25, 11), (22, 10, 25, 15)):
        dunes.path(*rect)
    dunes.port("COUMARINE_ALTA", 13, 0, 13, 1)
    dunes.landmarks.update(canal_seco=(10, 10), desvio_barranco=(7, 14),
                           fronteira_usina_selada=(22, 17))
    return {"R13_NORTE": dunes.layout()}


def gate(page):
    original = page.attrs["@list"]
    transfer = original[0]
    transfer.attrs["@indent"] = 1
    blocked = command(355, b"BlueKalosRoute13Fly.route_blocked")
    blocked.attrs["@indent"] = 1
    true_end, false_end = command(0), command(0)
    true_end.attrs["@indent"] = false_end.attrs["@indent"] = 1
    page.attrs["@list"] = [
        command(111, 12, b"BlueKalosRoute13Fly.route_open?"),
        transfer, true_end, command(411), blocked, false_end, command(412), original[1],
    ]


def binding_source(layouts, ids):
    landings = []
    for exterior, clinic, label in DESTINATIONS:
        port = layouts[exterior]["links"][clinic]
        x, y = port["standing"]
        # Sourced only from the approved full map registry and dry native anchors.
        landings.append(f'    ["{exterior}", "{label}", {ids[exterior]}, {x}, {y}].freeze')
    rows = ",\n".join(landings)
    return ("# Generated from the exact Kalos reservation and map landings.\n"
            "module BlueKalosFlyBindings\n  LANDINGS = [\n" + rows +
            "\n  ].freeze\nend\n").encode("ascii")


def bind(obj, area, walkable, ports, marker, ids):
    events = obj.attrs["@events"]
    if area in VISIT_EVENTS:
        event_id, expected, key, old_handler = VISIT_EVENTS[area]
        original = events.get(event_id)
        if not original or original.attrs["@name"] != expected:
            raise ValueError(f"Centro original de Kalos não encontrado: {area}")
        script = f'BlueKalosRoute13Fly.register("{key}",{ids[area]}); {old_handler}'
        original.attrs["@pages"] = [event_page(script=script, sprite=marker)]
    taken = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    taken |= {tuple(port[k]) for port in ports for k in ("trigger", "standing")}
    rows = ACTIONS.get(area, ())
    points = {point for _, point, _, _ in rows}
    if taken & points or not points <= walkable or len(rows) != len(points):
        raise ValueError(f"Posições indisponíveis em Rota 13/Fly: {area}")
    out = []
    for number, (x, y), name, action in rows:
        neighbours = {(x-1, y), (x+1, y), (x, y-1), (x, y+1)}
        if number in events or not neighbours & (walkable - points - taken):
            raise ValueError(f"Interação inacessível na Rota 13/Fly: {name}")
        script = f"BlueKalosRoute13Fly.{action}" if action else f"BlueKalosRoute13Fly.board({ids[area]})"
        events[number] = ruby("RPG::Event", id=number, x=x, y=y, name=name.encode("ascii"),
                              pages=[event_page(script=script, sprite=marker)])
        out.append({"event": number, "tile": (x, y), "name": name})
    return out


def runtime_source():
    return Path(__file__).with_name(RUNTIME).read_bytes()
