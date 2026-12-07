"""Recognizable paving at the two actual authored Union Cave entrances."""
from copy import deepcopy
from io import BytesIO
import json
import os
from pathlib import Path
import shutil
import struct
import sys

from PIL import Image
from johto_jv05_violet_gym_approach_floor import ROOT,require
from johto_jv06_violet_gym_scratch import files,sha
from johto_jv01_elm_composed_floor import fetch_exact_author_archive
from qa.unified_campaign import johto_author_geometry as geometry
from qa.unified_campaign import johto_author_new_bark as opening
from qa.unified_campaign import johto_author_preview as preview
from qa.unified_campaign import johto_native_overlay as overlay
from qa.unified_campaign import johto_union_cave_trial as union
from server.ruby_marshal import loads,text

sys.path.insert(0,str(ROOT/"scripts/regions"))
from build_johto_elm_lab_v1 import table_values
from johto_visual import TABLES,extend_tileset

W=H=86
N=W*H
ASSET="Graphics/Tilesets/BLUE_JOHTO_PREVIEW_Caves.png"
GFX="BLUE_JOHTO_PREVIEW_UnionCaveLandmarks"
TEMP_ART=f"Graphics/Tilesets/{GFX}.png"
ORIGINAL="aba654fb05704c387851a4aa6c09ff66029a3508406c69c28b3cb6a74e4b3fd5"
CAVES="2adc7757bffe8afdfd67aeb06c3c65dc49a8fc196268884368d43c0fa32ce814"


def signatures(tiles):
    return tuple(zip(*(table_values(tiles.attrs[n].data,1)[1] for n in TABLES),strict=True))


def exact_original(directory):
    p=directory/"Data/Map110.rxdata"
    require(p.is_file() and sha(p.read_bytes())==ORIGINAL,"source does not contain exact reviewed Map110")
    room=loads(p.read_bytes())
    registry=json.loads((ROOT/"qa/mapid_lab/johto_lab_candidate.json").read_bytes())["maps"]
    rows=[r for r in registry if r["source_id"]==110]
    require(len(rows)==1 and
            (rows[0]["id"],rows[0]["title"],rows[0]["tileset"],rows[0]["sha256"])==(1032,"Union Cave",22,ORIGINAL)
            and room.attrs["@tileset_id"]==22,"source attribution changed")


def style(art,key):
    # Inset stone markers, not tiles with any navigation or sight semantics.
    face=bytearray(art)
    for y in range(5,27):
        for x in range(5,27):
            i=4*(32*y+x)
            if face[i+3]!=255:
                continue
            d=abs(x-15)+abs(y-15)
            if key=="north" and (7<=d<=11 or (x in (14,15) and 12<=y<=17)):
                val=(164,193,194) if (x+y)%3 else (108,143,150)
            elif key=="south" and (8<=max(abs(x-15),abs(y-15))<=10 or
                                   (13<=x<=17 and 13<=y<=17)):
                val=(207,171,102) if (x+y)%3 else (149,112,73)
            else:
                continue
            face[i:i+3]=bytes(val)
    change=sum(art[i:i+3]!=face[i:i+3] for i in range(0,len(art),4))
    require(art[3::4]==face[3::4],"marker changed source transparency")
    return bytes(face),change


