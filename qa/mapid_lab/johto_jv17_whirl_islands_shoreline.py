"""Fix measurable poor is-it-water readability at the exact authored Whirl Islands shore."""
from collections import Counter,defaultdict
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

MAP="Data/Map123.rxdata"
ATLAS="Graphics/Tilesets/Caves.png"
MAP_SHA="532f92c4d0db003210f9c953cf11b2ac78a884d2075c301d5594400fab91e415"
ATLAS_SHA="2adc7757bffe8afdfd67aeb06c3c65dc49a8fc196268884368d43c0fa32ce814"
PALETTE="Data/Tilesets.rxdata"
NAMES="Data/MapInfos.rxdata"
FLAGS=("@passages","@priorities","@terrain_tags")
WATER=frozenset((5,6,7))
ADJ=((1,0),(-1,0),(0,1),(0,-1))


def exact(cache):
    pin=geometry.reviewed()
    selected=(NAMES,MAP,PALETTE,ATLAS,*[k for k in pin if k.startswith("Graphics/Autotiles/")])
    spec={k:pin[k] for k in selected}
    raw=geometry.sevenzip_reader(Path(shutil.which("7z")).resolve(strict=True),
                                 source.acquire(cache,fetch_exact_author_archive),
                                 [geometry.ROOT+"/"+k for k in spec])
    return geometry.checked_stream(raw,spec)


def encode(img):
    o=BytesIO();img.save(o,"PNG")
    return o.getvalue()


def rgb_luma(v):
    return (54*v[0]+183*v[1]+19*v[2])/256


def luminance(img):
    pixels=[p for p in img.getdata() if p[3]>=235]
    return sum(rgb_luma(p) for p in pixels)/len(pixels) if len(pixels)>=64 else None


def visible_work(art,delta):
    img=art.copy()
    for y in range(img.height):
        for x in range(img.width):
            r,g,b,a=art.getpixel((x,y))
            if not a:
                continue
            # Preserve original shore outline, the textures and the ordering
            # of all authored frames. Separate the water class perceptually,
            # not by mixing surf and walkable tiles or inventing Whirlpool.
            img.putpixel((x,y),tuple(max(0,min(255,round(c+delta+s))) for c,s in
                                    ((r,-3),(g,0),(b,4)))+(a,))
    need(img.size==art.size and art.getchannel("A").tobytes()==img.getchannel("A").tobytes(),
         "water silhouette or frame dimensions altered")
    return img


