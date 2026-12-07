"""Host-only geometry witness for the disposable M03 fixture, not a map-ID detector."""
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO

from PIL import Image


DISPLAY = (640, 320)
LOGICAL = (512, 384)
TILE = 32
TREE = ("Graphics/Characters/Object_Cut.png",
        "5421832be8e26ff488e9be56d585f278e025f7daf5d77007ab398ceefe32052b", (256, 256), 4096)
RED = ("Graphics/Characters/trainer_PLAYER_TRAINER_FRLG_Red.png",
       "561f21f151addc1216794b68ac3118afcaf3ef55a694a50c1de6f924393f3262", (256, 256), 8192)
FLOOR = ("Graphics/Tilesets/Custom Outside tileset.png",
         "0581b372a444c59de96c016c95c735f0eb0610635255b1010c0be24f32b9d8e6", (256, 12576), 300000)


def _asset(raw, pin):
    _, digest, dimensions, maximum = pin
    if type(raw) is not bytes or not 1 <= len(raw) <= maximum or sha256(raw).hexdigest() != digest:
        raise ValueError("wrong fixture asset or size")
    with Image.open(BytesIO(raw), formats=("PNG",)) as png:
        if png.size != dimensions:
            raise ValueError("wrong fixture asset dimensions")
        return png.convert("RGBA")


def _cell(img, column, row):
    return img.crop((64 * column, 64 * row, 64 * (column + 1), 64 * (row + 1)))


def _d(a, b):
    return sum(abs(x - y) for x, y in zip(a, b))


