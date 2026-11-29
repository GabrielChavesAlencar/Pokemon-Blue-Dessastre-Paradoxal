"""Original Coumarine rail stations, cliffside neighborhood and clinic."""
from pathlib import Path

from build_johto_events import command, event_page, ruby
from kalos_opening_terrain import INDOOR, OUTDOOR, Terrain

RUNTIME = "KalosCoumarineRail.rb"
LABELS = {
    "COUMARINE_ESTACAO_MARINA": "Coumarine - Estacao da Marina",
    "COUMARINE_ESTACAO_ALTA": "Coumarine - Estacao do Mirante",
    "COUMARINE_ALTA": "Coumarine - Bairro Alto",
    "COUMARINE_CENTRO": "Centro Pokemon de Coumarine",
}
META_LABELS = {
    "COUMARINE_ESTACAO_MARINA": ("Coumarine · Estação da Marina", False),
    "COUMARINE_ESTACAO_ALTA": ("Coumarine · Estação do Mirante", False),
    "COUMARINE_ALTA": ("Coumarine · Bairro Alto", True),
    "COUMARINE_CENTRO": ("Centro Pokémon de Coumarine", False),
}
EDGES = (("COUMARINE_MARINA", "COUMARINE_ESTACAO_MARINA"),
         ("COUMARINE_ESTACAO_MARINA", "COUMARINE_ESTACAO_ALTA"),
         ("COUMARINE_ESTACAO_ALTA", "COUMARINE_ALTA"),
         ("COUMARINE_ALTA", "COUMARINE_CENTRO"))
MONORAIL = {EDGES[1]: "hill", EDGES[1][::-1]: "harbor"}
ACTIONS = {
    "COUMARINE_MARINA": ((2001, (8, 14), "KALOS_COUMARINE_FISHERMAN", "good_rod"),),
    "COUMARINE_ESTACAO_MARINA": (
        (2001, (5, 7), "KALOS_COUMARINE_SYCAMORE", "fly_hm"),
        (2002, (13, 7), "KALOS_COUMARINE_DIANTHA", "diantha"),
    ),
    "COUMARINE_ALTA": ((2001, (18, 10), "KALOS_COUMARINE_HILL_SIGN", "hill_sign"),),
    "COUMARINE_CENTRO": ((2001, (7, 4), "KALOS_COUMARINE_NURSE", "heal"),),
}


