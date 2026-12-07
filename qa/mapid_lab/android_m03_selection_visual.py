"""Read-only 640x320 visual QA. No game, input, or installer dependency."""
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
import re

from PIL import Image, ImageOps


DISPLAY = (640, 320)
LOGICAL = (512, 384)
FIT = (106, 0, 533, 320)
STRETCH = (0, 0, 640, 320)
BG = ("Graphics/UI/Load/bg.png",
      "11782ad6ed4fadb9700ba9bbb1a6264e987f852ca49155029bc20bfec3e2ea6f", LOGICAL)
ATLAS = ("Graphics/UI/Load/panels.png",
         "2543100cbe4c8a985648277fc66081bef02e74711719bc608dd56b503d363208", (408, 536))
ROWS = (32, 80)
LABEL_RECT = (77, 88, 381, 123)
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
        normalized = after.crop(viewport).resize(LOGICAL, Image.Resampling.BILINEAR)
        label = normalized.crop(LABEL_RECT).convert("L").point(lambda p: 0 if p >= 140 else 255)
        label = ImageOps.expand(label.resize((label.width * 3, label.height * 3),
                                              Image.Resampling.NEAREST), border=12, fill=255)
        raw = BytesIO()
        label.save(raw, format="PNG")
        return PreviewSwap(viewport, 2, raw.getvalue())
