"""Prepare approved Hisui artwork in memory, never edit a game or allocate a MapID.

The checkout must supply the original, pinned bytes rather than the GitHub web
rendering. This module is not an installer, workflow, or test entry point.
"""
from __future__ import annotations

from hashlib import sha256
import json
import re
import struct

EXTERIOR = "docs/hisui/exteriores-kanto-v02"
INTERIOR = "docs/hisui/interiores-kanto-v02"
EXTERIOR_REF = "382af244c53f6fe2bfa6ad842b6f0c7eb217dcb6"
INTERIOR_REF = "c7eefadedcd445161c1564da1ab0c118b01aa52b"
OUTSIDE = {"alab", "cobalt", "coronet", "jubi", "mire", "obs", "retreat"}
INTERIOR_KEYS = {f"I{n:02}" for n in range(1, 33) if n != 14} | {
    "I14-1F", "I14-2F", "I14-3F", "I14-4F", "I14-B1F"
}
NO_STANDALONE_MAP = {"I12", "I13"}  # model tents, no verified individual residences
PNG_SIG = b"\x89PNG\r\n\x1a\n"
TILE = 32
MAX_BYTES = 12_000_000
MAX_CELLS = 250_000


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(blob):
    return sha256(blob).hexdigest()


def is_digest(value):
    return isinstance(value, str) and bool(re.fullmatch(r"[0-9a-f]{64}", value))


def pinned_bytes(read, ref, path, expected):
    require(is_digest(expected), "approved hash required")
    raw = read(ref, path)
    require(isinstance(raw, bytes) and 0 < len(raw) <= MAX_BYTES,
            "asset missing or above size limit")
    require(digest(raw) == expected, f"asset differs from reference revision: {path}")
    return raw


def png_size(raw):
    require(len(raw) >= 33 and raw[:8] == PNG_SIG and raw[8:16] == b"\x00\x00\x00\x0dIHDR",
            "missing native PNG header")
    return tuple(struct.unpack(">II", raw[16:24]))


def decode_layer(pairs, cells):
    require(isinstance(pairs, list) and 0 < len(pairs) <= cells,
            "wrong number of approved layer runs")
    result = []
    for run in pairs:
        require(isinstance(run, list) and len(run) == 2, "malformed layer run")
        tile, count = run
        require(type(tile) is int and (tile in (0, 48) or 384 <= tile <= 65_535),
                "unsupported source atlas symbol")
        require(type(count) is int and count > 0 and len(result) + count <= cells, "run exceeds layer")
        result.extend([tile] * count)
    require(len(result) == cells, "truncated layer")
    return tuple(result)


def intake_one(item, exterior, read):
    key = item["key"]
    size = item["size"]
    require(isinstance(size, list) and len(size) == 2 and all(type(n) is int and n > 0 for n in size)
            and size[0] * size[1] <= MAX_CELLS, "invalid approved grid bounds")
    width, height = size
    if exterior:
        require(key in OUTSIDE, "unknown exterior asset")
        ref, base, matrix, picture = EXTERIOR_REF, EXTERIOR, f"{key}-matrix.rle.json", f"{key}-native.png"
    else:
        require(key in INTERIOR_KEYS, "unknown interior asset")
        ref, base, matrix, picture = INTERIOR_REF, INTERIOR, f"{key}.json", f"{key}.png"
    raw = pinned_bytes(read, ref, f"{base}/{matrix}", item["matrix_sha256"])
    png = pinned_bytes(read, ref, f"{base}/{picture}", item["png_sha256"])
    require(png_size(png) == (width * TILE, height * TILE), "native PNG dimensions changed")
    layout = json.loads(raw)
    require(layout["size"] == size and layout["tile_px"] == TILE and layout["map_id"] is None
            and layout["functional_transfers"] is False, "archive is not an isolated approved plant")
    if exterior:
        require(layout["region"] == key, "mismatched exterior source region")
    else:
        sector = key.partition("-")[2]
        require(layout["id"] == int(key[1:3]) and (layout["sector"] or "") == sector,
                "mismatched approved interior sector")
        require(layout["archived_png_sha256"] == item["png_sha256"], "PNG alias changed")
    require(len(layout["layers_rle"]) == 3, "RMXP requires exactly three approved art layers")
    layers = tuple(decode_layer(layer, width * height) for layer in layout["layers_rle"])
    return {
        "key": key, "revision": ref, "width": width, "height": height, "layers": layers,
        "matrix_sha256": item["matrix_sha256"], "png_sha256": item["png_sha256"],
        "palette": "Outside+Sea" if exterior else layout["tileset"],
        "special_sea_symbol": any(48 in layer for layer in layers),
        "map_id": None, "activation": False,
        "standalone_candidate": key not in NO_STANDALONE_MAP,
    }


def intake_catalog(index, read):
    require(index["activation"] is False and index["map_ids_assigned"] == 0,
            "unexpected campaign state for isolated intake")
    result = {}
    for group, expected in (("exterior", OUTSIDE), ("interior", INTERIOR_KEYS)):
        rows = index["assets"][group]
        require(len(rows) == len(expected) and {row["key"] for row in rows} == expected,
                "approved catalog incomplete or contains duplicates")
        for row in rows:
            asset = intake_one(row, group == "exterior", read)
            result[asset["key"]] = asset
    return result


def detached_native_blob(payload, receipt, native_builder):
    """Use the project's explicit RPG::Map serializer, not Marshal.load.

    The caller supplies the native tileset as accepted on the target revision.
    This returns bytes only. No index update, symbol-to-MapID assignment, music,
    encounter list, events, teleports, or installed files.
    """
    require(payload["standalone_candidate"], "template only; no separate room")
    require(receipt["status"] == "verified_qa_palette" and receipt["asset_key"] == payload["key"]
            and receipt["palette"] == payload["palette"]
            and receipt["matrix_sha256"] == payload["matrix_sha256"]
            and is_digest(receipt["base_digest"]) and is_digest(receipt["tileset_graphic_sha256"]),
            "palette binding lacks verification for exact target")
    ts = receipt["tileset_id"]
    require(type(ts) is int and ts > 0, "invalid native tileset")
    remap = receipt["tile_remap"]
    if payload["special_sea_symbol"]:
        require("48" in remap and receipt.get("sea_symbol_verified") is True,
                "48 is a project graphic token, not a native autotile ID")
    geometry = []
    for layer in payload["layers"]:
        values = [0 if tile == 0 else remap.get(str(tile)) for tile in layer]
        require(all(type(tile) is int and 0 <= tile <= 65_535 for tile in values) and
                all(old == 0 or new > 0 for old,new in zip(layer,values)),
                "missing or invalid atlas translation")
        geometry.append(values)
    return native_builder({"width": payload["width"], "height": payload["height"],
                           "tileset_id": ts, "layers": geometry}, b"")
