"""Render the exact approved Hano Grand Resort exterior exterior matrix from the existing project assets.

Requires Pillow, the audited Kanto FRLG Outside.png and Sea.png.
Does not modify game directories, collision data, events, or save files.
"""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

from PIL import Image


def render(matrix, outside, sea):
    doc = json.loads(matrix.read_text(encoding="utf-8"))
    w, h = doc["size"]
    assert (doc["map_id"], w, h, doc["tile_px"]) == (6054, 60, 55, 32)
    assert doc["functional_transfers"] is False
    assert len(doc["layers"]) == 3 and all(len(layer) == w * h for layer in doc["layers"])
    assert sha256(outside.read_bytes()).hexdigest() == doc["tileset_sha256"]
    assert sha256(sea.read_bytes()).hexdigest() == "abedadfe35d9d8bea6b3f46a076297c9b42ebd5a68fcc28703b13397d3478da0"
    atlas = Image.open(outside).convert("RGBA")
    sea = Image.open(sea).convert("RGBA")
    water = Image.new("RGBA", (32, 32))
    for i, n in enumerate((27, 28, 33, 34)):
        s = n - 1
        x, y = 16 * (s % 6), 16 * (s // 6)
        water.paste(sea.crop((x, y, x + 16, y + 16)), (i % 2 * 16, i // 2 * 16))
    cache = {48: water}
    out = Image.new("RGBA", (w * 32, h * 32), "#15352d")
    for layer in doc["layers"]:
        for i, n in enumerate(layer):
            if not n:
                continue
            if n not in cache:
                assert n >= 384
                s = n - 384
                x, y = 32 * (s % 8), 32 * (s // 8)
                assert y + 32 <= atlas.height
                cache[n] = atlas.crop((x, y, x + 32, y + 32))
                assert cache[n].getbbox()
            out.alpha_composite(cache[n], (i % w * 32, i // w * 32))
    png = BytesIO()
    out.convert("RGB").save(png, format="PNG", optimize=True)
    return png.getvalue()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for field in ("matrix", "outside", "sea", "output"):
        parser.add_argument(field, type=Path)
    args = parser.parse_args()
    assert args.output.suffix.lower() == ".png"
    args.output.write_bytes(render(args.matrix, args.outside, args.sea))










