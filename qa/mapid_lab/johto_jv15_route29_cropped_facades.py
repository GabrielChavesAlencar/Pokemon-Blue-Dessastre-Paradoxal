"""Replace the documented Route 29 duplicate facade fragments without opening or closing tiles."""
from collections import Counter
from copy import deepcopy
from io import BytesIO
import json
import os
from pathlib import Path
import shutil
import struct
import sys

from PIL import Image
from johto_jv02_slowpoke_well_floor import (
    ROOT,geometry,source,fetch_exact_author_archive,loads,text,table_values,need,digest,serialize
)
from johto_visual import TABLES,extend_tileset,CHERRYGROVE_BUSINESSES
from qa.unified_campaign.johto_author_r29_gate import GATES,Ground

ROUTE="Data/Map104.rxdata"
CITY="Data/Map080.rxdata"
ART="Graphics/Tilesets/JohtoCompactExterior.png"
MAP_SHA="ed550e9012f294f39f44ac2df63451011f2c9b09610910d702595cc30810264f"
ART_SHA="4e44c1435579c9c6b15680d0fedb18f41d98651b6d1112d5b16ec089ba5454f2"
FOOTPRINT={(x,y) for x in range(3) for y in range(7,12)}
FOREST=tuple((656,657,664,665,672,673,680,681,670,671,678,679))
BANDS=((656,657),(664,665),(672,673),(680,681),(678,679))


def exact(cache):
    members=("Data/MapInfos.rxdata",ROUTE,CITY,"Data/Tilesets.rxdata",ART)
    plan=geometry.reviewed()
    pins={n:plan[n] for n in members}
    raw=geometry.sevenzip_reader(Path(shutil.which("7z")).resolve(strict=True),
                                 source.acquire(cache,fetch_exact_author_archive),
                                 [geometry.ROOT+"/"+n for n in members])
    return geometry.checked_stream(raw,pins)


def chip(img,t):
    r,c=divmod(t-384,8)
    return img.crop((c*32,r*32,(c+1)*32,(r+1)*32)).tobytes()


def masked_forest(src,forest,fills):
    # Keep every original coverage byte. Fill an opaque facade pixel with
    # the native canopy chip RGB, falling back to an opaque dark-leaf sample
    # from the same approved sheet (never spread transparency over the route).
    target=bytearray(src)
    for i in range(0,len(src),4):
        if src[i+3]:
            color=forest[i:i+3] if forest[i+3] else fills[i:i+3]
            target[i:i+3]=color
    need(target[3::4]==src[3::4],"original footprint transparency changed")
    return bytes(target)


