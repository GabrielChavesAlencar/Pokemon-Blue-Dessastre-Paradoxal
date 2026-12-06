"""Build an isolated Cabo Poco Map8000 fixture with the existing Kanto Outside palette."""
from __future__ import annotations

import argparse
from collections import deque
import hashlib
import json
from pathlib import Path
import struct
import sys
import tempfile

from registry import validate

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts/regions")]
from server.ruby_marshal import RubyData, RubyObject, loads, text
from stage import serialize

KEY = "paldea:sv:cabo_poco"
ID = 8000
MARKER = "MAPID_PALDEA_CABO_POCO_AUTHORED_TERRAIN_STATIC_OK"
PLAN = "regional:plan:6c9b3468ac42caf02382892f4627459843caf731"
SHEET = "269d26248caa09c44596e0bfcdcd0034f9b39957288461a428875f8c1aca0650"
TABLE_HASHES = {
    "@passages": "fba350b07b115503e7a5854d01a91e465d8a64bea88e2a5a8863ca63db1da12c",
    "@priorities": "573b6c86b6e50f949799793fe35ce164d375be4758b53b42e508fa3e15c5f693",
    "@terrain_tags": "a4bccaa361437546042ada2f95e4ada614c50c60f024f558b5155dd3ba1727e9",
}
PREFIXES = ("", "FRLG_Preview_", "FRLG_Pilot_")
AUTOTILE_NAMES = ("Sea", "Sea without shore", "Sea deep", "Sand shore",
                  "Flowers1", "Water rock", "Fountain1")
SEA_ART = "1372e0609a2377b1248d0774a77ff61d938d2667e885384aadc9e52ac0899645"
LAND = {"dirt": (484, 485, 486, 487), "sand": (540, 541, 542, 543)}
# All IDs selected by visual inspection of the existing Outside sheet. Rooftop
# crests render above a solid footprint; no IDs are added to the shared palette.
PATTERNS = {
    "player_home": (
        (1960, 1961, 1962, 1963, 1964),
        (1968, 1969, 1970, 1971, 1972),
        (1976, 1977, 1978, 1979, 1980),
        (1984, 1985, 1986, 1987, 1988),
        (1992, 1995, 1994, 1995, 1996),
    ),
    "nemona_home": (
        (1920, 1921, 1921, 1922, 1922, 1923, 1923, 1923, 1924),
        (1928, 1929, 1929, 1930, 1930, 1931, 1931, 1931, 1932),
        (1936, 1937, 1937, 1938, 1938, 1939, 1939, 1939, 1940),
        (1944, 1945, 1945, 1946, 1946, 1947, 1947, 1947, 1948),
        (1952, 1953, 1953, 1955, 1953, 1955, 1955, 1955, 1956),
    ),
    "steps_three": ((717, 718, 719), (725, 726, 727)),
    "gate": ((1666, 1668, 1667),),
    "tree_pair": ((872, 873, 874), (880, 881, 882), (888, 889, 890)),
    "fence_vertical": ((1665,), (1665,)),
    "fence_short": ((1666, 1668, 1667),),
    # Two ends of the marked court and contrasting centerline on the beach.
    "court": (
        (648, 649, 649, 649, 649, 649, 650),
        (656, 652, 655, 652, 655, 652, 658),
        (656, 652, 655, 652, 655, 652, 658),
        (664, 665, 665, 665, 665, 665, 666),
    ),
}
DIR = ((0, 1, 1, 8), (-1, 0, 2, 4), (1, 0, 4, 2), (0, -1, 8, 1))


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def json_read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def own_slot(registry, candidate):
    need(validate(registry).get(ID) == KEY, "central registry no longer owns this slot")
    row = registry["maps"][KEY]
    need(row["state"] == "reserved" and row["evidence"] == PLAN, "Cabo Poco reservation changed")
    found = [v for v in candidate["maps"] if v["id"] == ID or v["key"] == KEY]
    need(candidate["owner"] == "paldea" and found == [{
        "key": KEY, "name": "Cabo Poco", "source_code": "C01", "id": ID, "state": "reference_only",
    }], "terrain must be based on the existing C01 plan")


def read(root, rel):
    file = root / rel
    need(file.is_file() and not file.is_symlink() and file.resolve() == file,
         f"no bounded regular palette input: {rel}")
    need(0 < file.stat().st_size <= 32_000_000, f"invalid palette input size: {rel}")
    return file.read_bytes()


def obj(value, name):
    need(isinstance(value, RubyObject) and value.name == name, f"expected {name}")
    return value.attrs


def table(value, dims, width, height, depth):
    need(isinstance(value, RubyData) and value.name == "Table", "expected native Table")
    count = width * height * depth
    need(len(value.data) == 20 + 2 * count and
         struct.unpack_from("<5I", value.data) == (dims, width, height, depth, count),
         "invalid native Table layout")
    return struct.unpack_from(f"<{count}H", value.data, 20)


