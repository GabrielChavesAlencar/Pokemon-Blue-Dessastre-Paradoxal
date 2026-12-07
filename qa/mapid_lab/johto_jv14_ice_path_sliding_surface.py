"""Make actual native sliding ice distinct from dry or surf tiles in the exact Ice Path."""
from collections import Counter
from copy import deepcopy
from io import BytesIO
import json
import os
from pathlib import Path
import shutil
import sys

from PIL import Image
from johto_jv02_slowpoke_well_floor import (
    ROOT,geometry,source,fetch_exact_author_archive,loads,text,table_values,need,digest,serialize
)

MAP="Data/Map134.rxdata"
MAP_SHA="2d3a012b6c937c11ca31ef2e94840ccd11dc9fdf7784e4d07acbc098965eb681"
CAVES="Graphics/Tilesets/Caves.png"
CAVES_SHA="2adc7757bffe8afdfd67aeb06c3c65dc49a8fc196268884368d43c0fa32ce814"
PALETTE="Data/Tilesets.rxdata"
NAMES="Data/MapInfos.rxdata"
# The Essentials TerrainTag table uses the explicit Ice/sliding terrain 12.
# No inference of working Ice can be made from a cave's label or its appearance.
ICE=12
COMP=("@passages","@priorities","@terrain_tags")


def original(cache):
    spec=geometry.reviewed()
    names=(NAMES,MAP,PALETTE,CAVES,*[p for p in spec if p.startswith("Graphics/Autotiles/")])
    pins={p:spec[p] for p in names}
    raw=geometry.sevenzip_reader(Path(shutil.which("7z")).resolve(strict=True),
                                source.acquire(cache,fetch_exact_author_archive),
                                [geometry.ROOT+"/"+p for p in pins])
    return geometry.checked_stream(raw,pins)


def texture(pixels,w,h):
    old=pixels.copy()
    count=0
    for y in range(h):
        for x in range(w):
            r,g,b,a=old.getpixel((x,y))
            if not a:
                continue
            # Cool under-ice tint and physically distinct, restrained frost
            # streaks; source texture remains visible beneath the new tone.
            sheen=17 if ((x+2*y)%23 in (2,3)) else 4
            if min(x%32,y%32,31-x%32,31-y%32)<2:
                sheen=0
            new=(max(0,round(r*.80+sheen)),min(255,round(g*.90+10+sheen)),
                 min(255,round(b*.94+22+sheen)),a)
            if new!=(r,g,b,a):
                pixels.putpixel((x,y),new);count+=1
    need(old.getchannel("A").tobytes()==pixels.getchannel("A").tobytes(),
         "ice edges/alpha changed")
    return count


def encoded(img):
    f=BytesIO();img.save(f,"PNG")
    return f.getvalue()