def proof(parts):
    route,city=loads(parts[ROUTE]),loads(parts[CITY])
    info=loads(parts["Data/MapInfos.rxdata"])
    palette=loads(parts["Data/Tilesets.rxdata"])
    current=palette[23]
    catalog=json.loads((ROOT/"qa/mapid_lab/johto_lab_candidate.json").read_bytes())["maps"]
    expected={int(r["source_id"]):r for r in catalog}
    need(digest(parts[ROUTE])==MAP_SHA and digest(parts[ART])==ART_SHA and
         expected[104]["id"]==1026 and expected[104]["sha256"]==MAP_SHA and
         expected[80]["sha256"]==digest(parts[CITY]) and
         text(info[104].attrs["@name"])=="Route 29" and text(info[80].attrs["@name"])=="Cherrygrove City" and
         route.attrs["@tileset_id"]==city.attrs["@tileset_id"]==23 and
         text(current.attrs["@tileset_name"])=="JohtoCompactExterior",
         "source map pair or historical exterior atlas drifted")
    w,h,d=shape=table_values(route.attrs["@data"].data,3)[0]
    orig=table_values(route.attrs["@data"].data,3)[1]
    cw,ch,cd=table_values(city.attrs["@data"].data,3)[0]
    c=table_values(city.attrs["@data"].data,3)[1]
    n=w*h;cn=cw*ch
    need(d==cd==3 and min(w,h,cw,ch)>=12,"native map layers changed")
    route_doors=set(GATES[104][:2])|(set((e.attrs["@x"],e.attrs["@y"]) for e in route.attrs["@events"].values()))
    need(not FOOTPRINT&route_doors,"route fragment strays into an authored path/warp anchor")
    sig=tuple(zip(*(table_values(current.attrs[k].data,1)[1] for k in TABLES),strict=True))
    need(all(0<=t<len(sig) for t in orig),"tile outside historical behavior table")
    tree_checks=Counter(orig)
    need(sum(tree_checks[t] for t in FOREST)>=12,"native forest materials not instantiated in the exact route")
    city_clips={t for t in c[cn:] if t>=384}
    # The existing project explicitly documents that it removed a cropped
    # Center and another facade at this rectangle in its old style routine.
    # Independently corroborate repeated original tile IDs on the donor town.
    _,(cx,cy),_=CHERRYGROVE_BUSINESSES[684]
    town_center={c[y*cw+x+z*cn] for z in (1,2) for x in range(cx-4,cx+5)
                 for y in range(cy-7,cy+1) if 0<=x<cw and 0<=y<ch}
    authored=[(x,y,z,orig[y*w+x+z*n]) for x,y in sorted(FOOTPRINT)
              if (z:=next((k for k in (2,1) if orig[y*w+x+k*n]),0))]
    duplicates=[a for a in authored if a[3] in city_clips and a[3] not in FOREST]
    print("JOHTO_JV15_EXACT_CROPPED_FACADE_CENSUS "+json.dumps(
          {"overlay_cells":len(authored),"exact_city_chip_matches":len(duplicates),
           "center_footprint_chip_matches":sum(a[3] in town_center for a in duplicates),
           "native_chips":sorted({a[3] for a in duplicates})}, sort_keys=True),flush=True)
    need(len(duplicates)>=6 and any(a[3] in town_center for a in duplicates),
         "pinned route doesn't corroborate the previously documented actual duplicated facade")
    image=Image.open(BytesIO(parts[ART])).convert("RGBA")
    need(image.width==256 and image.height%32==0,"not the original exterior tile geometry")
    forest={t:chip(image,t) for t in FOREST}
    fill=max(forest.values(),key=lambda a:a[3::4].count(255))
    need(fill[3::4].count(255)>=1020,"no continuously opaque original tree chip exists")
    indices=[];chips=[];flags=[];points=[]
    for x,y,z,tid in duplicates:
        src=chip(image,tid)
        if sum(v>=128 for v in src[3::4])<128:
            continue
        tree=BANDS[y-7][x%2]
        art=masked_forest(src,forest[tree],fill)
        visible=sum(src[i:i+3]!=art[i:i+3] for i in range(0,len(art),4))
        if visible<128:
            continue
        indices.append(y*w+x+z*n)
        points.append([x,y,z])
        flags.append(sig[tid])
        chips.append([art[i:i+128] for i in range(0,len(art),128)])
    need(len(chips)>=6,"no authored visually substantial facade pixels can be isolated")
    clone=deepcopy(palette)
    atlas,start=extend_tileset(clone,23,"BLUE_JOHTO_PREVIEW_Route29WestTrees",parts[ART],chips,flags)
    derived=tuple(zip(*(table_values(clone[-1].attrs[k].data,1)[1] for k in TABLES),strict=True))
    need(clone[:-1]==palette and derived[:len(sig)]==sig and derived[start:start+len(flags)]==tuple(flags),
         "shared historical palette or native boundary flags changed")
    edit=list(orig)
    for j,i in enumerate(indices):
        edit[i]=start+j
    room=deepcopy(route)
    room.attrs["@tileset_id"]=len(palette)
    room.attrs["@data"].data=struct.pack("<5I",3,*shape,len(edit))+struct.pack(f"<{len(edit)}H",*edit)
    blob=serialize(room)
    out=loads(blob)
    shape2,new=table_values(out.attrs["@data"].data,3)
    def g(room,pal):
        copy=deepcopy(room);copy.attrs["@events"]={}
        return Ground(copy,pal)
    a,b=g(route,palette),g(out,clone)
    need(len(a.cells)==len(b.cells) and shape2==shape and all(sig[i]==derived[j] for i,j in zip(orig,new,strict=True)) and
         all(a.plain((x,y))==b.plain((x,y)) for x in range(w) for y in range(h)) and
         {i for i,(n,m) in enumerate(zip(orig,new,strict=True)) if n!=m}==set(indices) and
         all(v==out.attrs[k] for k,v in route.attrs.items() if k not in ("@data","@tileset_id")),
         "the proposed graphic affected terrain, walkability, layout, gate or an event")
    img2=Image.open(BytesIO(atlas)).convert("RGBA")
    need(img2.crop((0,0,image.width,image.height)).tobytes()==image.tobytes(),"historical atlas updated")
    def render(sheet,store):
        f=Image.new("RGBA",(7*32,9*32))
        for y in range(5,14):
            for x in range(7):
                for z in range(3):
                    t=store[y*w+x+z*n]
                    if t>=384:
                        f.alpha_composite(Image.frombytes("RGBA",(32,32),chip(sheet,t)),(x*32,(y-5)*32))
        return f
    before,after=render(image,orig),render(img2,new)
    pixels=sum(a!=b for a,b in zip(before.getdata(),after.getdata(),strict=True))
    need(pixels>=1000 and before.getchannel("A").tobytes()==after.getchannel("A").tobytes(),
         "replacement not visible or original outline changed")
    pair=Image.new("RGBA",(before.width*2,before.height));pair.paste(before);pair.paste(after,(before.width,0))
    buf=BytesIO();pair.save(buf,format="PNG")
    return dict(author_route_map=104,existing_qa_reference=1026,documented_route_fragment_removed=True,
                repaired_visible_facade_cells=len(chips),rendered_rgb_pixels_changed=pixels,
                expected_source_city_facade_matches=len(duplicates),candidate_room_sha256=digest(blob),
                paired_standard_tile_render_sha256=digest(buf.getvalue()),same_native_collision_priority_terrain=True,
                historical_palette_rows_preserved=len(palette),same_original_alpha=True,
                direct_gate_unchanged=True,all_static_walkable_points_equal=True,source_events_unchanged=len(route.attrs["@events"]),
                runtime_map_id_changed=False,engine_tested=False,installed=False,exported=False)


if __name__=="__main__":
    cache=Path(sys.argv[1]).resolve(strict=True)
    temp=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    need(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and
         os.getenv("RUNNER_OS")=="Linux" and os.getenv("GITHUB_REPOSITORY")==
         "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
         os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-johto-jv15-route29-cropped-facades" and
         cache.is_relative_to(temp) and cache!=temp and not any(cache.iterdir()),"exact host scratch only")
    print("JOHTO_JV15_ROUTE29_NATIVE_FOREST_VISUAL_OK "+json.dumps(proof(exact(cache)),sort_keys=True),flush=True)
