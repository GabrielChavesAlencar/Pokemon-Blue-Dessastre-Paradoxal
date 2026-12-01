"""Original art reproducibility and detached contract; never authorize a release."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts" / "regions")]
from build_johto_elm_lab_v1 import decode_png, encode_png
from qa.kalos_r22 import authored_waterfall_art as art
from qa.kalos_r22 import detached_palette_clone as clone
from server.ruby_marshal import RubyData, RubyObject

ART = ROOT / "qa" / "kalos_r22" / "artwork"


def load_proposal():
    return json.loads((ART / "waterfall-r22-original-proposal.json").read_bytes())


class OriginalWaterfallArtTests(unittest.TestCase):
    def test_pngs_are_exact_reproducible_new_art_and_review_is_pending(self):
        manifest = load_proposal()
        self.assertEqual(manifest["provenance"], "NEW_ORIGINAL_CODE_AUTHORED_PIXELS_NO_EXTERNAL_INPUT")
        self.assertEqual(manifest["external_assets_used"], [])
        self.assertEqual(manifest["status"], "ART_PROPOSAL_REVIEW_PENDING")
        for key in ("owner_approval", "may_install", "may_publish", "native_gameplay_verified"):
            self.assertIs(manifest[key], False)
        self.assertEqual(set(manifest["artwork"]), {"body", "crest"})
        for kind in ("body", "crest"):
            row = manifest["artwork"][kind]
            self.assertEqual(row["file"], f"waterfall-r22-{kind}-proposal.png")
            self.assertEqual(row["size_px"], [32, 32])
            raw = (ART / row["file"]).read_bytes()
            self.assertEqual(raw, art.png(kind))
            self.assertEqual(sha256(raw).hexdigest(), row["sha256"])
            width, height, pixels = decode_png(raw)
            self.assertEqual((width, height, tuple(pixels)), (32, 32, art.pixels(kind)))

    def test_tiles_have_distinct_art_and_are_vertically_seam_safe(self):
        body, crest = art.pixels("body"), art.pixels("crest")
        self.assertNotEqual(body, crest)
        self.assertEqual(body[-1], body[0])
        self.assertEqual(crest[-1], body[0])
        self.assertNotEqual(crest[0], crest[-1], "pool side must read distinctly from face")
        for rows in (body, crest):
            palette = {r[x:x + 4] for r in rows for x in range(0, 128, 4)}
            self.assertGreaterEqual(len(palette), 9)
            self.assertTrue(all(value[3] == 255 for value in palette))
        with self.assertRaises(ValueError):
            art.png("unknown")

    def test_merely_new_art_and_its_manifest_do_not_self_approve(self):
        with self.assertRaisesRegex(ValueError, "art witness"):
            art.bind_after_review(None, b"")
        with self.assertRaisesRegex(ValueError, "art witness"):
            art.bind_after_review(None, b"", verified_art_witness=load_proposal())

    def test_distinct_authored_tiles_fit_existing_clone_in_detached_fixture(self):
        n = 392
        dry = encode_png(256, [b"\x22\x33\x44\xff" * 256] * 32)
        attrs = {"@id": 1, "@name": b"Outside", "@tileset_name": b"Outside",
                 "@autotile_names": [name.encode("ascii") for name in clone.ORIGINAL_GROUPS]}
        for field in clone.FIELDS:
            attrs[field] = RubyData("Table", struct.pack("<5I", 1, n, 1, 1, n) + bytes(n * 2))
        donor = RubyObject("RPG::Tileset", attrs)
        pins = {"png": clone.hash_(dry), **{field: clone.hash_(attrs[field].data) for field in clone.FIELDS}}
        # This witness exists only inside a test fixture using a tiny mock
        # donor. It must never accompany the actual PNGs or a game installation.
        fixture_review = {"schema": 1, "scope": "DETACHED_KALOS_R22_STATIC_ATLAS_QA",
                          "decision": "OWNER_AUTHORED_REVIEWED", "review_reference": "fixture:branch-only",
                          "art_sha256": art.digests()}
        with patch.object(clone, "PINS", pins):
            result = art.bind_after_review(donor, dry, verified_art_witness=fixture_review)
            with self.assertRaisesRegex(ValueError, "not bound"):
                art.bind_after_review(donor, dry, verified_art_witness={**fixture_review,
                    "art_sha256": {**art.digests(), "crest": "1" * 64}})
        self.assertEqual((result.metadata["body_tile"], result.metadata["crest_tile"]), (392, 393))
        self.assertIsNone(result.tileset.attrs["@id"])
        self.assertEqual(result.metadata["map_ids_allocated"], [])
        self.assertFalse(result.metadata["installed"])
        atlas = decode_png(result.png)[2]
        self.assertEqual(atlas[:32], decode_png(dry)[2])
        self.assertEqual(tuple(row[:128] for row in atlas[32:]), art.pixels("body"))
        self.assertEqual(tuple(row[128:256] for row in atlas[32:]), art.pixels("crest"))


if __name__ == "__main__":
    unittest.main()
