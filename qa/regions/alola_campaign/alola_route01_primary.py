"""Compose approved Rota 1A / 1B geometry as the candidate primary Map6010.

This module serializes terrain only. The caller must not install it as a
playable campaign map until the separate event and transfer migration passes.
"""
from pathlib import Path
from hashlib import sha256
import json

HERE = Path(__file__).resolve().parent
MAP_ID = 6010
WIDTH, HEIGHT = 68, 65
SPECS = (
    ("alola_route01a_usum_v02.json", "trecho-principal", 26, 1, 1,
     "b585fd0f436146fea3e7aeffc630425d0b47388e7c435d1cf41902afcda1a3a0"),
    ("alola_route01b_usum_v02.json", "arredores", 35, 3, 29,
     "c4cea86a04f4ff074bd4bd23c87962ddbfcebf1ad64f0024fd6aafe2debfc4c1"),
)
# One internal path only, on a neutral strip between the two artwork panels.
# These are absolute 6010 coordinates, not transfers or event coordinates.
JOINT = ((48, 27), (48, 28))
D, G, TREE = 490, 385, 859
PALETTE = {
    "@passages": "fba350b07b115503e7a5854d01a91e465d8a64bea88e2a5a8863ca63db1da12c",
    "@priorities": "573b6c86b6e50f949799793fe35ce164d375be4758b53b42e508fa3e15c5f693",
    "@terrain_tags": "a4bccaa361437546042ada2f95e4ada614c50c60f024f558b5155dd3ba1727e9",
}
OUTSIDE_PNG = "269d26248caa09c44596e0bfcdcd0034f9b39957288461a428875f8c1aca0650"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read_panel(spec):
    filename, kind, height, _, _, digest = spec
    # Git on Windows may check out text with CRLF; pin the canonical LF bytes.
    buf = (HERE / filename).read_bytes().replace(b"\r\n", b"\n")
    require(sha256(buf).hexdigest() == digest, f"approved geometry changed: {kind}")
    panel = json.loads(buf)
    require(panel["project_map_candidate"] == MAP_ID and panel["part"] == kind and
            panel["revision"] == "v02-USUM" and panel["size"] == [64, height],
            "unexpected section metadata")
    layers = panel["layers"]
    require(len(layers) == 3 and all(len(p) == 64 * height for p in layers), "invalid layer sizes")
    require(all(type(t) is int and (t in (0, 48) or 384 <= t < 4400)
                for layer in layers for t in layer), "invalid palette index")
    return layers


def compose():
    planes = [[G] * (WIDTH * HEIGHT), [TREE] * (WIDTH * HEIGHT), [0] * (WIDTH * HEIGHT)]
    used = set()
    for spec in SPECS:
        layers = read_panel(spec)
        _, _, height, ox, oy, _ = spec
        for row in range(height):
            for x in range(64):
                dst = (ox+x, oy+row)
                require(dst not in used, "panels overlap")
                used.add(dst)
                for a, b in zip(planes, layers):
                    a[dst[0]+dst[1]*WIDTH] = b[x+row*64]
    for x, y in JOINT:
        require((x, y) not in used, "join would repaint approved art")
        i = x+y*WIDTH
        planes[0][i], planes[1][i] = D, 0
    return tuple(planes)


def engine_bytes(tileset, palette_png, serialize_map):
    """Produce RPG::Map bytes in memory. Never writes a profile or installs it."""
    name = tileset.attrs["@tileset_name"].decode("ascii")
    require(name == "Outside" or name.endswith("_Outside"), "wrong palette role")
    require(sha256(palette_png).hexdigest() == OUTSIDE_PNG, "wrong Kanto Outside graphics")
    for attr, expected in PALETTE.items():
        require(sha256(tileset.attrs[attr].data).hexdigest() == expected, f"wrong {attr}")
    slot, writer = serialize_map
    require(type(slot) is int and slot > 0, "wrong staged palette slot")
    return writer({"size": [WIDTH, HEIGHT]}, compose(), slot)


def dry_walk_plan(passages, terrains, priorities):
    """Walk both halves and return, without opening an exterior or running events."""
    from collections import deque
    import struct
    axes = {(0, 1): 2, (-1, 0): 4, (1, 0): 6, (0, -1): 8}
    layers = compose()

    def field(table, tile):
        return struct.unpack_from("<H", table, 20+2*tile)[0]

    def dry(x, y):
        if not (0 <= x < WIDTH and 0 <= y < HEIGHT):
            return False
        ids = [p[x+y*WIDTH] for p in layers]
        return all(field(passages, i) & 15 == 0 and
                   field(terrains, i) not in (5, 6, 7, 8, 9) and
                   field(priorities, i) < 3 for i in ids if i)

    def steps(start, end):
        require(dry(*start) and dry(*end), f"walk point off dry terrain: {start}, {end}")
        prev, q = {start: None}, deque([start])
        while q and end not in prev:
            x, y = q.popleft()
            for dx, dy in axes:
                n = (x+dx, y+dy)
                if n not in prev and dry(*n):
                    prev[n] = (x, y)
                    q.append(n)
        require(end in prev, f"no dry path: {start}→{end}")
        points = [end]
        while points[-1] != start:
            points.append(prev[points[-1]])
        return points[::-1]

    # These anchors are for the QA avatar, not migrated story coordinates.
    start = (8, 3)
    north = (18, 1)
    west = (3, 54)
    via = [start, north, (48, 26), *JOINT, (48, 29), (49, 33), west]
    points = [start]
    for a, b in zip(via, via[1:]):
        points.extend(steps(a, b)[1:])
    require(len(points) > 100 and all(p in points for p in JOINT), "both sectors not exercised")
    records = []
    negatives = {north: (8, (18, 0)), west: (4, (2, 54)),
                 (48, 27): (4, (47, 27)), (48, 28): (6, (49, 28))}
    tested = set()
    for a, b in zip(points + points[-2:0:-1], points[1:] + points[-2::-1]):
        if a in negatives and a not in tested:
            direction, cap = negatives[a]
            require(not dry(*cap), f"expected blocked cell at {cap}")
            records.append((0, direction, *a))
            tested.add(a)
        records.append((1, axes[b[0]-a[0], b[1]-a[1]], *b))
    require(tested == set(negatives) and records[-1][2:] == start, "round-trip plan incomplete")
    return records
