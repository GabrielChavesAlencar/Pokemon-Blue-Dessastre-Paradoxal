"""Check already-approved stock walking art only. Never bind, copy or edit images."""
import argparse
import hashlib
from pathlib import Path
import struct
import subprocess
import zlib

DONOR = "ff6091b23603b3298ad72a7584b02a51e1d01c0e"
STOCK = {
    "calem": ("Graphics/Characters/trainer_YOUNGSTER.png", "b82d94b70c283d6ec0d64e23a302df57652b23ce", 3188, 128, 192),
    "serena": ("Graphics/Characters/NPC_FRLG_Lass.png", "7edcf29025f696a979eaf49e446ac29dfca8787f", 7570, 256, 256),
}
SIGNATURE = b"\x89PNG\r\n\x1a\n"


def require(ok, note):
    if not ok:
        raise ValueError(note)


def paeth(a, b, c):
    p = a + b - c
    return min((abs(p - x), i, x) for i, x in enumerate((a,b,c)))[2]


def rgba_rows(raw, width, height):
    require(raw.startswith(SIGNATURE), "invalid PNG")
    pos, pieces, first = 8, [], True
    while pos+12 <= len(raw):
        n = int.from_bytes(raw[pos:pos+4],"big")
        tag = raw[pos+4:pos+8]
        body = raw[pos+8:pos+8+n]
        end = pos+n+12
        require(end <= len(raw) and zlib.crc32(tag+body) == int.from_bytes(raw[end-4:end],"big"),
                "unexpected PNG chunk")
        if first:
            require(tag == b"IHDR" and struct.unpack(">IIBBBBB",body) == (width,height,8,6,0,0,0),
                    "expected exact stock non-interlaced RGBA")
            first = False
        if tag == b"IDAT":
            pieces.append(body)
        if tag == b"IEND":
            require(n == 0 and end == len(raw), "unexpected PNG end")
            break
        pos = end
    else:
        raise ValueError("missing PNG end")
    stride = width*4
    inflater = zlib.decompressobj()
    pixels = inflater.decompress(b"".join(pieces), (stride+1)*height+1)
    require(len(pixels) == (stride+1)*height and inflater.eof and not inflater.unused_data,
            "wrong PNG raster length")
    scan = bytearray(stride)
    rows = []
    for y in range(height):
        k = y*(stride+1)
        filt = pixels[k]
        require(filt < 5,"unknown PNG row filter")
        out = bytearray(stride)
        for i, value in enumerate(pixels[k+1:k+stride+1]):
            left = out[i-4] if i>=4 else 0
            upper_left = scan[i-4] if i>=4 else 0
            predict = (0,left,scan[i],(left+scan[i])//2,paeth(left,scan[i],upper_left))[filt]
            out[i] = (value+predict)&255
        rows.append(bytes(out))
        scan = out
    return rows


def audit_png(raw, width, height):
    rows = rgba_rows(raw, width, height)
    require(width%4 == height%4 == 0, "wrong size for RPG Maker XP grid")
    fw, fh = width//4, height//4
    face = []
    for direction in range(4):
        frames = [b"".join(row[x*fw*4:(x+1)*fw*4] for row in rows[direction*fh:(direction+1)*fh])
                  for x in range(4)]
        alphas = [image[3::4] for image in frames]
        require(all(any(a) and 0 in a for a in alphas) and len(set(alphas)) >= 2,
                "missing body, transparency or walking animation")
        face.append(frames[0])
    require(len(set(face)) == 4,"missing directional poses")
    return (4,4,fw,fh)


def read_role(donor, role, kind, *, approved_exact_present):
    require(kind == "walking" and approved_exact_present is False, "fallback is for missing walking art only")
    require(role in STOCK,"unknown role")
    rel, blob, size, width, height = STOCK[role]
    candidate = donor / rel
    for path in (donor, donor/"Graphics", donor/"Graphics/Characters", candidate):
        require(not path.is_symlink(), "stock path redirects")
    require(candidate.is_file() and candidate.stat().st_size == size, "unexpected stock length")
    raw = candidate.read_bytes()
    require(hashlib.sha1(f"blob {size}\0".encode()+raw).hexdigest() == blob,"stock blob drift")
    return audit_png(raw, width, height), hashlib.sha256(raw).hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("donor",type=Path)
    donor = ap.parse_args().donor
    head = subprocess.check_output(["git","-C",str(donor),"rev-parse","HEAD"],text=True).strip()
    require(head == DONOR,"wrong stock checkout")
    for role in sorted(STOCK):
        grid, digest = read_role(donor, role, "walking", approved_exact_present=False)
        print(f"KALOS_WALK_QA role={role} grid={grid[0]}x{grid[1]} frame={grid[2]}x{grid[3]} sha256={digest}")
        for kind, exact in (("battle_back",False),("battle_front",False),("walking",True)):
            try:
                read_role(donor, role, kind, approved_exact_present=exact)
            except ValueError as e:
                require(str(e) == "fallback is for missing walking art only", "wrong refusal")
            else:
                raise ValueError("accepted fallback outside its scope")
    print("KALOS_K09_WALK_FALLBACK_QA_OK stock=2 rows=4 frames_per_row=4 wrong_kind_denied=1 exact_wins=1 bound=0 back_ready=0")


if __name__ == "__main__":
    main()
