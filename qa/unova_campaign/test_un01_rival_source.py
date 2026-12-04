"""UN01 negative checks, independent of third-party downloads."""
import struct
import unittest
import zlib

import un01_rival_source as a


def chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))


def png():
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(b"\0" * 5)) + chunk(b"IEND", b""))


class RivalSources(unittest.TestCase):
    def test_png_shape_and_integrity(self):
        self.assertEqual(a.png_dimensions(png(), (1, 1)), (1, 1))
        with self.assertRaisesRegex(ValueError, "dimensions"):
            a.png_dimensions(png(), (2, 2))
        raw = png()
        with self.assertRaisesRegex(ValueError, "CRC"):
            a.png_dimensions(raw[:-1] + bytes([raw[-1] ^ 1]), (1, 1))

    def test_trainer_type_parser_rejects_duplicate_sections(self):
        raw = b"[UNOVAIAN_B1W1_BIANCA]\nName= Unovaian Pokemon Trainer\nGender=Female\n"
        self.assertEqual(a.trainer_sections(raw)["UNOVAIAN_B1W1_BIANCA"]["Gender"], "Female")
        with self.assertRaisesRegex(ValueError, "duplicate"):
            a.trainer_sections(raw + raw)

    def test_wrong_source_cannot_be_promoted_even_if_it_is_a_png(self):
        path = "Graphics/Characters/NPC_B1W1_Bianca.png"
        with self.assertRaisesRegex(ValueError, "source mismatch"):
            a.pinned(path, png())

    def test_pilot_and_castle_are_not_moved_or_activated(self):
        baseline = a.verify_lab_anchor()
        self.assertEqual((baseline["authored_terrain"], baseline["opening_doors"]), (7, 12))
        self.assertFalse(baseline["can_install"])
