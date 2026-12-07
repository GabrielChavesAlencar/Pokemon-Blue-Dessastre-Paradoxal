"""Exact-source visual-only repair for one repeated cave-wall trim seam."""
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import shutil
import struct
import sys

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts/regions")]
from build_johto_elm_lab_v1 import table_values
from build_johto_events import EVENT_CLASSES
from qa.unified_campaign import johto_author_geometry as geometry
from qa.unified_campaign import johto_author_source as source
from johto_jv01_elm_composed_floor import fetch_exact_author_archive
from server.ruby_marshal import loads, text
from stage import serialize

BRANCH="qa/mapid-johto-jv19-cave-trim-break"
AREA={107:1029,139:1060,147:1068,148:1069,149:1070,150:1071,151:1072}
PAL="Data/Tilesets.rxdata"
INF="Data/MapInfos.rxdata"
ATL="Graphics/Tilesets/Caves.png"

def need(ok, msg):
    if not ok:
        raise ValueError(msg)

def digest(x):
    return sha256(x).hexdigest()

def structural_runs(w,h,layers,signatures,events,swatches):
    for level in range(3):
        for y in range(3,h-3):
            for x in range(3,w-3):
                if any(abs(x-a)+abs(y-b)<=5 for a,b in events):
                    continue
                p=y*w+x
                old=layers[level][p]
                if not (old in swatches and signatures[old][0]&15==15 and signatures[old][2]==0):
                    continue
                for step,axis in ((1,"horizontal"),(w,"vertical")):
                    neighbor=tuple(p+n*step for n in (-2,-1,1,2))
                    new=layers[level][neighbor[0]]
                    if (new==old or new not in swatches or signatures[old]!=signatures[new] or
                        any(layers[level][i]!=new for i in neighbor)):
                        continue
                    context = tuple((layers[z][p] if z!=level else None) for z in range(3))
                    if any(tuple(layers[z][i] if z!=level else None for z in range(3))!=context for i in neighbor):
                        continue
                    if any(layers[z][p] for z in range(level+1,3)):
                        continue
                    yield p, level, step, axis, old, new

def line_rgba(tile,axis,edge):
    idx = ((edge*32+i if axis=="vertical" else i*32+edge)*4 for i in range(32))
    return [tile[k:k+4] for k in idx]

def seam_score(left,right,axis):
    return sum(sum(abs(a[i]-b[i]) for i in range(3)) for a,b in
               zip(line_rgba(left,axis,31),line_rgba(right,axis,0),strict=True) if a[3] and b[3])

def synthetic_preflight():
    s=(0,15,0),(15,1,0),(15,1,0)
    w,h=11,11
    layer=[0]*(w*h)
    for x in (3,4,6,7):
        layer[5*w+x]=2
    layer[5*w+5]=1
    layers=[[0]*(w*h),layer,[0]*(w*h)]
    need(list(structural_runs(w,h,layers,s,[],{1:b'a',2:b'b'}))==
         [(5*w+5,1,1,"horizontal",1,2)],"detector must find only the gap")
    need(not list(structural_runs(w,h,layers,s,[(5,5)],{1:0,2:0})),"near authored event")
    need(not list(structural_runs(w,h,layers,((0,15,0),(15,1,0),(15,2,0)),[],{1:0,2:0})),"priority mismatch")
    layers[2][5*w+5]=2
    need(not list(structural_runs(w,h,layers,s,[],{1:0,2:0})),"hidden gap")

def build(cache):
    keys=[INF,PAL,ATL]+[f"Data/Map{src:03d}.rxdata" for src in AREA]
    pin={k:geometry.reviewed()[k] for k in keys}
    archive=source.acquire(cache,fetch_exact_author_archive)
    seven=Path(shutil.which("7z")).resolve(strict=True)
    blob=geometry.sevenzip_reader(seven,archive,[geometry.ROOT+"/"+k for k in keys])
    return geometry.checked_stream(blob,pin)

