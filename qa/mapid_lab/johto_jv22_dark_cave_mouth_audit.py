"""Read-only exact-palette audit for local Dark Cave mouth clues.

A dark-looking graphic is a clue, not a door contract. In particular, a
purely geometric candidate must never be turned into a native transfer.
Only coordinates in the reviewed author maps are examined. No donor
graphics or individual pixel samples are emitted or uploaded.
"""
from collections import defaultdict, deque
from io import BytesIO
import json
from pathlib import Path
import shutil
import sys

from PIL import Image, ImageDraw

from qa.mapid_lab import johto_jv21_dark_cave_ports as ports
from qa.unified_campaign import johto_author_geometry as room
from qa.unified_campaign import johto_author_source as source
from server.ruby_marshal import loads, text

ATLAS = ("Graphics/Tilesets/Caves.png", "Graphics/Tilesets/JohtoCompactExterior.png")


def dark_mouth_clue(sprite):
    def opaque_dark_box(x1, y1, x2, y2):
        p = list(sprite.crop((x1, y1, x2, y2)).getdata())
        return sum(a >= 240 and max(r, g, b) <= 42 for r,g,b,a in p)/len(p)
    # Dark entrance-like rectangle with contrasting shoulders; not flat void,
    # black stamps, or shadow alpha. No role assigned based on pixels alone.
    def contrast_shoulder(x1, x2):
        p = list(sprite.crop((x1, 6, x2, 27)).getdata())
        return sum(a >= 240 and max(r, g, b) >= 65 for r,g,b,a in p)/len(p)
    return (opaque_dark_box(11, 11, 21, 28) >= .55 and
            max(contrast_shoulder(0, 8), contrast_shoulder(24, 32)) >= .25)


def label_dry_components(dry):
    sizes = {}
    todo = set(dry)
    while todo:
        point = todo.pop()
        visited = [point]
        q = deque([point])
        while q:
            x, y = q.popleft()
            for dx, dy in ports.DIR:
                pos = x+dx, y+dy
                if pos in todo:
                    todo.remove(pos)
                    visited.append(pos)
                    q.append(pos)
        sizes.update(dict.fromkeys(visited,len(visited)))
    return sizes


def proofs():
    valid = Image.new("RGBA", (32,32), (120,100,80,255))
    ImageDraw.Draw(valid).rectangle((10,8,22,30),fill=(0,0,0,255))
    shadow = valid.copy()
    ImageDraw.Draw(shadow).rectangle((10,8,22,30),fill=(0,0,0,128))
    for pic,want in ((valid,True),(shadow,False),
                     (Image.new("RGBA",(32,32),(0,0,0,255)),False)):
        ports.need(dark_mouth_clue(pic)==want,"graphic clue filter regression")
    ports.need(label_dry_components({(1,1),(1,2),(2,2),(4,4)})==
               {(1,1):3,(1,2):3,(2,2):3,(4,4):1},"movement cluster regression")


def audit(parts):
    author_geometry = ports.geometry(parts)
    palette = loads(parts[ports.PAL])
    sheets = {}
    for key in ATLAS:
        with Image.open(BytesIO(parts[key])) as img:
            ports.need(img.width==256 and 32<=img.height<=32768,
                       f"unexpected XP atlas format: {key} {img.size}")
            sheets[Path(key).stem] = img.convert("RGBA")
    results = []
    for name,(_,_,src,target,title,index) in ports.PINS.items():
        m = loads(parts[f"Data/Map{src:03}.rxdata"]).attrs
        t = palette[index].attrs
        atlasname = text(t["@tileset_name"])
        img = sheets[atlasname]
        dims,values = ports.table(m["@data"],3)
        w,h,z = dims
        n = w*h
        sig = tuple(zip(*(ports.table(t[k],1)[1] for k in
                  ("@passages","@priorities","@terrain_tags")),strict=True))
        cells = {(i%w,i//w):tuple(values[i+n*l] for l in range(3) if values[i+n*l]) for i in range(n)}
        dry = {p for p,stack in cells.items() if values[p[0]+w*p[1]]
               and stack and all(sig[v]==(0,0,0) for v in stack)}
        sizes = label_dry_components(dry)
        ports.need(len(dry)==author_geometry[src]["dry_cells"],"audit movement criteria diverged")
        top = {p:stack[-1] for p,stack in cells.items() if stack}
        clue_tiles = []
        by_tile = defaultdict(list)
        for tile in sorted(set(top.values())):
            if tile < 384:
                continue
            x,y=((tile-384)%8)*32,((tile-384)//8)*32
            ports.need(y+32<=img.height,"map references unbacked atlas tile")
            if dark_mouth_clue(img.crop((x,y,x+32,y+32))):
                clue_tiles.append(tile)
        for (x,y),tile in top.items():
            if tile not in clue_tiles or not (0<x<w-1 and 0<y<h-1):
                continue
            near = [((p[0]-x,p[1]-y),sizes[p]) for dx,dy in ports.DIR
                    if (p:=(x+dx,y+dy)) in sizes]
            if near:
                by_tile[tile].append([x,y,near])
        counts = {key:len(val) for key,val in by_tile.items()}
        results.append({"preview":target,"source":src,"title":title,
                        "atlas":atlasname,"atlas_dimensions":list(img.size),"common_exact_graphics":counts,
                        "atlas_clue_tiles":clue_tiles,
                        "clues_with_dry_approach":{k:v for k,v in sorted(by_tile.items()) if len(v)<=12},
                        "strict_dry_cells":len(dry),
                        "author_events":author_geometry[src]["events"],
                        "author_transfer_commands":author_geometry[src]["native_transfer_event_commands"],
                        "confirmed_transfer_anchors":0})
    return results


def main(cache):
    proofs()
    keys = [ports.INF,ports.PAL,*ATLAS,*[f"Data/Map{x[2]:03}.rxdata" for x in ports.PINS.values()]]
    reviewed = room.reviewed()
    seven = Path(shutil.which("7z")).resolve(strict=True)
    archive = source.acquire(cache)
    raw = room.sevenzip_reader(seven,archive,[room.ROOT+"/"+key for key in keys])
    parts = room.checked_stream(raw,{k:reviewed[k] for k in keys})
    for r in audit(parts):
        print(json.dumps(r,sort_keys=True),flush=True)
    print("JOHTO_JV22_EXACT_PALETTE_CLUES_OK: 5 maps; 2 PNG digests; 4 controls; no semantic claims; 0 map/event changes.")


if __name__=="__main__":
    main(Path(sys.argv[1]))
