"""Cyllage bike shop and an authored Route 10 Strength fork."""
from pathlib import Path

from build_johto_events import command, event_page, ruby
from kalos_opening_terrain import INDOOR, OUTDOOR, Terrain

LABELS = {
    "LOJA_BICICLETA": "Cyllage - Loja de Bicicletas",
    "R10": "Rota 10 - Trilha Menir",
}
META_LABELS = {
    "LOJA_BICICLETA": ("Cyllage · Loja de Bicicletas", False),
    "R10": ("Rota 10 · Trilha Menir", True),
}
EDGES = (("CYLLAGE", "LOJA_BICICLETA"), ("CYLLAGE", "R10"))
GATE = EDGES[1]
RUNTIME = "KalosCyllageField.rb"
BOULDER_MARKERS = ("Object boulder", "Object Boulder", "Boulder", "Object strength")
NPCS = {
    "CYLLAGE": ((1001, (26, 10), "KALOS_STRENGTH_GRANT", "hm_guide"),),
    "LOJA_BICICLETA": ((1001, (7, 3), "KALOS_CYCLE_SHOP_OWNER", "cycle_shop"),),
    "R10": (
        (1001, (24, 12), "KALOS_R10_STRENGTH_BOULDER", None),
        (1002, (28, 11), "KALOS_R10_THUNDERWAVE", "side_reward"),
        (1003, (14, 20), "KALOS_R10_SIGN", "r10_sign"),
    ),
}
BOULDER_SCRIPT = ("kalos_push = BlueKalosCyllageField.prepare_push(get_self); "
                  "if kalos_push; pbStrength unless $PokemonMap.strengthUsed; "
                  "if BlueKalosCyllageField.authorized_push?(get_self, kalos_push); "
                  "pbPushThisBoulder; BlueKalosCyllageField.confirm_push(get_self, kalos_push); end; end")


def layouts(previous):
    town = previous["CYLLAGE"]
    # Retain all three former portals even though LOJA_BICICLETA sorts
    # ahead of R08 and would otherwise renumber its existing exit.
    for key, number in (("CENTRO_CYLLAGE", 1), ("GINASIO_CYLLAGE", 2), ("R08_BAIXA", 3)):
        town["links"][key]["event"] = number
    bike_x, bike_y = 16, 6
    town["local_tile_slots"][bike_y + 3][bike_x] = (385, 1993)
    town["local_tile_slots"][bike_y + 4][bike_x] = OUTDOOR["path"]
    town["links"]["LOJA_BICICLETA"] = {"trigger": [bike_x, 9], "standing": [bike_x, 10], "event": 4}
    town["local_tile_slots"][0][17] = OUTDOOR["path"]
    town["local_tile_slots"][1][17] = OUTDOOR["path"]
    town["links"]["R10"] = {"trigger": [17, 0], "standing": [17, 1], "event": 5}
    town["landmarks"].pop("fronteira_r10", None)

    bike = Terrain(15, 11, indoor=True)
    bike.fill(3, 2, 11, 2, INDOOR["wall"])
    bike.fill(2, 5, 4, 6, INDOOR["wall"])
    bike.fill(10, 5, 12, 6, INDOOR["wall"])
    bike.port("CYLLAGE", 7, 10, 7, 9)
    bike.landmarks.update(balcao=(7, 3))

    route = Terrain(35, 27)
    route.fill(1, 1, 33, 25, "wall")
    for rect in ((12, 19, 19, 26), (14, 14, 19, 22), (11, 9, 18, 17),
                 (11, 5, 17, 13), (12, 3, 21, 7), (17, 15, 24, 18),
                 (24, 11, 24, 17), (25, 10, 29, 12),
                 (8, 9, 14, 11), (16, 21, 24, 23)):
        route.path(*rect)
    # Stone rows remain obstacles. One annex is reached via the actual
    # boulder: north from the single southern entry, then east at y12.
    for x, y in ((12, 10), (13, 12), (16, 11), (17, 13), (14, 6), (16, 5), (18, 5), (20, 5)):
        route.fill(x, y, x, y, "wall")
    route.port("CYLLAGE", 16, 26, 16, 25)
    route.landmarks.update(fileiras_menir=(17, 5), boulder=(24, 12),
                           reentrancia=(28, 11), fronteira_geosenge=(17, 1))
    return {"LOJA_BICICLETA": bike.layout(), "R10": route.layout()}


def apply_gate(page):
    old = page.attrs["@list"]
    transfer = old[0]
    transfer.attrs["@indent"] = 1
    deny = command(355, b"BlueKalosCyllageField.route_blocked")
    deny.attrs["@indent"] = 1
    yes_end, no_end = command(0), command(0)
    yes_end.attrs["@indent"] = no_end.attrs["@indent"] = 1
    page.attrs["@list"] = [
        command(111, 12, b"BlueKalosCyllageField.route_open?"), transfer, yes_end,
        command(411), deny, no_end, command(412), old[1],
    ]


def boulder_sprite(base, read_inside):
    for marker in BOULDER_MARKERS:
        try:
            raw = read_inside(base, f"Graphics/Characters/{marker}.png")
        except ValueError:
            continue
        if raw.startswith(bytes.fromhex("89504e470d0a1a0a")):
            return marker
    raise ValueError("Nenhum sprite de boulder aprovado no jogo base; não será usado marcador genérico.")


def bind_events(obj, area, walkable, ports, marker, boulder_marker):
    events = obj.attrs["@events"]
    taken = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    taken |= {tuple(port[k]) for port in ports for k in ("trigger", "standing")}
    rows = NPCS.get(area, ())
    positions = {point for _, point, _, _ in rows}
    if positions & taken or not positions <= walkable or len(rows) != len(positions):
        raise ValueError(f"Posições ocupadas no lote de campo de Cyllage: {area}")
    if area == "R10" and not {(24, 11), (24, 13), (25, 12)} <= walkable:
        raise ValueError("O circuito físico da pedra de Strength foi interrompido.")
    ready = []
    for event_id, point, name, callback in rows:
        x, y = point
        adj = {(x-1,y), (x+1,y), (x,y-1), (x,y+1)}
        if event_id in events or not adj & (walkable - taken - positions):
            raise ValueError(f"Evento inacessível no lote de campo de Cyllage: {name}")
        script = BOULDER_SCRIPT if callback is None else f"BlueKalosCyllageField.{callback}"
        page = event_page(script=script, sprite=boulder_marker if callback is None else marker)
        events[event_id] = ruby("RPG::Event", id=event_id, name=name.encode("ascii"),
                                x=x, y=y, pages=[page])
        ready.append({"event": event_id, "name": name, "tile": point})
    return ready


def runtime_source():
    return Path(__file__).with_name(RUNTIME).read_bytes()
