"""Make the original Tohjo Falls foam visible without changing the waterfall's frame geometry."""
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

MAP="Data/Map100.rxdata"
MAP_SHA="db120720be9022e9a2ac92a50059799562b537ac74e028cc3b9ca4284e04793e"
AUTOS={
    "TFJ_Waterfall":("0e284eeeb7f50b7c9c5ac3f0bdfe835454ca0d188615ac1b1b3049238fb41dd2","Curtain"),
    "Waterfall crest":("8711e1904d326f4a25d0a387359f1c7ddd8ac22c2fd019ea8c2503452c21614d","Foam"),
}
NAMES=("Data/MapInfos.rxdata",MAP,"Data/Tilesets.rxdata",*(f"Graphics/Autotiles/{k}.png" for k in AUTOS))
PARTS=("@passages","@priorities","@terrain_tags")


def exact(cache):
    reviewed=geometry.reviewed()
    selection={n:reviewed[n] for n in NAMES}
    raw=geometry.sevenzip_reader(Path(shutil.which("7z")).resolve(strict=True),
                                 source.acquire(cache,fetch_exact_author_archive),
                                 [geometry.ROOT+"/"+p for p in selection])
    return geometry.checked_stream(raw,selection)


def lum(p):
    return (54*p[0]+183*p[1]+19*p[2])/256


def water_pixels(img):
    return [v for v in img.getdata() if v[3] and v[2]>=v[0]+6 and v[1]>=v[0]]


