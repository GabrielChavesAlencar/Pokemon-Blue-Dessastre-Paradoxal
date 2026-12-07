"""Rendered facing controls at the actual 640x320 guest size; no emulator."""
from io import BytesIO
import os
from pathlib import Path
import unittest

from PIL import Image, ImageDraw

from qa.mapid_lab.android_m03_fixture_facing import DIRECTIONS, FacingWitness
from qa.mapid_lab.android_m03_fixture_visual import DISPLAY, LOGICAL, RED, TREE, FixtureObservation, _asset


FIT = (106, 0, 533, 320)
STRETCH = (0, 0, 640, 320)
MIDDLE = FixtureObservation("first-or-intermediate", 11, 6, (256,208), (64,176), False, True)
LAST = FixtureObservation("last-layout", 5, 6, (256,208), (256,176), True, False)


def png(image):
    out = BytesIO()
    image.save(out, format="PNG")
    return out.getvalue()


class FacingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        base = Path(os.environ["M03_FACING_SYNTHETIC_ASSETS"]).resolve(strict=True)
        raw = (base / RED[0]).read_bytes()
        cls.witness = FacingWitness(raw)
        cls.red = _asset(raw, RED)
        cls.tree = _asset((base / TREE[0]).read_bytes(), TREE).crop((0,0,64,64))

    def screen(self, direction, frame, rect, mode, fixture, *, nudge=(0, 0), occlude=None):
        canvas = Image.new("RGB", LOGICAL, (131, 200, 126))
        x, y = fixture.player_xy_in_game_canvas
        for sx,sy in (fixture.switch_xy_in_game_canvas,
                      (x+32,y) if fixture.east_visible else (x-96,y)):
            canvas.paste(self.tree,(sx-32,sy-64),self.tree)
        row = DIRECTIONS.index(direction)
        sprite = self.red.crop((frame*64, row*64, (frame+1)*64, (row+1)*64))
        canvas.paste(sprite,(x-32+nudge[0],y-64+nudge[1]),sprite)
        if occlude is not None:
            ImageDraw.Draw(canvas).rectangle(occlude, fill=(41, 46, 62))
        display = Image.new("RGB", DISPLAY)
        display.paste(canvas.resize((rect[2]-rect[0],rect[3]-rect[1]),mode),rect[:2])
        return png(display)

    def test_pinned_rows_and_4_animation_phases_under_expected_filters(self):
        for rect in (FIT, STRETCH):
            for filter_ in (Image.Resampling.NEAREST, Image.Resampling.BILINEAR, Image.Resampling.BICUBIC, Image.Resampling.LANCZOS):
                for d, fixture in ((6,MIDDLE),(8,LAST)):
                    for phase in range(4):
                        with self.subTest(rect=rect, filter_=filter_, d=d, phase=phase):
                            frame = self.screen(d,phase,rect,filter_,fixture)
                            found = self.witness.observe(frame,rect,fixture)
                            self.assertIsNotNone(found)
                            self.assertEqual(found.direction,d)
                            self.assertGreaterEqual(found.margin,.18)

    def test_false_direction_is_not_accepted_at_valid_fixture_geometry(self):
        for wrong, wanted, fixture in ((2,6,MIDDLE),(4,6,MIDDLE),(8,6,MIDDLE),
                                        (2,8,LAST),(4,8,LAST),(6,8,LAST)):
            first,second=(self.screen(wrong,phase,FIT,Image.Resampling.BILINEAR,fixture) for phase in (0,1))
            self.assertFalse(self.witness.proves_pair(first,second,FIT,fixture,fixture,wanted))

    def test_small_anchor_jitter_and_independent_facing_samples(self):
        a,b=(self.screen(8,phase,FIT,Image.Resampling.BILINEAR,LAST,nudge=(2,-2)) for phase in (0,3))
        self.assertTrue(self.witness.proves_pair(a,b,FIT,LAST,LAST,8))
        self.assertFalse(self.witness.proves_pair(a,b,FIT,LAST,MIDDLE,8))
        self.assertFalse(self.witness.proves_pair(a,b,STRETCH,LAST,LAST,8))

    def test_occlusion_and_invalid_inputs_fail_closed(self):
        for d,scene in ((6,MIDDLE),(8,LAST)):
            for block in ((239,163,273,178),(235,145,275,204),(239,178,273,203)):
                frame=self.screen(d,0,FIT,Image.Resampling.BILINEAR,scene,occlude=block)
                with self.subTest(d=d,block=block):
                    self.assertIsNone(self.witness.observe(frame,FIT,scene))
        self.assertIsNone(self.witness.observe(b"not an image",FIT,LAST))
        self.assertIsNone(self.witness.observe(png(Image.new("RGB",(512,384))),FIT,LAST))
        with self.assertRaises(ValueError):
            FacingWitness(b"untrusted sprite")


if __name__ == "__main__":
    unittest.main()
