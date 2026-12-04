"""UN02 QA: original layout using FRLG interior tile IDs and temporary actor art.

No MapID allocation, transfer, event, gameplay, installation, or source-byte output.
"""
from collections import deque
from hashlib import sha256
from struct import pack, unpack_from
import json

from source_inventory import git_blob, loads, require
from un01_rival_source import RAW, png_dimensions, verify_lab_anchor
from build_johto_events import ruby
from server.ruby_marshal import RubyData, text
from stage import serialize
from urllib.request import urlopen

WIDTH, HEIGHT = 15, 11
DOOR, ARRIVAL, PLAYER_SCENE = (7, 10), (7, 9), (7, 5)
ACTORS = {"UNOVA_NPC_BIANCA": (7, 4), "UNOVA_NPC_BIANCA_FATHER": (9, 4)}
# (RMXP tile ID, intended walking). Existing FRLG Interior general slots only.
PALETTE = {
    "#": (542, False),
    "t": (416, False),
    ".": (760, True),
    "a": (1512, False),
    "b": (1513, False),
    "c": (1520, True),
    "d": (1521, True),
    "e": (1569, False),
    "f": (1570, False),
    "g": (1168, True),
    "h": (1169, True),
    "i": (1170, True),
    "j": (1176, True),
    "k": (1177, True),
    "l": (1178, True),
    "m": (1184, True),
    "n": (1185, True),
    "o": (1186, True),
    "u": (2083, False),
    "v": (2084, False),
    "w": (2085, False),
    "x": (2091, False),
    "y": (2092, False),
    "z": (2093, False),
    "P": (1770, True),
    "Q": (1778, False),
    "D": (1295, True),
}
ROWS = (
    "#ttttttttttttt#",
    "#.ab..........#",
    "#.cd......ef..#",
    "#.....ghi.....#",
    "#.....jkl.....#",
    "#.....mno.....#",
    "#.uvw.........#",
    "#.xyz.......P.#",
    "#...........Q.#",
    "#.............#",
    "#######D#######",
)
FRLG_PINS = {
    "Data/Map007.rxdata": "eb0012c373fed06426a1efcf27cb9a20099b224cb9f590f646affede3c86f6cd",
    "Data/Tilesets.rxdata": "580cf7c888cd318c7e87e595fd215ba09923306ecbf3abe103660c32e1d66c14",
    "Graphics/Tilesets/Interior general.png": "4676b506cd3b59014056e99ed8517cc9116a28a8c15f0728a4a0a8eeabedc440",
}
PLACEHOLDER_PINS = {
    "Graphics/Characters/NPC_DPP_Professor_Oak.png": ("7efddccf45da35e96e1b21e656de479fdc555ca5", 4394, (256, 256)),
    "Graphics/Characters/NPC_FRLG_Daisy_Oak.png": ("c5cdc2a919fdf17db9680f8bd53e48a124c1af3b", 7158, (256, 256)),
    "Graphics/Characters/NPC_FRLG_Gentleman.png": ("589032fc7fe0f664b5bd376162591afb16b71795", 7613, (256, 256)),
    "Graphics/Characters/NPC_FRLG_Ruin_Maniac.png": ("068915efdb70aed291ff25aaedd9d5fdeb7fe052", 7881, (256, 256)),
    "Graphics/Characters/NPC_FRLG_Mr_Fuji.png": ("cca2c2a555a881dc549bc4743eb4de4f859017fb", 7370, (256, 256)),
    "Graphics/Trainers/KANTOIAN_FRLG_RUIN_MANIAC.png": ("a131ee53996794d2bb5f29030d623c6c19fd0bb7", 2591, (160, 160)),
}
TEMP_ART = {
    "UNOVA_NPC_JUNIPER": ("NPC_DPP_Professor_Oak", None),
    "UNOVA_NPC_MOM": ("NPC_FRLG_Daisy_Oak", None),
    "UNOVA_NPC_BIANCA_FATHER": ("NPC_FRLG_Gentleman", None),
    "UNOVA_NPC_N": ("NPC_FRLG_Ruin_Maniac", "KANTOIAN_FRLG_RUIN_MANIAC"),
    "UNOVA_NPC_GHETSIS": ("NPC_FRLG_Mr_Fuji", None),
}
def connected(start, walkable):
    require(start in walkable, "blocked start")
    seen, queue = {start}, deque([start])
    while queue:
        x, y = queue.popleft()
        for target in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
            if target in walkable and target not in seen:
                seen.add(target)
                queue.append(target)
    return seen