def verify(parts):
    raw=parts[MAP]
    map_=loads(raw);infos=loads(parts[NAMES]);stock=loads(parts[PALETTE]);p=stock[22]
    registry=json.loads((ROOT/"qa/mapid_lab/johto_lab_candidate.json").read_bytes())["maps"]
    declared=[j for j in registry if j["source_id"]==134]
    need(digest(raw)==MAP_SHA and digest(parts[CAVES])==CAVES_SHA and
         len(declared)==1 and (declared[0]["id"],declared[0]["title"],declared[0]["sha256"])==(1055,"Ice Path",MAP_SHA)
         and text(infos[134].attrs["@name"])=="Ice Path" and map_.attrs["@tileset_id"]==22
         and text(p.attrs["@tileset_name"])=="Caves","not the verified existing authored Ice Path and palette")
    shape,cells=table_values(map_.attrs["@data"].data,3);w,h,d=shape;n=w*h
    sig=tuple(zip(*(table_values(p.attrs[key].data,1)[1] for key in COMP),strict=True))
    need(d==3 and all(t<len(sig) for t in cells),"invalid native behavior table")
    use=Counter(t for t in cells if t>0)
    visible=Counter(next((cells[i+z*n] for z in (2,1,0) if cells[i+z*n]),0) for i in range(n))
    ice={t:v for t,v in use.items() if sig[t][2]==ICE}
    count=sum(visible[t] for t in ice)
    print("JOHTO_JV14_NATIVE_ICE_CENSUS "+json.dumps(
          {"authored_cells":sum(ice.values()),"topmost_visible":count,"native_tile_ids":sorted(ice),
           "raw_used_terrain_tags":dict(Counter(sig[t][2] for t in cells if t))},sort_keys=True),flush=True)
    need(count>=32,"the verified source does not encode a substantial exposed native sliding-ice surface")
    art={}
    clone=deepcopy(p)
    rendered_interiors=[]
    used_surface_types={"atlas":0,"autotile":0}
    if standard:=[t for t in ice if t>=384 and visible[t]]:
        with Image.open(BytesIO(parts[CAVES])) as img:
            original_atlas=img.convert("RGBA")
        scratch=original_atlas.copy()
        for t in standard:
            rr,cc=divmod(t-384,8)
            loc=(cc*32,rr*32,(cc+1)*32,(rr+1)*32)
            need(rr*32+32<=scratch.height,"original ice chip beyond Caves atlas")
            before=original_atlas.crop(loc);after=before.copy()
            delta=texture(after,32,32)
            need(delta>=128,"native ice tile doesn't yield visible frost")
            scratch.paste(after,(cc*32,rr*32))
            rendered_interiors.append((before,after))
        edited={(x//32,y//32) for y in range(scratch.height) for x in range(scratch.width)
                 if scratch.getpixel((x,y))!=original_atlas.getpixel((x,y))}
        need(edited=={((t-384)%8,(t-384)//8) for t in standard},"non-ice cave tile changed")
        clone.attrs["@tileset_name"]=b"BLUE_JOHTO_PREVIEW_IcePathIceCaves"
        art["BLUE_JOHTO_PREVIEW_IcePathIceCaves"]=encoded(scratch)
        used_surface_types["atlas"]=sum(visible[t] for t in standard)
    auto=p.attrs["@autotile_names"]
    slots={t//48-1 for t in ice if 48<=t<384 and visible[t]}
    for slot in sorted(slots):
        all_slot={t for t in use if 48<=t<384 and t//48-1==slot}
        need(all(t in ice for t in all_slot),"same native autotile seat serves ice and non-ice; no blanket edit")
        rel="Graphics/Autotiles/"+text(auto[slot])+".png"
        need(rel in parts,"native ice slot lacks a review-pinned original drawing")
        with Image.open(BytesIO(parts[rel])) as img:
            before=img.convert("RGBA")
        after=before.copy()
        need(texture(after,*before.size)>=128 and after.size==before.size,"source frozen sprite not visibly different")
        label=f"BLUE_JOHTO_PREVIEW_IcePathIce{slot}"
        clone.attrs["@autotile_names"][slot]=label.encode("ascii")
        art[label]=encoded(after)
        rendered_interiors.append((before,after))
        used_surface_types["autotile"]+=sum(visible[t] for t in all_slot)
    need(sum(used_surface_types.values())==count and count>=32 and len(rendered_interiors)>0,
         "verified ice data uses an unclassified native position")
    clone.attrs["@id"]=len(stock)
    appended=loads(serialize([*stock,clone]))
    candidate=deepcopy(map_)
    candidate.attrs["@tileset_id"]=len(stock)
    draft=serialize(candidate)
    verified=loads(draft)
    need(appended[:-1]==stock and
         all(v==appended[-1].attrs[k] for k,v in p.attrs.items() if k not in ("@id","@tileset_name","@autotile_names")) and
         all(a==verified.attrs[k] for k,a in map_.attrs.items() if k!="@tileset_id") and
         tuple(zip(*(table_values(appended[-1].attrs[key].data,1)[1] for key in COMP),strict=True))==sig,
         "original map/terrain metadata or an existing shared palette changed")
    panels=Image.new("RGBA",(2*max(a.width for a,_ in rendered_interiors),
                            sum(a.height for a,_ in rendered_interiors)))
    y=0;pixel_count=0
    for a,b in rendered_interiors:
        panels.paste(a,(0,y));panels.paste(b,(panels.width//2,y));y+=a.height
        pixel_count+=sum(a!=b for a,b in zip(a.getdata(),b.getdata(),strict=True))
    return dict(authored_map=134,existing_reference=1055,native_sliding_terrain=12,
                map_shape=list(shape),authored_visible_sliding_cells=count,
                visible_native_sources=used_surface_types,
                source_grid_unchanged=True,source_grid_sha256=digest(map_.attrs["@data"].data),
                source_map_sha256=MAP_SHA,candidate_room_sha256=digest(draft),
                current_map_events_unchanged=len(map_.attrs["@events"]),palette_rows_unchanged=len(stock),
                old_collision_priority_terrain_tables_identical=True,
                source_pattern_frames_unchanged=True,render_changed_pixels=pixel_count,
                render_size=list(panels.size),render_sha256=digest(encoded(panels)),
                generated_room_only_assets={name:digest(blob) for name,blob in art.items()},
                export=False,installed=False,engine_tested=False)


if __name__=="__main__":
    cache=Path(sys.argv[1]).resolve(strict=True)
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    need(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and
         os.getenv("RUNNER_OS")=="Linux" and os.getenv("GITHUB_REPOSITORY")==
         "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
         os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-johto-jv14-ice-path-sliding-surface" and
         cache.is_relative_to(tmp) and cache!=tmp and not any(cache.iterdir()),"isolated Linux CI required")
    print("JOHTO_JV14_ICE_PATH_NATIVE_SLIDING_ART_OK "+json.dumps(verify(original(cache)),sort_keys=True),flush=True)