def patch(parts):
    atlas_path=parts[ATL]
    with Image.open(BytesIO(atlas_path)) as img:
        need(img.format=="PNG" and img.width==256 and img.height%32==0 and img.height<=16000,"bad Caves atlas geometry")
        art=img.convert("RGBA")
    palette=loads(parts[PAL])[22]
    need(palette.name=="RPG::Tileset" and palette.attrs["@id"]==22 and text(palette.attrs["@tileset_name"])=="Caves","wrong exact native palette")
    signatures=tuple(zip(*(table_values(palette.attrs[k].data,1)[1]
                           for k in ("@passages","@priorities","@terrain_tags")),strict=True))
    images={}
    for slot in range(384,min(384+art.height//4,len(signatures))):
        if signatures[slot][0]&15!=15 or signatures[slot][2]!=0:
            continue
        y,x=divmod(slot-384,8)
        a=art.crop((x*32,y*32,x*32+32,y*32+32)).tobytes()
        if sum(i>0 for i in a[3::4])>=640:
            images[slot]=a
    metadata=loads(parts[INF])
    inventory=json.loads((ROOT/"qa/mapid_lab/johto_lab_candidate.json").read_text("utf-8"))
    for n,target in AREA.items():
        filename=f"Data/Map{n:03d}.rxdata"
        orig=parts[filename]
        rows=[r for r in inventory["maps"] if r["source_id"]==n]
        need(len(rows)==1 and (rows[0]["id"],rows[0]["title"],rows[0]["tileset"],rows[0]["sha256"])==
             (target,text(metadata[n].attrs["@name"]),22,digest(orig)),"real Johto author reservation moved")
        room=loads(orig)
        (w,h,z),cells=table_values(room.attrs["@data"].data,3)
        count=w*h
        need(z==3 and len(cells)==count*3 and max(cells)<len(signatures) and
             room.name=="RPG::Map" and room.attrs["@tileset_id"]==22,"map not exact source cave shape")
        layers=[cells[l*count:(l+1)*count] for l in range(3)]
        events={(e.attrs["@x"],e.attrs["@y"]) for e in room.attrs["@events"].values()}
        all_runs=list(structural_runs(w,h,layers,signatures,events,images))
        choices=[]
        for p,level,step,axis,old,new in all_runs:
            a,b=images[old],images[new]
            if a[3::4]!=b[3::4]:
                continue
            before=[seam_score(b,a,axis),seam_score(a,b,axis)]
            after=seam_score(b,b,axis)
            pixels=sum(a[i:i+4]!=b[i:i+4] for i in range(0,4096,4))
            if min(before)-after>=800 and pixels>=180:
                choices.append((2*after-sum(before),p,level,axis,old,new,before,after,pixels))
        print("JOHTO_JV19_SEAM_SCAN",n,w,h,len(all_runs),len(choices),flush=True)
        if not choices:
            continue
        _,p,level,axis,old,new,before,after,pixels=min(choices)
        dest=p+level*count
        changed=list(cells)
        changed[dest]=new
        candidate=deepcopy(room)
        candidate.attrs["@data"].data=struct.pack("<5I",3,w,h,3,len(changed))+struct.pack(f"<{len(changed)}H",*changed)
        raw=serialize(candidate,EVENT_CLASSES)
        recovered=loads(raw)
        actual=table_values(recovered.attrs["@data"].data,3)[1]
        need([i for i,(a,b) in enumerate(zip(cells,actual,strict=True)) if a!=b]==[dest] and
             all(signatures[a]==signatures[b] for a,b in zip(cells,actual,strict=True)) and
             all(recovered.attrs[k]==v for k,v in room.attrs.items() if k!="@data"),"strict one-cell visual invariant failed")
        # Compare real decoded visible swatches without exporting third-party art.
        return dict(verified_map_name=rows[0]["title"],reservation=target,source_map=n,
                    position=[p%w,p//w],layer=level,axis=axis,from_tile=old,to_tile=new,
                    matched_neighbors_each_side=2,native_same_behavior=list(signatures[old]),
                    before_edge_error=before,after_edge_error=[after,after],pixel_changes=pixels,
                    source_sha256=digest(orig),candidate_sha256=digest(raw),atlas_sha256=digest(atlas_path),
                    preserved_events=len(room.attrs["@events"]),warps_changed=0,runtime_tested=False,files_exported=0)
    raise ValueError("No verified broken pattern in exact source; no candidate authored")

def main(cache):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    need(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("RUNNER_ENVIRONMENT")=="github-hosted"
         and os.getenv("RUNNER_OS")=="Linux" and os.getenv("GITHUB_REF")=="refs/heads/"+BRANCH
         and os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
         and cache.is_relative_to(tmp) and cache!=tmp and not any(cache.iterdir()),"hosted isolated Linux only")
    synthetic_preflight()
    print("JOHTO_JV19_CAVE_TRIM_BREAK_SOURCE_OK "+json.dumps(patch(build(cache)),sort_keys=True),flush=True)

if __name__=="__main__":
    main(Path(sys.argv[1]).resolve(strict=True))
