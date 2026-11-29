"""Dendemille's original town and two purposeful service buildings."""
from pathlib import Path

from build_johto_events import command, event_page, ruby
from kalos_opening_terrain import INDOOR, OUTDOOR, Terrain

RUNTIME = "KalosDendemille.rb"
LABELS = {"DENDEMILLE": "Dendemille - Praca do Moinho",
          "CENTRO_POKEMON_DENDEMILLE": "Centro Pokemon de Dendemille",
          "CASA_GOLPES_DENDEMILLE": "Dendemille - Casa de Golpes"}
META_LABELS = {"DENDEMILLE": ("Dendemille · Praça do Moinho", True),
               "CENTRO_POKEMON_DENDEMILLE": ("Centro Pokémon de Dendemille", False),
               "CASA_GOLPES_DENDEMILLE": ("Dendemille · Casa de Golpes", False)}
EDGES = (("R15", "DENDEMILLE"), ("DENDEMILLE", "CENTRO_POKEMON_DENDEMILLE"),
         ("DENDEMILLE", "CASA_GOLPES_DENDEMILLE"))
GATE = EDGES[0]
ACTIONS = {
    "DENDEMILLE": ((3701, (11, 10), "DENDEMILLE_MILK_VENDOR", "milk"),
                   (3702, (8, 13), "DENDEMILLE_TOWN_SIGN", "town_sign"),
                   (3703, (19, 4), "DENDEMILLE_NORTH_WATCH", "north_post"),
                   (3704, (30, 17), "DENDEMILLE_EAST_WATCH", "east_post")),
    "CENTRO_POKEMON_DENDEMILLE": ((3701, (9, 4), "DENDEMILLE_NURSE", "heal"),
                                 (3702, (5, 5), "DENDEMILLE_PC", "pc"),
                                 (3703, (14, 5), "DENDEMILLE_MART", "mart")),
    "CASA_GOLPES_DENDEMILLE": ((3701, (5, 5), "DENDEMILLE_MOVE_REMINDER", "remind"),
                              (3702, (11, 5), "DENDEMILLE_MOVE_DELETER", "forget")),
}


def layouts(previous):
    autumn = previous["R15"]
    # The northerly lane bypasses the old sign and does not cross hotel tiles.
    for x, y in ((34, 8), (35, 8), (35, 9), (36, 9)):
        autumn["local_tile_slots"][y][x] = OUTDOOR["path"]
    autumn["links"]["DENDEMILLE"] = {"trigger": [36, 9], "standing": [35, 9], "event": 4}
    autumn["landmarks"].pop("fronteira_dendemille_fechada", None)
    autumn["landmarks"]["fronteira_dendemille"] = (36, 9)

    town = Terrain(35, 25)
    for rect in ((1, 12, 14, 15), (8, 9, 13, 14), (12, 12, 25, 16), (20, 10, 26, 15),
                 (18, 3, 21, 13), (24, 14, 31, 18), (27, 17, 33, 18), (13, 16, 17, 19)):
        town.path(*rect)
    for rect in ((1, 2, 5, 9), (14, 2, 17, 7), (22, 2, 29, 4), (5, 17, 10, 21),
                 (2, 17, 3, 22), (19, 19, 24, 22), (28, 20, 31, 23), (29, 6, 32, 10)):
        town.fill(*rect, "wall")
    town.facade(11, 5, door=True)
    town.facade(22, 6, door=True)
    town.facade(15, 7)  # Windmill landmark facade only; no gratuitous interior.
    town.port("R15", 0, 13, 1, 13)
    town.port("CENTRO_POKEMON_DENDEMILLE", 12, 8, 12, 9, facade=True)
    town.port("CASA_GOLPES_DENDEMILLE", 23, 9, 23, 10, facade=True)
    town.links["R15"]["event"] = 1
    town.links["CENTRO_POKEMON_DENDEMILLE"]["event"] = 2
    town.links["CASA_GOLPES_DENDEMILLE"]["event"] = 3
    town.landmarks.update(moinho=(17, 8), trilha_norte_selada=(20, 2), estrada_leste_selada=(33, 17))

    clinic = Terrain(19, 12, indoor=True)
    clinic.fill(3, 3, 15, 3, INDOOR["wall"])
    clinic.port("DENDEMILLE", 9, 11, 9, 10)

    tutors = Terrain(17, 12, indoor=True)
    tutors.fill(4, 3, 12, 3, INDOOR["wall"])
    tutors.fill(8, 6, 8, 8, INDOOR["wall"])
    tutors.port("DENDEMILLE", 8, 11, 8, 10)

    return {"DENDEMILLE": town.layout(), "CENTRO_POKEMON_DENDEMILLE": clinic.layout(),
            "CASA_GOLPES_DENDEMILLE": tutors.layout()}


def gate(page):
    old = page.attrs["@list"]
    transfer = old[0]
    transfer.attrs["@indent"] = 1
    blocked = command(355, b"BlueKalosDendemille.blocked")
    blocked.attrs["@indent"] = 1
    yes, no = command(0), command(0)
    yes.attrs["@indent"] = no.attrs["@indent"] = 1
    page.attrs["@list"] = [command(111, 12, b"BlueKalosDendemille.open?"), transfer, yes,
                          command(411), blocked, no, command(412), old[1]]


def bind(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    if area == "R15":
        sign = events.get(3503)
        if sign is None or sign.attrs["@name"] != b"AUTUMN_R15_FRONTIER":
            raise ValueError("Letreiro da fronteira de Dendemille não encontrado.")
        sign.attrs["@pages"] = [event_page(script="BlueKalosDendemille.r15_post", sprite=marker)]
    taken = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    taken |= {tuple(port[k]) for k in ("trigger", "standing") for port in ports}
    rows = ACTIONS.get(area, ())
    points = {point for _, point, _, _ in rows}
    if taken & points or not points <= walkable or len(points) != len(rows):
        raise ValueError(f"Evento de Dendemille em saída ou parede: {area}")
    result = []
    for number, (x, y), name, callback in rows:
        if number in events or not ({(x-1, y), (x+1, y), (x, y-1), (x, y+1)}
                                    & (walkable - points - taken)):
            raise ValueError(f"Serviço de Dendemille inacessível: {name}")
        events[number] = ruby("RPG::Event", id=number, x=x, y=y, name=name.encode("ascii"),
                              pages=[event_page(script=f"BlueKalosDendemille.{callback}", sprite=marker)])
        result.append({"event": number, "tile": (x, y), "name": name})
    return result


def runtime_source():
    return Path(__file__).with_name(RUNTIME).read_bytes()
