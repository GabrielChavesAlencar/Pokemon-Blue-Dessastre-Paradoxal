"""Encode the detached Hisui terrain format used by the QA staging bundle.

Writes no files. Uses the same RPG::Map, audio and three-plane Table layout
as the project's reviewed Sinnoh geometry converter. It accepts tiles only.
"""
from __future__ import annotations

from struct import pack

from approved_map_payloads import MAX_CELLS, require
from server.ruby_marshal import integer


def symbol(name):
    word = name.encode("ascii")
    return b":" + integer(len(word)) + word


def object_value(name, fields):
    return (b"o" + symbol(name) + integer(len(fields)) +
            b"".join(symbol(key) + value for key, value in fields))


def number(value):
    return b"i" + integer(value)


def silent_audio():
    return object_value("RPG::AudioFile", [
        ("@name", b'"' + integer(0)),
        ("@volume", number(80)),
        ("@pitch", number(100)),
    ])


def serialize_geometry(geometry, attachment):
    require(type(geometry) is dict and set(geometry) == {"width", "height", "tileset_id", "layers"}
            and attachment == b"", "only detached terrain without payloads is supported")
    width, height, tileset, layers = (geometry[key] for key in ("width", "height", "tileset_id", "layers"))
    require(type(width) is int and type(height) is int and width > 0 and height > 0 and
            width * height <= MAX_CELLS, "invalid native map dimensions")
    require(type(tileset) is int and 0 < tileset <= 65535, "invalid tileset")
    cells = width * height
    require(isinstance(layers, (list, tuple)) and len(layers) == 3, "exactly three planes required")
    packed = []
    for layer in layers:
        require(isinstance(layer, (list, tuple)) and len(layer) == cells and
                all(type(tile) is int and 0 <= tile <= 65535 for tile in layer),
                "invalid tile plane")
        packed.append(pack(f"<{cells}H", *layer))
    # RMXP Table order: x advances first, then y, then z. Preserve exact
    # source dimensions; no resizing, padding, or passability guesses.
    # Use the canonical binary packing for the Table user data object.
    table_data = pack("<5I", 3, width, height, 3, cells * 3) + b"".join(packed)
    table = b"u" + symbol("Table") + integer(len(table_data)) + table_data
    return b"\x04\x08" + object_value("RPG::Map", [
        ("@tileset_id", number(tileset)),
        ("@width", number(width)),
        ("@height", number(height)),
        ("@autoplay_bgm", b"F"),
        ("@bgm", silent_audio()),
        ("@autoplay_bgs", b"F"),
        ("@bgs", silent_audio()),
        ("@encounter_list", b"[" + integer(0)),
        ("@encounter_step", number(30)),
        ("@data", table),
        ("@events", b"{" + integer(0)),
    ])