def proof(parts):
    room=loads(parts[MAP]);stock=loads(parts[PALETTE]);native=stock[22]
    catalog=json.loads((ROOT/"qa/mapid_lab/johto_lab_candidate.json").read_bytes())["maps"]
    look=[r for r in catalog if r["source_id"]==123]
    need(digest(parts[MAP])==MAP_SHA and digest(parts[ATLAS])==ATLAS_SHA and
         len(look)==1 and (look[0]["id"],look[0]["title"],look[0]["sha256"])==(1044,"Whirl Islands",MAP_SHA) and
         text(loads(parts[NAMES])[123].attrs["@name"])=="Whirl Islands" and
         room.attrs["@tileset_id"]==22 and text(native.attrs["@tileset_name"])=="Caves","wrong cave provenance")
    shape,cells=table_values(room.attrs["@data"].data,3);w,h,d=shape;n=w*h
    sig=tuple(zip(*(table_values(native.attrs[k].data,1)[1] for k in FLAGS),strict=True))
    need(d==3 and all(0<=t<len(sig) for t in cells),"unreviewed movement table")
    top=[next((cells[i+z*n] for z in (2,1,0) if cells[i+z*n]),0) for i in range(n)]
    used=Counter(cells)
    groups=Counter(top)
    water={t for t in groups if t and sig[t][2] in WATER}
    need(sum(groups[t] for t in water)>=50,"not a substantial exposed original surf-water surface")
    with Image.open(BytesIO(parts[ATLAS])) as f:
        old=f.convert("RGBA")
    name_list=native.attrs["@autotile_names"]
    cache={}
    def crop(sheet,t):
        row,col=divmod(t-384,8)
        return sheet.crop((col*32,row*32,(col+1)*32,(row+1)*32))
    def colors(t):
        if t>=384:
            return crop(old,t)
        slot=t//48-1
        if slot<0 or slot>=len(name_list):return None
        if slot not in cache:
            path=f"Graphics/Autotiles/{text(name_list[slot])}.png"
            if path not in parts:return None
            with Image.open(BytesIO(parts[path])) as f:
                cache[slot]=f.convert("RGBA")
        return cache[slot]
    banks=defaultdict(list)
    tested={}
    walkable_pairs=0
    solid_stone_pairs=0
    for i,t in enumerate(top):
        if t not in water:
            continue
        x,y=i%w,i//w
        if t not in tested:
            a=colors(t)
            tested[t]=luminance(a) if a else None
        if tested[t] is None:
            continue
        key=("sheet",t) if t>=384 else ("auto",t//48-1)
        for dx,dy in ADJ:
            J,K=x+dx,y+dy
            if not 0<=J<w or not 0<=K<h:
                continue
            q=top[K*w+J]
            if q<384 or sig[q][2] not in (0,4):
                continue
            # Opaque solid rock is a visible shore boundary too, never a
            # walkable one. Keep the source counts separate for attribution.
            if q not in tested:
                tested[q]=luminance(crop(old,q))
            if tested[q] is not None:
                banks[key].append((t,tested[q]))
                if sig[q][0]&15 or sig[q][1]!=0:
                    solid_stone_pairs+=1
                else:
                    walkable_pairs+=1
    print("JOHTO_JV17_WHIRL_SHORE_CENSUS "+json.dumps({"real_topmost_water":sum(groups[t] for t in water),
          "shore_pairs":sum(map(len,banks.values())),"water_texture_binding_groups":len(banks),
          "dry_walkable_shore_pairs":walkable_pairs,"solid_rock_shore_pairs":solid_stone_pairs,
          "weak_shore_pairs":sum(abs(tested[t]-land)<=35 for g in banks.values() for t,land in g)},
          sort_keys=True),flush=True)
    candidate=deepcopy(native)
    changed_atlas=old.copy()
    replacements={}
    changes={}
    wet_count=set()
    previews=[]
    seen=0
    for (kind,select),pairs in sorted(banks.items()):
        weak=[(t,land) for t,land in pairs if abs(tested[t]-land)<=35]
        if len(weak)<8:
            continue
        if kind=="auto":
            subgroup=[t for t in used if 48<=t<384 and t//48-1==select]
            if not subgroup or any(sig[t][2] not in WATER for t in subgroup):
                continue
            im=cache[select]
        else:
            subgroup=[select]
            im=crop(old,select)
        before=luminance(im)
        options=[]
        for delta in (-24,-32,24,32):
            variant=visible_work(im,delta)
            after=luminance(variant)
            if after is None:
                continue
            benefit=sum(abs(after-land)-abs(tested[t]-land) for t,land in weak)/len(weak)
            nonweak=sum(abs(after-land)<abs(tested[t]-land)-3 for t,land in pairs if abs(tested[t]-land)>35)
            if benefit>=10 and nonweak<=len(pairs)//6:
                options.append((-benefit,abs(delta),delta,variant,after))
        if not options:
            continue
        profit,_,delta,after,after_l=min(options,key=lambda a:a[:3])
        if kind=="sheet":
            r,c=divmod(select-384,8);changed_atlas.paste(after,(32*c,32*r))
        else:
            name=f"BLUE_JOHTO_PREVIEW_WhirlShore{select}"
            candidate.attrs["@autotile_names"][select]=name.encode("ascii")
            replacements[name]=encode(after)
        wet_count.update(subgroup)
        seen+=len(weak)
        changes[f"{kind}_{select}"]={"matched_authored_water_tiles":sorted(subgroup),"weak_actual_boundaries_repaired":len(weak),
                              "mean_grayscale_boundary_gain":round(-profit,2),"source_luma":round(before,2),
                              "candidate_luma":round(after_l,2),"authored_frame_sheet":list(im.size),"visual_shift":delta}
        previews.append((im,after))
    need(seen>=16 and sum(groups[t] for t in wet_count)>=50,
         "no substantial exact shoreline deficit can be corrected without worse existing faces or mixed slot behavior")
    if any(k.startswith("sheet_") for k in changes):
        label="BLUE_JOHTO_PREVIEW_WhirlShoreCaves"
        candidate.attrs["@tileset_name"]=label.encode("ascii")
        replacements[label]=encode(changed_atlas)
    candidate.attrs["@id"]=len(stock)
    new_palette=loads(serialize([*stock,candidate]))
    output=deepcopy(room)
    output.attrs["@tileset_id"]=len(stock)
    blob=serialize(output)
    reread=loads(blob)
    need(new_palette[:-1]==stock and
         all(v==new_palette[-1].attrs[k] for k,v in native.attrs.items()
             if k not in ("@id","@autotile_names","@tileset_name")) and
         all(v==reread.attrs[k] for k,v in room.attrs.items() if k!="@tileset_id"),
         "native tile metadata, shared sheets, events or original map grid changed")
    both=Image.new("RGBA",(2*max(a.width for a,_ in previews),sum(a.height for a,_ in previews)))
    Y=0;changed=0
    for a,b in previews:
        both.paste(a,(0,Y));both.paste(b,(both.width//2,Y));Y+=a.height
        changed+=sum(a!=b for a,b in zip(a.getdata(),b.getdata(),strict=True))
    return dict(source_map=123,existing_qa_reference=1044,
                visible_native_surf_tiles_restyled=sum(groups[t] for t in wet_count),
                weak_real_shoreline_edges_repaired=seen,source_map_sha256=MAP_SHA,
                dry_walkable_shore_pairs=walkable_pairs,solid_rock_shore_pairs=solid_stone_pairs,
                original_map_layer_grid_door_and_events_unchanged=True,full_passage_priority_terrain=True,
                untouched_original_shared_palette_rows=len(stock),no_whirlpool_or_waterfall_changed=True,
                measurement_units="opaque texture mean Rec.709 luminance over authored tile adjacencies",
                audited_shore_luminance_groups=changes,static_source_texture_render_size=list(both.size),
                static_source_texture_render_sha256=digest(encode(both)),visual_pixels_changed=changed,
                candidate_room_sha256=digest(blob),scratch_art={p:digest(b) for p,b in replacements.items()},
                registered_id_changed=False,released=False,installed=False,engine_tested=False)


if __name__=="__main__":
    cache=Path(sys.argv[1]).resolve(strict=True)
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    need(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and
         os.getenv("RUNNER_OS")=="Linux" and os.getenv("GITHUB_REPOSITORY")==
         "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
         os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-johto-jv17-whirl-islands-shoreline" and
         cache.is_relative_to(tmp) and cache!=tmp and not any(cache.iterdir()),"exact isolated Linux only")
    print("JOHTO_JV17_WHIRL_ISLANDS_SHORELINE_VISUAL_OK "+json.dumps(proof(exact(cache)),sort_keys=True),flush=True)