def layouts(previous):
    harbor = previous["COUMARINE_MARINA"]
    harbor["links"]["R12_LESTE"]["event"] = 1
    harbor["links"]["COUMARINE_ESTACAO_MARINA"] = {"trigger": [23, 7], "standing": [23, 8], "event": 2}
    harbor["local_tile_slots"][7][23] = (385, 1993)
    harbor["local_tile_slots"][8][23] = OUTDOOR["path"]
    harbor["landmarks"].pop("estacao_selada", None)
    harbor["landmarks"]["estacao_marina"] = (23, 7)

    lower = Terrain(19, 15, indoor=True)
    lower.fill(3, 2, 15, 3, INDOOR["wall"])
    lower.fill(3, 5, 6, 5, INDOOR["wall"])
    lower.fill(12, 5, 15, 5, INDOOR["wall"])
    lower.port("COUMARINE_MARINA", 9, 14, 9, 13)
    lower.port("COUMARINE_ESTACAO_ALTA", 9, 4, 9, 5)
    lower.links["COUMARINE_MARINA"]["event"] = 1
    lower.links["COUMARINE_ESTACAO_ALTA"]["event"] = 2
    lower.landmarks["plataforma_subida"] = (9, 4)

    uphill = Terrain(17, 13, indoor=True)
    uphill.fill(2, 2, 14, 3, INDOOR["wall"])
    uphill.fill(3, 6, 4, 8, INDOOR["wall"])
    uphill.fill(12, 6, 13, 8, INDOOR["wall"])
    uphill.port("COUMARINE_ALTA", 8, 12, 8, 11)
    uphill.port("COUMARINE_ESTACAO_MARINA", 8, 4, 8, 5)
    uphill.links["COUMARINE_ALTA"]["event"] = 1
    uphill.links["COUMARINE_ESTACAO_MARINA"]["event"] = 2
    uphill.landmarks["plataforma_descida"] = (8, 4)

    hill = Terrain(35, 24)
    for rect in ((8, 11, 13, 17), (10, 9, 28, 13), (20, 8, 28, 13),
                 (16, 13, 20, 22), (4, 11, 11, 13)):
        hill.path(*rect)
    for rect in ((2, 2, 8, 5), (12, 2, 21, 4), (25, 2, 31, 4),
                 (2, 15, 5, 21), (24, 15, 32, 18), (27, 20, 32, 22)):
        hill.fill(*rect, "wall")
    hill.facade(8, 6, door=True)
    hill.facade(22, 5, door=True)
    hill.facade(27, 5)
    hill.port("COUMARINE_ESTACAO_ALTA", 9, 9, 9, 10, facade=True)
    hill.port("COUMARINE_CENTRO", 23, 8, 23, 9, facade=True)
    hill.links["COUMARINE_ESTACAO_ALTA"]["event"] = 1
    hill.links["COUMARINE_CENTRO"]["event"] = 2
    hill.landmarks.update(mirante=(19, 12), ginasio_futuro=(28, 8), rota13_selada=(18, 22))

    center = Terrain(15, 11, indoor=True)
    center.fill(3, 3, 11, 3, INDOOR["wall"])
    center.port("COUMARINE_ALTA", 7, 10, 7, 9)
    return {"COUMARINE_ESTACAO_MARINA": lower.layout(), "COUMARINE_ESTACAO_ALTA": uphill.layout(),
            "COUMARINE_ALTA": hill.layout(), "COUMARINE_CENTRO": center.layout()}


def conductor_page(port, ids, marker, direction):
    page = event_page(warp=(ids[port["target"]], *port["arrival"]), sprite=marker)
    warp, end = page.attrs["@list"]
    warp.attrs["@parameters"][4] = port["arrival_direction"]
    warp.attrs["@indent"] = 1
    branch_end = command(0)
    branch_end.attrs["@indent"] = 1
    page.attrs["@list"] = [command(111, 12, f"BlueKalosCoumarineRail.board?(:{direction})".encode("ascii")),
                            warp, branch_end, command(412), end]
    return page


def bind(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    if area == "COUMARINE_MARINA":
        sign = events.get(1901)
        if not sign or sign.attrs["@name"] != b"KALOS_COUMARINE_STATION":
            raise ValueError("Letreiro original da marina não encontrado.")
        sign.attrs["@pages"] = [event_page(script="BlueKalosCoumarineRail.harbor_sign", sprite=marker)]
    occupied = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    occupied |= {tuple(port[k]) for port in ports for k in ("trigger", "standing")}
    rows = ACTIONS.get(area, ())
    points = {point for _, point, _, _ in rows}
    if occupied & points or not points <= walkable or len(rows) != len(points):
        raise ValueError(f"Posição de interação indisponível em Coumarine: {area}")
    records = []
    for number, (x, y), name, handler in rows:
        neighbours = {(x-1, y), (x+1, y), (x, y-1), (x, y+1)}
        if number in events or not neighbours & (walkable - occupied - points):
            raise ValueError(f"Interação inacessível em Coumarine: {name}")
        events[number] = ruby("RPG::Event", id=number, x=x, y=y, name=name.encode("ascii"),
                              pages=[event_page(script=f"BlueKalosCoumarineRail.{handler}", sprite=marker)])
        records.append({"event": number, "name": name, "tile": (x, y)})
    return records


def runtime_source():
    return Path(__file__).with_name(RUNTIME).read_bytes()
