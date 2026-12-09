"""Opt-in Elm atlas custody through the actual Android export gate, not native QA."""
import re
import struct
import unittest
import zlib

from qa.mapid_lab import android_integrated_compile_receipt as cr
from qa.mapid_lab import test_android_integrated_postcompile_plan as existing
from scripts.regions.stage import serialize
from server.ruby_marshal import RubyObject

ATLAS_NAME = "BLUE_JOHTO_ELM_INSIDE"
ATLAS = f"Graphics/Tilesets/{ATLAS_NAME}.png"
ELM = "Data/Map1074.rxdata"
TILESETS = "Data/Tilesets.rxdata"


def png(rgb):
    """A valid same-shape, same-size RGB fixture, not an authored game image."""
    def chunk(tag, body):
        return (struct.pack(">I", len(body)) + tag + body
                + struct.pack(">I", zlib.crc32(tag + body)))
    width, height = 256, 32
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress((b"\0" + rgb * width) * height, level=0))
            + chunk(b"IEND", b""))


def owned_elm_fixture(scope_atlas):
    class OwnedElmFixture(existing.PostcompilePlan):
        def __init__(self, scope_atlas):
            super().__init__()
            self.scope_atlas = scope_atlas
            self.original_atlas = png(b"\x1b\x22\x30")
            self.other_atlas = png(b"\x53\x22\x30")

        def add_synthetic_kanto_runtime(self):
            super().add_synthetic_kanto_runtime()
            # Called before render creates the compiler archive and pins source scope.
            # The existing fixture already emits Map1074 using slot 3.
            tilesets = [None, None, None,
                        RubyObject("RPG::Tileset", {"@id": 3, "@tileset_name": ATLAS_NAME.encode()})]
            raw = serialize(tilesets)
            self.base.source["files"][TILESETS] = cr.record(raw)
            self.base.put(TILESETS, raw)
            if self.scope_atlas:
                self.base.source["files"][ATLAS] = cr.record(self.original_atlas)
                self.base.put(ATLAS, self.original_atlas)


    return OwnedElmFixture(scope_atlas)

class AndroidElmAtlas(unittest.TestCase):
    def fixture(self, *, scope_atlas):
        scenario = owned_elm_fixture(scope_atlas)
        self.addCleanup(scenario.doCleanups)
        scenario.setUp(runtime=True)
        # With a scoped atlas, initial handoff already carries the same record.
        # Without it, this is only a transported graphic, like the earlier recipe.
        if not scope_atlas:
            scenario.rebind_transport(ATLAS, scenario.original_atlas)
        return scenario

    def test_exact_map_tileset_and_atlas_read_back(self):
        scenario = self.fixture(scope_atlas=True)
        before = scenario.base.inventory()
        result = scenario.plan()
        self.assertEqual(result["maps_indexed"], 991)
        self.assertTrue(result["plan_only"])
        self.assertFalse(result["native_gameplay_verified"])
        self.assertFalse(result["publishable"])
        for path in (ELM, TILESETS, ATLAS):
            self.assertEqual(result["files"][path], {
                "origin": "owned-workshop", **scenario.base.source["files"][path]})
        self.assertEqual(scenario.base.inventory(), before)
        self.assertEqual(list(scenario.target.iterdir()), [scenario.stable_save])

    def test_scoped_atlas_refuses_reissued_transport_for_same_shape_png(self):
        scenario = self.fixture(scope_atlas=True)
        self.assertEqual(len(scenario.original_atlas), len(scenario.other_atlas))
        self.assertEqual(scenario.original_atlas[:33], scenario.other_atlas[:33])
        self.assertNotEqual(scenario.original_atlas, scenario.other_atlas)
        trusted_source = cr.canonical_json(scenario.base.source)
        old_lease = scenario.base.owner["scope_digest"]
        scenario.rebind_transport(ATLAS, scenario.other_atlas)
        self.assertEqual(scenario.transport[ATLAS], cr.record(scenario.other_atlas))
        before = scenario.base.inventory()
        with self.assertRaisesRegex(ValueError, "attested file digest differs: " + re.escape(ATLAS)):
            scenario.plan()
        self.assertEqual(cr.canonical_json(scenario.base.source), trusted_source)
        self.assertEqual(scenario.base.owner["scope_digest"], old_lease)
        self.assertEqual(scenario.base.inventory(), before)
        self.assertEqual(list(scenario.target.iterdir()), [scenario.stable_save])

    def test_transport_only_atlas_keeps_legacy_behavior(self):
        scenario = self.fixture(scope_atlas=False)
        self.assertNotIn(ATLAS, scenario.base.source["files"])
        self.assertEqual(scenario.plan()["files"][ATLAS]["sha256"],
                         cr.record(scenario.original_atlas)["sha256"])
        scenario.rebind_transport(ATLAS, scenario.other_atlas)
        result = scenario.plan()
        self.assertEqual(result["files"][ATLAS]["sha256"], cr.record(scenario.other_atlas)["sha256"])
        self.assertFalse(result["native_gameplay_verified"])


if __name__ == "__main__":
    unittest.main()
