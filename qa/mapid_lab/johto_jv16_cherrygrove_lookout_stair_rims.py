"""Distinguish Cherrygrove's already-solid lookout rims from the visible stairs."""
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
from johto_visual import TABLES,extend_tileset
from qa.unified_campaign.johto_author_r29_gate import Ground,GATES

MAP="Data/Map080.rxdata"
ART="Graphics/Tilesets/JohtoCompactExterior.png"
MAP_SHA="8d093bea6142e2d809f2c3371f44c19a14443db1a3189ddadbeb5b2b0c33f2d6"
ART_SHA="4e44c1435579c9c6b15680d0fedb18f41d98651b6d1112d5b16ec089ba5454f2"
RIM={(x,y) for x in range(33,39) for y in (15,16,17)}
LEGACY_LANDINGS={(36,17),(33,16),(34,16),(37,17)}


def exact(cache):
    members=("Data/MapInfos.rxdata",MAP,"Data/Tilesets.rxdata",ART)
    known=geometry.reviewed()
    pins={n:known[n] for n in members}
    raw=geometry.sevenzip_reader(Path(shutil.which("7z")).resolve(strict=True),
                                 source.acquire(cache,fetch_exact_author_archive),
                                 [geometry.ROOT+"/"+n for n in members])
    return geometry.checked_stream(raw,pins)


def source_chip(sheet,t):
    row,col=divmod(t-384,8)
    return sheet.crop((col*32,row*32,(col+1)*32,(row+1)*32))


def distinguish(tile):
    """Deepen the existing opaque vertical wall face, leaving a stone lip."""
    src=tile.tobytes()
    out=bytearray(src)
    for y in range(2,31):
        for x in range(2,31):
            p=(32*y+x)*4
            if src[p+3]<160:
                continue
            # Do not resemble luminous guidance or change occupied silhouette.
            # Native stone texture remains while the lip/body look less like
            # the separate traversable horizontal step.
            if y in (8,9):
                dr,dg,db=(13,10,4)
            elif y>=12:
                # A dark vertical face is visibly different from the tread.
                dr,dg,db=(-23,-24,-20) if y%7 not in (0,1) else (-16,-17,-13)
            else:
                dr,dg,db=(-8,-10,-8)
            vals=(dr,dg,db)
            out[p:p+3]=bytes(min(255,max(0,src[p+i]+vals[i])) for i in range(3))
    need(src[3::4]==out[3::4],"solid stair rim alpha changed")
    return bytes(out),sum(src[k:k+3]!=out[k:k+3] for k in range(0,len(src),4))


def ground(room,palette):
    inert=deepcopy(room);inert.attrs["@events"]={}
    return Ground(inert,palette)


