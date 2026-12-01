"""Reproduce the pinned Decades Waterfall palette feasibility result, not an install."""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import stat
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts" / "regions")]
from server.ruby_marshal import RubyObject, loads, text
from kalos_final_routes import ASCENT, BODY, CREST, LOWER_LANDING, UPPER_EXIT, layouts, table_at, waterfall_layout
from kalos_opening_terrain import OUTDOOR, Terrain

MANIFEST = Path(__file__).with_name("decades-r22-waterfall-source.json")
MAP_FILE = re.compile(r"Map([0-9]{3})\.rxdata")


def require(value, reason):
    if not value:
        raise ValueError(reason)


def content(base, rel):
    path = base / rel
    require(not path.is_symlink() and path.resolve() == path,
            f"Redirected pinned source path: {rel}")
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and not getattr(info, "st_file_attributes", 0) & 0x400
            and 0 < info.st_size <= 32_000_000, f"Invalid pinned source file: {rel}")
    return path.read_bytes()


def digest(blob):
    return sha256(blob).hexdigest()


def png_size(blob):
    if not blob.startswith(b"\x89PNG\r\n\x1a\n") or blob[12:16] != b"IHDR" or len(blob) < 24:
        raise ValueError("Invalid pinned PNG")
    return list(struct.unpack_from(">II", blob, 16))


def rm_object(value, name):
    require(isinstance(value, RubyObject) and value.name == name, f"Expected {name}")
    return value.attrs


def tile_fields(attrs, tile):
    return [table_at(attrs[key].data, tile) for key in
            ("@terrain_tags", "@passages", "@priorities")]


def check_asset_manifest(manifest, data_game, art_game):
    verified = {}
    for name, evidence in manifest["files"].items():
        base = data_game if name.startswith("Data/") else art_game
        blob = content(base, name)
        require(digest(blob) == evidence["sha256"], f"Different source bytes: {name}")
        if name.endswith(".png"):
            require(png_size(blob) == evidence["size_px"], f"Different PNG header: {name}")
        verified[name] = blob
    return verified


def map_census(data_game, infos, manifest):
    data = data_game / "Data"
    disk = {int(m[1]): file.name for file in data.iterdir() if (m := MAP_FILE.fullmatch(file.name))}
    require(set(disk) == set(infos) and len(disk) == manifest["maps_indexed"],
            "Expected a complete pinned Decades map snapshot, not a partial install")
    counts, hashes = Counter(), {}
    for mid, file in sorted(disk.items()):
        source = content(data_game, f"Data/{file}")
        attrs = rm_object(loads(source), "RPG::Map")
        counts[attrs["@tileset_id"]] += 1
        hashes[file] = digest(source)
    fingerprint = digest("".join(f"{name}:{sha}\n" for name, sha in sorted(hashes.items())).encode("ascii"))
    require(fingerprint == manifest["full_map_set_sha256"], "Map bytes differ from the reviewed full snapshot")
    require({str(tid): counts[tid] for tid in (2, 6, 25)} == manifest["maps_using_selected_tilesets"],
            "Unexpected reference count in reviewed Decades maps")
    return {"maps_read": len(disk), "tile_refs": manifest["maps_using_selected_tilesets"], "map_set_sha256": fingerprint}


def review_source(manifest, data_game, art_game, *, full_map_census=False):
    data_game, art_game = Path(data_game).absolute(), Path(art_game).absolute()
    files = check_asset_manifest(manifest, data_game, art_game)
    infos, tiles = (loads(files[f"Data/{rel}.rxdata"]) for rel in ("MapInfos", "Tilesets"))
    require(isinstance(infos, dict) and len(infos) == manifest["maps_indexed"], "Unexpected MapInfos shape")
    require(isinstance(tiles, list) and len(tiles) == manifest["tileset_slots"], "Unexpected Tilesets shape")
    for tid, record in manifest["palette_tiles"].items():
        attrs = rm_object(tiles[int(tid)], "RPG::Tileset")
        require(text(attrs["@name"]) == record["editor_name"], "Unexpected native tileset name")
        require(text(attrs["@tileset_name"]) == record["base_graphic"], "Unexpected native tileset graphic")
        for slot, wanted in record["terrain_passage_priority"].items():
            require(tile_fields(attrs, int(slot)) == wanted, f"Native tile fields changed: {tid}/{slot}")
        for slot, wanted in record["autotile_slots"].items():
            require(text(attrs["@autotile_names"][int(slot) // 48 - 1]) == wanted,
                    f"Native autotile name changed: {tid}/{slot}")
    source_layout = layouts({"SNOWBELLE": Terrain(37, 25).layout()})["R22"]
    outputs = {}

    def asset_read(_, rel):
        if rel not in files or not rel.startswith("Graphics/"):
            raise ValueError(f"Asset not in the pinned art manifest: {rel}")
        return files[rel]

    for tid in (2, 25):
        attrs = tiles[tid].attrs
        art = files["Graphics/Tilesets/Outside.png"]
        width, height = png_size(art)
        require(width == 256 and height % 32 == 0, "Unexpected outside artwork dimensions")
        # Intentional feasibility input, not changing the Kanto donor selector.
        # An empty selected-set reflects no existing donor map using tileset #2.
        sheet = (tid, attrs["@passages"].data, 384 + 8 * (height // 32),
                 set(), digest(art), attrs["@terrain_tags"])
        spec, _, result = waterfall_layout(source_layout, sheet, tiles, art_game, asset_read)
        require(result == manifest["expected_layout"][str(tid)], f"Authored R22 layout changed for {tid}")
        if tid == 2:
            coords = spec["local_tile_slots"]

            def slot(point):
                x, y = point
                return coords[y][x][0]

            require(all(slot(p) == result["body_tile"] for p in BODY | {ASCENT}), "Wrong waterfall body slots")
            require(slot(CREST) == result["crest_tile"], "Wrong crest slot")
            require(slot((22, 13)) == slot((22, 7)) == result["pool"]["tile"], "Wrong native pool slots")
            require(all(slot(p) == OUTDOOR["path"][0] and tile_fields(attrs, slot(p))[1] & 15 == 0
                        for p in (UPPER_EXIT, LOWER_LANDING)), "Dry return slots do not meet the source mask")
        outputs[str(tid)] = result

    census = map_census(data_game, infos, manifest) if full_map_census else None
    return {"status": "DETACHED_SOURCE_PALETTE_FEASIBILITY_ONLY", "pin": manifest["revision"],
            "files_sha_verified": len(files), "indexed_maps": len(infos), "map_census": census,
            "layout": outputs, "kanto_role_verified": False, "native_gameplay_verified": False,
            "map_ids_allocated": [], "installed": False, "release_ready": False}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--data-game", required=True, type=Path)
    cli.add_argument("--art-game", required=True, type=Path)
    cli.add_argument("--full-map-census", action="store_true")
    args = cli.parse_args()
    manifest = json.loads(MANIFEST.read_bytes())
    try:
        evidence = review_source(manifest, args.data_game, args.art_game, full_map_census=args.full_map_census)
    except (OSError, TypeError, ValueError, KeyError) as error:
        cli.exit(2, f"Pinned R22 source probe blocked: {error}\n")
    print(json.dumps(evidence, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
