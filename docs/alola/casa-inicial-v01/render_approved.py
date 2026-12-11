"""Rebuild Casa inicial v01 only from its matrix and pinned Kanto atlas."""
import argparse
import json
from hashlib import sha256
from pathlib import Path
from PIL import Image

def render(matrix, source, destination):
    m=json.loads(matrix.read_text(encoding='utf-8'))
    assert (m['map_id'],m['size'],m['tile_px'])==(6027,[22,16],32)
    assert m['functional_transfers'] is False and not m['collisions_validated_in_engine']
    assert sha256(source.read_bytes()).hexdigest()==m['tileset_sha256']=='4676b506cd3b59014056e99ed8517cc9116a28a8c15f0728a4a0a8eeabedc440'
    w,h=m['size']
    assert len(m['layers'])==3 and all(len(l)==w*h for l in m['layers'])
    atlas=Image.open(source).convert('RGBA')
    out=Image.new('RGBA',(w*32,h*32),'#151a20')
    cache={}
    for layer in m['layers']:
        for i,n in enumerate(layer):
            if not n:continue
            if n not in cache:
                k=n-384
                x,y=k%8*32,k//8*32
                assert k>=0 and y+32<=atlas.height
                cache[n]=atlas.crop((x,y,x+32,y+32))
            out.alpha_composite(cache[n],(i%w*32,i//w*32))
    out.convert('RGB').save(destination,optimize=True)
    return sha256(destination.read_bytes()).hexdigest()==m['clean_sha256']

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for x in ('matrix','atlas','output'):
        parser.add_argument(x,type=Path)
    args=parser.parse_args()
    print('PNG SHA-256 identical:',render(args.matrix,args.atlas,args.output))
