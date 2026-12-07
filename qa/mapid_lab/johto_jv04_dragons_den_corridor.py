"""JV04: correct a visible cave-wall tile seam in the exact author's Dragon's Den."""
from collections import Counter, deque
from copy import deepcopy
from io import BytesIO
import argparse
import json
import os
from pathlib import Path
import shutil
import struct

from PIL import Image

from johto_jv02_slowpoke_well_floor import (
    ROOT, digest, fetch_exact_author_archive, geometry, loads, need, serialize,
    source, table_values, text,
)

MAP = "Data/Map096.rxdata"
MAP_SHA = "a5cf3292125c423f3239a95d7fdf59c365d27d239283ecee61b1ee87cdf58573"
ATLAS = "Graphics/Tilesets/Caves.png"
ATLAS_SHA = "2adc7757bffe8afdfd67aeb06c3c65dc49a8fc196268884368d43c0fa32ce814"
DELTA = ((1,0),(-1,0),(0,1),(0,-1))


def exact(cache):
    r = geometry.reviewed()
    names = ("Data/MapInfos.rxdata", MAP, "Data/Tilesets.rxdata", ATLAS)
    selected = {n: r[n] for n in names}
    raw = geometry.sevenzip_reader(Path(shutil.which("7z")).resolve(strict=True),
                                  source.acquire(cache, fetch_exact_author_archive),
                                  [geometry.ROOT + "/" + n for n in names])
    return geometry.checked_stream(raw, selected)


