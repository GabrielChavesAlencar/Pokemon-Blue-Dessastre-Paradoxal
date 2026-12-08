"""Detached Cliff Edge Gate geometry draft. No map ID, map file, actor or portal.

HGSS source (pret/pokeheartgold 1bb969ba) models a cave with reciprocal
Cianwood east approach, Route 47 southwest approach and two N-S workers.
Layout below is new project art direction, NOT the original geometry and
NOT a proposed edit to Map1017. The existing Johto Caves palette is read
from its authenticated original author source; no new media is written.
"""
from collections import Counter, deque
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import shutil
import struct
import sys

from PIL import Image
from qa.unified_campaign import johto_author_geometry as geometry
from qa.unified_campaign import johto_author_source as source
from server.ruby_marshal import loads, text

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/regions"))
from stage import serialize

TOWN, ART = "Data/Map095.rxdata", "Graphics/Tilesets/Caves.png"
FILES = ("Data/MapInfos.rxdata", "Data/Tilesets.rxdata", TOWN, ART)
SOURCE_SHA = "1a0dd95fbb2d099b8fc2255ef8d00eb14cc38ac08fedba6d7d5e8536e169d88e"
ART_SHA = "2adc7757bffe8afdfd67aeb06c3c65dc49a8fc196268884368d43c0fa32ce814"
W, H = 36, 32
EAST, SOUTH = (33, 11), (8, 29)  # symbolic private draft arrival tiles, not warps
WORKERS = {(19, 10), (19, 11)}
DIR4 = ((1,0), (-1,0), (0,1), (0,-1))


def need(ok, message):
    if not ok:
        raise ValueError(message)


def rect(x0, x1, y0, y1):
    return {(x, y) for y in range(y0, y1+1) for x in range(x0, x1+1)}


def floorplan():
    # East gallery, narrow two-lane throat, west gallery, southwest elbow
    # and return bay. Rock-cut notches break up rectangular room edges.
    east = rect(23, 33, 7, 14) - {(23,7),(33,7),(23,14),(33,14)}
    throat = rect(15, 25, 10, 11)
    west = rect(7, 17, 8, 16) - {(7,8),(17,8),(7,16),(17,16)}
    elbow = rect(8, 12, 15, 26) - {(12,26)}
    south = rect(5, 17, 24, 29) - {(5,24),(17,24),(5,29),(17,29)}
    return east | throat | west | elbow | south


def walk(valid, start):
    if start not in valid:
        return {}
    distances = {start: 0}
    work = deque([start])
    while work:
        x, y = work.popleft()
        for dx, dy in DIR4:
            new = (x+dx, y+dy)
            if new in valid and new not in distances:
                distances[new] = distances[(x,y)] + 1
                work.append(new)
    return distances


def structural(dry):
    need(WORKERS <= dry and EAST in dry and SOUTH in dry, "required draft marker isn't on dry floor")
    need(all(0 < x < W-1 and 0 < y < H-1 for x,y in dry), "unsealed draft border")
    need({(x,y) for x,y in dry if x==19}==WORKERS, "throat has an alternate lane")
    full = walk(dry, EAST)
    reverse = walk(dry, SOUTH)
    need(len(full)==len(reverse)==len(dry) and full[SOUTH]==reverse[EAST], "open plan is asymmetric/orphaned")
    closed = dry - WORKERS
    east, south = set(walk(closed, EAST)), set(walk(closed, SOUTH))
    need(not east & south and east | south == closed and min(len(east),len(south))>60,
         "closed pair did not make exactly two substantial dry approach wings")
    need({(32,11),(31,11),(20,10),(20,11)} <= east and
         {(8,28),(8,27),(18,10),(18,11)} <= south, "closed approach cannot turn back safely")
    need(all(SOUTH in walk(dry-{w}, EAST) for w in WORKERS),
         "negative control: either single blocker should leave a traversable second lane")
    return (len(dry), len(east), len(south), full[SOUTH])


def fixture_controls():
    good=floorplan()
    structural(good)
    for bad in (good-{EAST}, good|{(35,11)}, good|{(19,12)}, good-{(20,10),(20,11)}):
        try:
            structural(bad)
        except ValueError:
            pass
        else:
            raise AssertionError("unsafe synthetic draft reached source geometry")


def table(blob):
    d,w,h,z,n=struct.unpack_from("<5I",blob.data)
    need(0<w<=65536 and 0<h<=512 and 0<z<=3 and n==w*h*z and len(blob.data)==20+2*n,
         "invalid exact palette/map table")
    return (d,w,h,z),struct.unpack_from(f"<{n}H",blob.data,20)