def _probes(sprite, lo, hi, *, step=4):
    """Opaque, locally stable pixels; ignore alpha edges under resampling."""
    pixels = sprite.load()
    points = []
    for y in range(lo, hi, step):
        for x in range(16, 48, step):
            r, g, b, alpha = pixels[x, y]
            if alpha != 255:
                continue
            if any(pixels[x + dx, y + dy][3] != 255 or
                   _d(pixels[x + dx, y + dy][:3], (r, g, b)) > 35
                   for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                continue
            points.append((x - 32, y - 64, (r, g, b)))
    if len(points) < 6:
        raise ValueError("not enough stable sprite samples")
    # Keep a bounded spread across shape/colors and scan candidate anchors with
    # a prominent non-floor color before invoking the full fingerprint.
    points.sort(key=lambda p: (_d(p[2], (130, 198, 126)), p[1], p[0]), reverse=True)
    return tuple(points[:30])


def _score(pixels, x, y, points, tolerance=62):
    return sum(_d(pixels[x + dx, y + dy], rgb) <= tolerance
               for dx, dy, rgb in points) / len(points)


@dataclass(frozen=True)
class FixtureObservation:
    layout: str
    x: int
    y: int
    player_xy_in_game_canvas: tuple
    switch_xy_in_game_canvas: tuple
    west_visible: bool
    east_visible: bool

    @property
    def ready_for_tree_action(self):
        # Facing is a separate control witness; this proves position only.
        return self.layout == "last-layout" and (self.x, self.y) == (5, 6)


class FixtureVisual:
    def __init__(self, tree_bytes: bytes, player_bytes: bytes, floor_bytes: bytes):
        tree, red, floor = (_asset(raw, pin) for raw, pin in
                            zip((tree_bytes, player_bytes, floor_bytes), (TREE, RED, FLOOR)))
        # Tree behind the trainer: only the top canopy is unoccluded at (5,6).
        self.tree = _probes(_cell(tree, 0, 0), 30, 44, step=2)
        self.red = tuple(_probes(_cell(red, col, row), 19, 56, step=3)
                         for row in range(4) for col in range(4))
        floor = floor.crop((0, 0, TILE, TILE))
        self.floor = tuple((dx, dy, floor.getpixel((dx, dy))[:3])
                           for dx, dy in ((4, 6), (11, 9), (23, 19), (27, 26)))
        self.empty_slot = tuple((dx - 16, dy - 32, floor.getpixel((dx, dy))[:3])
                                for dx, dy in ((8, 2), (20, 5), (10, 8), (23, 9)))

    @staticmethod
    def _inside(x, y, points):
        return all(2 <= x + dx < LOGICAL[0] - 2 and 2 <= y + dy < LOGICAL[1] - 2
                   for dx, dy, _ in points)

    def _trees(self, pixels):
        dx, dy, rgb = self.tree[0]
        xa = max(-p[0] for p in self.tree) + 2
        xb = LOGICAL[0] - max(p[0] for p in self.tree) - 2
        ya = max(-p[1] for p in self.tree) + 2
        yb = LOGICAL[1] - max(p[1] for p in self.tree) - 2
        hits = []
        for y in range(ya, yb):
            for x in range(xa, xb):
                pixel = pixels[x + dx, y + dy]
                if max(abs(pixel[k] - rgb[k]) for k in (0, 1, 2)) > 35:
                    continue
                score = _score(pixels, x, y, self.tree)
                if score >= .83:
                    hits.append((score, x, y))
                    if len(hits) > 1400:
                        return ()
        selected = []
        for _, x, y in sorted(hits, reverse=True):
            if not any(max(abs(x - a), abs(y - b)) <= 8 for a, b in selected):
                selected.append((x, y))
        return tuple(selected) if 1 <= len(selected) <= 8 else ()

    def observe(self, screenshot: bytes, viewport: tuple) -> FixtureObservation | None:
        """Return geometry only, and refuse unknown crops, assets and ambiguity.

        Supply a separately verified content rectangle, not the whole Android
        display. Fixed target is the known 640x320 disposable guest capture.
        """
        if (type(screenshot) is not bytes or not 1 <= len(screenshot) <= 1_500_000
                or type(viewport) is not tuple or len(viewport) != 4
                or any(type(n) is not int for n in viewport)):
            return None
        l, t, r, b = viewport
        if not (0 <= l < r <= DISPLAY[0] and 0 <= t < b <= DISPLAY[1]
                and 250 <= r - l and 180 <= b - t):
            return None
        try:
            with Image.open(BytesIO(screenshot), formats=("PNG",)) as im:
                if im.size != DISPLAY:
                    return None
                canvas = im.crop(viewport).convert("RGB").resize(LOGICAL, Image.Resampling.NEAREST)
        except (OSError, ValueError, Image.DecompressionBombError):
            return None
        pixels = canvas.load()
        trees = self._trees(pixels)
        out = []
        for sx, sy in trees:
            def near(x, y):
                return [p for p in trees if abs(p[0] - x) <= 4 and abs(p[1] - y) <= 4]

            wx, ex, gy = sx - 3 * TILE, sx + 7 * TILE, sy + TILE
            west, east = near(wx, gy), near(ex, gy)
            west_on = self._inside(wx, gy, self.tree)
            east_on = self._inside(ex, gy, self.tree)
            # No unexplained full-size trees; the stencil is only this fixture.
            if len(west) > 1 or len(east) > 1 or len(trees) != 1 + len(west) + len(east):
                continue
            if east and not west:
                if west_on and _score(pixels, wx, gy, self.empty_slot, 42) < .75:
                    continue  # obscured is not absent
                layout = "first-layout" if west_on else "first-or-intermediate"
            elif west and east:
                layout = "intermediate-layout"
            elif west and not east:
                if east_on and _score(pixels, ex, gy, self.empty_slot, 42) < .75:
                    continue  # e.g. Android touch controls obscure the east event
                layout = "last-layout" if east_on else "intermediate-or-last"
            else:
                continue

            # Three bare floor tiles below the event row plus independent Red
            # checks. Earn position from pixels, not elapsed inputs or camera.
            good_floor = 0
            for tx, ty in ((4, 8), (5, 8), (6, 8)):
                ox = sx + (tx - 5) * TILE - 16
                oy = sy + (ty - 5) * TILE - 32
                if all(0 <= ox + i < LOGICAL[0] and 0 <= oy + j < LOGICAL[1] for i, j, _ in self.floor):
                    good_floor += _score(pixels, ox, oy, self.floor, 52) >= .75
            if good_floor < 2:
                continue

            for chosen_x in range(1, 15):
                if (chosen_x == 2 and west) or (chosen_x == 12 and east):
                    continue  # blocked event cell
                px = sx + (chosen_x - 5) * TILE
                py = gy
                best = 0
                for dy in range(-3, 4):
                    for dx in range(-3, 4):
                        for template in self.red:
                            if self._inside(px + dx, py + dy, template):
                                best = max(best, _score(pixels, px + dx, py + dy, template))
                if best >= .79:
                    out.append(FixtureObservation(layout, chosen_x, 6, (px, py), (sx, sy), bool(west), bool(east)))
        return out[0] if len(out) == 1 else None
