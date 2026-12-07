"""Check the pinned stock Decades title and its actual Press Enter strip in memory."""
from hashlib import sha1
from io import BytesIO
from pathlib import Path
import sys

from PIL import Image, ImageChops

TITLE = "5724f3156a1e5fe4a9420864cdcc4559b0759872"
START = "94e6410ab09f9aaaf38128f813fb3677e59f6038"
SCREEN = (512, 384)


def official(root, name, digest, size):
    path = root / "Graphics" / "Titles" / name
    if not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(root):
        raise ValueError("missing staged title asset")
    data = path.read_bytes()
    git = sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()
    if git != digest:
        raise ValueError("title asset differs from the pinned Decades Git blob")
    with Image.open(BytesIO(data)) as img:
        if img.size != size:
            raise ValueError("title asset dimensions differ")
        return img.convert("RGB")


class Title:
    def __init__(self, root):
        self.title = official(root, "title.png", TITLE, SCREEN)
        self.start = official(root, "start.png", START, (512, 10))
        self.orange = self.title.getpixel((4, 62))
        self.bounds = self.orange_bounds(self.title)
        if self.bounds is None or self.bounds[2] - self.bounds[0] < 496:
            raise ValueError("title band is not a reliable viewport anchor")
        self.bg_points = [(x, y) for y in range(5, 376, 7) for x in range(5, 506, 7)
                          if not 317 <= y <= 337]
        gs = self.start.convert("L")
        self.white = [(x, y) for y in range(10) for x in range(165, 345) if gs.getpixel((x,y)) >= 120]
        self.black = [(x, y) for y in range(10) for x in range(165, 345) if gs.getpixel((x,y)) <= 8]
        if len(self.white) < 900 or len(self.black) < 750:
            raise ValueError("Press Enter glyph mask differs")

    def orange_bounds(self, img):
        if img.mode != "RGB":
            img = img.convert("RGB")
        rub = []
        for channel, pivot in zip(img.split(), self.orange):
            rub.append(channel.point([255 if abs(pivot - n) <= 20 else 0 for n in range(256)]))
        return ImageChops.multiply(ImageChops.multiply(rub[0], rub[1]), rub[2]).getbbox()

    def match(self, png):
        with Image.open(BytesIO(png)) as picture:
            if not (512 <= picture.width <= 3000 and 384 <= picture.height <= 3000):
                return None
            new = picture.convert("RGB")
        bbox = self.orange_bounds(new)
        if bbox is None:
            return None
        sx = (bbox[2] - bbox[0]) / (self.bounds[2] - self.bounds[0])
        sy = (bbox[3] - bbox[1]) / (self.bounds[3] - self.bounds[1])
        if not (0.7 <= sx <= 5.6 and 0.7 <= sy <= 5.6 and 0.75 <= sx/sy <= 1.35):
            return None
        x = bbox[0] - self.bounds[0] * sx
        y = bbox[1] - self.bounds[1] * sy
        box = (x, y, x + 512 * sx, y + 384 * sy)
        if x < -4 or y < -4 or box[2] > new.width + 4 or box[3] > new.height + 4:
            return None
        scaled = new.transform(SCREEN, Image.Transform.EXTENT, box,
                               resample=Image.Resampling.BILINEAR)
        base, view = self.title.load(), scaled.load()
        same = sum(sum(abs(v-t) for v,t in zip(view[x,y], base[x,y])) <= 72
                   for x,y in self.bg_points)
        if same / len(self.bg_points) < 0.83:
            return None
        luminance = scaled.convert("L")
        g = luminance.load()
        for off_y in range(-2, 3):
            for off_x in range(-3, 4):
                white = sum(g[xx + off_x, 322 + yy + off_y] >= 65 for xx,yy in self.white)
                black = sum(g[xx + off_x, 322 + yy + off_y] <= 59 for xx,yy in self.black)
                if white / len(self.white) >= .72 and black / len(self.black) >= .77:
                    return tuple(round(v) for v in box)
        return None


def encoded(frame):
    into = BytesIO()
    frame.save(into, format="PNG")
    return into.getvalue()


if __name__ == "__main__":
    witness = Title(Path(sys.argv[1]).resolve(strict=True))
    done = witness.title.copy()
    done.paste(witness.start, (0, 322))
    screen = Image.new("RGB", (1368, 788))
    screen.paste(done.resize((1024, 768), Image.Resampling.NEAREST), (172, 10))
    if witness.match(encoded(screen)) != (172, 10, 1196, 778):
        raise SystemExit("synthetic exact stock title not located")
    screen.paste(witness.title.resize((1024, 768), Image.Resampling.NEAREST), (172, 10))
    if witness.match(encoded(screen)):
        raise SystemExit("title without blinking prompt unexpectedly accepted")
    noise = Image.new("RGB", SCREEN, witness.orange)
    noise.paste(witness.start, (0, 322))
    if witness.match(encoded(noise)):
        raise SystemExit("prompt without stock title unexpectedly accepted")
    print("M03_TITLE_PATTERN_CONTROLS_OK cases=3 actual_guest_not_tested=true")