def anchor_pallet(read_file, mode, *, expected_open_id=ID):
    need(mode in ("source", "installed"), "unknown Kanto palette profile")
    source_id = 5 if mode == "source" else 276
    infos = loads(read_file("Data/MapInfos.rxdata"))
    need(isinstance(infos, dict) and source_id in infos and expected_open_id not in infos,
         "expected an open Cabo Poco slot and the Pallet anchor")
    anchor_info = obj(infos[source_id], "RPG::MapInfo")
    need(text(anchor_info["@name"]).endswith("Pallet Town"), "anchor is not Kanto Pallet Town")
    anchor = obj(loads(read_file(f"Data/Map{source_id:03d}.rxdata")), "RPG::Map")
    palettes = loads(read_file("Data/Tilesets.rxdata"))
    palette_id = anchor["@tileset_id"]
    need(type(palette_id) is int and 0 < palette_id < len(palettes), "invalid Kanto palette ID")
    palette = obj(palettes[palette_id], "RPG::Tileset")
    need(palette["@id"] == palette_id, "inconsistent palette registry")
    graphic = text(palette["@tileset_name"])
    prefix = next((p for p in PREFIXES if graphic == p + "Outside"), None)
    need(prefix is not None, "Kanto Outside art name differs")
    need(tuple(text(v) for v in palette["@autotile_names"]) ==
         tuple(prefix + v for v in AUTOTILE_NAMES), "Kanto autotile slots changed")
    for field, expected in TABLE_HASHES.items():
        need(sha(palette[field].data) == expected, f"Kanto shared table differs: {field}")
    art = read_file(f"Graphics/Tilesets/{graphic}.png")
    need(sha(art) == SHEET and struct.unpack_from(">2I", art, 16) == (256, 16064),
         "Kanto sheet is not the audited asset")
    sea = read_file(f"Graphics/Autotiles/{prefix}Sea without shore.png")
    need(sha(sea) == SEA_ART, "Kanto sea autotile is not the audited asset")
    return infos, palette_id, table(palette["@passages"], 1, 4400, 1, 1), graphic


def layout(spec):
    need((spec["format"], spec["key"], spec["map_id"]) ==
         ("blue-mapid-paldea-cabo-poco-v1", KEY, ID), "wrong authoring manifest")
    w, h = spec["width"], spec["height"]
    need((w, h) == (46, 34), "unexpected geometry dimensions")
    coast, last = spec["coast"]["x_by_row"], spec["coast"]["land_until"]
    need(len(coast) == h and all(type(x) is int and 26 <= x < w for x in coast)
         and type(last) is int and 0 < last < h - 1, "invalid cape coastline")
    planes = [[0] * (w * h) for _ in range(3)]

    def at(x, y):
        need(0 <= x < w and 0 <= y < h, "geometry reaches outside its own map")
        return y * w + x

    for y in range(h):
        for x in range(w):
            i = at(x, y)
            if y > last or x >= coast[y]:
                planes[0][i] = 96  # existing Sea without shore, all-neighbors variant
            else:
                planes[0][i] = 385 + (x * 31 + y * 17 + (x * y) % 7) % 5
                if x == 0 or y == 0 or x == coast[y] - 1 or y == last:
                    planes[1][i] = 1185
    for path in spec["paths"]:
        x1, x2, y1, y2 = path["span"]
        need(x1 <= x2 and y1 <= y2, "reversed path coordinates")
        material = LAND[path["material"]]
        for y in range(y1, y2 + 1):
            for x in range(x1, x2 + 1):
                i = at(x, y)
                if planes[0][i] != 96:
                    planes[0][i] = material[(x * 5 + y * 7 + (x * y) % 3) % len(material)]
    for x1, x2, y in spec["cliff_runs"]:
        need(x1 < x2, "invalid cliff run")
        for x in range(x1, x2 + 1):
            i = at(x, y)
            need(planes[0][i] != 96 and not planes[1][i], f"cliff crosses coast at {x},{y}")
            planes[1][i] = 1184 if x == x1 else 1178 if x == x2 else 1185

    occupied = set()
    for stamp in spec["stamps"]:
        name = stamp["pattern"]
        x0, y0 = stamp["at"]
        for dy, row in enumerate(PATTERNS[name]):
            for dx, tile in enumerate(row):
                x, y = x0 + dx, y0 + dy
                i = at(x, y)
                need(planes[0][i] != 96 and not planes[1][i] and i not in occupied,
                     f"{name} overlaps another feature or the sea at {x},{y}")
                occupied.add(i)
                if name == "court":
                    planes[0][i] = tile
                elif name in ("player_home", "nemona_home") and dy == 0:
                    planes[1][i], planes[2][i] = 1185, tile
                else:
                    planes[1][i] = tile
    return planes


