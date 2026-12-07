"""Synthetic controls using exact pinned fixture sprites; no game/emulator."""
from io import BytesIO
from pathlib import Path
import os
import unittest

from PIL import Image

from qa.mapid_lab.android_m03_fixture_visual import (
    DISPLAY, FLOOR, LOGICAL, RED, TREE, FixtureVisual, _asset, _cell,
)


CROP = (106, 0, 533, 320)


def png(img):
    out = BytesIO()
    img.save(out, format="PNG")
    return out.getvalue()


class FixtureVisualTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(os.environ["M03_SYNTHETIC_VISUAL_ASSETS"]).resolve(strict=True)
        read = lambda pin: (root / pin[0]).read_bytes()
        cls.witness = FixtureVisual(*map(read, (TREE, RED, FLOOR)))
        cls.tree = _cell(_asset(read(TREE), TREE), 0, 0)
        cls.red = _asset(read(RED), RED)
        cls.floor = _asset(read(FLOOR), FLOOR).crop((0, 0, 32, 32))

    def make(self, room, player_x, *, player_y=6, row=3, col=0, avatar=True,
             filter_=Image.Resampling.BILINEAR, floor=True, extra=(), xoffset=0, yoffset=0, obscure_east=False):
        frame = Image.new("RGB", LOGICAL)
        tx, ty = 240 - 32 * player_x + xoffset, -16 + yoffset
        for y in range(12):
            for x in range(16):
                if floor:
                    frame.paste(self.floor, (tx + x * 32, ty + y * 32))
        positions = [(5, 5)] + list(extra)
        if room != "first":
            positions.append((2, 6))
        if room != "last":
            positions.append((12, 6))
        for x, y in positions:
            frame.paste(self.tree, (tx + 32*x - 16, ty + 32*y - 32), self.tree)
        if avatar:
            red = _cell(self.red, col, row)
            x, y = player_x, player_y
            frame.paste(red, (tx + 32*x - 16, ty + 32*y - 32), red)
        if obscure_east:
            frame.paste((32, 32, 32), (tx + 32 * 12, ty + 32 * 6 - 12,
                                       tx + 32 * 13, ty + 32 * 6 + 17))
        android = Image.new("RGB", DISPLAY)
        android.paste(frame.resize((427, 320), filter_), CROP[:2])
        return png(android)

    def test_normal_640x320_routes_and_exact_position(self):
        for filtering in (Image.Resampling.NEAREST, Image.Resampling.BILINEAR):
            for room, x, want in (("first", 10, "first-or-intermediate"), ("first", 9, "first-layout"), ("middle", 5, "intermediate-layout"),
                                  ("middle", 3, "intermediate-or-last"), ("last", 3, "intermediate-or-last"),
                                  ("last", 5, "last-layout"), ("last", 4, "intermediate-or-last")):
                with self.subTest(room=room, x=x, filtering=filtering):
                    result = self.witness.observe(self.make(room, x, filter_=filtering), CROP)
                    self.assertIsNotNone(result)
                    self.assertEqual((result.layout, result.x, result.y, result.ready_for_tree_action),
                                     (want, x, 6, room == "last" and x == 5))

    def test_camera_displacement_and_player_facing(self):
        frame = self.make("last", 5, xoffset=-8, yoffset=15, row=2)
        result = self.witness.observe(frame, CROP)
        self.assertIsNotNone(result)
        self.assertTrue(result.ready_for_tree_action)

    def test_reject_wrong_row_wrong_floor_missing_player_and_extra_tree(self):
        for args in (dict(player_y=7), dict(floor=False), dict(avatar=False), dict(extra=((8, 7),)),
                     dict(obscure_east=True)):
            with self.subTest(args=args):
                self.assertIsNone(self.witness.observe(self.make("last", 5, **args), CROP))

    def test_reject_black_bad_png_bad_crop_and_wrong_size(self):
        empty = png(Image.new("RGB", DISPLAY))
        for raw, crop in ((empty, CROP), (b"not a PNG", CROP),
                          (png(Image.new("RGB", LOGICAL)), CROP),
                          (self.make("last", 5), (0, 0, 640, 320))):
            self.assertIsNone(self.witness.observe(raw, crop))


if __name__ == "__main__":
    unittest.main()
