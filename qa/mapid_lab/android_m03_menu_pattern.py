"""QA-only non-OCR menu verification from exact Decades assets in memory."""
from io import BytesIO
from pathlib import Path
import sys

from PIL import Image
from android_m03_title_pattern import encoded

from hashlib import sha256

BG = "11782ad6ed4fadb9700ba9bbb1a6264e987f852ca49155029bc20bfec3e2ea6f"
PANELS = "2543100cbe4c8a985648277fc66081bef02e74711719bc608dd56b503d363208"
SIZE = (512, 384)


def exact(root, relative, digest, expected):
    p = root / relative
    if not p.is_file() or p.is_symlink() or not p.resolve().is_relative_to(root):
        raise ValueError("missing exact Decades menu asset")
    raw = p.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError("Decades menu asset hash differs")
    with Image.open(BytesIO(raw)) as data:
        if data.size != expected:
            raise ValueError("Decades menu asset size differs")
        return data.convert("RGB")


class Menu:
    def __init__(self, root):
        self.bg = exact(root, "Graphics/UI/Load/bg.png", BG, SIZE)
        self.panels = exact(root, "Graphics/UI/Load/panels.png", PANELS, (408, 536))
        self.red = [(x,y,self.bg.getpixel((x,y))) for x in (15,25,38) for y in (88,105,137,160,180)]
        self.slate = [(x,y,self.bg.getpixel((x,y))) for x in (20,29,41) for y in (303,325,350,371)]
        self.gold = [(x,y,self.panels.getpixel((x-48,490+y-32))) for x in (249,285,330,387,426)
                     for y in (32,33,34)]
        self.gray = [(x,y,self.panels.getpixel((x-48,444+y-80))) for x in (249,285,330,387,426)
                     for y in (80,81,82)]

    def visible(self, png):
        with Image.open(BytesIO(png)) as shot:
            if not (320 <= shot.width <= 3000 and 240 <= shot.height <= 3000):
                return False
            pic = shot.convert("RGB")
        w, h = pic.size
        pix = pic.load()
        fit = min(w / 512, h / 384)
        scales = {(w / 512, h / 384)} | {(fit * i / 100, fit * i / 100) for i in range(76, 101, 2)}

        def matches(points, x0, y0, sx, sy, tolerance):
            count = 0
            for x, y, rgb in points:
                cx, cy = round(x0 + x*sx), round(y0 + y*sy)
                # Inspect a bounded vertical tolerance for the fine striped texture.
                if any(sum(abs(a-b) for a,b in zip(pix[cx, yy], rgb)) <= tolerance
                       for yy in range(max(0,cy-2), min(h,cy+3))):
                    count += 1
            return count / len(points)

        for sx, sy in scales:
            dx, dy = max(0, int(w - 512*sx)), max(0, int(h - 384*sy))
            xs = {0, dx, dx//2} | {x for x in range(dx//2-24, dx//2+25, 6) if 0 <= x <= dx}
            ys = {0, dy, dy//2} | {y for y in range(dy//2-30, dy//2+31, 6) if 0 <= y <= dy}
            for x in xs:
                for y in ys:
                    if (matches(self.red, x, y, sx, sy, 49) >= .66 and
                            matches(self.slate, x, y, sx, sy, 40) >= .66 and
                            matches(self.gold, x, y, sx, sy, 75) >= .60 and
                            matches(self.gray, x, y, sx, sy, 57) >= .60):
                        return True
        return False


if __name__ == "__main__":
    m = Menu(Path(sys.argv[1]).resolve(strict=True))
    stage = m.bg.copy()
    stage.paste(m.panels.crop((0,490,408,536)), (48,32))
    stage.paste(m.panels.crop((0,444,408,490)), (48,80))
    frame = Image.new("RGB", (1280,768))
    frame.paste(stage.resize((1024,768), Image.Resampling.NEAREST), (128,0))
    if not m.visible(encoded(frame)):
        raise SystemExit("known menu texture rejected")
    if m.visible(encoded(m.bg)) or m.visible(encoded(Image.new("RGB", (512,384)))):
        raise SystemExit("empty menu or black frame took the success route")
    # The disposable JoiPlay surface is 640x320, below the 384 logical
    # game height. Exercise that exact display size without changing
    # templates/thresholds or accepting a blank/half-drawn game frame.
    def android_display(content, resampling):
        display = Image.new("RGB", (640, 320))
        target = content.resize((427, 320), resampling)
        display.paste(target, (106, 0))
        return encoded(display)

    only_first = m.bg.copy()
    only_first.paste(m.panels.crop((0,490,408,536)), (48,32))
    for filter_ in (Image.Resampling.NEAREST, Image.Resampling.BILINEAR):
        if not m.visible(android_display(stage, filter_)):
            raise SystemExit("known menu texture rejected at Android display size")
        if m.visible(android_display(m.bg, filter_)) or m.visible(android_display(only_first, filter_)):
            raise SystemExit("empty background or partial menu took the Android success route")
    print("M03_MENU_PATTERN_CONTROLS_OK cases=9 guest_size=640x320 guest_not_started=true")
