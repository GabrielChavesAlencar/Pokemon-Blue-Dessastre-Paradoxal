"""Add R07's western bank and the bridge story without allocating IDs."""
from pathlib import Path

from build_johto_events import command, event_page, ruby
from kalos_opening_terrain import OUTDOOR, Terrain

LABELS = {"R07_OESTE": "Rota 7 - Margem Oeste"}
META_LABELS = {"R07_OESTE": ("Rota 7 · Margem Oeste", True)}
EDGES = (("R07_LESTE", "R07_OESTE"),)
BRIDGE = EDGES[0]
RUNTIME = "KalosRouteSeven.rb"
NPCS = {
    "R07_LESTE": ((501, (6, 9), "KALOS_R07_FLUTE_KEEPER", "play_flute"),),
    "R07_OESTE": ((501, (4, 13), "KALOS_R07_WEST_SIGN", "west_sign"),),
}


def layouts(opening):
    east = opening["R07_LESTE"]
    for x in range(0, 6):
        east["local_tile_slots"][9][x] = OUTDOOR["path"]
    # New R07_OESTE sorts after CAMPHRIER and R06; earlier IDs do not move.
    east["links"]["R07_OESTE"] = {"trigger": [0, 9], "standing": [1, 9]}
    east["landmarks"]["ponte_snorlax"] = east["landmarks"].pop("fronteira_ponte")

    # River-facing strip, purple-flower beds as groundwork, estate exterior
    # and sealed cave frontier. Neither unfinished destination gets a door.
    west = Terrain(37, 23)
    west.path(25, 10, 36, 13)
    west.path(8, 12, 30, 15)
    west.path(3, 13, 12, 15)
    west.path(15, 6, 19, 13)
    for rect in ((1, 2, 5, 8), (2, 17, 34, 19),
                 (4, 9, 9, 10), (11, 7, 14, 9), (23, 4, 30, 5),
                 (24, 8, 29, 9), (19, 20, 32, 21)):
        west.fill(*rect, "wall")
    west.facade(15, 2)
    west.facade(20, 2)
    west.port("R07_LESTE", 36, 11, 35, 11)
    west.landmarks.update(chateau_fachada=(20, 3), fronteira_caverna=(1, 13),
                         margem_rio=(17, 17), canteiros=(26, 7))
    return {"R07_OESTE": west.layout()}


def apply_gate(page):
    old = page.attrs["@list"]
    transfer = old[0]
    transfer.attrs["@indent"] = 1
    denial = command(355, b"BlueKalosRouteSeven.bridge_blocked")
    denial.attrs["@indent"] = 1
    yes_end, no_end = command(0), command(0)
    yes_end.attrs["@indent"] = no_end.attrs["@indent"] = 1
    page.attrs["@list"] = [
        command(111, 12, b"BlueKalosRouteSeven.bridge_open?"),
        transfer, yes_end, command(411), denial, no_end, command(412), old[1],
    ]


def bind_events(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    if area == "R07_LESTE":
        # Keep the lot3 sign and position but replace its formerly
        # unconditional text with the true bridge state for this variant.
        sign = events.get(401)
        if not sign or sign.attrs["@name"] != b"KALOS_CLOSED_BRIDGE_SIGN":
            raise ValueError("O letreiro original de Rota 7 não foi encontrado.")
        sign.attrs["@pages"] = [event_page(script="BlueKalosRouteSeven.bridge_sign", sprite=marker)]
    locked = {(event.attrs["@x"], event.attrs["@y"]) for event in events.values()}
    locked |= {tuple(port[k]) for port in ports for k in ("trigger", "standing")}
    rows = NPCS.get(area, ())
    positions = {pos for _, pos, _, _ in rows}
    if positions & locked or not positions <= walkable or len(positions) != len(rows):
        raise ValueError(f"Posições reservadas para Rota 7: {area}")
    records = []
    for event_id, point, name, method in rows:
        x, y = point
        adj = {(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)}
        if event_id in events or not adj & (walkable - locked - positions):
            raise ValueError(f"Evento da Rota 7 inacessível: {name}")
        script = f"BlueKalosRouteSeven.{method}"
        events[event_id] = ruby("RPG::Event", id=event_id, name=name.encode("ascii"), x=x, y=y,
                                pages=[event_page(script=script, sprite=marker)])
        records.append({"event": event_id, "name": name, "tile": point})
    return records


def runtime_source():
    return Path(__file__).with_name(RUNTIME).read_bytes()
