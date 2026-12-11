"""Render an archived Alola interior preview. Never modifies a game or save."""
from io import BytesIO
from hashlib import sha256
from pathlib import Path
from PIL import Image
import argparse
import json

def render(matrix: Path, atlas_dir: Path, output_dir: Path):
    m=json.loads(matrix.read_text(encoding='utf-8'))
    if m['functional_transfers'] or m['runtime_validated']:
        raise ValueError('Not a visual-only interior matrix')
    cache={}
    output_dir.mkdir(parents=True,exist_ok=True)
    for p in m['sectors']:
        name=p['atlas'];expected=p['atlas_sha256']
        if Path(name).name!=name or Path(p['png']).name!=p['png']:
            raise ValueError('Unsafe asset name')
        if name not in cache:
            raw=(atlas_dir/(name+'.png')).read_bytes()
            if sha256(raw).hexdigest()!=expected:
                raise ValueError(f'Atlas SHA-256 mismatch: {name}')
            cache[name]=(Image.open(BytesIO(raw)).convert('RGBA'),expected,{})
        atlas,hsh,tiles=cache[name]
        if hsh!=expected:raise ValueError('Inconsistent atlas identity')
        w,h=p['size']
        layers=p['layers']
        if p['tile_px']!=32 or len(layers)!=3 or any(len(l)!=w*h for l in layers):
            raise ValueError('Malformed matrix')
        out=Image.new('RGBA',(w*32,h*32),'#14191e')
        for layer in layers:
            for i,t in enumerate(layer):
                if not t:continue
                if t not in tiles:
                    n=t-384;x=(n%8)*32;y=(n//8)*32
                    if n<0 or y+32>atlas.height:raise ValueError(f'Invalid tile {t}')
                    tiles[t]=atlas.crop((x,y,x+32,y+32))
                out.alpha_composite(tiles[t],((i%w)*32,(i//w)*32))
        dst=output_dir/p['png']
        out.convert('RGB').save(dst,optimize=True)
        print(dst.name,'sha-match' if sha256(dst.read_bytes()).hexdigest()==p['png_sha256'] else 'PNG encoding differs; compare decoded pixels')

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for item in ('matrix','atlas_dir','output_dir'):ap.add_argument(item,type=Path)
    a=ap.parse_args()
    render(a.matrix,a.atlas_dir,a.output_dir)
