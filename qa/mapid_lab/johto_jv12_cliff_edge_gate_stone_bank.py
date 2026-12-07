"""Feather the broken seams of an actual Cliff Edge Gate rock bank, not its route."""
from collections import Counter,deque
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

MAP="Data/Map095.rxdata"
ART="Graphics/Tilesets/Caves.png"
SOURCE_SHA="1a0dd95fbb2d099b8fc2255ef8d00eb14cc38ac08fedba6d7d5e8536e169d88e"
ART_SHA="2adc7757bffe8afdfd67aeb06c3c65dc49a8fc196268884368d43c0fa32ce814"
ADJ=((1,0),(-1,0),(0,1),(0,-1))


def exact(cache):
    members=("Data/MapInfos.rxdata",MAP,"Data/Tilesets.rxdata",ART)
    spec=geometry.reviewed()
    pins={n:spec[n] for n in members}
    raw=geometry.sevenzip_reader(Path(shutil.which("7z")).resolve(strict=True),
                                 source.acquire(cache,fetch_exact_author_archive),
                                 [geometry.ROOT+"/"+n for n in members])
    return geometry.checked_stream(raw,pins)


def largest_dry(cells,w,h,sig):
    available={(x,y) for y in range(h) for x in range(w)
               if cells[y*w+x] and all(not t or sig[t]==(0,0,0) for t in cells[y*w+x::w*h])}
    best=set()
    while available:
        init=min(available);available.remove(init)
        q=deque([init]);now={init}
        while q:
            a,b=q.popleft()
            for dx,dy in ADJ:
                p=(a+dx,b+dy)
                if p in available:
                    available.remove(p);now.add(p);q.append(p)
        if len(now)>len(best):
            best=now
    return best


def pixels(sheet,t):
    r,c=divmod(t-384,8)
    return sheet.crop((c*32,r*32,(c+1)*32,(r+1)*32)).tobytes()


