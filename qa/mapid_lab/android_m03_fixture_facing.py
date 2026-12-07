"""Pure visual QA: distinguish the pinned Lab Red sprite's physical facing."""
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO

from PIL import Image

from qa.mapid_lab.android_m03_fixture_visual import FixtureObservation, DISPLAY, LOGICAL, RED


# Pinned stock Sprite_Character section 537119:
# rect = frame * char_width, ((direction - 2) / 2) * char_height; 4x4 atlas.
# RPG directions: 2 south, 4 west, 6 east, 8 north.
DIRECTIONS = (2, 4, 6, 8)
BANDS = ((15, 29), (29, 43), (43, 59))
ORTHOGONAL = ((1, 0), (-1, 0), (0, 1), (0, -1))


def _distance(a, b):
    return abs(a[0]-b[0]) + abs(a[1]-b[1]) + abs(a[2]-b[2])


def _points(sprite):
    p = sprite.load()
    groups = []
    for lo, hi in BANDS:
        content = []
        for y in range(lo, hi):
            for x in range(10, 54):
                c = p[x, y]
                if c[3] != 255 or any(
                    p[x+dx, y+dy][3] != 255 or _distance(c, p[x+dx, y+dy]) > 40 for dx, dy in ORTHOGONAL
                ):
                    continue
                content.append((x-32, y-64, c[:3]))
        if len(content) < 10:
            raise ValueError("insufficient pinned facing sprite samples")
        size = min(len(content), 36)
        groups.append(tuple(content[(i*len(content))//size] for i in range(size)))
    return tuple(groups)


def _valid_view(viewport):
    if type(viewport) is not tuple or len(viewport) != 4 or any(type(x) is not int for x in viewport):
        return False
    l, t, r, b = viewport
    return 0 <= l < r <= 640 and 0 <= t < b <= 320 and r-l >= 250 and b-t >= 180


@dataclass(frozen=True)
class FacingObservation:
    direction: int
    player_xy: tuple
    game_xy: tuple
    confidence: float
    margin: float


class FacingWitness:
    def __init__(self, atlas: bytes):
        if type(atlas) is not bytes or not 1 <= len(atlas) <= RED[3] or sha256(atlas).hexdigest() != RED[1]:
            raise ValueError("wrong pinned Red facing atlas")
        with Image.open(BytesIO(atlas), formats=("PNG",)) as data:
            if data.size != RED[2]:
                raise ValueError("wrong Red atlas dimensions")
            red = data.convert("RGBA")
        self.templates = {
            direction: tuple(_points(red.crop((frame*64, row*64, (frame+1)*64, (row+1)*64)))
                             for frame in range(4))
            for row, direction in enumerate(DIRECTIONS)
        }

    def observe(self, png: bytes, viewport: tuple, fixture: FixtureObservation) -> FacingObservation | None:
        """Accept no direction when colors, anchor, or wrong-row margin are inconclusive."""
        if (type(fixture) is not FixtureObservation or fixture.y != 6 or not 1 <= fixture.x <= 14
                or not _valid_view(viewport) or type(png) is not bytes or not 1 <= len(png) <= 1500000):
            return None
        anchor = fixture.player_xy_in_game_canvas
        if type(anchor) is not tuple or len(anchor) != 2 or any(type(v) is not int for v in anchor):
            return None
        x, y = anchor
        if not (25 <= x < LOGICAL[0]-25 and 55 <= y < LOGICAL[1]):
            return None
        try:
            with Image.open(BytesIO(png), formats=("PNG",)) as im:
                if im.size != DISPLAY:
                    return None
                frame = im.crop(viewport).convert("RGB").resize(LOGICAL, Image.Resampling.NEAREST)
        except (OSError, ValueError, Image.DecompressionBombError):
            return None
        px = frame.load()

        def score(template, dx, dy):
            rates = [
                sum(_distance(px[x+dx+sx, y+dy+sy], color) <= 67 for sx, sy, color in band) / len(band)
                for band in template
            ]
            return (sum(rates)/3, min(rates))

        scored = []
        for direction, templates in self.templates.items():
            # Geometry anchor is supplied separately. Only a +/-3 native pixel
            # color sampling registration; not a search for another avatar.
            best = max(score(template, dx, dy) for template in templates
                       for dx in range(-3,4) for dy in range(-3,4))
            scored.append((best[0], best[1], direction))
        scored.sort(reverse=True)
        quality, weakest, winner = scored[0]
        margin = quality - scored[1][0]
        if quality < .91 or weakest < .80 or margin < .18:
            return None
        return FacingObservation(winner, anchor, (fixture.x, fixture.y), quality, margin)

    def proves_pair(self, first_png, second_png, viewport, first_fixture, second_fixture, expected):
        """Compare two frame reads; the caller must guarantee independent acquisition."""
        if type(expected) is not int or expected not in (6, 8) or first_fixture != second_fixture:
            return False
        a = self.observe(first_png, viewport, first_fixture)
        b = self.observe(second_png, viewport, second_fixture)
        return a is not None and b is not None and a.direction == b.direction == expected
