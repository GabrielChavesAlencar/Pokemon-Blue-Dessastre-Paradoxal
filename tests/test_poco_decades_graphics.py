import struct
import unittest
from copy import deepcopy

from PIL import Image

from scripts.mapid_windows.poco_decades_graphics import (
    append_roles, set_slot, verify_compaction, serialize, loads, RubyData, RubyObject,
)


def table(values, shape=None):
    dims = shape or (1, len(values), 1, 1)
    return RubyData("Table", struct.pack("<5I", *dims, len(values))
                    + struct.pack(f"<{len(values)}H", *values))


def make_map(slot, first=384):
    graphic = RubyObject("RPG::Event::Page::Graphic", {"@tile_id": first})
    page = RubyObject("RPG::Event::Page", {"@graphic": graphic, "@list": [123]})
    event = RubyObject("RPG::Event", {"@id": 1, "@pages": [page], "@x": 0, "@y": 0})
    return RubyObject("RPG::Map", {
        "@tileset_id": slot, "@width": 2, "@height": 1,
        "@events": {1: event}, "@autoplay_bgm": True,
        "@data": table([first, 48, 0, 0, 0, 0], (3, 2, 1, 3)),
    })


def make_role(id_):
    fields = ("@passages", "@priorities", "@terrain_tags")
    return RubyObject("RPG::Tileset", {
        "@id": id_, "@name": b"Outside", "@tileset_name": b"Outside",
        "@autotile_names": [b"Waterfall2"] + [b""] * 6,
        **{k: table([1] * 386) for k in fields},
    })


class DecadesTests(unittest.TestCase):
    def setUp(self):
        self.map1 = make_map(25)
        self.map2 = make_map(273, 385)
        self.role1, self.role2 = make_role(25), make_role(273)
        self.image1 = Image.new("RGBA", (256, 32), (0, 0, 0, 0))
        self.image2 = self.image1.copy()
        self.image1.putpixel((0, 0), (10, 20, 30, 255))
        self.image2.putpixel((32, 0), (10, 20, 30, 255))

    def check(self):
        return verify_compaction(self.map1, self.map2, self.role1, self.role2,
                                 self.image1, self.image2, 9077)

    def test_distinct_slot_width_and_linkless_append(self):
        raw = serialize(self.map2, ("RPG::Event", "RPG::Event::Page", "RPG::Event::Page::Graphic"))
        self.assertEqual(loads(set_slot(raw, 119)), make_map(119, 385))
        self.assertEqual(loads(set_slot(raw, 314)), make_map(314, 385))
        base = [None, self.role1]
        self.assertEqual(loads(append_roles(serialize(base), base, [self.role2])), base + [self.role2])

    def test_pixel_preserving_tile_only(self):
        self.assertEqual(self.check(), 3)

    def test_reject_changed_bgm_or_event(self):
        self.map2.attrs["@autoplay_bgm"] = False
        with self.assertRaisesRegex(ValueError, "non-graphic map content"):
            self.check()
        self.map2 = make_map(273, 385)
        self.map2.attrs["@events"][1].attrs["@x"] = 1
        with self.assertRaisesRegex(ValueError, "non-graphic map content"):
            self.check()

    def test_reject_changed_pixel(self):
        self.image2.putpixel((32, 0), (11, 20, 30, 255))
        with self.assertRaisesRegex(ValueError, "tile pixels differ"):
            self.check()

    def test_reject_changed_autotile_terrain_or_property(self):
        self.role2.attrs["@autotile_names"][0] = b"Grass"
        with self.assertRaisesRegex(ValueError, "autotile/fog"):
            self.check()
        self.role2 = deepcopy(self.role1)
        self.role2.attrs["@terrain_tags"] = table([1] * 385 + [2])
        with self.assertRaisesRegex(ValueError, "tile property changed"):
            self.check()