def feather(art,area,x0,y0,bw,bh):
    nW,nH=bw*32,bh*32
    src=Image.new("RGBA",(nW,nH))
    for (x,y),b in area.items():
        src.paste(Image.frombytes("RGBA",(32,32),b),((x-x0)*32,(y-y0)*32))
    # Model neighbor differences only at real touching opaque rock. Feather a
    # few pixels inward across those seams; never color in transparent areas.
    out=src.copy()
    def seam(img):
        ans=0;count=0
        for x in range(32,nW,32):
            for y in range(1,nH-1):
                a,b=img.getpixel((x-1,y)),img.getpixel((x,y))
                if a[3]==b[3]==255:
                    ans+=sum(abs(a[k]-b[k]) for k in range(3));count+=1
        for y in range(32,nH,32):
            for x in range(1,nW-1):
                a,b=img.getpixel((x,y-1)),img.getpixel((x,y))
                if a[3]==b[3]==255:
                    ans+=sum(abs(a[k]-b[k]) for k in range(3));count+=1
        return ans,count
    for y in range(1,nH-1):
        for x in range(1,nW-1):
            a=src.getpixel((x,y))
            if a[3]!=255:
                continue
            adj=[]
            for pos,dim in ((x,nW),(y,nH)):
                block,rem=divmod(pos,32)
                dif=None
                if block and rem<=3:
                    dif=-1-2*rem
                elif block<dim//32-1 and rem>=28:
                    dif=2*(31-rem)+1
                adj.append(dif)
            samples=[src.getpixel((x+adj[0],y))] if adj[0] is not None else []
            if adj[1] is not None:
                samples.append(src.getpixel((x,y+adj[1])))
            samples=[b for b in samples if b[3]==255]
            # A shallow two-band highlight follows the whole solid bank,
            # while 100% of the original silhouette and external edges remain.
            mortar=((y+2)//6)%5
            light=(10 if mortar==1 else -7 if mortar==4 else 0)
            if min(x,y,nW-1-x,nH-1-y)<4:
                light=0
            r=[]
            for k in range(3):
                mixed=round((2*a[k]+sum(b[k] for b in samples))/(2+len(samples))) if samples else a[k]
                r.append(max(0,min(255,mixed+light)))
            out.putpixel((x,y),(*r,255))
    before,pairs=seam(src);after,pairs2=seam(out)
    need(pairs==pairs2 and src.getchannel("A").tobytes()==out.getchannel("A").tobytes(),
         "rock bank changed transparency or native seam coverage")
    return src,out,before,after,pairs


def verify(parts):
    need(digest(parts[MAP])==SOURCE_SHA and digest(parts[ART])==ART_SHA,"original room or atlas differs")
    room=loads(parts[MAP]);palettes=loads(parts["Data/Tilesets.rxdata"])
    registry=json.loads((ROOT/"qa/mapid_lab/johto_lab_candidate.json").read_bytes())["maps"]
    entry=[r for r in registry if r["source_id"]==95]
    need(len(entry)==1 and (entry[0]["id"],entry[0]["title"],entry[0]["sha256"])==(1017,"Cliff Edge Gate",SOURCE_SHA)
         and text(loads(parts["Data/MapInfos.rxdata"])[95].attrs["@name"])=="Cliff Edge Gate"
         and room.attrs["@tileset_id"]==22,"not the exact authored Cliff Edge Gate shelter")
    layers,packed=table_values(room.attrs["@data"].data,3)
    w,h,d=layers;n=w*h
    need(d==3,"unknown layers")
    pal=palettes[22]
    need(text(pal.attrs["@tileset_name"])=="Caves","not the native Caves tile palette")
    sig=tuple(zip(*(table_values(pal.attrs[k].data,1)[1] for k in TABLES),strict=True))
    need(all(0<=t<len(sig) for t in packed),"unknown tile metadata")
    dry=largest_dry(packed,w,h,sig)
    events=room.attrs["@events"]
    protect={(e.attrs["@x"],e.attrs["@y"]) for e in events.values()}
    sheet=Image.open(BytesIO(parts[ART])).convert("RGBA")
    limit=min(len(sig),384+sheet.height//32*8)
    top={}
    swatch={}
    for y in range(3,h-3):
        for x in range(3,w-3):
            if any(max(abs(x-a),abs(y-b))<=4 for a,b in protect):
                continue
            c=y*w+x
            z=next((z for z in (2,1,0) if packed[c+z*n]),None)
            if z is None:
                continue
            t=packed[c+z*n]
            if not 384<=t<limit or sig[t][0]&15!=15 or sig[t][2]!=0:
                continue
            if t not in swatch:
                swatch[t]=pixels(sheet,t)
            if swatch[t][3::4].count(255)>=750:
                top[(x,y)]=(z,t)
    choices=[]
    for bw,bh in ((4,2),(2,4),(3,2),(2,3)):
        for x,y in top:
            region={(a,b) for a in range(x,x+bw) for b in range(y,y+bh)}
            if not region<=top.keys() or len({top[c][0] for c in region})!=1:
                continue
            looks={c for c in region if any((c[0]+dx,c[1]+dy) in dry for dx,dy in ADJ)}
            if len(looks)<2:
                continue
            identity=Counter(top[c][1] for c in region)
            if len(identity)<2:
                continue
            bundle={c:swatch[top[c][1]] for c in region}
            before,after,s0,s1,count=feather(sheet,bundle,x,y,bw,bh)
            if count<128 or s0<900 or s1*4>s0*3:
                continue
            changed=sum(a!=b for a,b in zip(before.getdata(),after.getdata(),strict=True))
            if changed<1700:
                continue
            choices.append((-len(region),s1-s0,-len(looks),x,y,bw,bh,after,s0,s1,count,changed))
    need(choices,"source contains no eligible contiguous local outcrop with substantial seam repair")
    _,_,_,x,y,bw,bh,crop,s0,s1,ed,px=min(choices,key=lambda a:a[:7])
    new=list(packed);chips=[];flags=[];index=[]
    for oy in range(bh):
        for ox in range(bw):
            a,b=x+ox,y+oy;z,t=top[(a,b)]
            candidate=crop.crop((ox*32,oy*32,(ox+1)*32,(oy+1)*32)).tobytes()
            ref=swatch[t]
            if ref==candidate:
                continue
            need(ref[3::4]==candidate[3::4],"per-chip silhouette changed")
            chips.append([candidate[i:i+128] for i in range(0,len(candidate),128)])
            flags.append(sig[t]);index.append(b*w+a+z*n)
    need(len(chips)>=6,"not enough actual solid tiles repaired")
    proposed_pal=deepcopy(palettes)
    art,start=extend_tileset(proposed_pal,22,"BLUE_JOHTO_PREVIEW_CliffGateCladding",parts[ART],chips,flags)
    result_meta=tuple(zip(*(table_values(proposed_pal[-1].attrs[k].data,1)[1] for k in TABLES),strict=True))
    need(proposed_pal[:-1]==palettes and result_meta[:len(sig)]==sig and start==len(sig)
         and result_meta[start:start+len(chips)]==tuple(flags),"old cave metadata or scratch chip flags changed")
    for i,k in enumerate(index):
        new[k]=start+i
    candidate=deepcopy(room)
    candidate.attrs["@tileset_id"]=len(palettes)
    candidate.attrs["@data"].data=struct.pack("<5I",3,*layers,len(new))+struct.pack(f"<{len(new)}H",*new)
    blob=serialize(candidate)
    got=loads(blob)
    check_shape,check=table_values(got.attrs["@data"].data,3)
    need(check_shape==layers and all(v==got.attrs[k] for k,v in room.attrs.items() if k not in ("@data","@tileset_id")) and
         {i for i,(a,b) in enumerate(zip(packed,check,strict=True)) if a!=b}==set(index) and
         all(sig[a]==result_meta[b] for a,b in zip(packed,check,strict=True)) and
         largest_dry(check,w,h,result_meta)==dry,"native route, event, warp or a non-local tile changed")
    art2=Image.open(BytesIO(art)).convert("RGBA")
    need(art2.crop((0,0,sheet.width,sheet.height)).tobytes()==sheet.tobytes(),"shared donor atlas changed")
    def show(picture,grid):
        a=Image.new("RGBA",((bw+4)*32,(bh+4)*32))
        for yy in range(y-2,y+bh+2):
            for xx in range(x-2,x+bw+2):
                for z in range(3):
                    t=grid[yy*w+xx+z*n]
                    if t>=384:
                        chip=Image.frombytes("RGBA",(32,32),pixels(picture,t))
                        a.alpha_composite(chip,((xx-x+2)*32,(yy-y+2)*32))
        return a
    before,after=show(sheet,packed),show(art2,check)
    changed=sum(a!=b for a,b in zip(before.getdata(),after.getdata(),strict=True))
    need(changed==px and before.getchannel("A").tobytes()==after.getchannel("A").tobytes(),
         "composited bank no longer matches the approved visible repair")
    pair=Image.new("RGBA",(before.width*2,before.height));pair.paste(before);pair.paste(after,(before.width,0))
    out=BytesIO();pair.save(out,format="PNG")
    return {"author_map":95,"existing_qa_reference":1017,"source_map_sha256":SOURCE_SHA,"source_atlas_sha256":ART_SHA,
            "map_dimensions":[w,h],"repaired_original_wall_tiles":len(chips),"wall_bank":[x,y,bw,bh],
            "before_neighbor_color_error":s0,"after_neighbor_color_error":s1,"opaque_seam_pixel_pairs":ed,
            "rendered_rgb_pixels_changed":changed,"before_after_render_sha256":digest(out.getvalue()),
            "candidate_map_sha256":digest(blob),"dry_component_cells_preserved":len(dry),
            "original_native_tile_flags_all_preserved":True,"author_events_preserved":len(events),
            "original_shared_atlas_unchanged":True,"source_map_id_modified":False,
            "exported":False,"installed":False,"game_tested":False}


if __name__=="__main__":
    cache=Path(sys.argv[1]).resolve(strict=True)
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    need(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and
         os.getenv("RUNNER_OS")=="Linux" and os.getenv("GITHUB_REPOSITORY")==
         "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
         os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-johto-jv12-cliff-edge-gate-stone-bank" and
         cache.is_relative_to(tmp) and cache!=tmp and not any(cache.iterdir()),"isolated hosted Linux source only")
    print("JOHTO_JV12_CLIFF_EDGE_GATE_SOLID_BANK_VISUAL_OK "+json.dumps(verify(exact(cache)),sort_keys=True),flush=True)
