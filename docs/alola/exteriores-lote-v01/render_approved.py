"""Render the exact Alola exterior previews from audited Kanto assets.

This is a documentation renderer only: no project files or saves are written.
The only output is a PNG in the directory passed on the command line.
"""
import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image

OUTSIDE = '269d26248caa09c44596e0bfcdcd0034f9b39957288461a428875f8c1aca0650'
SEA = 'abedadfe35d9d8bea6b3f46a076297c9b42ebd5a68fcc28703b13397d3478da0'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def render(matrix, outside, sea, out_dir):
    data = json.loads(matrix.read_text(encoding='utf-8'))
    width, height = data['size']
    layers = data['layers']
    if not (data['tile_px'] == 32 and len(layers) == 3 and
            all(len(layer) == width*height for layer in layers) and
            data['functional_transfers'] is False and
            data['tileset_sha256'] == OUTSIDE):
        raise ValueError(f'Invalid preview matrix: {matrix}')
    if sha(outside) != OUTSIDE or sha(sea) != SEA:
        raise ValueError('Use the audited Kanto Outside.png and Sea.png assets.')
    atlas = Image.open(outside).convert('RGBA')
    sea_atlas = Image.open(sea).convert('RGBA')
    water = Image.new('RGBA', (32, 32))
    for i, n in enumerate((27, 28, 33, 34)):
        k = n - 1
        x, y = k % 6 * 16, k // 6 * 16
        water.paste(sea_atlas.crop((x, y, x+16, y+16)), (i % 2 * 16, i // 2 * 16))
    cache = {48: water}
    preview = Image.new('RGBA', (width*32, height*32),
                        '#15352d' if data['map_id'] == 6067 else '#14382e')
    for layer in layers:
        for i, n in enumerate(layer):
            if n == 0:
                continue
            if n not in cache:
                k = n - 384
                x, y = k % 8 * 32, k // 8 * 32
                if k < 0 or x + 32 > atlas.width or y + 32 > atlas.height:
                    raise ValueError(f'Invalid tile ID: {n}')
                cache[n] = atlas.crop((x, y, x+32, y+32))
            preview.alpha_composite(cache[n], (i % width * 32, i // width * 32))
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f'{matrix.stem}.png'
    preview.convert('RGB').save(out, optimize=True)
    return out, sha(out) == data['clean_sha256']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('matrix', type=Path)
    parser.add_argument('outside', type=Path)
    parser.add_argument('sea', type=Path)
    parser.add_argument('output_dir', type=Path)
    args = parser.parse_args()
    out, exact = render(args.matrix, args.outside, args.sea, args.output_dir)
    print(f'{out}: {"SHA-256 identical" if exact else "PNG encoding differs; compare decoded pixels"}')


if __name__ == '__main__':
    main()
