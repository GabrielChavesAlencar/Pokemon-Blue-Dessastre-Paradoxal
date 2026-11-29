"""Original, disconnected Lost Hotel wings and local approach events."""
from pathlib import Path

from build_johto_events import command, event_page, ruby
from kalos_opening_terrain import FACADE, INDOOR, OUTDOOR, Terrain
from pbs import catalogue

RUNTIME = "KalosLostHotel.rb"
PBS_NAMES = ("PBS/encounters_kalos_lost_hotel.txt", "PBS/trainer_types_kalos_lost_hotel.txt",
             "PBS/trainers_kalos_lost_hotel.txt")
LABELS = {"LOST_HOTEL_NORTE": "Hotel Perdido - Ala Norte", "LOST_HOTEL_SUL": "Hotel Perdido - Ala Sul"}
META_LABELS = {"LOST_HOTEL_NORTE": ("Hotel Perdido · Ala Norte", False),
               "LOST_HOTEL_SUL": ("Hotel Perdido · Ala Sul", False)}
EDGES = (("R15", "LOST_HOTEL_NORTE"), ("R16", "LOST_HOTEL_SUL"))
GATES = {EDGES[0]: ("hotel", "verified post-factory regional progression"),
         EDGES[1]: ("south", "verified post-factory progression and native Route 16 boulder movement")}
BOULDER = 3601
BOULDER_SCRIPT = ("if BlueKalosLostHotel.can_push?(get_self); pbStrength unless $PokemonMap.strengthUsed; "
                  "if $PokemonMap.strengthUsed; pbPushThisBoulder; BlueKalosLostHotel.confirm_push(get_self); end; end")
ACTIONS = {
    "R15": ((3602, (27, 15), "HOTEL_R15_POST", "north_post"),),
    "R16": ((BOULDER, (25, 10), "HOTEL_R16_BOULDER", None), (3602, (22, 13), "HOTEL_R16_POST", "south_post")),
    "LOST_HOTEL_NORTE": (
        (3601, (7, 10), "HOTEL_PUNK_RUI", "battle(:rui)"),
        (3602, (18, 7), "HOTEL_PUNK_LIA", "battle(:lia)"),
        (3603, (10, 4), "HOTEL_WALL", "north_wall"),
    ),
    "LOST_HOTEL_SUL": (
        (3601, (8, 9), "HOTEL_PUNK_TEO", "battle(:teo)"),
        (3602, (16, 4), "HOTEL_FLING", "fling"),
    ),
}
TYPES = {"BLUE_KALOS_HOTEL_PUNK_M": ("Punk", "Male", 32), "BLUE_KALOS_HOTEL_PUNK_F": ("Punk", "Female", 32)}
TRAINERS = (("PUNK_M", "Rui", (("PANGORO", 40),)),
            ("PUNK_F", "Lia", (("SEVIPER", 39), ("DRAPION", 40))),
            ("PUNK_M", "Teo", (("KROKOROK", 40),)))
CAVE = {
    "LOST_HOTEL_NORTE": ((25, "LITWICK", 34, 36), (25, "MAGNETON", 35, 36), (20, "PAWNIARD", 35, 37),
                         (15, "KLEFKI", 35, 36), (15, "ELECTRODE", 35, 37)),
    "LOST_HOTEL_SUL": ((25, "LITWICK", 35, 37), (20, "MAGNETON", 35, 36), (25, "PAWNIARD", 36, 37),
                       (20, "KLEFKI", 35, 37), (10, "ELECTRODE", 35, 37)),
}


