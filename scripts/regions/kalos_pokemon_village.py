"""Original Route 20 and Pokémon Village in the isolated Snowbelle cluster."""
from pathlib import Path

from build_johto_events import event_page, ruby
from kalos_opening_terrain import OUTDOOR, Terrain
from pbs import catalogue

RUNTIME = "KalosPokemonVillage.rb"
PBS_NAMES = ("PBS/encounters_kalos_pokemon_village.txt",)
LABELS = {"R20": "Rota 20 - Bosque Sinuoso", "VILA_POKEMON": "Vila Pokemon - Clareira"}
META_LABELS = {"R20": ("Rota 20 · Bosque Sinuoso", True),
               "VILA_POKEMON": ("Vila Pokémon · Clareira", True)}
EDGES = (("SNOWBELLE", "R20"), ("R20", "VILA_POKEMON"))
GRASS_RECTS = {"R20": ((21, 5, 23, 8), (14, 13, 17, 15), (8, 22, 11, 23)),
               "VILA_POKEMON": ((23, 13, 28, 15), (11, 14, 16, 16), (16, 17, 21, 19))}
WATER_RECTS = ((5, 5, 10, 13), (7, 13, 10, 16))
LAND = {
    "R20": ((30, "TREVENANT", 48, 49), (20, "NOCTOWL", 48, 50), (20, "GOTHORITA", 48, 49),
            (15, "JIGGLYPUFF", 48, 49), (15, "AMOONGUSS", 49, 50)),
    "VILA_POKEMON": ((20, "DITTO", 48, 50), (20, "ZOROARK", 48, 50), (15, "JIGGLYPUFF", 48, 50),
                     (15, "NOCTOWL", 48, 50), (15, "AMOONGUSS", 49, 50), (15, "GOTHORITA", 48, 50)),
}
WATER = ((65, "LOMBRE", 48, 50), (35, "POLIWHIRL", 48, 50))
ACTIONS = {
    "R20": ((4701, (23, 4), "R20_ENTRY_SIGN", "forest_entry"),
            (4702, (18, 14), "R20_TRAIL_STONE", "forest_middle"),
            (4703, (5, 21), "R20_VILLAGE_SIGN", "forest_village")),
    "VILA_POKEMON": ((4701, (17, 9), "VILLAGE_WULFRIC", "meet_wulfric"),
                     (4702, (19, 12), "VILLAGE_FURFROU_GIFT", "present(:furfrou)"),
                     (4703, (13, 10), "VILLAGE_FLETCHLING_GIFT", "present(:fletchling)"),
                     (4704, (29, 12), "VILLAGE_QUIET_POST", "village_post")),
}


def water_cells(area):
    return ({(x, y) for a, b, c, d in WATER_RECTS for x in range(a, c+1) for y in range(b, d+1)}
            if area == "VILA_POKEMON" else set())


def layouts(previous):
    town = previous["SNOWBELLE"]
    for y in (23, 24):
        town["local_tile_slots"][y][15] = OUTDOOR["path"]
    town["links"]["R20"] = {"trigger": [15, 24], "standing": [15, 23], "event": 3}
    town["landmarks"].pop("futuro_r20", None)
    town["landmarks"]["trilha_bosque"] = (15, 24)

    forest = Terrain(35, 29)
    forest.fill(1, 1, 33, 27, "wall")
    for rc in ((21, 1, 25, 8), (16, 7, 24, 11), (18, 10, 20, 16), (12, 10, 18, 16),
               (12, 16, 15, 20), (6, 18, 15, 23), (1, 20, 8, 23), (24, 7, 27, 10),
               (25, 9, 29, 16), (17, 14, 26, 17), (13, 21, 19, 24), (18, 19, 20, 23)):
        forest.path(*rc)
    forest.port("SNOWBELLE", 23, 0, 23, 1)
    forest.port("VILA_POKEMON", 0, 21, 1, 21)
    forest.links["SNOWBELLE"]["event"] = 1
    forest.links["VILA_POKEMON"]["event"] = 2
    forest.landmarks.update(volta_da_pedra=(18, 14), clareira_ocidental=(7, 21))

    village = Terrain(35, 23)
    for rc in ((24, 10, 33, 14), (15, 10, 29, 15), (11, 7, 19, 13), (11, 11, 17, 17),
               (13, 16, 23, 20), (10, 16, 13, 18)):
        village.path(*rc)
    for rc in ((2, 2, 8, 4), (11, 2, 15, 4), (23, 3, 30, 6), (2, 17, 7, 20),
               (25, 17, 31, 20), (18, 4, 20, 5), (2, 10, 4, 14)):
        village.fill(*rc, "wall")
    village.port("R20", 34, 12, 33, 12)
    village.links["R20"]["event"] = 1
    village.landmarks.update(wulfric=(17, 9), margem_tranquila=(11, 14))
    return {"R20": forest.layout(), "VILA_POKEMON": village.layout()}


def bind(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    if area == "SNOWBELLE":
        sign = events.get(4603)
        if sign is None or sign.attrs["@name"] != b"SNOWBELLE_SOUTH_CLOSED":
            raise ValueError("Aviso original da saída sul de Snowbelle não encontrado.")
        sign.attrs["@pages"] = [event_page(script="BlueKalosPokemonVillage.south_post", sprite=marker)]
    taken = {(event.attrs["@x"], event.attrs["@y"]) for event in events.values()}
    taken |= {tuple(port[k]) for k in ("trigger", "standing") for port in ports}
    rows = ACTIONS.get(area, ())
    points = {point for _, point, _, _ in rows}
    if taken & points or not points <= walkable or len(points) != len(rows):
        raise ValueError(f"Interação em água, parede ou portal no bosque/vila: {area}")
    out = []
    for number, (x, y), name, callback in rows:
        if number in events or not ({(x-1, y), (x+1, y), (x, y-1), (x, y+1)}
                                    & (walkable - points - taken)):
            raise ValueError(f"Interação inacessível no bosque/vila: {name}")
        events[number] = ruby("RPG::Event", id=number, x=x, y=y, name=name.encode("ascii"),
                              pages=[event_page(script=f"BlueKalosPokemonVillage.{callback}", sprite=marker)])
        out.append({"event": number, "tile": (x, y), "name": name})
    return out


def fragments(base, ids):
    species = {mon for group in (*LAND.values(), WATER) for _, mon, _, _ in group}
    missing = species - catalogue(base, "pokemon")
    if missing:
        raise ValueError(f"Espécies do Bosque e Vila Pokémon ausentes: {sorted(missing)}")
    rows = []
    for area, land in LAND.items():
        rows.extend((f"[{ids[area]:03d}]", "Land,24"))
        rows.extend(f"    {weight},{mon},{lo},{hi}" for weight, mon, lo, hi in land)
        if area == "VILA_POKEMON":
            rows.append("Water,12")
            rows.extend(f"    {weight},{mon},{lo},{hi}" for weight, mon, lo, hi in WATER)
        rows.append("")
    return {PBS_NAMES[0]: ("\n".join(rows) + "\n").encode(),
            RUNTIME: Path(__file__).with_name(RUNTIME).read_bytes()}
