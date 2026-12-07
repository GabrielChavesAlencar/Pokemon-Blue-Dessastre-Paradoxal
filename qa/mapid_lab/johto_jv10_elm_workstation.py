"""Identify Elm's actual diagnostic fixtures in the composed room without touching play."""
from copy import deepcopy
from io import BytesIO
import json
import os
from pathlib import Path
import shutil
import struct
import sys

from PIL import Image

from johto_jv01_elm_composed_floor import (
    PROJECT, need, digest, fetch_exact_author_archive, preview, geometry, opening,
    exact_lab_art, compose, LAB_GRAPHIC, ROOM_PRE_REBASE_SHA,
    APPROACH, BALLS, ELM, DOOR, FROM_TOWN, EVENT_CLASSES,
    loads, serialize, text, table_values
)
from build_johto_elm_lab_v1 import tile, blueprint
from johto_visual import extend_tileset

W,H,D=20,16,3
N=W*H
GFX="BLUE_JOHTO_ELM_QA_WORKSTATION"
INPUT_SHA="39fef3a3c34a7027fe2e46f9e0cf9282a8d48338cc3bb4491bbac37f888a24d4"
SIG=("@passages","@priorities","@terrain_tags")
PLANNED={
    **{(x,y):("diagnostics",tile(257+y-3,x-14))
       for x in range(14,18) for y in (3,4)},
    **{(16,y):("scanner",tile(266+y-8,6)) for y in (8,9)},
}


def signatures(p):
    return tuple(zip(*(table_values(p.attrs[k].data,1)[1] for k in SIG),strict=True))


def alter(original,kind,xy):
    """Distinct on/dark screen lines within opaque hardware art; no footprint change."""
    after=bytearray(original)
    for y in range(6,22):
        for x in range(6,26):
            i=4*(32*y+x)
            if original[i+3]!=255:
                continue
            if x in (6,25) or y in (6,21):
                rgb=(17,43,52) if kind=="diagnostics" else (55,39,25)
            else:
                rgb=(29,68,78) if kind=="diagnostics" else (104,64,30)
                if y in (9,12,15) and 9<=x<=((22 if xy[0]%2==0 else 20)-(y%3)):
                    rgb=(103,209,184) if kind=="diagnostics" else (244,181,78)
                if y in (17,18) and x in (9,10,12,13):
                    rgb=(86,158,98) if kind=="diagnostics" else (200,134,59)
            after[i:i+3]=bytes(rgb)
    edited=sum(original[i:i+3]!=after[i:i+3] for i in range(0,len(after),4))
    need(original[3::4]==after[3::4],"diagnostic art changed furniture shape")
    return bytes(after),edited


