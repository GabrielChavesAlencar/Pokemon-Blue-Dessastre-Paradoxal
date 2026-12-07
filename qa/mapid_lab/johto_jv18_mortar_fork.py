"""Johto JV18: source-only, existing dry fork wayfinding in Mt. Mortar."""
from collections import Counter, deque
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

BRANCH = "qa/mapid-johto-jv18-mortar-fork"
NAMES = {128: (1049, "Mt. Mortar"), 129: (1050, "Mt. Mortar B1F"), 130: (1051, "Mt. Mortar B2F")}
ATLAS = "Graphics/Tilesets/Caves.png"
PALETTES = "Data/Tilesets.rxdata"
INFOS = "Data/MapInfos.rxdata"
ADJ = ((1,0),(-1,0),(0,1),(0,-1))

def need(valid, message):
    if not valid:
        raise ValueError(message)

def digest(data):
    return sha256(data).hexdigest()

def add(a,b):
    return a[0]+b[0],a[1]+b[1]

def reachable(graph, start, excluded=()):
    seen = {start}
    q = deque([start])
    while q:
        p = q.popleft()
        for d in ADJ:
            n = add(p,d)
            if n in graph and n not in seen and n not in excluded:
                seen.add(n)
                q.append(n)
    return seen

def choose_arm(graph, eligible):
    candidates = []
    for p in sorted(graph):
        neighbors = {d for d in ADJ if add(p,d) in graph}
        if len(neighbors) != 3:
            continue
        for d in sorted(neighbors):
            arm = tuple(add(p,(n*d[0],n*d[1])) for n in range(1,4))
            if any(x not in eligible or len([e for e in ADJ if add(x,e) in graph]) != 2 for x in arm):
                continue
            if len({eligible[x][0] for x in arm}) != 1:
                continue
            # The marked arm is already a real, independently reachable long
            # corridor, not a short dead end, shortcut, stair, or a new exit.
            reach = reachable(graph, arm[0], (p,))
            if len(reach) < 24 or len(reachable(graph,p)) < 75:
                continue
            candidates.append((-len(reach),p,arm))
    return min(candidates) if candidates else None

def synthetic_preflight():
    graph = {(x,5) for x in range(80)} | {(39,y) for y in range(6,45)}
    eligible = {p:(388,389) for p in graph if p not in {(39,5),(0,5),(79,5),(39,44)}}
    chosen = choose_arm(graph,eligible)
    need(chosen and chosen[1]==(39,5) and len(chosen[2])==3, "fork preflight")
    need(choose_arm({(x,5) for x in range(80)},eligible) is None, "not a fork")
    need(choose_arm(graph,{}) is None, "no floor permission")
    need(choose_arm({(x,5) for x in range(16)} | {(7,y) for y in range(6,14)},eligible) is None,
         "short fork refused")

def source_parts(cache):
    seven = Path(shutil.which("7z")).resolve(strict=True)
    archive = source.acquire(cache, fetch_exact_author_archive)
    manifest = geometry.reviewed()
    selected = [INFOS, PALETTES, ATLAS] + [f"Data/Map{n:03d}.rxdata" for n in NAMES]
    pin = {k:manifest[k] for k in selected}
    return geometry.checked_stream(geometry.sevenzip_reader(seven, archive,
                            [geometry.ROOT + "/" + k for k in pin]), pin)