def layouts(previous):
    r15, r16 = previous["R15"], previous["R16"]
    r15["links"]["LAVERRE_CENTRO"]["event"] = 1
    r15["links"]["R16"]["event"] = 2
    r16["links"]["R15"]["event"] = 1
    for dy, row in enumerate(FACADE):
        for dx, tile in enumerate(row):
            r15["local_tile_slots"][10 + dy][29 + dx] = (385, 1993 if (dx, dy) == (1, 3) else tile)
    r15["links"]["LOST_HOTEL_NORTE"] = {"trigger": [30, 13], "standing": [30, 14], "event": 3}
    r15["landmarks"]["hotel_escada_norte"] = (30, 13)
    # The parallel return aisle is independent of the boulder's position.
    # It reaches a locked staircase from outside but can always be used to leave.
    for x, y in ((23, 12), (24, 12), (25, 12), (25, 11), (25, 10), (25, 9),
                 (24, 11), (24, 10), (24, 9), (24, 8)):
        r16["local_tile_slots"][y][x] = OUTDOOR["path"]
    r16["links"]["LOST_HOTEL_SUL"] = {"trigger": [24, 8], "standing": [24, 9], "event": 2}
    r16["landmarks"].update(hotel_escada_sul=(24, 8), pedra_de_strength=(25, 10))

    north = Terrain(25, 19, indoor=True)
    north.fill(1, 1, 23, 17, "wall")
    for rc in ((10, 13, 14, 17), (5, 11, 19, 14), (5, 6, 9, 12),
               (7, 4, 14, 7), (14, 6, 21, 9), (17, 8, 21, 12), (12, 8, 14, 12)):
        north.fill(*rc, INDOOR["floor"])
    north.port("R15", 12, 18, 12, 17)
    north.landmarks.update(arquivo=(10, 4))

    south = Terrain(23, 17, indoor=True)
    south.fill(1, 1, 21, 15, "wall")
    for rc in ((9, 12, 13, 15), (5, 10, 17, 13), (5, 7, 9, 11), (8, 6, 15, 8),
               (13, 4, 18, 9), (15, 9, 19, 11)):
        south.fill(*rc, INDOOR["floor"])
    south.port("R16", 11, 16, 11, 15)
    return {"LOST_HOTEL_NORTE": north.layout(), "LOST_HOTEL_SUL": south.layout()}


def gate(page, key):
    rows = page.attrs["@list"]
    transfer = rows[0]
    transfer.attrs["@indent"] = 1
    blocked = command(355, f"BlueKalosLostHotel.{key}_blocked".encode("ascii"))
    blocked.attrs["@indent"] = 1
    yes, no = command(0), command(0)
    yes.attrs["@indent"] = no.attrs["@indent"] = 1
    page.attrs["@list"] = [command(111, 12, f"BlueKalosLostHotel.{key}_open?".encode("ascii")),
                          transfer, yes, command(411), blocked, no, command(412), rows[1]]


def bind(obj, area, walkable, ports, marker, boulder_art):
    events = obj.attrs["@events"]
    taken = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    taken |= {tuple(port[k]) for port in ports for k in ("trigger", "standing")}
    rows = ACTIONS.get(area, ())
    points = {point for _, point, _, _ in rows}
    if (taken & points or not points <= walkable or len(points) != len(rows)
            or (area == "R16" and (not boulder_art or not {(25, 9), (25, 11)} <= walkable))):
        raise ValueError(f"Portal, evento ou trecho de Strength bloqueado no Hotel Perdido: {area}")
    out = []
    for number, (x, y), name, callback in rows:
        if number in events or not ({(x-1, y), (x+1, y), (x, y-1), (x, y+1)}
                                    & (walkable - points - taken)):
            raise ValueError(f"Evento inacessível no Hotel Perdido: {name}")
        script = f"BlueKalosLostHotel.{callback}" if callback else BOULDER_SCRIPT
        events[number] = ruby("RPG::Event", id=number, x=x, y=y, name=name.encode("ascii"),
                              pages=[event_page(script=script, sprite=marker if callback else boulder_art)])
        out.append({"event": number, "tile": (x, y), "name": name})
    return out


def fragments(base, ids):
    if set(TYPES) & catalogue(base, "trainer_types"):
        raise ValueError("Tipos de treinador do Hotel Perdido já instalados.")
    species = {mon for table in CAVE.values() for _, mon, _, _ in table}
    species |= {mon for _, _, team in TRAINERS for mon, _ in team}
    missing = species - catalogue(base, "pokemon")
    if missing:
        raise ValueError(f"Espécies do Hotel Perdido ausentes: {sorted(missing)}")
    encounters, types, trainers = [], [], []
    for area, table in CAVE.items():
        encounters.extend((f"[{ids[area]:03d}]", "Cave,18"))
        encounters.extend(f"    {weight},{mon},{lo},{hi}" for weight, mon, lo, hi in table)
        encounters.append("")
    for kind, (name, gender, money) in TYPES.items():
        types.extend((f"[{kind}]", f"Name = {name}", f"Gender = {gender}", f"BaseMoney = {money}", ""))
    for kind, name, team in TRAINERS:
        trainers.extend((f"[BLUE_KALOS_HOTEL_{kind},{name},0]", "LoseText = Tudo certo por aqui."))
        trainers.extend(f"Pokemon = {mon},{level}" for mon, level in team)
        trainers.append("")
    files = {path: ("\n".join(lines) + "\n").encode()
             for path, lines in zip(PBS_NAMES, (encounters, types, trainers))}
    files[RUNTIME] = Path(__file__).with_name(RUNTIME).read_bytes()
    return files
