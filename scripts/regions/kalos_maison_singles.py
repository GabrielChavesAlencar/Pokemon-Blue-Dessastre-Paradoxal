"""Optional isolated Kiloude Maison source. No opponent PBS or awards."""
from pathlib import Path

from build_johto_events import command, event_page, ruby
from kalos_opening_terrain import INDOOR, OUTDOOR, Terrain
from kalos_kiloude_train import CITY, TERMINUS

RUNTIME = "KalosMaisonSingles.rb"
FOYER = "KILOUDE_MAISON_SAGUAO"
ARENA = "KILOUDE_MAISON_SINGLES"
LABELS = {FOYER: "Battle Maison - Saguao", ARENA: "Battle Maison - Sala Individual"}
META_LABELS = {FOYER: ("Battle Maison · Saguão", False),
               ARENA: ("Battle Maison · Sala individual", False)}
EDGES = ((CITY, FOYER), (FOYER, ARENA))
GATES = frozenset(EDGES)
ACTIONS = {
    TERMINUS: ((6401, (14, 10), "KALOS_MAISON_TRAIN_ARRIVAL", "confirm_arrival"),),
    FOYER: ((6401, (8, 10), "KALOS_MAISON_SINGLES_RULES", "rules"),),
    ARENA: ((6401, (12, 6), "KALOS_MAISON_SINGLES_MATCH", "play"),
            (6402, (8, 11), "KALOS_MAISON_SINGLES_RESET", "abandon")),
}


def room(w, h, rects):
    r = Terrain(w, h, indoor=True)
    r.fill(1, 1, w - 2, h - 2, "wall")
    for rc in rects:
        r.fill(*rc, INDOOR["floor"])
    return r


def layouts(previous):
    city = previous[CITY]
    city["links"][TERMINUS]["event"] = 1
    city["local_tile_slots"][4][13] = OUTDOOR["path"]
    city["links"][FOYER] = {"trigger": [13, 4], "standing": [13, 5], "event": 2}
    city["landmarks"].pop("acesso_maison_selado", None)
    city["landmarks"]["acesso_maison_condicional"] = (13, 4)

    foyer = room(23, 16, ((9, 12, 13, 14), (6, 8, 16, 13), (8, 6, 14, 9),
                           (10, 2, 12, 7)))
    foyer.port(CITY, 11, 15, 11, 14)
    foyer.port(ARENA, 11, 2, 11, 3)
    foyer.links[CITY]["event"] = 1
    foyer.links[ARENA]["event"] = 2

    arena = room(25, 17, ((10, 13, 14, 15), (7, 10, 17, 14), (7, 7, 17, 12),
                           (9, 5, 15, 8)))
    arena.port(FOYER, 12, 16, 12, 15)
    return {FOYER: foyer.layout(), ARENA: arena.layout()}


def gate(page):
    base = page.attrs["@list"]
    transfer = base[0]
    transfer.attrs["@indent"] = 1
    blocked = command(355, b"BlueKalosMaisonSingles.door_blocked")
    blocked.attrs["@indent"] = 1
    yes, no = command(0), command(0)
    yes.attrs["@indent"] = no.attrs["@indent"] = 1
    page.attrs["@list"] = [command(111, 12, b"BlueKalosMaisonSingles.admitted?"),
                          transfer, yes, command(411), blocked, no, command(412), base[1]]


def bind(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    if area == CITY:
        sign = events.get(6302)
        if sign is None or sign.attrs["@name"] != b"KALOS_KILOUDE_MAISON_WAIT":
            raise ValueError("Aviso original da Maison não encontrado.")
        sign.attrs["@pages"] = [event_page(script="BlueKalosMaisonSingles.city_sign", sprite=marker)]
    used = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    used |= {tuple(port[k]) for port in ports for k in ("trigger", "standing")}
    rows = ACTIONS.get(area, ())
    points = {point for _, point, _, _ in rows}
    if used & points or not points <= walkable or len(points) != len(rows):
        raise ValueError(f"Interação em parede ou portal na Maison: {area}")
    out = []
    for number, (x, y), name, callback in rows:
        neighbours = {(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)}
        if number in events or not neighbours & (walkable - used - points):
            raise ValueError(f"Interação inacessível na Maison: {name}")
        events[number] = ruby("RPG::Event", id=number, x=x, y=y, name=name.encode("ascii"),
                              pages=[event_page(script=f"BlueKalosMaisonSingles.{callback}", sprite=marker)])
        out.append({"event": number, "tile": (x, y), "name": name})
    return out


def fragments():
    return {RUNTIME: Path(__file__).with_name(RUNTIME).read_bytes()}
