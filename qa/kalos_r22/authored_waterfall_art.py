"""Original, reproducible 32 px waterfall art for detached review only.

The pixels below are newly authored, not copied, sampled or traced from a
game asset. No files are read to draw these proposals. Do not load in Game.exe.
"""
from __future__ import annotations

from hashlib import sha256
import struct
import zlib

SIZE = 32
RGBA = {
    "rock_shadow": bytes.fromhex("1C384BFF"),
    "rock_line": bytes.fromhex("2B4B5AFF"),
    "rock": bytes.fromhex("476678FF"),
    "rock_glint": bytes.fromhex("64868DFF"),
    "water_dark": bytes.fromhex("134A76FF"),
    "water_blue": bytes.fromhex("2275A6FF"),
    "aqua": bytes.fromhex("3697BBFF"),
    "light_aqua": bytes.fromhex("59B9CCFF"),
    "spray": bytes.fromhex("8BE1D8FF"),
    "foam": bytes.fromhex("C3F5DEFF"),
    "pool_depth": bytes.fromhex("276F9CFF"),
    "pool_light": bytes.fromhex("3B92AFFF"),
}


def body_row(x, y):
    # Column boundaries have a dry slate frame. Asymmetric highlights and a
    # two-level flow keep this legible at 1x without gradients or antialiasing.
    if x < 5 or x > 26:
        toward_rock = min(x, 31 - x)
        n = (y + x * 3) % 16
        if toward_rock in (0, 4):
            return "rock_shadow"
        if toward_rock == 1 or n in (0, 1, 7):
            return "rock_line"
        return "rock_glint" if toward_rock == 2 and n in (6, 8, 13) else "rock"
    if x in (5, 26):
        return "water_dark"
    if x in (6, 25):
        return "water_blue" if (y + x) % 8 < 6 else "aqua"
    for centre, period, offset in ((10, 16, 3), (15, 16, 10), (20, 16, 0), (23, 16, 6)):
        phase = (y + offset) % period
        if x == centre and phase < 7:
            return "foam" if phase in (2, 3) else "spray"
        if centre - 1 <= x <= centre + 1 and phase < 11:
            return "spray" if centre <= x and phase < 8 else "light_aqua"
    if x in (11, 17, 22):
        return "water_blue" if (y + x + 3) % 8 < 6 else "aqua"
    return "aqua" if (x + y // 4) % 4 else "light_aqua"


def crest_row(x, y):
    if y >= 26:
        return body_row(x, y - 31)
    if y < 9:
        # Pool-facing north edge: horizontal dashes in a lighter pool blue.
        phase = (x + 5 * (y // 2)) % 19
        if y in (2, 6) and phase in range(3, 8):
            return "light_aqua"
        if y in (3, 7) and phase in range(3, 13):
            return "pool_light"
        return "pool_depth"
    # A bowed spillway narrows to the face. Foam crests in two broken lines
    # rather than outlining the tile with a bright rectangular border.
    lip = 13 + (abs(x - 15) // 5)
    if y < lip:
        return "pool_light" if y >= lip - 2 else "pool_depth"
    if x < 5 or x > 26:
        return body_row(x, y)
    if x in (5, 26):
        return "water_dark"
    distance = y - lip
    if distance in (0, 1):
        return "foam" if (x + y) % 6 not in (0, 1) else "spray"
    if distance in (2, 3):
        return "spray" if (x + y * 2) % 8 < 5 else "light_aqua"
    if distance in (4, 5):
        return "light_aqua" if x % 4 != 1 else "foam"
    return body_row(x, y - 31)


def pixels(kind):
    if kind not in {"body", "crest"}:
        raise ValueError("Unknown R22 artwork role")
    choose = body_row if kind == "body" else crest_row
    # Bottom face matches the next tile's top; crest joins exactly at y=31.
    return tuple(b"".join(RGBA[choose(x, 0 if kind == "body" and y == 31 else y)]
                          for x in range(SIZE)) for y in range(SIZE))


def chunk(kind, value):
    return struct.pack(">I", len(value)) + kind + value + struct.pack(">I", zlib.crc32(kind + value))


def png(kind):
    rows = pixels(kind)
    raw = b"".join(b"\x00" + row for row in rows)
    # Single stored (uncompressed) Deflate block, deterministic across zlib
    # versions and small enough for these two canonical, hash-pinned assets.
    n = len(raw)
    stream = (b"\x78\x01\x01" + struct.pack("<HH", n, n ^ 0xffff) + raw
              + struct.pack(">I", zlib.adler32(raw)))
    header = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 6, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", stream) + chunk(b"IEND", b"")


def digests():
    return {key: sha256(png(key)).hexdigest() for key in ("body", "crest")}


def bind_after_review(base, donor_png, *, verified_art_witness=None):
    """No implicit approval; a separate authenticated review is mandatory."""
    from .detached_palette_clone import build_detached_palette

    return build_detached_palette(base, donor_png, chips={k: png(k) for k in ("body", "crest")},
                                  verified_art_witness=verified_art_witness)
