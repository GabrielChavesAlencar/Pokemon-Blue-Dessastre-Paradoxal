"""Original QA pixel art, not the retail sprite. No live game writes."""
from hashlib import sha256
from pathlib import Path
from struct import pack, unpack_from
from sys import argv
import zlib

NAME = "XTRANSCEIVER"
SIDE = 48
# An original horizontal charcoal-and-cyan communicator, authored on a
# 24-unit grid. Its outline, controls and diagonal display are not traced.
PALETTE = {
    "o": (20, 26, 38, 255), "r": (39, 49, 64, 255), "b": (61, 78, 98, 255),
    "d": (28, 58, 84, 255), "c": (51, 149, 197, 255), "h": (106, 202, 224, 255),
    "l": (180, 235, 230, 255), "g": (101, 113, 131, 255), "k": (12, 22, 34, 255),
    "s": (48, 128, 166, 255),
}

def grid():
    pix = [[(0,0,0,0) for _ in range(24)] for _ in range(24)]
    def color(x,y,c):
        assert 0 <= x < 24 and 0 <= y < 24
        pix[y][x] = PALETTE[c]
    def box(x0,y0,x1,y1,c):
        for y in range(y0,y1+1):
            for x in range(x0,x1+1):
                color(x,y,c)
    # Stepped corners, upper edge, dark lower lip and right-side depth.
    box(4,5,19,18,"o")
    box(3,6,20,17,"o")
    box(2,7,21,16,"o")
    box(4,6,19,16,"r")
    box(3,8,20,15,"r")
    box(4,6,17,6,"b")
    box(5,17,18,17,"d")
    box(20,9,20,14,"d")
    box(7,7,16,15,"k")
    box(8,8,15,14,"s")
    box(8,8,15,8,"h")
    box(8,9,8,14,"c")
    box(9,14,15,14,"d")
    for x,y in ((9,12),(10,11),(11,10),(12,9),(10,12),(11,11),(12,10),(13,9)):
        color(x,y,"c")
    for x,y in ((11,9),(12,9),(13,9),(14,9)):
        color(x,y,"h")
    for x,y in ((5,9),(4,10),(5,10),(6,10),(5,11)):
        color(x,y,"g")
    color(5,10,"b")
    box(4,14,5,14,"d")
    box(18,8,19,9,"k")
    color(18,8,"h")
    color(19,9,"c")
    color(18,12,"b")
    color(19,13,"c")
    color(18,15,"b")
    color(6,16,"c")
    color(17,16,"c")
    return pix

def png():
    signature = b"\x89PNG\r\n\x1a\n"
    def chunk(kind,payload):
        return pack(">I",len(payload))+kind+payload+pack(">I",zlib.crc32(kind+payload))
    rgba = []
    for row in grid():
        line = b"\0"+b"".join(bytes(pixel)*2 for pixel in row)
        rgba.extend((line,line))
    return signature+chunk(b"IHDR",pack(">IIBBBBB",SIDE,SIDE,8,6,0,0,0))+chunk(b"IDAT",zlib.compress(b"".join(rgba),9))+chunk(b"IEND",b"")

def verify(blob):
    assert blob.startswith(b"\x89PNG\r\n\x1a\n") and len(blob)<1000
    pos,chunks=8,[]
    while pos<len(blob):
        n=unpack_from(">I",blob,pos)[0]; tag=blob[pos+4:pos+8]
        payload=blob[pos+8:pos+8+n]
        assert unpack_from(">I",blob,pos+8+n)[0]==zlib.crc32(tag+payload)
        chunks.append((tag,payload)); pos+=12+n
    assert pos==len(blob) and [c[0] for c in chunks]==[b"IHDR",b"IDAT",b"IEND"]
    assert unpack_from(">IIBBBBB",chunks[0][1])==(SIDE,SIDE,8,6,0,0,0)
    raw=zlib.decompress(chunks[1][1]); assert len(raw)==SIDE*(SIDE*4+1)
    dots={}
    for y in range(SIDE):
        i=y*(SIDE*4+1); assert raw[i]==0
        for x in range(SIDE):
            v=tuple(raw[i+1+x*4:i+5+x*4])
            assert v in PALETTE.values() or v==(0,0,0,0)
            if v[3]: dots[(x,y)]=v
    bounds=tuple(f(k[j] for k in dots) for j in (0,1) for f in (min,max))
    assert bounds==(4,43,10,37)
    assert len(dots)>700 and len(set(dots.values()))>=8
    return bounds,len(dots)

if __name__=="__main__":
    root=Path(argv[1]).resolve(strict=True)
    assert root.name.startswith("unova-icon-"), "expected isolated temporary directory"
    assert not any(root.iterdir()), "expected empty scratch"
    blob=png()
    assert blob==png()
    bounds,pixels=verify(blob)
    path=root/f"{NAME}.png"
    with path.open("xb") as f: f.write(blob)
    assert path.read_bytes()==blob
    print("UNOVA_XTRANSCEIVER_ORIGINAL_ICON_OK sha256="+sha256(blob).hexdigest()+f" size={len(blob)} bounds={bounds} opaque={pixels} native_game=0 installed=0")