def audit(parts):
    inv = json.loads((ROOT/"qa/mapid_lab/johto_lab_candidate.json").read_text("utf8"))
    info = loads(parts[INFOS])
    palette = loads(parts[PALETTES])[22]
    need(palette.name=="RPG::Tileset" and palette.attrs["@id"]==22 and text(palette.attrs["@tileset_name"])=="Caves",
         "wrong native Caves palette")
    behavior = tuple(zip(*(table_values(palette.attrs[f].data,1)[1]
                         for f in ("@passages","@priorities","@terrain_tags")), strict=True))
    images = {}
    usage = Counter()
    exact = {}
    for n,(target,name) in NAMES.items():
        raw = parts[f"Data/Map{n:03d}.rxdata"]
        rows = [r for r in inv["maps"] if r["source_id"]==n]
        need(len(rows)==1 and (rows[0]["id"],rows[0]["title"],rows[0]["tileset"],rows[0]["sha256"]) ==
             (target,name,22,digest(raw)) and text(info[n].attrs["@name"])==name,
             "real MapID author inventory drift")
        room = loads(raw)
        (w,h,_),cells = table_values(room.attrs["@data"].data,3)
        count=w*h
        need(room.name=="RPG::Map" and room.attrs["@tileset_id"]==22 and
             len(cells)==count*3 and max(cells)<len(behavior), "inconsistent RPG map shape")
        usage.update(cells[k] for k in range(count) if not cells[k+count] and not cells[k+2*count])
        exact[n]=(raw,room,w,h,cells)
    with Image.open(BytesIO(parts[ATLAS])) as p:
        need(p.format=="PNG" and p.width==256 and 32<=p.height<=16000 and not p.height%32, "wrong Caves sheet")
        sheet=p.convert("RGBA")
    for k,v in usage.items():
        if 384<=k<min(len(behavior),384+sheet.height//4) and behavior[k]==(0,0,0) and v>=4:
            y,x=divmod(k-384,8)
            tile=sheet.crop((x*32,y*32,x*32+32,y*32+32)).tobytes()
            if tile[3::4]==b"\xff"*1024:
                images[k]=tile
    variants={}
    for k,a in images.items():
        options=[]
        for slot,b in images.items():
            if k==slot:
                continue
            delta=sum(abs(a[i]-b[i]) for i in range(4096) if i%4!=3)/(1024*3)
            changed=sum(a[i:i+4]!=b[i:i+4] for i in range(0,4096,4))
            if 6<=delta<=38 and changed>=260:
                options.append((abs(delta-18),slot,changed))
        if options:
            variants[k]=min(options)
    for n in (129,130,128):
        raw,room,w,h,cells=exact[n]
        count=w*h
        events={(e.attrs["@x"],e.attrs["@y"]) for e in room.attrs["@events"].values()}
        def dry(cells):
            return {(x,y) for y in range(h) for x in range(w) if (x,y) not in events and
                    cells[y*w+x] != 0 and all(behavior[k]==(0,0,0) for z in range(3)
                        if (k:=cells[z*count+y*w+x])!=0)}
        graph=dry(cells)
        eligible={}
        for x,y in graph:
            i=y*w+x
            k=cells[i]
            if k in variants and 3<=x<w-3 and 3<=y<h-3 and not cells[i+count] and not cells[i+2*count] and \
               all(abs(x-a)+abs(y-b)>4 for a,b in events):
                eligible[x,y]=(k,variants[k][1])
        choice=choose_arm(graph,eligible)
        print("JOHTO_JV18_ORIGINAL_FORK_SCAN", n, w,h,len(graph),len(eligible),len(images),bool(choice),"empty_layer_tuple",behavior[0],flush=True)
        if choice is None:
            continue
        negative, junction, area=choice
        old,new=eligible[area[0]]
        changed=list(cells)
        plan={y*w+x for x,y in area}
        for i in plan:
            changed[i]=new
        copy=deepcopy(room)
        copy.attrs["@data"].data=struct.pack("<5I",3,w,h,3,len(changed))+struct.pack(f"<{len(changed)}H",*changed)
        candidate=serialize(copy, EVENT_CLASSES)
        check=loads(candidate)
        recovered=table_values(check.attrs["@data"].data,3)[1]
        need(dry(recovered)==graph and
             {i for i,(a,b) in enumerate(zip(cells,recovered,strict=True)) if a!=b}==plan and
             all(behavior[a]==behavior[b] for a,b in zip(cells,recovered,strict=True)) and
             all(check.attrs[k]==v for k,v in room.attrs.items() if k!="@data"),
             "patch touched traversability, metadata, or any event")
        return dict(qa_reference=NAMES[n][0],source_map=n,junction=list(junction),changed_xy=[list(p) for p in area],
                    from_tile=old,to_tile=new,arm_connected_cells=-negative,pixels_changed=3*variants[old][2],
                    recipe="existing dry fork texture cue, not navigation event or new path",
                    source_sha256=digest(raw),candidate_sha256=digest(candidate),same_behavior=list(behavior[old]),
                    exact_Caves_atlas_sha256=digest(parts[ATLAS]),unchanged_event_records=len(events),dry_cells=len(graph),
                    warps_modified=0, maps_registered=0, gameplay_tested=False, files_exported=0)
    raise ValueError("real source has no matching dry fork; no change")

def main(cache):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    need(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("RUNNER_ENVIRONMENT")=="github-hosted"
         and os.getenv("RUNNER_OS")=="Linux" and os.getenv("GITHUB_REF")=="refs/heads/"+BRANCH
         and os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
         and cache.is_relative_to(tmp) and cache!=tmp and not any(cache.iterdir()),"hosted isolated Linux only")
    synthetic_preflight()
    print("JOHTO_JV18_MORTAR_DRY_FORK_SOURCE_OK "+json.dumps(audit(source_parts(cache)),sort_keys=True),flush=True)

if __name__=="__main__":
    main(Path(sys.argv[1]).resolve(strict=True))
