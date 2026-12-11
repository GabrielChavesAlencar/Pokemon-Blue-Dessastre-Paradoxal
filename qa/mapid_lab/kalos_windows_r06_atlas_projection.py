"""Stage a disposable R06 art grid from exact masters; never derive passability from art."""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

from PIL import Image

from kalos_windows_r06_cross_approval import DIMS, PAIRS, floors, read_json, require

ART = {
    5022: ('recuperados/ext-a/camphrier-v1.png', 24, '9ca31dbe20615f421986d8f70ad845f90b5abbc8437d486aab6144db3d46b84b'),
    5106: ('recuperados/ext-a/parfum-v1.png', 18, 'a181155ddb88420e9313b1aec652807facf1b6f4312c61142370b3c037213d90'),
    5110: ('rgb/r05-v3.png', 32, '4be07cf33bba664d5c821ca816bc37a4219cb76a59b4cef7cf305afaf4f2bc28'),
    5111: ('rgb/r06-v1.png', 32, '403be6db8f4bfea11a9ad3f431a2f28d0fa816c5ca39b8e7943dee0178596c30'),
    5112: ('rgb/r07-v3-leste.png', 32, '4e91e51574762636d6fbcafd533504fc706e39c57aa44fb0d60f2d1dab1c5935'),
    5139: ('recuperados/quarto/shabboneau-v1-mestre.png', 32, '4de02368372719c7e825d852ea43bce4b192c653077cf7bd6e4cca5b023239b5'),
}
TILE = 32
COLUMNS = 8
RESAMPLE = Image.Resampling.NEAREST

def digest(raw):
    return sha256(raw).hexdigest()

def projection(mid, path, unit, known_sha, dry, out, *, shape=None):
    width, height = DIMS[mid] if shape is None else shape
    require(digest(path.read_bytes()) == known_sha, f'wrong master {mid}')
    with Image.open(path) as png:
        require(png.size == (width * unit, height * unit), f'wrong author grid {mid}')
        original = png.convert('RGBA')
    require(dry and all(0 <= x < width and 0 <= y < height for x, y in dry),
            f'invalid independent dry witnesses {mid}')
    tiles, rows, observed_roles = {}, [], defaultdict(set)
    for y in range(height):
        row = []
        for x in range(width):
            region = original.crop((x * unit, y * unit, (x + 1) * unit, (y + 1) * unit))
            raw = region.resize((TILE, TILE), RESAMPLE).tobytes()
            role = 'known_dry' if (x, y) in dry else 'not_attested_dry'
            observed_roles[raw].add(role)
            row.append(tiles.setdefault((raw, role), len(tiles)))
        rows.append(row)
    require(max(max(r) for r in rows) + 384 < 32767, f'RGSS tile number overflow {mid}')
    per_page = COLUMNS * (4096 // TILE)
    # Pages here are a staging representation, not a claim the game renders paged tilesets.
    pages = []
    ordered = list(tiles)
    for i in range(0, len(ordered), per_page):
        part = ordered[i:i + per_page]
        atlas = Image.new('RGBA', (TILE * COLUMNS, TILE * ((len(part) + COLUMNS - 1) // COLUMNS)))
        for j, (rgba, role) in enumerate(part):
            atlas.paste(Image.frombytes('RGBA', (TILE, TILE), rgba),
                        (TILE * (j % COLUMNS), TILE * (j // COLUMNS)))
        name = f'{mid}-{i // per_page}.png'
        atlas.save(out / name)
        with Image.open(out / name) as saved:
            pages.append(saved.convert('RGBA'))
    rebuilt = Image.new('RGBA', original.size)
    for y, row in enumerate(rows):
        for x, index in enumerate(row):
            page, i = divmod(index, per_page)
            x0, y0 = TILE * (i % COLUMNS), TILE * (i // COLUMNS)
            tile = pages[page].crop((x0, y0, x0 + TILE, y0 + TILE))
            require(tile.tobytes() == ordered[index][0] and
                    (ordered[index][1] == 'known_dry') == ((x, y) in dry),
                    f'atlas readback or dry role mismatch {mid}')
            rebuilt.paste(tile.resize((unit, unit), RESAMPLE), (x * unit, y * unit))
    require(rebuilt.tobytes() == original.tobytes(), f'approved pixels did not round trip {mid}')
    table = {'map_id': mid, 'rows': rows, 'roles': [r for _, r in ordered]}
    (out / f'{mid}-grid.json').write_text(json.dumps(table, separators=(',', ':')), encoding='utf-8')
    ideal_h = TILE * ((len(tiles) + COLUMNS - 1) // COLUMNS)
    return dict(map_id=mid, approved_tile_px=unit, size=[width, height], tiles=len(tiles),
                atlas_height_8_columns=ideal_h, staged_pages=len(pages), dry=len(dry),
                shared_pixel_roles=sum(len(v) > 1 for v in observed_roles.values()),
                rgb_roundtrip=True, master_sha256=known_sha)

def main(out):
    require(out.is_dir() and not list(out.iterdir()), 'stage must be new and empty')
    archive = Path('kalos-approved-archive/docs/mapas-aprovados/kalos')
    draft = read_json(Path.cwd())
    dry = floors(draft)
    for (a, b), (p, q) in PAIRS.items():
        require(set(p[1:]) <= dry[a] and set(q[1:]) <= dry[b], 'owner dry portal changed')
    rows = [projection(mid, archive / ref, unit, stamp, dry[mid], out)
            for mid, (ref, unit, stamp) in ART.items()]
    print('MAPID_WINDOWS_KALOS_R06_ATLAS_STAGE_OK ' + json.dumps({
        'maps': rows, 'pairs': len(PAIRS), 'better_than_legacy_preview': False,
        'runtime_uses_staged_pages': False, 'rxdata_written': 0,
        'compiled': False, 'installed': False
    }, sort_keys=True))

if __name__ == '__main__':
    main(Path(sys.argv[1]))
