"""Battle Château and southern Connecting Cave passage to the Route 8 bluff."""
from collections import Counter
from pathlib import Path
import re
import struct

from build_johto_events import event_page, ruby
from kalos_opening_terrain import INDOOR, OUTDOOR, Terrain
from pbs import catalogue
from server.ruby_marshal import loads

LABELS = {
    "BATTLE_CHATEAU": "Battle Chateau - Sala Inicial",
    "CAVERNA_CONEXAO": "Caverna de Conexao - Tunel Sul",
    "R08_ALTA": "Rota 8 - Encosta Alta",
}
META_LABELS = {
    "BATTLE_CHATEAU": ("Battle Château · Sala inicial", False),
    "CAVERNA_CONEXAO": ("Caverna de Conexão · Túnel sul", False),
    "R08_ALTA": ("Rota 8 · Encosta alta", True),
}
EDGES = (
    ("R07_OESTE", "BATTLE_CHATEAU"),
    ("R07_OESTE", "CAVERNA_CONEXAO"),
    ("CAVERNA_CONEXAO", "R08_ALTA"),
)
RUNTIME = "KalosConnecting.rb"
PBS_NAMES = (
    "PBS/trainer_types_kalos_chateau.txt", "PBS/trainers_kalos_chateau.txt",
    "PBS/encounters_kalos_connecting.txt",
)
NPCS = {
    "BATTLE_CHATEAU": (
        (601, (9, 12), "KALOS_CHATEAU_HENNESSY", "reception"),
        (602, (5, 6), "KALOS_CHATEAU_CAMILLE", "challenger(:Camille)"),
        (603, (13, 6), "KALOS_CHATEAU_ESTELLE", "challenger(:Estelle)"),
        (604, (9, 3), "KALOS_CHATEAU_EVRAN", "challenger(:Evran)"),
    ),
    "CAVERNA_CONEXAO": ((601, (14, 12), "KALOS_CAVE_SCIENTIST", "scientist"),),
    "R08_ALTA": ((601, (13, 11), "KALOS_R08_CLIFF_SIGN", "cliff_sign"),),
}
CAVE_TABLE = (
    (30, "ZUBAT", 13, 15), (30, "WHISMUR", 13, 15),
    (30, "MEDITITE", 13, 15), (10, "AXEW", 13, 15),
)
TRAINERS = (
    ("BLUE_KALOS_CHATEAU_WOMAN", "Camille", "BIDOOF", "female"),
    ("BLUE_KALOS_CHATEAU_WOMAN", "Estelle", "HOPPIP", "female"),
    ("BLUE_KALOS_CHATEAU_MAN", "Evran", "BUDEW", "male"),
)


def layouts(previous):
    # Open one of the two estate façades already painted in lot4.
    old = previous["R07_OESTE"]
    old["local_tile_slots"][5][21] = (385, 1993)
    old["local_tile_slots"][6][21] = OUTDOOR["path"]
    old["local_tile_slots"][13][0] = OUTDOOR["path"]
    old["local_tile_slots"][13][1] = OUTDOOR["path"]
    # The new destination names sort before R07_LESTE: explicitly retain
    # existing gate 1 and dedicate the next two IDs to the new doors.
    old["links"]["R07_LESTE"]["event"] = 1
    old["links"]["BATTLE_CHATEAU"] = {"trigger": [21, 5], "standing": [21, 6], "event": 2}
    old["links"]["CAVERNA_CONEXAO"] = {"trigger": [0, 13], "standing": [1, 13], "event": 3}
    old["landmarks"].pop("fronteira_caverna", None)

    chateau = Terrain(19, 17, indoor=True)
    for rect in ((2, 3, 3, 4), (15, 3, 16, 4), (3, 8, 5, 8),
                 (13, 8, 15, 8), (3, 12, 5, 13), (13, 12, 15, 13)):
        chateau.fill(*rect, INDOOR["wall"])
    chateau.port("R07_OESTE", 9, 16, 9, 15)
    chateau.landmarks.update(recepcao=(9, 12), sala_de_desafio=(9, 6))

    cave = Terrain(29, 19, indoor=True)
    cave.fill(1, 1, 27, 17, "wall")
    for rect in ((0, 11, 8, 14), (6, 8, 10, 14), (8, 7, 17, 10),
                 (13, 8, 17, 13), (16, 11, 23, 14), (21, 7, 25, 14), (23, 7, 28, 10)):
        cave.fill(*rect, INDOOR["floor"])
    # No Cyllage shortcut or exit disguised as the northern tunnel.
    cave.port("R07_OESTE", 28, 8, 27, 8)
    cave.port("R08_ALTA", 0, 12, 1, 12)
    cave.landmarks.update(cientista=(14, 12), eixo_tunel=(15, 10))
    cave_spec = cave.layout()
    cave_spec["kanto_map_role"] = "36"  # official Kanto Mt. Moon 1F source
    cave_spec["automatic_cave_palette"] = True

    cliff = Terrain(25, 19)
    cliff.path(12, 8, 24, 11)
    cliff.path(7, 9, 16, 13)
    for rect in ((2, 2, 12, 3), (3, 5, 11, 6), (2, 14, 20, 16), (16, 2, 21, 4)):
        cliff.fill(*rect, "wall")
    cliff.port("CAVERNA_CONEXAO", 24, 9, 23, 9)
    cliff.landmarks.update(mirante=(11, 11), fronteira_ambrette=(11, 17))
    return {"BATTLE_CHATEAU": chateau.layout(), "CAVERNA_CONEXAO": cave_spec,
            "R08_ALTA": cliff.layout()}