def probe(raw,palette_blob,atlas,atlas_sources):
    need(digest(raw)==ROOM_PRE_REBASE_SHA and exact_lab_art(atlas,atlas_sources),
         "not the actual previously authenticated Elm room/official atlas")
    room=loads(raw)
    palettes=loads(palette_blob)
    tid=room.attrs["@tileset_id"]
    original=palettes[tid]
    need(text(original.attrs["@tileset_name"])=="BLUE_JOHTO_ELM_INSIDE",
         "actual room lost the existing private Elm-specific palette")
    sig=signatures(original)
    expected,description=blueprint(tuple(x[0] for x in sig))
    shape,cells=table_values(room.attrs["@data"].data,3)
    _,uncomposed=table_values(expected,3)
    furnishings={r["name"]:(r["x"],r["y"],r["width"],r["height"]) for r in description["furniture"]}
    need(furnishings["diagnostics_computer"]==(14,3,4,3) and furnishings["lab_scanner"]==(16,8,1,3)
         and shape==(W,H,D),"fixture identity or coordinates changed")
    protected=set((*APPROACH,*BALLS,ELM,DOOR,FROM_TOWN))
    protected.update((e.attrs["@x"],e.attrs["@y"]) for e in room.attrs["@events"].values())
    need(len(room.attrs["@events"])==5 and not (protected & PLANNED.keys()),"starter/Elm/door cell would change")
    image=Image.open(BytesIO(atlas)).convert("RGBA")
    def sample(img,tid):
        row,col=divmod(tid-384,8)
        return img.crop((col*32,row*32,col*32+32,row*32+32))
    indices=[];chips=[];flags=[];coverage={"diagnostics":0,"scanner":0}
    planned=list(cells)
    for (x,y),(kind,t) in PLANNED.items():
        i=y*W+x+2*N
        need(cells[i]==uncomposed[i]==t,"no authored equipment chip at expected fixture position")
        cand,n=alter(sample(image,t).tobytes(),kind,(x,y))
        if n<100:
            continue
        coverage[kind]+=1
        indices.append(i)
        chips.append([cand[i:i+128] for i in range(0,len(cand),128)])
        flags.append(sig[t])
    need(coverage["diagnostics"]>=5 and coverage["scanner"]>=1,
         "original equipment panes cannot support intended visible indicators")
    next_palette=deepcopy(palettes)
    new_art,first=extend_tileset(next_palette,tid,GFX,atlas,chips,flags)
    next_palette[tid]=next_palette.pop()
    next_palette[tid].attrs["@id"]=tid  # same dedicated slot in this one isolated visual branch
    new_sig=signatures(next_palette[tid])
    need(len(next_palette)==len(palettes) and all(a==b for i,(a,b) in enumerate(
         zip(palettes,next_palette,strict=True)) if i!=tid) and new_sig[:len(sig)]==sig
         and new_sig[first:first+len(flags)]==tuple(flags),
         "shared palette or authored fixture metadata changed")
    for n,i in enumerate(indices):
        planned[i]=first+n
    edited=deepcopy(room)
    edited.attrs["@data"].data=struct.pack("<5I",3,*shape,len(planned))+struct.pack(f"<{len(planned)}H",*planned)
    changed=serialize(edited,EVENT_CLASSES)
    check=loads(changed)
    shape2,actual=table_values(check.attrs["@data"].data,3)
    need(shape2==shape and {i for i,(a,b) in enumerate(zip(cells,actual,strict=True)) if a!=b}==set(indices)
         and all(sig[a]==new_sig[b] for a,b in zip(cells,actual,strict=True))
         and all(v==check.attrs[k] for k,v in room.attrs.items() if k!="@data"),
         "a warp, actor, tile footprint, priority, passability or terrain changed")
    added=Image.open(BytesIO(new_art)).convert("RGBA")
    need(added.crop((0,0,image.width,image.height)).tobytes()==image.tobytes(),
         "original dedicated fixture atlas pixels changed")
    def render(sheet,grid):
        frame=Image.new("RGBA",(6*32,10*32))
        for y in range(2,12):
            for x in range(13,19):
                for z in range(3):
                    t=grid[y*W+x+z*N]
                    if t:
                        need(t>=384,"render crop uses an unapproved autotile")
                        frame.alpha_composite(sample(sheet,t),((x-13)*32,(y-2)*32))
        return frame
    a,b=render(image,cells),render(added,actual)
    visible=set();pixels=0
    for y in range(a.height):
        for x in range(a.width):
            if a.getpixel((x,y))!=b.getpixel((x,y)):
                pixels+=1;visible.add((x//32+13,y//32+2))
    eligible={(i%W,(i%N)//W) for i in indices}
    need(visible==eligible and pixels>=700 and
         a.getchannel("A").tobytes()==b.getchannel("A").tobytes(),"equipment replacement was not meaningfully visible")
    pair=Image.new("RGBA",(a.width*2,a.height));pair.paste(a);pair.paste(b,(a.width,0))
    result=BytesIO();pair.save(result,format="PNG")
    return {"fixture_cells":coverage,"visible_pixels_changed":pixels,"original_map_sha256":digest(raw),
            "candidate_map_sha256":digest(changed),"original_atlas_encoding_reviewed":digest(atlas)==INPUT_SHA,
            "candidate_atlas_sha256":digest(new_art),"published_map_id_changed":False,
            "map_files_exported":0,"same_dedicated_palette_slot":tid,"shared_palettes_changed":0,
            "matched_full_native_flags":True,"alpha_mask_changed":False,"unchanged_room_events":5,
            "protected_actor_and_door_cells":len(protected),"render_crop_size":list(pair.size),
            "paired_render_sha256":digest(result.getvalue()),"installer_changed":False,"gameplay_tested":False}


def main(root):
    root=root.resolve(strict=True)
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    need(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and
         os.getenv("RUNNER_OS")=="Linux" and os.getenv("GITHUB_REPOSITORY")==
         "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
         os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-johto-jv10-elm-workstation" and
         root.name.startswith("jv10-") and root.is_relative_to(tmp),"isolated Linux scratch only")
    seven=Path(shutil.which("7z")).resolve(strict=True)
    read=lambda archive,names:geometry.sevenzip_reader(seven,archive,names)
    game=root/"game"
    opening.check_base(game)
    arts=tuple((game/p).read_bytes() for p in ("Graphics/Tilesets/Inside.png","Graphics/Characters/Object_Ball.png"))
    geometry.prepare(root/".blue-work",read=read,fetch=fetch_exact_author_archive)
    preview.prepare_preview(root,project=PROJECT,compact_paths=True)
    stage,receipt=opening.prepare(root,project=PROJECT,read=read,compact_paths=True)
    need(receipt["can_install"] is False,"not an isolated author opening stage")
    manifest=json.loads((stage/"johto-stage.json").read_bytes())
    ids={r["symbol"]:r["destination_id"] for r in manifest["maps"]}
    lab=ids["JOHTO_NEW_BARK_ELM_LAB"]; town=ids["JOHTO_NEW_BARK_TOWN"]
    read_map=lambda i:(stage/"Data"/f"Map{i:03d}.rxdata").read_bytes()
    atlas=(stage/LAB_GRAPHIC).read_bytes()
    raw=compose(lab=read_map(lab),town=read_map(town),art=atlas,old_lab=lab,old_town=town,
                warps=json.loads((PROJECT/"data/regions/johto-stage07-warps.json").read_bytes()),
                story=json.loads((PROJECT/"data/regions/johto-stage08-story.json").read_bytes()),
                preserved_author_maps=74,atlas_sources=arts)["qa_room_only_bytes"]
    tid=loads(raw).attrs["@tileset_id"]
    need([i for i in ids.values() if loads(read_map(i)).attrs["@tileset_id"]==tid]==[lab],
         "another source room uses the dedicated Elm atlas")
    stats=probe(raw,(stage/"Data/Tilesets.rxdata").read_bytes(),atlas,arts)
    opening.check_base(game)
    print("JOHTO_JV10_ELM_DIAGNOSTICS_EXACT_VISUAL_OK "+json.dumps(stats,sort_keys=True),flush=True)


if __name__=="__main__":
    main(Path(sys.argv[1]))
