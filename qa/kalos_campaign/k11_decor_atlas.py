"""Deterministic QA-only RMXP atlas encoding of the original K11 wall relief."""
from hashlib import sha256
import json
import struct
import unittest
import xml.etree.ElementTree as ET
import zlib

from k11_decor_preview import ART, DESIGN, OBSERVATION, decode, need, verify
from scripts.regions.build_johto_elm_lab_v1 import decode_png

TILE = 32
ART_WIDTH, HEIGHT, ATLAS_WIDTH = 3 * TILE, TILE, 8 * TILE
ART_SHA = "97b1d1c67a91dc98a3b5e72bdd09d5bc3f9580b9fdece7727f64ed9d1cad3708"
ONLY_BLOCKED_LOCAL_CELLS = [(7, 2), (8, 2), (9, 2)]
SIGNATURE = bytes.fromhex("89504e470d0a1a0a")


def pixels_from_reviewed_geometry(raw):
    need(sha256(raw).hexdigest() == ART_SHA, "QA SVG fingerprint changed")
    layers = decode(raw)
    fills = {n.get("id"): bytes.fromhex(n.get("fill")[1:]) + b"\xff"
             for n in list(ET.fromstring(raw))[1:]}
    rows = [bytearray(ART_WIDTH * 4) for _ in range(HEIGHT)]
    # Draw in the SVG's explicit composition order: later shapes occlude earlier ones.
    for ident, cells in layers.items():
        for x, y in cells:
            rows[y][4 * x:4 * x + 4] = fills[ident]
    return tuple(map(bytes, rows))


def png_chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff)


def encode(rows):
    need(len(rows) == HEIGHT and all(len(row) == ATLAS_WIDTH * 4 for row in rows),
         "RMXP atlas requires 256px width and a full row of 32px tiles")
    scanlines = b"".join(b"\x00" + row for row in rows)
    size = len(scanlines)
    need(size < 65536, "QA atlas must fit a single literal DEFLATE block")
    # One RFC 1951 stored block (BFINAL=1); exact PNG bytes independent of zlib compression version.
    packet = b"\x78\x01\x01" + struct.pack("<HH", size, size ^ 0xffff) + scanlines
    packet += struct.pack(">I", zlib.adler32(scanlines) & 0xffffffff)
    header = struct.pack(">IIBBBBB", ATLAS_WIDTH, HEIGHT, 8, 6, 0, 0, 0)
    return SIGNATURE + png_chunk(b"IHDR", header) + png_chunk(b"IDAT", packet) + png_chunk(b"IEND", b"")


def check_atlas(png, sprite):
    width, height, rows = decode_png(png, expected_width=ATLAS_WIDTH, max_height=HEIGHT)
    need((width, height) == (ATLAS_WIDTH, HEIGHT), "atlas shape changed")
    sw = ART_WIDTH * 4
    need(all(row[sw:] == bytes((ATLAS_WIDTH - ART_WIDTH) * 4) for row in rows),
         "unused atlas slots must be fully transparent")
    need(tuple(row[:sw] for row in rows) == sprite, "atlas slot order, pixels or geometry changed")
    need(all(row[3::4].count(0) + row[3::4].count(255) == width for row in rows),
         "QA atlas cannot contain partial alpha")
    occupancy = [sum(row[(i * TILE * 4) + 3:(i + 1) * TILE * 4:4].count(255) for row in rows)
                 for i in range(8)]
    need(all(0 < n < TILE * TILE for n in occupancy[:3]) and not any(occupancy[3:]),
         "expected three readable 32px slots and five transparent ones")
    return occupancy


def build(raw, design, observation):
    original = verify(raw, design, observation)
    sprite = pixels_from_reviewed_geometry(raw)
    rows = [row + bytes((ATLAS_WIDTH - ART_WIDTH) * 4) for row in sprite]
    png = encode(rows)
    occupancy = check_atlas(png, sprite)
    need(sum(occupancy) == original["opaque_pixels"] == 1760 and
         original["footprint"] == ONLY_BLOCKED_LOCAL_CELLS,
         "native-format atlas changed the approved-for-QA geometric footprint")
    return png, {"shape": [ATLAS_WIDTH, HEIGHT], "tile_pixels": TILE,
                 "opaque_pixels": occupancy, "png_sha256": sha256(png).hexdigest(),
                 "sprite_rgba_sha256": sha256(b"".join(sprite)).hexdigest(),
                 "svg_sha256": ART_SHA, "sealed_map_sha256": original["unchanged_map_sha256"],
                 "local_cells": original["footprint"], "map_id": None, "files_written": 0,
                 "events": 0, "transfers": 0, "tileset_metadata_bound": False,
                 "native_gameplay": False, "art_approved": False, "installed": False}


def inputs():
    return ART.read_bytes(), json.loads(DESIGN.read_text(encoding="utf-8")), json.loads(OBSERVATION.read_text(encoding="utf-8"))


class AtlasTests(unittest.TestCase):
    def setUp(self):
        self.inputs = inputs()
        self.pixels = pixels_from_reviewed_geometry(self.inputs[0])
        self.png, self.report = build(*self.inputs)
        self.rows = [bytearray(row) for row in decode_png(self.png)[2]]

    def test_rmxp_grid_and_transparency(self):
        self.assertEqual(self.report["shape"], [256, 32])
        self.assertEqual(self.report["tile_pixels"], 32)
        self.assertEqual(sum(self.report["opaque_pixels"]), 1760)
        self.assertEqual(self.report["opaque_pixels"][3:], [0] * 5)

    def test_deterministic_and_detached(self):
        self.assertEqual(build(*self.inputs)[0], self.png)
        self.assertIsNone(self.report["map_id"])
        self.assertFalse(self.report["tileset_metadata_bound"] or self.report["installed"])
        self.assertEqual(self.report["events"], 0)

    def test_unused_slot_pixels_are_refused(self):
        self.rows[2][4 * ART_WIDTH:4 * ART_WIDTH + 4] = bytes.fromhex("010203ff")
        with self.assertRaisesRegex(ValueError, "unused atlas"):
            check_atlas(encode(self.rows), self.pixels)

    def test_swapped_slices_cannot_change_alignment(self):
        for row in self.rows:
            row[:128], row[128:256] = row[128:256], row[:128]
        with self.assertRaisesRegex(ValueError, "slot order"):
            check_atlas(encode(self.rows), self.pixels)

    def test_svg_source_change_requires_review(self):
        with self.assertRaisesRegex(ValueError, "fingerprint"):
            build(self.inputs[0].replace(b"#554a67", b"#554a68"), *self.inputs[1:])

    def test_bad_crc_is_refused_by_existing_decoder(self):
        broken = bytearray(self.png)
        broken[40] ^= 1
        with self.assertRaisesRegex(ValueError, "CRC"):
            check_atlas(bytes(broken), self.pixels)


if __name__ == "__main__":
    res = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(AtlasTests))
    need(res.wasSuccessful() and res.testsRun == 6, "atlas proof failed")
    _, report = build(*inputs())
    print("KALOS_K11_TRANSPARENT_ATLAS_CANDIDATE " + json.dumps(report, sort_keys=True))
