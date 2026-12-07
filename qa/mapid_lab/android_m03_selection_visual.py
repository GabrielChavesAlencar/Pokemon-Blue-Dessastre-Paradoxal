"""Read-only 640x320 visual QA. No game, input, or installer dependency."""
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
import re

from PIL import Image, ImageDraw, ImageFont, ImageOps


DISPLAY = (640, 320)
LOGICAL = (512, 384)
FIT = (106, 0, 533, 320)
STRETCH = (0, 0, 640, 320)
BG = ("Graphics/UI/Load/bg.png",
      "11782ad6ed4fadb9700ba9bbb1a6264e987f852ca49155029bc20bfec3e2ea6f", LOGICAL)
ATLAS = ("Graphics/UI/Load/panels.png",
         "2543100cbe4c8a985648277fc66081bef02e74711719bc608dd56b503d363208", (408, 536))
ROWS = (32, 80)
LITERAL = "MapID Lab (Preview)"
FONT_SHA = "f2ca5d693564d43f5fc4ad05bbb32991e61627ed541446dc0b4dbefbebdcec3d"
LABEL_RECT = (77, 88, 381, 120)
BACKGROUND = (
    [(x, y) for x in (15, 26, 37) for y in (87, 105, 136, 159, 175)],
    [(x, y) for x in (15, 26, 37) for y in (302, 323, 351, 371)],
    [(x, y) for x in (475, 496) for y in (50, 121, 171, 247, 351)],
)
MODES = (Image.Resampling.NEAREST, Image.Resampling.BILINEAR)


def _asset(raw, pin):
    _, digest, shape = pin
    if type(raw) is not bytes or not 1 <= len(raw) <= 20000 or sha256(raw).hexdigest() != digest:
        raise ValueError("wrong pinned menu asset")
    with Image.open(BytesIO(raw), formats=("PNG",)) as im:
        if im.size != shape:
            raise ValueError("wrong pinned menu dimensions")
        return im.convert("RGBA")


def _crop_ok(v):
    if type(v) is not tuple or len(v) != 4 or any(type(x) is not int for x in v):
        return False
    l, t, r, b = v
    return 0 <= l < r <= 640 and 0 <= t < b <= 320 and 400 <= r-l and 290 <= b-t


def _read(raw):
    if type(raw) is not bytes or not 1 <= len(raw) <= 1500000:
        return None
    try:
        with Image.open(BytesIO(raw), formats=("PNG",)) as im:
            return im.convert("RGB") if im.size == DISPLAY else None
    except (OSError, ValueError, Image.DecompressionBombError):
        return None


def _fit(actual, expected, points, tolerance):
    return sum(sum(abs(x-y) for x,y in zip(actual[p], expected[p])) <= tolerance
               for p in points) / len(points)


def exact_lab_label(text):
    """Whole label only; parentheses may vanish in OCR, not any label words."""
    return type(text) is str and len(text) <= 64 and bool(re.fullmatch(
        r"(?ai)map ?id +lab +(?:\(preview\)|preview)", text.strip(" \r\n\t")
    ))


@dataclass(frozen=True)
class PreviewSwap:
    viewport: tuple
    selected_row: int
    label_crop_png: bytes

    def confirms_label(self, ocr_text):
        return exact_lab_label(ocr_text)


class SelectionVisual:
    def __init__(self, background: bytes, panels: bytes):
        bg, atlas = _asset(background, BG), _asset(panels, ATLAS)
        self.templates = {}
        for selected in (1, 2):
            stage = bg.copy()
            for idx, y in enumerate(ROWS, 1):
                top = 490 if idx == selected else 444
                stage.alpha_composite(atlas.crop((0, top, 408, top + 46)), (48, y))
            self.templates[selected] = stage.convert("RGB")

    def _state(self, screen, viewport, selected):
        if not _crop_ok(viewport):
            return False
        crop = screen.crop(viewport)
        w, h = crop.size
        got = crop.load()

        def target(points):
            return set((int((x+.5)*w/512), int((y+.5)*h/384)) for x, y in points)

        # Independent top, bottom, left and non-text body groups for BOTH rows.
        cols = (249, 286, 325, 374, 424)
        rows = [[target(group) for group in (
            [(x, y + d) for x in cols for d in range(5)],
            [(x, y + d) for x in cols for d in range(40, 46)],
            [(x, y + d) for x in (64, 65) for d in (8, 13, 20, 27, 34, 38)],
            [(x, y + d) for x in (357, 380, 403, 425) for d in (8, 16, 21, 28, 35)],
        )] for y in ROWS]
        back = [target(group) for group in BACKGROUND]
        for mode in MODES:
            a = self.templates[selected].resize((w, h), mode).load()
            b = self.templates[3-selected].resize((w, h), mode).load()
            if any(_fit(got, a, g, t) < threshold
                   for g, t, threshold in zip(back, (47, 43, 36), (.78, .78, .73))):
                continue
            votes = 0
            for row in rows:
                scores = [_fit(got, a, g, t) for g, t in zip(row, (55, 55, 62, 47))]
                contrary = [_fit(got, b, g, 55) for g in row[:2]]
                if min(scores) >= .66 and min(x-y for x,y in zip(scores[:2], contrary)) >= .32:
                    votes += 1
            if votes == 2:
                return True
        return False

    def calibrate_first(self, first: bytes, *, witnessed_viewport=None) -> tuple | None:
        """Validate row one and return only a unique, fully witnessed rectangle."""
        frame = _read(first)
        if frame is None:
            return None
        candidates = (FIT, STRETCH) if witnessed_viewport is None else (witnessed_viewport,)
        accepted = [v for v in candidates if self._state(frame, v, 1)]
        return accepted[0] if len(accepted) == 1 else None

    def swapped(self, first: bytes, second: bytes, *, witnessed_viewport=None) -> PreviewSwap | None:
        """Require both frames to prove opposite selections on the same crop."""
        viewport = self.calibrate_first(first, witnessed_viewport=witnessed_viewport)
        after = _read(second)
        if viewport is None or after is None or first == second or not self._state(after, viewport, 2):
            return None
        label = _label_mask(after.crop(viewport))
        raw = BytesIO()
        ImageOps.invert(label).save(raw, format="PNG")
        return PreviewSwap(viewport, 2, raw.getvalue())