def check(parts):
    need((digest(parts[MAP]), digest(parts[ATLAS])) == (MAP_SHA, ATLAS_SHA), "source pins differ")
    entries = json.loads((ROOT / "qa/mapid_lab/johto_lab_candidate.json").read_bytes())["maps"]
    key = [r for r in entries if r["id"] == 1018]
    need(len(key) == 1 and tuple(key[0][k] for k in ("source_id","title","tileset","sha256")) ==
         (96, "Dragon's Den", 22, MAP_SHA), "exact registry identity differs")
    room = loads(parts[MAP])
    name = text(loads(parts["Data/MapInfos.rxdata"])[96].attrs["@name"])
    p = loads(parts["Data/Tilesets.rxdata"])[22]
    need(room.name == "RPG::Map" and room.attrs["@tileset_id"] == 22 and name == "Dragon's Den"
         and p.attrs["@id"] == 22 and text(p.attrs["@tileset_name"]) == "Caves", "not the audited cave")
    (w,h,layers), cells = table_values(room.attrs["@data"].data, 3)
    need(layers == 3, "unknown layer semantics")
    n = w*h
    attrs = room.attrs
    positions = [(e.attrs["@x"],e.attrs["@y"]) for e in attrs["@events"].values()]
    need(all(0 <= x < w and 0 <= y < h for x,y in positions), "unexpected event positions")
    sig = tuple(zip(*(table_values(p.attrs[field].data, 1)[1] for field in
                      ("@passages", "@priorities", "@terrain_tags")), strict=True))
    need(all(0 <= v < len(sig) for v in cells), "tile outside verified behavior table")
    dry = set()
    for y in range(h):
        for x in range(w):
            i=y*w+x
            if cells[i] and all(not t or sig[t] == (0,0,0) for t in cells[i::n]):
                dry.add((x,y))
    group, todo = set(), set(dry)
    while todo:
        root = min(todo)
        comp = {root}
        q = deque([root])
        todo.remove(root)
        while q:
            x,y = q.popleft()
            for dx,dy in DELTA:
                pt=(x+dx,y+dy)
                if pt in todo:
                    todo.remove(pt)
                    comp.add(pt)
                    q.append(pt)
        if len(comp) > len(group):
            group=comp
    need(len(group) >= 20, "no reviewed dry corridor nearby")
    with Image.open(BytesIO(parts[ATLAS])) as im:
        need(im.format=="PNG" and im.width==256 and im.height % 32==0, "Caves atlas shape differs")
        native = im.convert("RGBA")
    atlas={}
    kmax=min(len(sig),384 + native.height//32*8)
    for t,count in Counter(cells).items():
        if not 384 <= t < kmax or count < 2 or sig[t] != (15,0,0):
            continue
        row,col=divmod(t-384,8)
        swatch=native.crop((col*32,row*32,col*32+32,row*32+32)).tobytes()
        if swatch[3::4] == b"\xff"*1024:
            atlas[t] = swatch
    if not atlas:
        return "NO_SAFE_SEAM", {"source":96, "qa_reference":1018, "eligible_opaque_wall_tiles":0,
                                "map_changed":False}
    sides={}
    for t,pix in atlas.items():
        sides[t]=[
            bytes(pix[(y*32+31)*4+c] for y in range(32) for c in range(3)),
            bytes(pix[y*32*4+c] for y in range(32) for c in range(3)),
            bytes(pix[(31*32+x)*4+c] for x in range(32) for c in range(3)),
            bytes(pix[x*4+c] for x in range(32) for c in range(3)),
        ]
    def distance(edgeA,edgeB):
        return sum(abs(a-b) for a,b in zip(edgeA,edgeB,strict=True))
    def tile_difference(a,b):
        old,new=atlas[a],atlas[b]
        tot=sum(abs(i-j) for i,j in zip(old,new,strict=True))
        return tot/(32*32*3), sum(old[i:i+3] != new[i:i+3] for i in range(0,4096,4))
    visual={}
    for a in atlas:
        v=[]
        for b in atlas:
            if a==b:
                continue
            avg,pixels=tile_difference(a,b)
            if 3 <= avg <= 29 and pixels>=100 and sig[a]==sig[b]:
                v.append((b,pixels))
        visual[a]=v
    choices=[]
    for z in range(3):
        for y in range(4,h-4):
            for x in range(4,w-4):
                i=y*w+x
                old=cells[i+z*n]
                if (old not in visual or any(cells[i+k*n] for k in range(z+1,3)) or
                        not any((x+dx,y+dy) in group for dx,dy in DELTA) or
                        any(max(abs(x-ex),abs(y-ey)) <= 3 for ex,ey in positions)):
                    continue
                context=[]
                for d,(dx,dy) in enumerate(DELTA):
                    j=(y+dy)*w+x+dx
                    neighbor=cells[j+z*n]
                    if neighbor in atlas and not any(cells[j+k*n] for k in range(z+1,3)):
                        context.append((d,neighbor))
                if len(context)<2:
                    continue
                base=[distance(sides[old][d],sides[t][d^1]) for d,t in context]
                for new,pixels in visual[old]:
                    # Both observed neighbor seams must stay at least as smooth.
                    # Interior pattern similarity and corridor visibility are independent gates.
                    next_=[distance(sides[new][d],sides[t][d^1]) for d,t in context]
                    gain=sum(base)-sum(next_)
                    if any(a > b for a,b in zip(next_,base,strict=True)) or gain < 600:
                        continue
                    choices.append((-gain,-len(context),y,x,z,old,new,pixels,base,next_))
    stats={"source":96, "qa_reference":1018, "source_map_sha256":MAP_SHA, "native_sheet_sha256":ATLAS_SHA,
           "dimensions":[w,h],"largest_dry_component":len(group),"eligible_opaque_wall_tiles":len(atlas),
           "candidate_options":len(choices),"game_run":False,"installer_changed":False,"files_exported":0}
    if not choices:
        return "NO_SAFE_SEAM", dict(stats,map_changed=False)
    gain,_,y,x,z,old,new,pixels,baseline,improved=min(choices)
    i=y*w+x+z*n
    tiles=list(cells);tiles[i]=new
    proposed=deepcopy(room)
    proposed.attrs["@data"].data=struct.pack("<5I",3,w,h,layers,len(tiles))+struct.pack(f"<{len(tiles)}H",*tiles)
    encoded=serialize(proposed)
    decoded=loads(encoded)
    shape,after=table_values(decoded.attrs["@data"].data,3)
    need(shape==(w,h,layers) and digest(encoded)!=MAP_SHA and
         [j for j,(a,b) in enumerate(zip(cells,after,strict=True)) if a!=b]==[i] and
         all(sig[a]==sig[b] for a,b in zip(cells,after,strict=True)) and
         all(decoded.attrs[k]==v for k,v in attrs.items() if k!="@data"),"proposal changed behavior or metadata")
    return "VISUAL_SOURCE_OK",dict(stats,edited_in_memory=True,cell=[x,y,z],old_tile=old,new_tile=new,
                                   before_edge_error=baseline,after_edge_error=improved,edge_error_drop=-gain,
                                   contact_behavior=list(sig[old]),different_pixels=pixels,
                                   maps_registered=0,events_changed=0,candidate_sha256=digest(encoded),
                                   rendered_pair_sha256=digest(atlas[old]+atlas[new]))


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--cache",type=Path,required=True)
    cache=cli.parse_args().cache.resolve(strict=True)
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    need(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and
         os.getenv("RUNNER_OS")=="Linux" and os.getenv("GITHUB_REPOSITORY")==
         "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
         os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-johto-jv04-dragons-den-corridor" and
         cache.is_relative_to(tmp) and cache!=tmp and not any(cache.iterdir()),"isolated Linux runner only")
    verdict,result=check(exact(cache))
    print("JOHTO_JV04_DRAGONS_DEN_"+verdict+" "+json.dumps(result,sort_keys=True),flush=True)