def validate_layout(rows=ROWS, actors=ACTORS):
    require(len(rows) == HEIGHT and all(len(s) == WIDTH and set(s) <= PALETTE.keys() for s in rows),
            "invalid layout or unknown FRLG tile")
    walk = {(x,y) for y,row in enumerate(rows) for x,c in enumerate(row) if PALETTE[c][1]}
    boundary = {p for p in walk if p[0] in (0,WIDTH-1) or p[1] in (0,HEIGHT-1)}
    require(boundary == {DOOR}, "interior needs exactly one passable edge")
    require(rows[DOOR[1]][DOOR[0]]=="D" and sum(r.count("D") for r in rows)==1, "invalid entrance")
    require(set(actors) == set(ACTORS) and len(set(actors.values())) == 2 and set(actors.values()) <= walk
            and not (set(actors.values()) & {DOOR,ARRIVAL,PLAYER_SCENE}), "actor blocks critical tile")
    require(connected(ARRIVAL, walk) == walk, "disconnected floor")
    usable = walk - set(actors.values())
    corridor = connected(ARRIVAL, usable)
    require({PLAYER_SCENE,DOOR} <= corridor, "scene staging blocks exit")
    return walk


def fetch_asset(path, limit):
    with urlopen(RAW + path, timeout=15) as res:
        require(res.geturl() == RAW + path, "unexpected placeholder origin")
        return res.read(limit+1)


def verify_placeholder_assets(read=fetch_asset):
    expected_paths = {f"Graphics/Characters/{field}.png" for field, _ in TEMP_ART.values()}
    expected_paths |= {f"Graphics/Trainers/{portrait}.png" for _, portrait in TEMP_ART.values() if portrait}
    require(expected_paths == PLACEHOLDER_PINS.keys() and not any("Gary" in p for p in expected_paths),
            "placeholder roster or Gary isolation drift")
    result = {}
    for path, (blob, limit, dims) in PLACEHOLDER_PINS.items():
        raw = read(path, limit)
        require(len(raw) == limit and git_blob(raw) == blob, "placeholder bytes changed: " + path)
        png_dimensions(raw, dims)
        result[path] = {"dimensions": dims, "sha256": sha256(raw).hexdigest()}
    return result


def materialize_from_fr_lg(read):
    """Optional read-only preparation from verified original FRLG bytes. Returns anonymous RMXP, not a mounted map."""
    raw = {p: read(p) for p in FRLG_PINS}
    require(all(sha256(raw[p]).hexdigest() == pin for p,pin in FRLG_PINS.items()), "FRLG palette pin mismatch")
    source_map, tilesets = loads(raw["Data/Map007.rxdata"]), loads(raw["Data/Tilesets.rxdata"])
    require(source_map.name == "RPG::Map", "FRLG role 7 is not a map")
    tileset_id = source_map.attrs["@tileset_id"]  # Source-local palette ID, never a campaign MapID.
    tile = tilesets[tileset_id]
    require(tile.name == "RPG::Tileset" and text(tile.attrs["@tileset_name"]) == "Interior general", "wrong FRLG palette")
    sheet = raw["Graphics/Tilesets/Interior general.png"]
    w,h = unpack_from(">II", sheet, 16)
    png_dimensions(sheet, (w,h))
    require(w == 256 and h >= 32 and h % 32 == 0, "invalid FRLG sheet dimensions")
    passages = tile.attrs["@passages"].data
    for tile_id, walk in set(PALETTE.values()):
        require(384 <= tile_id < 384+8*(h//32) and 22+tile_id*2 <= len(passages),
                "tile is outside verified FRLG palette: " + str(tile_id))
        require(unpack_from("<H", passages, 20+tile_id*2)[0] & 15 == (0 if walk else 15), f"unexpected tile passability: {tile_id} (walk={walk})")
    validate_layout()
    size = WIDTH * HEIGHT
    entries = [PALETTE[c][0] if c in "#t" else PALETTE["."][0] for row in ROWS for c in row]
    entries += [PALETTE[c][0] if c not in "#t." else 0 for row in ROWS for c in row] + [0]*size
    data = RubyData("Table", pack("<5i",3,WIDTH,HEIGHT,3,len(entries))+pack(f"<{len(entries)}H",*entries))
    return serialize(ruby("RPG::Map", width=WIDTH, height=HEIGHT, tileset_id=tileset_id,
                          data=data, events={}, encounter_list=[], encounter_step=30,
                          autoplay_bgm=False, autoplay_bgs=False,
                          bgm=ruby("RPG::AudioFile",name=b"",volume=100,pitch=100),
                          bgs=ruby("RPG::AudioFile",name=b"",volume=80,pitch=100)))


if __name__ == "__main__":
    baseline = verify_lab_anchor()
    walk = validate_layout()
    print("UNOVA_UN02_BIANCA_HOME_DRAFT_AND_KANTO_PLACEHOLDERS_ONLY",
          json.dumps({"native_events": 0, "native_tests": 0, "new_campaign_phases": 0,
                      "layout": [WIDTH,HEIGHT], "connected_walkable_cells": len(walk),
                      "new_map_id": None, "entry_binding": None, "can_install": False,
                      "kanto_palette": "FRLG 21.1 / role 7 / Interior general / binding pending",
                      "placeholder_art": verify_placeholder_assets(), "existing_pilot": baseline}, sort_keys=True))