def adapt_cave(base, roles, tilesets, spec, read_inside):
    """Reuse two tile indices from Mt. Moon, not maps or graphics."""
    old_id = roles[spec["kanto_map_role"]]
    if type(old_id) is not int or not 1 <= old_id <= 999:
        raise ValueError("Referência Mt. Moon inválida.")
    donor = loads(read_inside(base, f"Data/Map{old_id:03d}.rxdata"))
    if donor.name != "RPG::Map":
        raise ValueError("A referência de caverna não é um mapa.")
    sheet = tilesets[donor.attrs["@tileset_id"]].attrs
    sheet_name = sheet["@tileset_name"].decode("utf-8")
    if not re.fullmatch(r"[A-Za-z0-9 _-]+", sheet_name):
        raise ValueError("Nome inesperado no tileset de Mt. Moon.")
    table = donor.attrs["@data"].data
    _, w, h, layers, cells = struct.unpack_from("<5i", table)
    if not (w > 0 and h > 0 and layers >= 1 and cells == w*h*layers and len(table) == 20 + 2*cells):
        raise ValueError("Tabela inesperada na referência de caverna.")
    floors = Counter(tile for (tile,) in struct.iter_unpack("<H", table[20:20 + 2*w*h]))
    walls = Counter(tile for (tile,) in struct.iter_unpack("<H", table[20:]))
    masks = sheet["@passages"].data
    priority = sheet["@priorities"].data
    tags = sheet["@terrain_tags"].data

    def read(tile, field):
        if len(field) < 22 + tile*2:
            return None
        return struct.unpack_from("<H", field, 20 + tile*2)[0]

    def choose(blocked):
        source = walls if blocked else floors
        for tile, _ in sorted(source.items(), key=lambda pair: (-pair[1], pair[0])):
            if tile < 384:
                continue
            mask = read(tile, masks)
            if mask is None or (mask & 15) != (15 if blocked else 0):
                continue
            if not blocked and (read(tile, priority) != 0 or read(tile, tags) != 0):
                continue
            return (tile, 0)
        raise ValueError("O tileset de Mt. Moon não forneceu chão e parede da caverna.")

    floor, wall = choose(False), choose(True)
    rows = [[floor if tuple(tile) == INDOOR["floor"] else wall for tile in row]
            for row in spec["local_tile_slots"]]
    name = sheet_name
    for prefix in ("FRLG_Pilot_", "FRLG_Preview_"):
        if name.startswith(prefix):
            name = name[len(prefix):]
            break
    return dict(spec, sheet_role=name, local_tile_slots=rows)


def bind_events(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    if area == "R07_OESTE":
        sign = events.get(501)
        if not sign or sign.attrs["@name"] != b"KALOS_R07_WEST_SIGN":
            raise ValueError("O letreiro antigo do trecho oeste não foi encontrado.")
        sign.attrs["@pages"] = [event_page(script="BlueKalosConnecting.west_sign", sprite=marker)]
    taken = {(event.attrs["@x"], event.attrs["@y"]) for event in events.values()}
    taken |= {tuple(port[k]) for port in ports for k in ("trigger", "standing")}
    definitions = NPCS.get(area, ())
    positions = {pos for _, pos, _, _ in definitions}
    if taken & positions or not positions <= walkable or len(positions) != len(definitions):
        raise ValueError(f"Posições inválidas no Château/caverna: {area}")
    records = []
    for event_id, pos, name, callback in definitions:
        x, y = pos
        adjacent = {(x-1, y), (x+1, y), (x, y-1), (x, y+1)}
        if event_id in events or not adjacent & (walkable - positions - taken):
            raise ValueError(f"Interação inacessível no Château/caverna: {name}")
        events[event_id] = ruby("RPG::Event", id=event_id, name=name.encode("ascii"), x=x, y=y,
                                pages=[event_page(script=f"BlueKalosConnecting.{callback}", sprite=marker)])
        records.append({"event": event_id, "name": name, "tile": pos})
    return records


def source_fragments(base, ids):
    types = {
        "BLUE_KALOS_CHATEAU_WOMAN": ("Baronesa", "Female"),
        "BLUE_KALOS_CHATEAU_MAN": ("Barão", "Male"),
    }
    if set(types) & catalogue(base, "trainer_types"):
        raise ValueError("Uma classe do Château já está instalada.")
    needed = {species for _, species, _, _ in CAVE_TABLE}
    needed.update(species for _, _, species, _ in TRAINERS)
    if missing := needed - catalogue(base, "pokemon"):
        raise ValueError(f"Espécies ausentes do PBS: {sorted(missing)}")
    trainers = []
    for kind, name, species, gender in TRAINERS:
        trainers.extend((f"[{kind},{name},0]", "LoseText = Excelente duelo!",
                         f"Pokemon = {species},15", f"    Gender = {gender}", ""))
    type_rows = []
    for kind, (title, gender) in types.items():
        type_rows.extend((f"[{kind}]", f"Name = {title}", "BaseMoney = 64", f"Gender = {gender}", ""))
    encounters = [f"[{ids['CAVERNA_CONEXAO']:03d}]", "Cave,15"]
    encounters.extend("    " + ",".join(map(str, row)) for row in CAVE_TABLE)
    return {
        PBS_NAMES[0]: ("\n".join(type_rows) + "\n").encode(),
        PBS_NAMES[1]: ("\n".join(trainers) + "\n").encode(),
        PBS_NAMES[2]: ("\n".join(encounters) + "\n").encode(),
        RUNTIME: Path(__file__).with_name(RUNTIME).read_bytes(),
    }
