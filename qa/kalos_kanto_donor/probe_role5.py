"""Verify FRLG source Role 5 / optional Windows donor state without mounting anything."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import stat
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts" / "regions")]
from server.ruby_marshal import RubyObject, loads, text
from kalos_opening_terrain import Terrain
from kalos_final_routes import layouts, waterfall_layout
from kalos_route12_surf import water_layout

MANIFEST = Path(__file__).with_name("role5-author-source.json")
TRIPLE = ("@terrain_tags", "@passages", "@priorities")
PREFIXES = ("FRLG_Preview_", "FRLG_Pilot_", "")


def need(test, message):
    if not test:
        raise ValueError(message)


def read(base, path):
    file = base / path
    need(file.absolute() == file.resolve() and not file.is_symlink(), f"Path is redirected: {path}")
    st = file.lstat()
    need(stat.S_ISREG(st.st_mode) and not getattr(st, "st_file_attributes", 0) & 0x400
         and 0 < st.st_size <= 32_000_000, f"Not a bounded regular file: {path}")
    return file.read_bytes()


def hash_(data):
    return sha256(data).hexdigest()


def attrs(obj, kind):
    need(isinstance(obj, RubyObject) and obj.name == kind, f"Expected {kind}")
    return obj.attrs


def check_palette(base, read_file, map_blob, table_blob, prefix):
    map_ = attrs(loads(map_blob), "RPG::Map")
    tiles = loads(table_blob)
    index = map_["@tileset_id"]
    need(isinstance(tiles, list) and type(index) is int and 0 < index < len(tiles), "Invalid Role 5 palette index")
    a = attrs(tiles[index], "RPG::Tileset")
    graphic = text(a["@tileset_name"])
    need(graphic == prefix + "Outside", "Role 5 is not the audited Outside sheet")
    art = read_file(base, f"Graphics/Tilesets/{graphic}.png")
    need(art[:8] == b"\x89PNG\r\n\x1a\n" and art[12:16] == b"IHDR", "Invalid donor PNG")
    width, height = struct.unpack_from(">II", art, 16)
    need(width == 256 and height and height % 32 == 0, "Invalid donor PNG height")
    dimension = [map_["@width"], map_["@height"]]
    used = {i for (i,) in struct.iter_unpack("<H", map_["@data"].data[20:])}
    known = (index, a["@passages"].data, 384 + 8 * (height // 32), used, hash_(art), a["@terrain_tags"])
    spec = layouts({"SNOWBELLE": Terrain(37, 25).layout()})["R22"]
    _, _, waterfall = waterfall_layout(spec, known, tiles, base, read_file)
    _, _, pool = water_layout(spec, known, tiles, base, read_file)
    table_hashes = {k[1:]: hash_(a[k].data) for k in TRIPLE}
    terrain_counts = {str(tag): sum(n == tag for (n,) in struct.iter_unpack("<H", a["@terrain_tags"].data[20:]))
                      for tag in (8, 9)}
    return {"palette_index": index, "graphic": graphic, "art_sha256": hash_(art),
            "art_size_px": [width, height], "map_size": dimension, "table_sha256": table_hashes,
            "waterfall_tag_counts": terrain_counts, "waterfall": waterfall, "pool": pool}


def verify_source(source, manifest):
    actual = {}
    for rel, pin in manifest["files"].items():
        blob = read(source, rel)
        need(hash_(blob) == pin["sha256"] and len(blob) == pin["size"], f"Pinned FRLG source differs: {rel}")
        actual[rel] = blob
    index = loads(actual["Data/MapInfos.rxdata"])
    need(text(attrs(index[5], "RPG::MapInfo")["@name"]) == "Pallet Town", "Wrong FRLG Role 5 map")
    evidence = check_palette(source, lambda _, rel: actual[rel], actual["Data/Map005.rxdata"],
                             actual["Data/Tilesets.rxdata"], "")
    need(evidence == manifest["expected_source"], "Actual Route 22 builder output or donor table changed")
    return evidence


def verify_installed(game, manifest, source_evidence):
    proof = json.loads(read(game, "Data/blue-kanto-install.json"))
    mapping = proof.get("maps")
    need(proof.get("schema") == 1 and proof.get("source") == "Essentials FRLG 21.1" and
         proof.get("content_stage") == "K06_CELADON_SERVICES" and isinstance(mapping, dict) and
         len(mapping) == 182 and all(type(mid) is int and 1 <= mid <= 999 for mid in mapping.values())
         and len(set(mapping.values())) == len(mapping), "Expected fresh authored 182-map Windows receipt")
    own = {name.replace(chr(92), "/"): digest for name, digest in proof["installed_sha256"].items()}
    mid = mapping["5"]
    name = f"Data/Map{mid:03d}.rxdata"
    map_blob, table = (read(game, f) for f in (name, "Data/Tilesets.rxdata"))
    infos = loads(read(game, "Data/MapInfos.rxdata"))
    need(text(attrs(infos[mid], "RPG::MapInfo")["@name"]).endswith("Pallet Town"), "Role 5 not indexed as Pallet Town")
    need(own.get(name) == hash_(map_blob), "Role 5 does not match its installed hash")
    anchor = attrs(loads(map_blob), "RPG::Map")
    tiles = loads(table)
    idx = anchor["@tileset_id"]
    need(type(idx) is int and 0 < idx < len(tiles), "Invalid installed palette index")
    a = attrs(tiles[idx], "RPG::Tileset")
    installed = text(a["@tileset_name"])
    prefix = next((p for p in PREFIXES if installed == p + "Outside"), None)
    need(prefix is not None, "Different Windows Outside sheet")
    read_graphic = lambda base, rel: read(base, rel)
    actual = check_palette(game, read_graphic, map_blob, table, prefix)
    for field in ("art_sha256", "art_size_px", "map_size", "table_sha256", "waterfall_tag_counts", "waterfall"):
        need(actual[field] == source_evidence[field], f"Windows donor differs in {field}; keep R22 closed")
    return actual


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--donor", required=True, type=Path, help="Isolated extraction of the official hashed archive")
    cli.add_argument("--mounted-windows-copy", type=Path, help="Optional fresh disposable approved Windows import")
    a = cli.parse_args()
    m = json.loads(MANIFEST.read_bytes())
    try:
        src = verify_source(a.donor.absolute(), m)
        windows = (verify_installed(a.mounted_windows_copy.absolute(), m, src)
                   if a.mounted_windows_copy else None)
    except (OSError, KeyError, IndexError, AttributeError, TypeError, ValueError, struct.error) as e:
        cli.exit(2, f"Kanto Role 5 probe blocked: {e}\n")
    print(json.dumps({"status": "KANTO_ROLE5_KEEP_R22_SEALED",
                      "recipe": m["windows_recipe"]["revision"], "raw_source": src,
                      "disposable_windows_evidence": windows, "mapids_allocated": [],
                      "r22_activated": False, "native_gameplay_verified": False}, indent=2))


if __name__ == "__main__":
    main()