def grade(blob,role):
    with Image.open(BytesIO(blob)) as f:
        need(f.format=="PNG","expected real PNG autotile")
        old=f.convert("RGBA")
    w,h=old.size
    # RPG Maker XP water patterns are an unchanged stack of 96x128 grids.
    # Flat animated strips are 32 pixels high; small one-frame edges remain
    # single frame. No rewrite of RGSS autotile quadrant/order tables.
    unit=96 if h==128 and w%96==0 else 32 if h in (32,48,64) and w%32==0 else w
    need(w>0 and h>0 and w<=1536 and h<=128 and w%unit==0,"unexpected native frame dimensions")
    frames=w//unit
    p=water_pixels(old)
    need(len(p)>=64,"approved waterfall texture has too little authentic cool colored water")
    # Preserve all transparent edge masks and per-frame arrangement. Lift
    # the real existing foam highlight while deepening the lower half.
    values=sorted(lum(v) for v in p)
    q1,q9=values[len(values)//10],values[(9*len(values))//10]
    mid=(q1+q9)/2
    need(q9-q1>=6,"capture has too little water/crest contrast to improve safely")
    changed=old.copy()
    frame_changes=[0]*frames
    mask=old.getchannel("A").tobytes()
    for y in range(h):
        for x in range(w):
            r,g,b,a=old.getpixel((x,y))
            if not a or b<r+6 or g<r:
                continue
            light=lum((r,g,b,a))
            contrast=0.33*(light-mid)
            # A coherent scene palette: blue in shadow, white-blue for foam.
            shadow=max(0,(mid-light))/11 if role=="Curtain" else 0
            crest=max(0,(light-mid))/13
            after=tuple(max(0,min(255,round(v))) for v in
                        (r+contrast+crest-shadow,g+contrast+crest,b+contrast+crest+shadow))+(a,)
            if after!=(r,g,b,a):
                changed.putpixel((x,y),after)
                frame_changes[x//unit]+=1
    need(changed.getchannel("A").tobytes()==mask and changed.size==old.size,"frame layout or transparency changed")
    nextvals=sorted(lum(new) for a,new in zip(old.getdata(),changed.getdata(),strict=True)
                    if a[3] and a[2]>=a[0]+6 and a[1]>=a[0])
    nextspread=nextvals[(9*len(nextvals))//10]-nextvals[len(nextvals)//10]
    need(nextspread>=1.12*(q9-q1) and sum(frame_changes)>=64,"contrast improvement isn't visibly substantive")
    for i in range(frames):
        box=(i*unit,0,(i+1)*unit,h)
        if water_pixels(old.crop(box)):
            need(frame_changes[i]>0,"visible native frame skipped")
    out=BytesIO();changed.save(out,format="PNG")
    image=Image.new("RGBA",(w*2,h));image.paste(old);image.paste(changed,(w,0))
    render=BytesIO();image.save(render,format="PNG")
    return out.getvalue(),{
        "source_frame_sheet":[w,h],"frame_count":frames,"frame_pixel_changes":frame_changes,
        "source_cool_water_contrast":round(q9-q1,2),"candidate_cool_water_contrast":round(nextspread,2),
        "render_before_after_sha256":digest(render.getvalue()),"render_dimensions":list(image.size),
        "same_pixel_alpha_mask":True,
    }


def proof(parts):
    raw=parts[MAP];room=loads(raw);infos=loads(parts[NAMES[0]])
    tiles=loads(parts["Data/Tilesets.rxdata"]);native=tiles[22]
    registry=json.loads((ROOT/"qa/mapid_lab/johto_lab_candidate.json").read_bytes())["maps"]
    rows=[r for r in registry if r["source_id"]==100]
    need(digest(raw)==MAP_SHA and len(rows)==1 and
         (rows[0]["id"],rows[0]["title"],rows[0]["tileset"],rows[0]["sha256"])==(1022,"Tohjo Falls",22,MAP_SHA) and
         text(infos[100].attrs["@name"])=="Tohjo Falls" and room.attrs["@tileset_id"]==22 and
         native.attrs["@id"]==22 and text(native.attrs["@tileset_name"])=="Caves",
         "not the reviewed authored Tohjo Falls room and Caves palette")
    shape,cells=table_values(room.attrs["@data"].data,3)
    original_names=native.attrs["@autotile_names"];palette=deepcopy(native)
    original_palette=deepcopy(tiles)
    signatures=tuple(zip(*(table_values(native.attrs[k].data,1)[1] for k in PARTS),strict=True))
    events=room.attrs["@events"]
    counts=Counter(t//48-1 for t in cells if 48<=t<384)
    found={}
    art={}
    for slot,value in enumerate(original_names):
        key=text(value)
        if key not in AUTOS or not counts[slot]:
            continue
        pin,role=AUTOS[key]
        rel=f"Graphics/Autotiles/{key}.png"
        need(key not in found and digest(parts[rel])==pin,"unexpected native waterfall bytes or mapping")
        product,stats=grade(parts[rel],role)
        name=f"BLUE_JOHTO_PREVIEW_TohjoFalls{role}"
        palette.attrs["@autotile_names"][slot]=name.encode("ascii")
        art[name]=product
        found[key]={**stats,"same_slot":slot,"authored_instance_count":counts[slot],
                    "affected_native_variants":len({t for t in cells if 48<=t<384 and t//48-1==slot}),
                    "source_asset_sha256":pin,"candidate_asset_sha256":digest(product)}
    need("TFJ_Waterfall" in found and found["TFJ_Waterfall"]["authored_instance_count"]>=8,
         "exact authored room does not place enough of the reviewed waterfall texture")
    palette.attrs["@id"]=len(original_palette)
    append=serialize([*original_palette,palette])
    replay=loads(append)
    need(replay[:-1]==tiles and all(v==replay[-1].attrs[k] for k,v in native.attrs.items()
                                   if k not in ("@id","@autotile_names")),
         "shared Caves palette or original traversal metadata changed")
    new=deepcopy(room)
    new.attrs["@tileset_id"]=len(original_palette)
    raw2=serialize(new)
    reparsed=loads(raw2)
    need(all(v==reparsed.attrs[k] for k,v in room.attrs.items() if k!="@tileset_id") and
         tuple(zip(*(table_values(replay[-1].attrs[k].data,1)[1] for k in PARTS),strict=True))==signatures,
         "water transition, events, topology or traversal metadata changed")
    return dict(room="Tohjo Falls",source_map=100,existing_reference=1022,
                source_sha256=MAP_SHA,map_shape=list(shape),original_map_data_unchanged=True,
                original_map_data_sha256=digest(room.attrs["@data"].data),
                known_room_events_unchanged=len(events),candidate_map_sha256=digest(raw2),
                original_palette_rows_unchanged=len(tiles),scratch_palette_only=True,
                verified_surfaces=found,shared_art_overwritten=False,
                source_maps_written=False,installed=False,engine_playback=False,files_released=0)


if __name__=="__main__":
    cache=Path(sys.argv[1]).resolve(strict=True)
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    need(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and
         os.getenv("RUNNER_OS")=="Linux" and os.getenv("GITHUB_REPOSITORY")==
         "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
         os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-johto-jv13-tohjo-falls-waterfall" and
         cache.is_relative_to(tmp) and cache!=tmp and not any(cache.iterdir()),"exact isolated Linux runner only")
    print("JOHTO_JV13_TOHJO_FALLS_WATERFALL_VISUAL_OK "+json.dumps(proof(exact(cache)),sort_keys=True),flush=True)