def _label_mask(game_crop):
    normalized = game_crop.resize(LOGICAL, Image.Resampling.BILINEAR)
    label = normalized.crop(LABEL_RECT).convert("L").point(lambda p: 255 if p >= 140 else 0)
    return ImageOps.expand(label.resize((label.width * 3, label.height * 3),
                                        Image.Resampling.NEAREST), border=12)


def _foreground(mask):
    box = mask.getbbox()
    if box is None:
        return None
    im = mask.crop(box)
    return box, im


def _iou(a, b):
    union = sum(bool(x or y) for x, y in zip(a, b))
    return sum(bool(x and y) for x, y in zip(a, b)) / max(union, 1)


class LiteralPreviewGlyphs:
    """Fail closed on a different string/font; no OCR alias or substring rescue."""
    def __init__(self, visual: SelectionVisual, font: bytes):
        if type(font) is not bytes or len(font) != 25864 or sha256(font).hexdigest() != FONT_SHA:
            raise ValueError("wrong bundled menu glyph source")
        if type(visual) is not SelectionVisual:
            raise ValueError("exact menu visual model required")
        self.stage = visual.templates[2].copy()
        self.font = ImageFont.truetype(BytesIO(font), 27)

    def matches(self, swap: PreviewSwap) -> bool:
        if type(swap) is not PreviewSwap or swap.selected_row != 2 or not _crop_ok(swap.viewport):
            return False
        if type(swap.label_crop_png) is not bytes or len(swap.label_crop_png) > 90_000:
            return False
        expected_shape = ((LABEL_RECT[2]-LABEL_RECT[0])*3 + 24, (LABEL_RECT[3]-LABEL_RECT[1])*3 + 24)
        try:
            with Image.open(BytesIO(swap.label_crop_png), formats=("PNG",)) as img:
                if img.size != expected_shape:
                    return False
                observed = _foreground(ImageOps.invert(img.convert("L")).point(lambda p: 255 if p >= 128 else 0))
        except (OSError, ValueError, Image.DecompressionBombError):
            return False
        if observed is None:
            return False
        obs_box, obs = observed
        l, t, r, b = swap.viewport
        # Bounded x/y nudges absorb subpixel filter phase and the stock font
        # ascender placement. Text shape and *each* glyph must independently fit.
        for dx in (0, -1, 1):
            for dy in (0, -1, 1, -2, 2):
                x, y = 80+dx, 94+dy
                stage = self.stage.copy()
                ImageDraw.Draw(stage).text((x,y), LITERAL, font=self.font, fill=(248, 248, 248))
                for mode in MODES:
                    ref_pair = _foreground(_label_mask(stage.resize((r-l,b-t), mode)))
                    if ref_pair is None:
                        continue
                    ref_box, ref = ref_pair
                    if abs(obs.width-ref.width) > 6 or abs(obs.height-ref.height) > 6:
                        continue
                    if abs(obs_box[0]-ref_box[0]) > 12 or abs(obs_box[1]-ref_box[1]) > 21:
                        continue
                    actual = obs.resize(ref.size, Image.Resampling.NEAREST)
                    if _iou(actual.get_flattened_data() if hasattr(actual, "get_flattened_data") else actual.getdata(),
                            ref.get_flattened_data() if hasattr(ref, "get_flattened_data") else ref.getdata()) < .96:
                        continue
                    # Whole-text IoU can hide one changed letter. Check local
                    # ranges derived from source font advances, excluding spaces.
                    local_scores = []
                    for i, char in enumerate(LITERAL):
                        if char == " ":
                            continue
                        start = round((x + self.font.getlength(LITERAL[:i]) - LABEL_RECT[0])*3 + 12 - ref_box[0])
                        stop = round((x + self.font.getlength(LITERAL[:i+1]) - LABEL_RECT[0])*3 + 12 - ref_box[0])
                        rect = (max(start,0), 0, min(stop,ref.width), ref.height)
                        if rect[2] <= rect[0]:
                            return False
                        local_scores.append(_iou(actual.crop(rect).getdata(), ref.crop(rect).getdata()))
                    if min(local_scores) >= .88:
                        return True
        return False