def proof(parts):
    raw=parts[MAP];city=loads(raw);infos=loads(parts["Data/MapInfos.rxdata"])
    stock=loads(parts["Data/Tilesets.rxdata"]);native=stock[23]
    manifest=json.loads((ROOT/"qa/mapid_lab/johto_lab_candidate.json").read_bytes())["maps"]
    expected=[r for r in manifest if r["source_id"]==80]
    need(len(expected)==1 and expected[0]["id"]==1003 and expected[0]["sha256"]==MAP_SHA and
         digest(raw)==MAP_SHA and digest(parts[ART])==ART_SHA and
         text(infos[80].attrs["@name"])=="Cherrygrove City" and city.attrs["@tileset_id"]==23 and
         text(native.attrs["@tileset_name"])=="JohtoCompactExterior","exact donor stairs or exterior sheet drifted")
    shape,orig=table_values(city.attrs["@data"].data,3);w,h,d=shape;n=w*h
    sig=tuple(zip(*(table_values(native.attrs[k].data,1)[1] for k in TABLES),strict=True))
    need(w>=40 and h>=20 and d==3 and all(t<len(sig) for t in orig),"unknown lookout map dimensions")
    g0=ground(city,stock)
    blocked=[(x,16) for x in range(34,38) if not g0.plain((x,16))]
    adjacent_walk=[(x,y) for y in (15,17) for x in range(34,38) if g0.plain((x,y))]
    print("JOHTO_JV16_LOOKOUT_SOURCE_GEOMETRY "+json.dumps(
          {"middle_blocked":blocked,"neighboring_walkable":adjacent_walk,
           "middle_layer_stacks":[[x,[orig[16*w+x+z*n] for z in range(3)]] for x in range(34,38)]},
          sort_keys=True),flush=True)
    need(len(blocked)>=1 and len(adjacent_walk)>=1,
         "authored donor has no mixed accessible treads and blocked middle riser at documented coordinates")
    original_events=city.attrs["@events"]
    protect=set(LEGACY_LANDINGS)|set(GATES[80][:2])|{(e.attrs["@x"],e.attrs["@y"]) for e in original_events.values()}
    sheet=Image.open(BytesIO(parts[ART])).convert("RGBA")
    candidates=[];indices=[];old_flags=[];modified=[]
    for x,y in sorted(RIM):
        if (x,y) in protect or g0.plain((x,y)):
            continue
        i=y*w+x
        z=next((z for z in (2,1,0) if orig[i+z*n]),None)
        if z is None:
            continue
        t=orig[i+z*n]
        # Only solid topmost native stone; no dry route, staircase tread,
        # water or tree substitution, no automatic movement changes.
        if not 384<=t<384+sheet.height//32*8 or sig[t][0]&15!=15 or sig[t][2]!=0:
            continue
        point=source_chip(sheet,t)
        alt,count=distinguish(point)
        if count<180:
            continue
        indices.append(i+z*n)
        old_flags.append(sig[t])
        candidates.append([alt[k:k+128] for k in range(0,len(alt),128)])
        modified.append([x,y,z])
    need(len(candidates)>=4 and any(y==16 for x,y,z in modified),
         "fewer than four solid visible lookout risers can be safely clarified")
    trial=deepcopy(stock)
    atlas,first=extend_tileset(trial,23,"BLUE_JOHTO_PREVIEW_LookoutStairRim",parts[ART],candidates,old_flags)
    trial_sig=tuple(zip(*(table_values(trial[-1].attrs[k].data,1)[1] for k in TABLES),strict=True))
    edit=list(orig)
    for i,p in enumerate(indices):edit[p]=first+i
    variant=deepcopy(city)
    variant.attrs["@tileset_id"]=len(stock)
    variant.attrs["@data"].data=struct.pack("<5I",3,*shape,len(edit))+struct.pack(f"<{len(edit)}H",*edit)
    blob=serialize(variant);b=loads(blob)
    shape2,result=table_values(b.attrs["@data"].data,3)
    g1=ground(b,trial)
    need(trial[:-1]==stock and trial_sig[:len(sig)]==sig and trial_sig[first:first+len(old_flags)]==tuple(old_flags) and
         shape2==shape and {i for i,(a,v) in enumerate(zip(orig,result,strict=True)) if a!=v}==set(indices) and
         all(sig[a]==trial_sig[v] for a,v in zip(orig,result,strict=True)) and
         all(a==b.attrs[k] for k,a in city.attrs.items() if k not in ("@data","@tileset_id")) and
         all(g0.plain((x,y))==g1.plain((x,y)) for x in range(w) for y in range(h)),
         "altered original route/gate/event behavior or shared palette")
    extra=Image.open(BytesIO(atlas)).convert("RGBA")
    need(extra.crop((0,0,sheet.width,sheet.height)).tobytes()==sheet.tobytes(),"original historical atlas overwritten")
    def render(art,cells):
        f=Image.new("RGBA",(10*32,9*32))
        for y in range(12,21):
            for x in range(31,41):
                for z in range(3):
                    t=cells[y*w+x+z*n]
                    if t>=384:
                        f.alpha_composite(source_chip(art,t),((x-31)*32,(y-12)*32))
        return f
    before,after=render(sheet,orig),render(extra,result)
    pix=sum(v!=k for v,k in zip(before.getdata(),after.getdata(),strict=True))
    print("JOHTO_JV16_LOOKOUT_VISIBLE_PIXELS "+json.dumps({"changed":pix,"cells":len(indices),
          "alpha_unchanged":before.getchannel("A").tobytes()==after.getchannel("A").tobytes()}),flush=True)
    need(before.getchannel("A").tobytes()==after.getchannel("A").tobytes() and pix>=1800,
         "stair risk area is not visibly distinguished")
    pair=Image.new("RGBA",(before.width*2,before.height))
    pair.paste(before);pair.paste(after,(before.width,0))
    im=BytesIO();pair.save(im,format="PNG")
    return dict(donor_map=80,existing_qa_reference=1003,source_sha256=MAP_SHA,
                solid_rim_cells_visually_distinguished=modified,pixels_changed=pix,
                before_after_standard_tile_render_sha256=digest(im.getvalue()),candidate_room_sha256=digest(blob),
                original_shared_palette_rows_unchanged=len(stock),original_collision_priority_terrain_unchanged=True,
                original_room_events_unchanged=len(original_events),original_route_and_landing_points_unchanged=True,
                original_source_dry_grid_unchanged=True,stair_trap_gameplay_fix=False,new_ids_registered=False,
                engine_tested=False,installed=False,source_files_overwritten=False)


if __name__=="__main__":
    cache=Path(sys.argv[1]).resolve(strict=True)
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    need(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and
         os.getenv("RUNNER_OS")=="Linux" and os.getenv("GITHUB_REPOSITORY")==
         "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
         os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-johto-jv16-cherrygrove-lookout-stair-rims" and
         cache.is_relative_to(tmp) and cache!=tmp and not any(cache.iterdir()),"exact host scratch only")
    print("JOHTO_JV16_CHERRYGROVE_LOOKOUT_SOLID_RIMS_OK "+json.dumps(proof(exact(cache)),sort_keys=True),flush=True)