def verified_chips(data, native, pal):
    sig=tuple(zip(*(table(pal[k])[1] for k in ("@passages","@priorities","@terrain_tags")),strict=True))
    (dim,w,h,z),v=table(native["@data"])
    need(dim==3 and z==3 and max(v)<len(sig), "unknown source tile or layer")
    n=w*h
    tiles=Counter()
    # Never select unused chips, event assets, or external autotile graphics.
    for i in range(n):
        stack=tuple(k for k in v[i::n] if k)
        if stack and stack[-1]>=384:
            tiles[stack[-1]]+=1
    with Image.open(BytesIO(data)) as img:
        need(img.format=="PNG" and img.width==256 and 32<=img.height<=32768 and img.height%32==0,
             "unexpected exact authored cave atlas")
        rgba=img.convert("RGBA")
        def count(chip):
            row,col=divmod(chip-384,8)
            need(row*32<rgba.height,"native map references an unbacked tile")
            return rgba.crop((col*32,row*32,(col+1)*32,(row+1)*32)).getchannel("A").tobytes().count(255)
        grounds=sorted((t for t in tiles if sig[t]==(0,0,0) and count(t)==1024),key=lambda t:(-tiles[t],t))
        walls=sorted((t for t in tiles if sig[t]==(15,0,0) and count(t)==1024),key=lambda t:(-tiles[t],t))
        need(grounds and walls, "no authenticated opaque ordinary floor/full-wall pair, keep the draft dormant")
        need(rgba.width==256, "invalid exact tile stride")
        return grounds[0],walls[0],sig, len(grounds), len(walls)


def verify(cache):
    fixture_controls()
    archive=source.acquire(cache)
    reader=geometry.sevenzip_reader(Path(shutil.which("7z")).resolve(strict=True),archive,
                                    [geometry.ROOT+"/"+n for n in FILES])
    manifests=geometry.reviewed()
    parts=geometry.checked_stream(reader,{p:manifests[p] for p in FILES})
    before={n:sha256(v).hexdigest() for n,v in parts.items()}
    need(before[TOWN]==SOURCE_SHA and before[ART]==ART_SHA, "different authored map or cave atlas")
    index, palettes=loads(parts[FILES[0]]),loads(parts[FILES[1]])
    ref=loads(parts[TOWN])
    catalog=json.loads((ROOT/"qa/mapid_lab/johto_lab_candidate.json").read_bytes())["maps"]
    row=[r for r in catalog if r["source_id"]==95]
    need(len(row)==1 and (row[0]["id"],row[0]["title"],row[0]["sha256"])==(1017,"Cliff Edge Gate",SOURCE_SHA)
         and text(index[95].attrs["@name"])=="Cliff Edge Gate" and ref.attrs["@tileset_id"]==22
         and not ref.attrs["@events"] and not ref.attrs["@encounter_list"], "wrong sealed donor identity")
    pal=palettes[22].attrs
    need(pal["@id"]==22 and text(pal["@tileset_name"])=="Caves", "wrong native cave palette")
    floor, wall, sig, floor_choices, wall_choices=verified_chips(parts[ART],ref.attrs,pal)
    dry=floorplan()
    open_count,east_count,south_count,steps=structural(dry)
    draft=deepcopy(ref)
    draft.attrs["@width"],draft.attrs["@height"]=W,H
    draft.attrs["@autoplay_bgm"]=draft.attrs["@autoplay_bgs"]=False
    draft.attrs["@encounter_list"],draft.attrs["@events"]=[],{}
    plane=[floor if (i%W,i//W) in dry else wall for i in range(W*H)]
    values=plane+[0]*(2*W*H)
    draft.attrs["@data"].data=struct.pack("<5I",3,W,H,3,len(values))+struct.pack(f"<{len(values)}H",*values)
    raw=serialize(draft)  # disposable bytes in memory; never a Map### filename
    checked=loads(raw).attrs
    dims,tiles=table(checked["@data"])
    n=W*H
    measured={(i%W,i//W) for i,t in enumerate(tiles[:n]) if sig[t]==(0,0,0)}
    need(dims==(3,W,H,3) and not any(tiles[n:]) and checked["@tileset_id"]==22 and dry==measured
         and {sig[t] for t in tiles[:n]}=={(0,0,0),(15,0,0)}
         and structural(measured)==(open_count,east_count,south_count,steps)
         and checked["@events"]=={} and checked["@encounter_list"]==[]
         and not checked["@autoplay_bgm"] and not checked["@autoplay_bgs"], "in-memory Marshal layout no longer sealed")
    need(before=={n:sha256(v).hexdigest() for n,v in parts.items()} and archive==source.cached(archive),
         "source map/palette was not kept immutable")

    return {"layout_owner":"new_project_draft_only","reference_hgss":"east_Cianwood_southwest_Route47_two_N_S_workers",
            "draft_sha256":sha256(raw).hexdigest(),"draft_width":W,"draft_height":H,
            "open_dry_cells":open_count,"sealed_east_approach_cells":east_count,"sealed_south_approach_cells":south_count,
            "open_both_ways_steps":steps,"mandatory_blocker_cells":len(WORKERS),"single_blocker_bypass_proved":True,
            "floor_wall_tile_ids":[floor,wall],"authenticated_opaque_floor_wall_choices":[floor_choices,wall_choices],
            "original_1017_preserved_sha256":before[TOWN],"original_palette_unchanged_sha256":before[FILES[1]],
            "new_map_id":None,"maps_written":0,"events_bound":0,"warps_bound":0,"native":False,"media_uploaded":False}


if __name__=="__main__":
    print("JOHTO_JV34_CLIFF_GATE_DETACHED_CAVE_PROOF_OK",json.dumps(verify(Path(sys.argv[1]).resolve()),sort_keys=True))
