"""Exact-asset rendered controls, not emulator validation."""
from hashlib import sha256
from io import BytesIO
import os
from pathlib import Path
import subprocess
import unittest

from PIL import Image, ImageDraw, ImageFont

from qa.mapid_lab.android_m03_selection_visual import (
    ATLAS, BG, DISPLAY, FIT, LABEL_RECT, MODES, STRETCH, LiteralPreviewGlyphs, SelectionVisual, exact_lab_label,
)


def png(image):
    out = BytesIO()
    image.save(out, format="PNG")
    return out.getvalue()


class SelectionVisualTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(os.environ["M03_MENU_SYNTHETIC_ASSETS"]).resolve(strict=True)
        cls.bg, cls.panels = [(root / pin[0]).read_bytes() for pin in (BG, ATLAS)]
        font = (root / "Fonts/power green.ttf").read_bytes()
        if sha256(font).hexdigest() != "f2ca5d693564d43f5fc4ad05bbb32991e61627ed541446dc0b4dbefbebdcec3d":
            raise ValueError("wrong pinned synthetic font")
        cls.font = ImageFont.truetype(BytesIO(font), 27)
        cls.visual = SelectionVisual(cls.bg, cls.panels)
        cls.glyphs = LiteralPreviewGlyphs(cls.visual, font)

    def shot(self, state, box=FIT, mode=Image.Resampling.BILINEAR, *, label="MapID Lab (Preview)", edit=None, text_font=None, xy=(80,94)):
        image = self.visual.templates[state].copy()
        draw = ImageDraw.Draw(image)
        draw.text((80, 46), "New Game", font=self.font, fill=(248, 248, 248))
        draw.text(xy, label, font=text_font or self.font, fill=(248, 248, 248))
        draw.text((80, 142), "Options", font=self.font, fill=(248, 248, 248))
        if edit:
            edit(image)
        out = Image.new("RGB", DISPLAY)
        out.paste(image.resize((box[2]-box[0], box[3]-box[1]), mode), box[:2])
        return png(out)

    def test_row_one_and_swapped_pair_at_both_supported_displays(self):
        for rect in (FIT, STRETCH):
            for transform in MODES:
                with self.subTest(rect=rect, transform=transform):
                    first, second = [self.shot(state, rect, transform) for state in (1, 2)]
                    self.assertEqual(self.visual.calibrate_first(first), rect)
                    self.assertIsNone(self.visual.calibrate_first(second))
                    swap = self.visual.swapped(first, second)
                    self.assertEqual((swap.viewport, swap.selected_row), (rect, 2))
                    with Image.open(BytesIO(swap.label_crop_png)) as im:
                        self.assertEqual(im.size, ((LABEL_RECT[2]-LABEL_RECT[0])*3+24,
                                                   (LABEL_RECT[3]-LABEL_RECT[1])*3+24))

    def test_refuses_replay_moved_viewport_and_partial_or_faked_swaps(self):
        first, real = self.shot(1), self.shot(2)
        for second in (
            first, self.shot(2, STRETCH), png(Image.new("RGB", DISPLAY)),
            self.shot(2, edit=lambda im: im.paste(self.visual.templates[1].crop((48, 32, 456, 78)), (48, 32))),
            self.shot(2, edit=lambda im: ImageDraw.Draw(im).rectangle((48, 119, 455, 125), fill=(96, 96, 96))),
            self.shot(2, edit=lambda im: ImageDraw.Draw(im).rectangle((58, 80, 452, 125), fill=(255, 155, 0))),
            self.shot(2, edit=lambda im: ImageDraw.Draw(im).rectangle((0, 280, 47, 383), fill=(0, 0, 0))),
        ):
            self.assertIsNone(self.visual.swapped(first, second))
        self.assertIsNone(self.visual.swapped(first, real, witnessed_viewport=STRETCH))
        self.assertIsNone(self.visual.swapped(first, real, witnessed_viewport=(105, 0, 533, 321)))
        self.assertIsNone(self.visual.calibrate_first(b"garbage"))
        with self.assertRaises(ValueError):
            SelectionVisual(self.bg[:-1], self.panels)

    @staticmethod
    def ocr(crop):
        return subprocess.run(
            ["tesseract", "stdin", "stdout", "--psm", "7", "-l", "eng"],
            input=crop, capture_output=True, timeout=10, check=True,
        ).stdout.decode("utf-8")

    def test_constrained_ocr_when_glyphs_are_legible(self):
        first = self.shot(1)
        # This control uses legible glyphs; the stock Power Green pixel font
        # still renders on the visual controls. OCR success is not presumed.
        font = ImageFont.truetype("DejaVuSans.ttf", 22)
        ok = self.visual.swapped(first, self.shot(2, text_font=font))
        off = self.visual.swapped(first, self.shot(2, label="MapID Lab (Practice)", text_font=font))
        self.assertIsNotNone(off)  # Borders are not a label witness.
        self.assertTrue(ok.confirms_label(self.ocr(ok.label_crop_png)))
        self.assertFalse(off.confirms_label(self.ocr(off.label_crop_png)))

    def test_exact_pinned_glyph_shape_and_near_miss_controls(self):
        for box in (FIT, STRETCH):
            for transform in MODES:
                first = self.shot(1, box, transform)
                for xy in ((80,94), (79,95), (81,93)):
                    correct = self.visual.swapped(first, self.shot(2, box, transform, xy=xy))
                    self.assertTrue(self.glyphs.matches(correct), (box, transform, xy))
                for label in ("MapID Lab (Practice)", "New Game", "LapID Lab (Preview)",
                              "MapID Lab (Prevlew)", "Map1D Lab (Preview)", "MapID Lab Preview",
                              "MapID Lab (PrevieW)", ""):
                    wrong = self.visual.swapped(first, self.shot(2, box, transform, label=label))
                    self.assertFalse(self.glyphs.matches(wrong), (box, transform, label))

    def test_label_is_a_complete_allowlist(self):
        for value in ("MapID Lab (Preview)\n", "Map ID Lab Preview", "mapid lab (preview)"):
            self.assertTrue(exact_lab_label(value))
        for value in ("Lab Preview", "MapID Lab", "MapID Lab (Preview) Options", "MapID Lab (Practice)",
                      "My MapID Lab Preview", "ManTD Lab (Preview)", "MapID Lab (Preview)\nOptions", "MapID Lab (Prev", b"MapID Lab Preview"):
            self.assertFalse(exact_lab_label(value))


if __name__ == "__main__":
    unittest.main()
