"""Exact detached Kanto material composition for three original K11 wall cells."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest

from k11_chamber_draft import MEMBERS, require, table
from k11_decor_atlas import ONLY_BLOCKED_LOCAL_CELLS, build, inputs
from k11_sealed_roundtrip import WIDTH, HEIGHT
from k11_seven_map_source_overlay import CHAMBER, extract_verified_members, overlay, real_base
from scripts.regions.build_johto_elm_lab_v1 import decode_png, encode_png
from server.ruby_marshal import RubyData, loads
from stage import serialize

KANTO_ID = 3          # Palette index in the author archive, not a MapID.
QA_NAME = b"Blue QA K11 Wall"
TABLES = {"@passages": 15, "@priorities": 0, "@terrain_tags": 0}


def sha(raw):
    return sha256(raw).hexdigest()


def rgba(source):
    require(source[:16] == b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR", "invalid donor image")
    width, height = struct.unpack_from(">II", source, 16)
    require(width == 256 and 0 < height <= 16352 and height % 32 == 0, f"Kanto sheet grid changed: {width}x{height}")
    # Donor is SHA-verified before this conversion. It may be indexed or have RGB alpha.
    converter = shutil.which("magick") or shutil.which("convert")
    require(converter is not None, "PNG RGBA converter unavailable")
    result = subprocess.run([converter, "png:-", "-depth", "8", "rgba:-"], input=source,
                            capture_output=True, check=True, timeout=25).stdout
    stride = width * 4
    require(len(result) == stride * height, "unexpected donor pixel conversion size")
    return width, height, [result[i:i + stride] for i in range(0, len(result), stride)]


def add_rmxp_row(base_rows, motif_rows):
    require(len(motif_rows) == 32 and all(len(row) == 1024 for row in motif_rows), "invalid motif row")
    candidate = encode_png(256, base_rows + motif_rows)
    width, height, verified = decode_png(candidate, expected_width=256, max_height=16384)
    require(width == 256 and height == len(base_rows) + 32 and
            verified[:len(base_rows)] == base_rows and verified[len(base_rows):] == motif_rows,
            "existing donor pixels or the motif row changed")
    return candidate


def extend_native_tables(original, new_id, first):
    require(original.name == "RPG::Tileset" and original.attrs["@id"] == KANTO_ID,
            "original palette identity changed")
    fresh = deepcopy(original)
    fresh.attrs.update({"@id": new_id, "@name": QA_NAME, "@tileset_name": QA_NAME})
    for field, new_value in TABLES.items():
        vec = table(original.attrs[field], 1)
        # The graphically unused portion may be already initialized by the
        # editor, but cannot claim any nonzero prior flags in the appended row.
        require(first <= len(vec) and not any(vec[first:first + 8]),
                f"existing metadata overlaps the new row: {field} index={first} len={len(vec)}")
        values = (*vec[:first], *((new_value,) * 8), *vec[first + 8:])
        fresh.attrs[field] = RubyData("Table", struct.pack("<5i", 1, len(values), 1, 1, len(values))
                                      + struct.pack(f"<{len(values)}H", *values))
        require(table(fresh.attrs[field], 1)[:first] == vec[:first] and
                table(fresh.attrs[field], 1)[first + 8:] == vec[first + 8:],
                f"native neighbor metadata changed: {field}")
    require(all(fresh.attrs[key] == original.attrs[key] for key in original.attrs
                if key not in {"@id", "@name", "@tileset_name", *TABLES}), "unrelated donor attribute changed")
    require(loads(serialize(fresh)) == fresh, "candidate palette cannot round-trip")
    return fresh


def build_chamber(original_chamber, new_id, first, tileset):
    room = loads(original_chamber)
    count = WIDTH * HEIGHT
    cells = list(table(room.attrs["@data"], 3))
    previous = cells[:]
    expected = {}
    for i, (x, y) in enumerate(ONLY_BLOCKED_LOCAL_CELLS):
        place = y * WIDTH + x
        require(cells[place] == 542 and cells[place + count] == cells[place + 2 * count] == 0,
                "decorative contact no longer sits on an intact blocked original wall")
        require(table(tileset.attrs["@passages"], 1)[first + i] & 15 == 15 and
                table(tileset.attrs["@priorities"], 1)[first + i] == 0,
                "new decorative tile has unexpected field behavior")
        cells[place + count] = first + i
        expected[place + count] = first + i
    require({i: tile for i, tile in enumerate(cells) if previous[i] != tile} == expected,
            "a neighboring map tile changed")
    room.attrs["@tileset_id"] = new_id
    room.attrs["@data"] = RubyData("Table", struct.pack("<5i", 3, WIDTH, HEIGHT, 3, len(cells)) +
                                  struct.pack(f"<{len(cells)}H", *cells))
    base_room = loads(original_chamber)
    require(all(v == base_room.attrs[k] for k, v in room.attrs.items() if k not in {"@data", "@tileset_id"}) and
            room.attrs["@events"] == {} and room.attrs["@encounter_list"] == [],
            "decorative composition affected map behavior")
    result = serialize(room)
    require(loads(result) == room, "decorated chamber failed in-memory round trip")
    return result


def compose(folder):
    six = real_base(folder)   # Actual author archive checked before material use.
    staged, sealed_report = overlay(six)
    raw = (folder / MEMBERS[1]).read_bytes()
    palettes = loads(raw)
    new_id = len(palettes)   # private candidate palette entry, does not touch a map index
    require(all(t is None or t.attrs["@id"] != new_id for t in palettes),
            "candidate private palette index is already used")
    donor = palettes[KANTO_ID]
    width, height, original_rgba = rgba((folder / MEMBERS[2]).read_bytes())
    atlas, report = build(*inputs())
    motif_rows = decode_png(atlas, expected_width=width, max_height=32)[2]
    new_graphic = add_rmxp_row(original_rgba, motif_rows)
    first = 384 + width // 32 * (height // 32)
    fork = extend_native_tables(donor, new_id, first)
    sealed = staged[CHAMBER]
    rendered = build_chamber(sealed, new_id, first, fork)
    require(all(loads(blob).attrs["@tileset_id"] == KANTO_ID for blob in six.values()) and
            all(six[name] == staged[name] for name in six) and
            loads(raw)[KANTO_ID] == donor and len(palettes) == new_id,
            "published donor palette or another map was affected")
    return (donor, fork, sealed, rendered, new_graphic, first, new_id), {
        "qa_only": True, "map_id": None, "source_art_approved_for_release": False,
        "six_parent_maps_unchanged": len(six), "original_donor_rgba_rows_unchanged": height,
        "decor_cells": ONLY_BLOCKED_LOCAL_CELLS, "placement_layer": 1,
        "original_wall_collision_unchanged": True, "native_tile_slots": list(range(first, first + 3)),
        "private_palette_index": new_id, "atlas_sha256": report["png_sha256"],
        "candidate_sheet_sha256": sha(new_graphic), "candidate_chamber_sha256": sha(rendered),
        "seal": sealed_report["perimeter_seal"], "new_events": 0, "new_transfers": 0,
        "gameplay_tested": False, "files_written_to_game": 0,
    }


class MaterialTests(unittest.TestCase):
    parts = None
    report = None

    def test_only_three_cells_changed_on_upper_layer(self):
        _, _, before, after, _, first, _ = self.parts
        one, two = [table(loads(raw).attrs["@data"], 3) for raw in (before, after)]
        self.assertEqual([(i, b) for i, (a, b) in enumerate(zip(one, two)) if a != b],
                         [(WIDTH * HEIGHT + y * WIDTH + x, first + i)
                          for i, (x, y) in enumerate(ONLY_BLOCKED_LOCAL_CELLS)])
        self.assertEqual(one[:WIDTH * HEIGHT], two[:WIDTH * HEIGHT])

    def test_roles_remain_detached(self):
        self.assertEqual(self.report["six_parent_maps_unchanged"], 6)
        self.assertEqual(self.report["seal"], "4303_unchanged")
        self.assertEqual(self.report["new_transfers"], 0)
        self.assertIsNone(self.report["map_id"])

    def test_refuses_motif_on_unblocked_floor(self):
        _, fork, old, _, _, first, new_id = self.parts
        room = loads(old)
        raw = bytearray(room.attrs["@data"].data)
        struct.pack_into("<H", raw, 20 + 2 * (2 * WIDTH + 7), 760)
        room.attrs["@data"] = RubyData("Table", bytes(raw))
        with self.assertRaisesRegex(ValueError, "intact blocked"):
            build_chamber(serialize(room), new_id, first, fork)

    def test_refuses_nonzero_occupied_metadata(self):
        donor, _, _, _, _, _, new_id = self.parts
        # The original floor tile is not an available slot: its terrain flags
        # may be zero, but the following existing native wall slots are not.
        with self.assertRaisesRegex(ValueError, "existing metadata overlaps"):
            extend_native_tables(donor, new_id, 542)

    def test_unreferenced_slots_have_no_new_pixels(self):
        _, _, _, _, graphic, _, _ = self.parts
        rows = decode_png(graphic, expected_width=256, max_height=16384)[2]
        self.assertTrue(all(not any(row[3 * 32 * 4:]) for row in rows[-32:]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="k11-owned-material-") as tmp:
        work = Path(tmp).resolve()
        extract_verified_members(args.archive.absolute(), work)
        MaterialTests.parts, MaterialTests.report = compose(work)
        result = unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(MaterialTests))
        require(result.wasSuccessful() and result.testsRun == 5, "K11 exact material composition checks failed")
    print("KALOS_K11_OWNED_MATERIAL_COMPOSITION_OK " + json.dumps(MaterialTests.report, sort_keys=True))