def patch(game,source,payload,claims,scenario):
    exact_original(source)
    classes,_,_,_,encode,_=opening.gate.tools(ROOT)
    staged,trial=union.mount(payload,scenario,opening.gate.tools(ROOT))
    base={**payload,**staged}
    outside_id,mid=trial["ids"]
    rel=f"Data/Map{mid:03d}.rxdata"
    front=f"Data/Map{outside_id:03d}.rxdata"
    require(claims[rel] is None and not (game/rel).exists() and
            scenario["runtime_ids_only"] is True and 800<=mid<1000 and
            mid not in overlay.native_claims(game,loads(overlay.read(game,overlay.INFOS))),
            "interior slot is not the existing scratch-only one")
    bmp=base[ASSET]
    require(sha(bmp)==CAVES,"not the exact reviewed Caves.png used by Map110")
    art=Image.open(BytesIO(bmp)).convert("RGBA")
    stage_room=loads(base[rel])
    outside=loads(base[front])
    palette=loads(base[overlay.TILES])
    oldslot=stage_room.attrs["@tileset_id"]
    require(text(palette[oldslot].attrs["@tileset_name"])=="BLUE_JOHTO_PREVIEW_Caves" and
            len(stage_room.attrs["@events"])==len(outside.attrs["@events"])==2,
            "cave atlas or verified dual-mouth triggers differ")
    # This read-only terrain helper deliberately accepts geometry-only input.
    # Keep and compare the real room/events separately; strip them only in the
    # temporary terrain-view argument for the baseline and candidate.
    def ground(room,tiles):
        geometry_view=deepcopy(room)
        geometry_view.attrs["@events"]={}
        return union.geo.Ground(geometry_view,tiles)
    geom=ground(stage_room,palette)
    union.checked_geometry(ground(outside,palette),geom)
    start,other=union.NORTH_APRON,union.SOUTH_APRON
    door={union.NORTH_OUT,union.SOUTH_OUT,start,other}
    raw=stage_room.attrs["@data"].data
    shape,old=table_values(raw,3)
    sig=signatures(palette[oldslot])
    require(shape==(W,H,3) and shaft(geom,start,other)==112,"original dry route has changed")
    def get(tile):
        row,col=divmod(tile-384,8)
        return art.crop((32*col,32*row,32*(col+1),32*(row+1))).tobytes()
    chosen={}
    per={}
    for name,anchor in (("north",start),("south",other)):
        X,Y=anchor
        walk=union.geo.walk(geom,anchor,(union.NORTH_OUT,union.SOUTH_OUT))
        candidates=[]
        for y in range(Y-7,Y+8):
            for x in range(X-7,X+8):
                q=y*W+x
                a=(x,y)
                cost=abs(x-X)+abs(y-Y)
                # Existing thresholds and whole protected door frame row are untouched.
                if a in door or y in (union.NORTH_OUT[1],union.SOUTH_OUT[1]) or a not in walk or not 2<=cost<=9:
                    continue
                if not union.geo.dry(geom,a):
                    continue
                visible_layer=max((z for z in range(3) if old[q+z*N]),default=-1)
                if visible_layer<0:
                    continue
                iq=q+visible_layer*N
                t=old[iq]
                if not 384<=t<min(len(sig),384+art.height//32*8) or sig[t][0]&15==15 or sig[t][1]!=0:
                    continue
                swatch,visible=style(get(t),name)
                if visible>=120:
                    candidates.append((cost,abs(x-X),y,x,iq,swatch,visible))
        require(len(candidates)>=3,"no safe visible three-stone motif at "+name+" entrance")
        points=sorted(candidates)[:3]
        per[name]=[[x,y] for _,_,y,x,_,_,_ in points]
        chosen.update({q:(blob,np) for _,_,_,_,q,blob,np in points})
    require(len(chosen)==6,"northern and southern entrance motifs would overlap")
    p2=deepcopy(palette)
    chips=[[b[i:i+128] for i in range(0,len(b),128)] for b,_ in chosen.values()]
    inherited=[sig[old[q]] for q in chosen]
    new_art,first=extend_tileset(p2,oldslot,GFX,bmp,chips,inherited)
    sig2=signatures(p2[-1])
    require(p2[:-1]==palette and sig2[:len(sig)]==sig and first==len(sig) and
            sig2[first:first+len(chips)]==tuple(inherited),"shared cave slots or behavior changed")
    new=list(old)
    for i,q in enumerate(chosen):
        new[q]=first+i
    candidate=deepcopy(stage_room)
    candidate.attrs["@tileset_id"]=len(palette)
    candidate.attrs["@data"].data=struct.pack("<5I",3,*shape,len(new))+struct.pack(f"<{len(new)}H",*new)
    binary=encode(candidate,classes)
    read=loads(binary)
    altered=ground(read,p2)
    require(all(sig[a]==sig2[b] for a,b in zip(old,new,strict=True)) and
            {i for i,(a,b) in enumerate(zip(old,new,strict=True)) if a!=b}==chosen.keys() and
            all(v==read.attrs[k] for k,v in stage_room.attrs.items() if k not in ("@data","@tileset_id")) and
            shaft(altered,start,other)==112 and
            all(union.geo.walk(geom,p,tuple(q for q in (union.NORTH_OUT,union.SOUTH_OUT) if q!=q1))==
                union.geo.walk(altered,p,tuple(q for q in (union.NORTH_OUT,union.SOUTH_OUT) if q!=q1))
                for p,q1 in ((start,union.SOUTH_OUT),(other,union.NORTH_OUT))),
            "cave path, warp, collision, priority or terrain changed")
    # Full source atlas prefix plus both doorway crops, never export.
    art2=Image.open(BytesIO(new_art)).convert("RGBA")
    require(art2.crop((0,0,art.width,art.height)).tobytes()==art.tobytes(),"shared donor graphics mutated")
    def draw(sheet,grid,anchor):
        X,Y=anchor
        canvas=Image.new("RGBA",(15*32,15*32))
        for y in range(Y-7,Y+8):
            for x in range(X-7,X+8):
                for z in range(3):
                    t=grid[y*W+x+z*N]
                    if t>=384:
                        r,c=divmod(t-384,8)
                        canvas.alpha_composite(sheet.crop((32*c,32*r,32*(c+1),32*(r+1))),
                                               ((x-X+7)*32,(y-Y+7)*32))
        return canvas
    render=Image.new("RGBA",(30*32,30*32))
    visible=0
    for i,a in enumerate((start,other)):
        before=draw(art,old,a);after=draw(art2,new,a)
        diffs=sum(before.getpixel((x,y))!=after.getpixel((x,y)) for y in range(before.height) for x in range(before.width))
        require(diffs>=360 and before.getchannel("A").tobytes()==after.getchannel("A").tobytes(),
                "physical doorway motif not distinct or surface transparency changed")
        visible+=diffs
        render.paste(before,(0,i*before.height))
        render.paste(after,(before.width,i*before.height))
    out=BytesIO();render.save(out,format="PNG")
    improvements={rel:binary,TEMP_ART:new_art,overlay.TILES:encode(p2)}
    receipt={"exact_project_room":"Union Cave 1F","source_map":110,"existing_qa_reference":1032,
             "temporary_legacy_slot":mid,"from_author_map_sha256":ORIGINAL,"original_caves_atlas_sha256":CAVES,
             "north_and_south_landmark_cells":per,"changed_original_surface_cells":len(chosen),"visible_pixels_changed":visible,
             "paired_render_size":list(render.size),"paired_render_sha256":sha(out.getvalue()),
             "same_112_step_cave_path_both_ways":True,"original_entrance_fixture_cells_preserved":True,
             "preserved_dual_mouth_transfers":4,"changed_events":0,"full_native_signatures_preserved":True,
             "original_palette_rows_unchanged":len(palette),"new_runtime_map_id_registered":False,
             "candidate_room_sha256":sha(binary),"engine_run":False,"installed_maps_changed":0}
    return base,improvements,receipt


def shaft(ground,start,other):
    return union.geo.walk(ground,start,(union.NORTH_OUT,)).get(union.SOUTH_OUT)


def run(root):
    root=root.resolve(strict=True);tmp=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    require(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and
            os.getenv("RUNNER_OS")=="Linux" and os.getenv("GITHUB_REPOSITORY")==
            "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
            os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-johto-jv11-union-cave-wayfinding" and
            root.is_relative_to(tmp) and root.name.startswith("blue-johto-native-"),
            "disposable Linux scratch only")
    game=root/"game";original=files(game)
    opening.check_base(game)
    seven=Path(shutil.which("7z")).resolve(strict=True)
    read=lambda archive,names:geometry.sevenzip_reader(seven,archive,names)
    source=geometry.prepare(root/".blue-work",read=read,fetch=fetch_exact_author_archive)
    preview.prepare_preview(root,project=ROOT,compact_paths=True)
    stage,receipt=opening.prepare(root,project=ROOT,read=read,compact_paths=True)
    require(receipt["can_install"] is False,"expected the exact disposable preview")
    p,prior,sc=overlay.build(game,stage,opening.canonical_pbs(root,ROOT,read=read),project=ROOT)
    base,delta,result=patch(game,source,p,prior,sc)
    require(TEMP_ART not in base and TEMP_ART not in original and set(base)==set(p) and len(delta)==3,
            "unexpected extra runtime file")
    dest=root/"native-game";shutil.copytree(game,dest,ignore=shutil.ignore_patterns(".git"))
    overlay.apply_to_copy(game,dest,{**base,**delta},{**prior,TEMP_ART:None})
    mounted=files(dest)
    require(original==files(game) and all(mounted[k]==sha(v) for k,v in delta.items()) and
            not set(original).intersection(k for k in base if overlay.FILE.fullmatch(Path(k).name)),
            "stock source map was modified")
    print("JOHTO_JV11_UNION_CAVE_LANDMARKS_EXACT_SCRATCH_OK "+json.dumps(result,sort_keys=True),flush=True)


if __name__=="__main__":
    run(Path(sys.argv[1]))