def check_walk(spec, planes, passage):
    w, h = spec["width"], spec["height"]

    def permits(x, y, mask):
        return all(not tile or not (passage[tile] & mask)
                   for tile in (row[y * w + x] for row in planes))

    def reachable(start):
        seen = {start}
        stack = deque([start])
        while stack:
            x, y = stack.popleft()
            for dx, dy, out, incoming in DIR:
                nx, ny = dest = (x + dx, y + dy)
                if dest not in seen and 0 <= nx < w and 0 <= ny < h and (
                        permits(x, y, out) and permits(nx, ny, incoming)):
                    seen.add(dest)
                    stack.append(dest)
        return seen

    landmarks = {name: tuple(p) for name, p in spec["landmarks"].items()}
    start = landmarks["spawn"]
    visible = set(landmarks) - {"poco_path_seal"}
    need(all(0 < x < w - 1 and 0 < y < h - 1 for x, y in landmarks.values()),
         "landmark on map edge")
    need(permits(*start, 15), "blocked isolated spawn")
    result = reachable(start)
    for name in sorted(visible):
        point = landmarks[name]
        need(permits(*point, 15) and point in result and start in reachable(point),
             f"missing two-way walking line: {name}")
    need(not permits(*landmarks["poco_path_seal"], 15) and
         landmarks["poco_path_seal"] not in result, "Poco Path opens without its map")
    need(all(0 < x < w - 1 and 0 < y < h - 1 for x, y in result),
         "walk can escape a border")
    need(not any(planes[0][y * w + x] == 96 for x, y in result), "walk opens into sea")
    return len(result)


def pack(spec, palettes_id, planes):
    w, h = spec["width"], spec["height"]
    cells = [tile for row in planes for tile in row]
    data = RubyData("Table", struct.pack("<5I", 3, w, h, 3, len(cells))
                    + struct.pack(f"<{len(cells)}H", *cells))
    blank = RubyObject("RPG::AudioFile", {"@name": b"", "@volume": 80, "@pitch": 100})
    m = RubyObject("RPG::Map", {
        "@width": w, "@height": h, "@tileset_id": palettes_id, "@data": data, "@events": {},
        "@bgm": blank, "@bgs": blank, "@autoplay_bgm": False, "@autoplay_bgs": False,
        "@encounter_list": [], "@encounter_step": 30,
    })
    raw = serialize(m)
    need(table(obj(loads(raw), "RPG::Map")["@data"], 3, w, h, 3) == tuple(cells),
         "map geometry did not survive serialization")
    return raw


def stage_payload(read_file, mode, spec, registry, candidate):
    own_slot(registry, candidate)
    original, palette_id, passage, graphic = anchor_pallet(read_file, mode)
    ground = layout(spec)
    width, height = spec["width"], spec["height"]
    count = check_walk(spec, ground, passage)
    out = pack(spec, palette_id, ground)
    updated = dict(original)
    updated[ID] = RubyObject("RPG::MapInfo", {
        "@name": b"Cabo Poco", "@order": max(obj(v, "RPG::MapInfo")["@order"]
                                           for v in original.values()) + 1,
        "@parent_id": 0, "@expanded": False, "@scroll_x": width * 16, "@scroll_y": height * 16,
    })
    new_index = serialize(updated)
    reread = loads(new_index)
    need(set(reread) - set(original) == {ID} and
         all(reread[k] == v for k, v in original.items()), "shared map index changed")
    receipt = {
        "marker": MARKER, "key": KEY, "map_id": ID, "palette_role": "Kanto Pallet Outside",
        "palette_id": palette_id, "palette_graphic": graphic,
        "width": width, "height": height, "walkable_from_spawn": count,
        "landmarks": spec["landmarks"], "map_sha256": sha(out), "index_sha256": sha(new_index),
        "native_gameplay_tested": False, "campaign_playable": False, "assets_copied": False,
        "map_events": 0, "outbound_transfers": 0,
    }
    return {"Data/Map8000.rxdata": out, "Data/MapInfos.rxdata": new_index}, receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kanto-root", type=Path, required=True)
    parser.add_argument("--mode", choices=("source", "installed"), required=True)
    parser.add_argument("--out", type=Path, required=True, help="new staging folder outside the source/game")
    a = parser.parse_args()
    root, out = a.kanto_root.resolve(strict=True), a.out.resolve()
    existing = root / "Data/Map8000.rxdata"
    need(not existing.exists() and not existing.is_symlink(), "physical Map8000 already exists")
    need(not out.exists() and not a.out.is_symlink() and not out.is_relative_to(root) and
         not root.is_relative_to(out), "output must be new and separate from the game")
    files, proof = stage_payload(lambda rel: read(root, rel), a.mode,
        json_read(HERE / "paldea_cabo_poco_layout.json"), json_read(HERE / "extended_registry.json"),
        json_read(HERE / "paldea_lab_candidate.json"))
    with tempfile.TemporaryDirectory(prefix=".blue-paldea-stage-", dir=out.parent) as work:
        staging = Path(work) / "payload"
        (staging / "Data").mkdir(parents=True)
        for rel, raw in files.items():
            (staging / rel).write_bytes(raw)
        (staging / "receipt.json").write_text(
            json.dumps(proof, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        need(not out.exists() and not out.is_symlink(), "staging output was taken")
        staging.rename(out)
    print(MARKER)


if __name__ == "__main__":
    main()
