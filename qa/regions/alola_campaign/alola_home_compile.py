"""Compile a sealed Map6027 collision preview from verified FRLG Kanto source."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import struct

from al00_baseline import LAB, require
from alola_home_layout import PATH, compose
from alola_trainers_school import map_bytes, read
from server.ruby_marshal import loads, text

SHEET = "Interior general"
SHA = "4676b506cd3b59014056e99ed8517cc9116a28a8c15f0728a4a0a8eeabedc440"
FRLG_HOME = 7
FRLG_SLOT = 3  # Origin slot only, never reuse as a destination remap assumption.


def attr_table(tileset, name):
    table = tileset[name].data
    dim, x, y, z, n = struct.unpack_from("<5I", table)
    require((dim, y, z, x) == (1, 1, 1, n) and len(table) == 20 + 2*n,
            f"invalid tileset table: {name}")
    return struct.unpack_from(f"<{n}H", table, 20)


def compile_source(source, doc, destination_slot=FRLG_SLOT, return_bytes=False):
    report = compose(doc)
    kanto = json.loads((LAB / "kanto_remap_candidate.json").read_text(encoding="utf-8"))
    require(kanto["maps"]["kanto:frlg:player_home"]["source_id"] == FRLG_HOME,
            "Kanto reference home moved")
    sheet = read(source, f"Graphics/Tilesets/{SHEET}.png")
    require(sha256(sheet).hexdigest() == SHA, "Kanto Interior general sheet hash differs")
    infos = loads(read(source, "Data/MapInfos.rxdata"))
    require(FRLG_HOME in infos, "reference house missing from the source map index")
    home = loads(read(source, f"Data/Map{FRLG_HOME:03}.rxdata")).attrs
    require(home["@tileset_id"] == FRLG_SLOT, "Kanto house interior slot differs")
    palette = loads(read(source, "Data/Tilesets.rxdata"))[FRLG_SLOT].attrs
    require(text(palette["@tileset_name"]) == SHEET, "incorrect source palette")
    flags, priority, terrain = [attr_table(palette, name)
                                for name in ("@passages", "@priorities", "@terrain_tags")]
    w, h = home["@width"], home["@height"]
    grid = home["@data"].data
    require(struct.unpack_from("<5I", grid) == (3, w, h, 3, w*h*3), "invalid home reference grid")
    cells = struct.unpack_from(f"<{w*h*3}H", grid, 20)

    def safe(t, mask):
        return (384 <= t < min(len(flags), len(priority), len(terrain))
                and (flags[t] & 15) == mask and priority[t] == 0 and terrain[t] == 0)

    base_floor = Counter(t for i, t in enumerate(cells[:w*h])
                         if not cells[i+w*h] and not cells[i+2*w*h] and safe(t, 0))
    edge_candidates = Counter()
    solids = Counter(t for t in cells if safe(t, 15))
    for i in range(w*h):
        x, y = i % w, i // w
        if x in (0, w-1) or y in (0, h-1):
            edge_candidates.update(t for t in cells[i::w*h] if safe(t, 15))
    require(base_floor and solids, "source home has no verified floor or full blocker")
    floor = base_floor.most_common(1)[0][0]
    wall = (edge_candidates or solids).most_common(1)[0][0]
    filler = next((t for t, _ in solids.most_common() if t != wall), wall)

    rows = doc["grid"]
    base = [floor if c == "." else (wall if c == "#" else filler)
            for row in rows for c in row]
    require(all(safe(t, 0 if c == "." else 15) for t, c in zip(base, "".join(rows), strict=True)),
            "source tile flags disagree with sealed layout")
    zero = [0]*len(base)
    raw = map_bytes(report, (base, zero, zero), destination_slot)
    if return_bytes:
        return raw
    return {**report, "map": 6027, "source_palette_slot": FRLG_SLOT,
            "neutral_floor": floor, "full_wall": wall, "placeholder_furniture_blocker": filler,
            "tileset_validated": True, "authored_furniture_art": False,
            "serialized_sha256": sha256(raw).hexdigest(), "bytes": len(raw)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frlg", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(compile_source(args.frlg.resolve(strict=True),
                                   json.loads(PATH.read_text(encoding="utf-8"))), sort_keys=True))
    print("ALOLA_AL01D_HOME_6027_KANTO_COLLISION_BYTES_OK native=false installed=false")
