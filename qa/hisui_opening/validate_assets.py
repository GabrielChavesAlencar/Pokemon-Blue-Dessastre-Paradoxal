#!/usr/bin/env python3
"""Fail-closed visual preflight for the Hisui opening; does not write game files."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
import sys
from zlib import crc32


class Invalid(ValueError):
    pass


def require(ok, message):
    if not ok:
        raise Invalid(message)


def pinned(path, hashes):
    if isinstance(hashes, str):
        hashes = [hashes]
    data = path.read_bytes()
    require(hashlib.sha256(data).hexdigest() in hashes, f"{path.name}: SHA-256 mismatch")
    return data


def png_size(data):
    require(data[:8] == b'\x89PNG\r\n\x1a\n', 'invalid PNG signature')
    require(len(data) >= 45 and data[8:16] == b'\0\0\0\rIHDR', 'invalid PNG header')
    require(crc32(data[12:29]) == int.from_bytes(data[29:33], 'big'), 'invalid PNG header CRC')
    require(data[-12:] == b'\0\0\0\0IEND\xaeB`\x82', 'invalid PNG end marker')
    return list(struct.unpack('>II', data[16:24]))


def bounds(tile, w, h):
    return (isinstance(tile, list) and len(tile) == 2
            and all(type(v) is int for v in tile)
            and 0 <= tile[0] < w and 0 <= tile[1] < h)


def inspect_matrix(d, spec):
    require(d.get('size') == spec['size'], 'matrix size mismatch')
    require(type(d.get('tile_px')) is int and d['tile_px'] == 32, 'matrix is not 32px/tile')
    require('map_id' in d and d['map_id'] is None, 'MapID active or state absent')
    require(d.get('functional_transfers') is False, 'transfers active or state absent')
    require(not any(d.get(k) for k in ('portals', 'events', 'spawn', 'transfers')),
            'matrix contains engine binding data')
    w, h = spec['size']
    require(('layers' in d) != ('layers_rle' in d), 'exactly one layer encoding is required')
    out = d.get('layers')
    if 'layers_rle' in d:
        out = []
        for runs in d['layers_rle']:
            q = []
            for value, count in runs:
                require(type(count) is int and 0 < count <= w*h - len(q), 'invalid RLE count')
                require(type(value) is int and 0 <= value <= 65535, 'invalid RLE value')
                q.extend([value] * count)
            out.append(q)
    require(len(out) == 3 and all(len(a) == w*h for a in out), 'invalid layer dimensions')
    require(all(type(v) is int and 0 <= v <= 65535 for a in out for v in a), 'invalid layer value')
    for label, anchor in spec['dry_visual_anchors'].items():
        tile = anchor['tile']
        require(bounds(tile,w,h), f'{label}: visual anchor out of range')
        x,y = tile
        stack = [a[y*w+x] for a in out]
        require(stack == anchor['stack'] and stack[0] not in (0,48) and stack[1:] == [0,0],
                f'{label}: expected clear dry visual stack not found')
    return out


def check(exterior, exterior_png, interior, quarters, hall, spec):
    require(spec.get('scope') == 'static_visual_only' and spec.get('map_ids_confirmed') is False
            and spec.get('functional_transfers') is False, 'manifest must remain visual only')
    es = spec['exterior']
    ed = json.loads(pinned(exterior, es['matrix_sha256']))
    require(ed.get('region') == es['region'], 'wrong exterior region')
    inspect_matrix(ed, es)
    require(png_size(pinned(exterior_png, es['png_sha256']))
            == [n*32 for n in es['size']], 'exterior PNG dimensions mismatch')
    w,h = es['size']
    rx,ry,ex,ey = ed['reference_rect']
    step = ed['geometry_reference_px_per_tile']
    require(step > 0 and math.isclose(ex-rx,w*step) and math.isclose(ey-ry,h*step),
            'nonuniform exterior reference scale')
    markers = ed['markers']
    require(len(markers) == es['marker_count'] and len({m['name'] for m in markers}) == len(markers),
            'marker tally or duplicate name')
    require(all(bounds(m['tile'],w,h) for m in markers), 'marker tile out of range')
    require(set(es['markers_for_review']) <= {m['name'] for m in markers}, 'missing opening marker')
    lid = None if interior.is_dir() else json.loads(pinned(interior, spec['interior_matrix_sha256']))
    for n, path in [(1,quarters),(2,hall)]:
        key = f'I{n:02}'
        ins = spec['interiors'][key]
        if lid is None:
            row = json.loads(pinned(interior / f'{key}.json', ins['archive_matrix_sha256']))
            png_hash, matrix_hash = ins['archive_png_sha256'], row.get('archived_png_sha256')
        else:
            matched = [row for row in lid['renders'] if row.get('id') == n and row.get('sector') is None]
            require(len(matched) == 1, f'{key}: missing or ambiguous render')
            row = matched[0]
            png_hash, matrix_hash = ins['png_sha256'], row.get('sha256_png')
        require(row.get('id') == n and row.get('sector') is None and
                row.get('tileset') == 'Interior general' and matrix_hash == png_hash,
                f'{key}: unexpected tileset or PNG identity')
        inspect_matrix(row, ins)
        require(png_size(pinned(path, png_hash)) == [s*32 for s in ins['size']],
                f'{key}: PNG dimensions mismatch')
    return {
        'status': 'HS00_STATIC_VISUAL_OK', 'asset_bindings': 3, 'layers_checked': 9,
        'exterior_markers_in_bounds': len(markers),
        'dry_visual_anchors': len(es['dry_visual_anchors']) + sum(
            len(s['dry_visual_anchors']) for s in spec['interiors'].values()),
        'map_ids_confirmed': False, 'functional_transfers': False, 'engine_ready': False,
        'engine_tests': 0,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--base', type=Path, default=Path(__file__).resolve().parent.parent,
                   help='Workspace or checkout root with standard asset subpaths')
    for name in ('exterior','exterior-png','interior','quarters','hall','manifest'):
        p.add_argument('--'+name, type=Path)
    p.add_argument('--require-engine-ready', action='store_true')
    a = p.parse_args()
    base = a.base
    try:
        s = json.loads((a.manifest or Path(__file__).with_name('opening_assets.json')).read_text())
        r = check(a.exterior or base/'out/jubi-matrix.json',
                  a.exterior_png or base/'out/jubi-native.png',
                  a.interior or base/'inside-out/Hisui_interiores_Kanto_matrizes_v02.json',
                  a.quarters or base/'inside-out/I01.png', a.hall or base/'inside-out/I02.png', s)
        print(json.dumps(r, sort_keys=True))
        if a.require_engine_ready:
            print('HS00_ENGINE_BLOCKED: no confirmed MapIDs, passability or portals.', file=sys.stderr)
            return 2
        return 0
    except (OSError, ValueError, KeyError, TypeError, IndexError, struct.error) as exc:
        print(f'HS00_STATIC_REJECTED: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
