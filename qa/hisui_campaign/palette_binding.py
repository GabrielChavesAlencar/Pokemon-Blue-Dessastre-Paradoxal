"""Bind approved art tiles to already present native palettes on one QA base."""
from __future__ import annotations

from hashlib import sha256
import re
from struct import unpack_from

from approved_map_payloads import is_digest, png_size, require
from server.ruby_marshal import RubyData, RubyObject, loads

MAX_NATIVE_BYTES = 16_000_000
SAFE_NAME = re.compile(r"[\w ().-]{1,100}\Z")


def read_blob(read, path):
    blob = read(path)
    require(isinstance(blob, bytes) and 0 < len(blob) <= MAX_NATIVE_BYTES,
            f"missing native palette input: {path}")
    return blob


def graphic_name(raw):
    require(isinstance(raw, bytes), "malformed native graphic name")
    name = raw.decode("utf-8", errors="strict")
    require(SAFE_NAME.fullmatch(name) and name not in (".", "..") and
            not name.endswith((".", " ")), "unsafe tileset path")
    return name


def table_size(value):
    require(isinstance(value, RubyData) and value.name == "Table" and len(value.data) >= 20,
            "unrecognized native tileset data")
    dimension, width, height, depth, count = unpack_from("<5I", value.data)
    require(dimension == 1 and height == depth == 1 and 0 < width == count and
            len(value.data) == 20 + count * 2, "invalid native tileset table shape")
    return count


def bind_batch_palettes(*, candidates, receipts, inventory, read_native, verify_review):
    # Only native bytes from the independently reviewed root may satisfy this
    # adapter. It never builds/patches a tileset or interprets tile flags as proof
    # of a walkable route.
    require(isinstance(receipts, dict) and set(receipts) == set(candidates),
            "missing per-map palette receipts")
    expected = inventory.get("tilesets_sha256")
    require(is_digest(expected), "missing sealed native tilesets identity")
    index = read_blob(read_native, "Data/Tilesets.rxdata")
    require(sha256(index).hexdigest() == expected, "tilesets differ from the sealed copy")
    data = loads(index)
    require(isinstance(data, list), "invalid native tileset list")
    files = {}
    accepted = {}
    for stable, candidate in candidates.items():
        receipt = receipts[stable]
        require(isinstance(receipt, dict) and receipt.get("base_digest") == inventory.get("base_digest")
                and receipt.get("tilesets_sha256") == expected,
                "palette receipt belongs to another base")
        ts = receipt.get("tileset_id")
        require(type(ts) is int and 0 < ts < len(data), "tileset outside the native index")
        entry = data[ts]
        require(isinstance(entry, RubyObject) and entry.name == "RPG::Tileset" and
                entry.attrs.get("@id") == ts, "native palette ID does not match its entry")
        main = graphic_name(entry.attrs.get("@tileset_name"))
        remap = receipt.get("tile_remap")
        original = {tile for layer in candidate["layers"] for tile in layer if tile != 0}
        require(isinstance(remap, dict) and {str(tile) for tile in original} <= remap.keys(),
                "approved art has tiles without a reviewed translation")
        native = {remap[str(tile)] for tile in original if type(remap[str(tile)]) is int}
        capacity = min(table_size(entry.attrs.get(key)) for key in
                       ("@passages", "@priorities", "@terrain_tags"))
        require(all(type(remap[str(tile)]) is int and 48 <= remap[str(tile)] < capacity
                    for tile in original), "tile outside native palette tables")
        require(not candidate["special_sea_symbol"] or
                (receipt.get("sea_symbol_verified") is True and 48 <= remap["48"] < 384),
                "the source sea symbol needs a native autotile proof")

        def graphic(path):
            if path not in files:
                pixels = read_blob(read_native, path)
                files[path] = (sha256(pixels).hexdigest(), png_size(pixels))
            return files[path]

        main_path = f"Graphics/Tilesets/{main}.png"
        digest, (width, height) = graphic(main_path)
        require(width == 256 and height > 0 and height % 32 == 0,
                "wrong native 32-pixel tileset geometry")
        require(all(tile < 384 + 8 * (height // 32) for tile in native if tile >= 384),
                "tile points beyond the checked tileset image")
        require(receipt.get("tileset_graphic_sha256") == digest, "tileset image differs from review")
        pictures = {main_path: digest}
        auto = entry.attrs.get("@autotile_names")
        for group in sorted({(tile - 48) // 48 for tile in native if tile < 384}):
            require(isinstance(auto, list) and 0 <= group < len(auto),
                    "native autotile slot is missing")
            path = f"Graphics/Autotiles/{graphic_name(auto[group])}.png"
            pictures[path] = graphic(path)[0]
        require(receipt.get("graphic_sha256_by_path") == pictures and
                verify_review(stable, candidate, receipt, pictures) is True,
                "palette mapping and image review not attested")
        accepted[stable] = receipt.copy()
    return accepted
