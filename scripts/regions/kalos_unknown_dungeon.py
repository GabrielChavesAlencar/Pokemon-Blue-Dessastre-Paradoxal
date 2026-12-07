"""Authored Unknown Dungeon off Pokémon Village; genuine native Surf geometry."""
from pathlib import Path

from build_johto_events import command, event_page, ruby
from kalos_opening_terrain import INDOOR, OUTDOOR, Terrain
from pbs import catalogue

RUNTIME = "KalosUnknownDungeon.rb"
VILLAGE = "VILA_POKEMON"
CAVE = "GRUTA_DESCONHECIDA"
LABELS = {CAVE: "Gruta Desconhecida - Camara"}
META_LABELS = {CAVE: ("Gruta Desconhecida · Câmara", False)}
GATE = (VILLAGE, CAVE)
EDGES = (GATE,)
EVACUATE = (6101, (3, 12), "KALOS_UNKNOWN_FERRY_BACK")
EAST_LANDING = (12, 13)
ACTIONS = {CAVE: ((6101, (12, 6), "KALOS_UNKNOWN_MEWTWO", "interact"),
                  (6102, (9, 12), "KALOS_UNKNOWN_SOUTH", "return_sign"))}


def layouts(previous):
    village = previous[VILLAGE]
    # Keep all existing east-bank events and grass. The existing real water
    # mask opens the x=5 barrier only where it contains water (y=5..13).
    rows = village["local_tile_slots"]
    for y, row in enumerate(rows):
        for x in range(6):
            row[x] = OUTDOOR["woods_b" if (x + y) % 2 else "woods_a"]
    for y in range(5, 15):
        for x in range(1, 5):
            rows[y][x] = OUTDOOR["path"]
    village["links"]["R20"]["event"] = 1
    village["links"][CAVE] = {"trigger": [2, 5], "standing": [2, 6], "event": 2}
    village["landmarks"].update(gruta_hall_margem_oposta=(2, 5), travessia_retorno=(3, 12))

    chamber = Terrain(25, 18, indoor=True)
    chamber.fill(1, 1, 23, 16, "wall")
    for rect in ((10, 14, 14, 16), (7, 11, 17, 15), (6, 8, 18, 12),
                 (8, 6, 16, 9), (11, 4, 13, 7)):
        chamber.fill(*rect, INDOOR["floor"])
    chamber.port(VILLAGE, 12, 17, 12, 16)
    chamber.landmarks["nicho_mewtwo"] = (12, 6)
    return {CAVE: dict(chamber.layout(), kanto_map_role="36", automatic_cave_palette=True)}


def gate(page):
    previous = page.attrs["@list"]
    transfer = previous[0]
    transfer.attrs["@indent"] = 1
    blocked = command(355, b"BlueKalosUnknownDungeon.door_blocked")
    blocked.attrs["@indent"] = 1
    yes, no = command(0), command(0)
    yes.attrs["@indent"] = no.attrs["@indent"] = 1
    page.attrs["@list"] = [command(111, 12, b"BlueKalosUnknownDungeon.door_open?"),
                          transfer, yes, command(411), blocked, no, command(412), previous[1]]


def evacuation_page(mid, marker):
    notice = event_page(script="BlueKalosUnknownDungeon.ferry_offer?(get_self)", sprite=marker)
    # Native same-map transfer, only after consent; west-to-east only.
    transfer = event_page(warp=(mid, *EAST_LANDING)).attrs["@list"][0]
    end = command(0)
    transfer.attrs["@indent"] = end.attrs["@indent"] = 1
    notice.attrs["@list"] = [command(111, 12, b"BlueKalosUnknownDungeon.ferry_offer?(get_self)"),
                            transfer, end, command(412), command(0)]
    return notice


def neighbours(point):
    x, y = point
    return {(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)}


def bind(obj, area, walkable, ports, marker, ids, reachable):
    events = obj.attrs["@events"]
    occupied = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    triggers = {tuple(p["trigger"]) for p in ports}
    anchors = {tuple(p["standing"]) for p in ports}
    taken = occupied | triggers | anchors
    if area == VILLAGE:
        number, point, name = EVACUATE
        east_anchor = tuple(next(p for p in ports if p["target"] == "R20")["standing"])
        west_anchor = tuple(next(p for p in ports if p["target"] == CAVE)["standing"])
        dry = walkable - occupied - triggers - {point}
        east_reachable = reachable(east_anchor, dry)
        west_reachable = reachable(west_anchor, dry)
        if (number in events or point in taken or point not in walkable
                or EAST_LANDING in taken or EAST_LANDING not in east_reachable
                or east_reachable & west_reachable
                or not neighbours(point) & west_reachable):
            raise ValueError("A travessia de retorno deve ligar a margem remota à margem livre da Vila.")
        events[number] = ruby("RPG::Event", id=number, x=point[0], y=point[1], name=name.encode("ascii"),
                              pages=[evacuation_page(ids[VILLAGE], marker)])
        return [{"event": number, "tile": point, "name": name, "dry_return": EAST_LANDING}]
    out = []
    rows = ACTIONS.get(area, ())
    points = {at for _, at, _, _ in rows}
    if taken & points or not points <= walkable or len(points) != len(rows):
        raise ValueError(f"Interação em parede/portal na Gruta Desconhecida: {area}")
    for number, (x, y), name, callback in rows:
        if number in events or not neighbours((x, y)) & (walkable - points - taken):
            raise ValueError(f"Interação inacessível na Gruta Desconhecida: {name}")
        events[number] = ruby("RPG::Event", id=number, x=x, y=y, name=name.encode("ascii"),
                              pages=[event_page(script=f"BlueKalosUnknownDungeon.{callback}", sprite=marker)])
        out.append({"event": number, "tile": (x, y), "name": name})
    return out


def fragments(base):
    if "MEWTWO" not in catalogue(base, "pokemon"):
        raise ValueError("A base não contém a espécie Mewtwo.")
    return {RUNTIME: Path(__file__).with_name(RUNTIME).read_bytes()}
