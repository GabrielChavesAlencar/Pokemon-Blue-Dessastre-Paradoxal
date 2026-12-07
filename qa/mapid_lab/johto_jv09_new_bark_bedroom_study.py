"""Reuse the original Blue study rug without moving the real bedroom stair pair."""
from copy import deepcopy
from io import BytesIO
import json
import os
from pathlib import Path
import shutil
import struct
import sys

from PIL import Image
from johto_jv05_violet_gym_approach_floor import ROOT,require,INSIDE_SHA
from johto_jv06_violet_gym_scratch import files,sha
from johto_jv01_elm_composed_floor import fetch_exact_author_archive
from qa.unified_campaign import johto_author_geometry as geometry
from qa.unified_campaign import johto_author_new_bark as opening
from qa.unified_campaign import johto_author_preview as preview
from qa.unified_campaign import johto_native_overlay as overlay
from server.ruby_marshal import loads,text

sys.path.insert(0,str(ROOT/"scripts/regions"))
import build_johto_bedroom_v1 as bedroom
from build_johto_violet_stage11 import passage_grid
from johto_visual import extend_tileset, rug_tiles, TABLES

W,H,D=14,11,3
N=W*H
GFX="BLUE_JOHTO_PREVIEW_NewBarkBedroomStudy"
ART=f"Graphics/Tilesets/{GFX}.png"
POS={(x,y):(y-4)*3+x-4 for y in range(4,7) for x in range(4,7)}


def signatures(p):
    return tuple(zip(*(bedroom.table_values(p.attrs[k].data,dimensions=1)[1] for k in TABLES),strict=True))


def patch(game,payload,previous,scenario):
    mapid=scenario["map_ids"][overlay.BED]
    homeid=scenario["map_ids"][overlay.HOME]
    rel=f"Data/Map{mapid:03d}.rxdata"
    require(previous[rel] is None and mapid not in overlay.native_claims(game,loads(overlay.read(game,overlay.INFOS)))
            and scenario["runtime_ids_only"] is True and 800<=mapid<=999 and not (game/rel).exists(),
            "not the existing composer-assigned scratch bedroom")
    base=loads(payload[rel])
    stock=loads(overlay.read(game,overlay.TILES))
    table=loads(payload[overlay.TILES])
    old_slot=base.attrs["@tileset_id"]
    original=table[old_slot]
    native=[p for p in stock if p and text(p.attrs["@tileset_name"])=="Inside"]
    require(len(native)==1 and text(original.attrs["@tileset_name"])=="Inside" and
            signatures(original)==signatures(native[0]),"not the exact native Inside tile behavior")
    sig=signatures(original)
    exact=base.attrs["@data"].data
    shape,cells=bedroom.table_values(exact,dimensions=3)
    expected,design=bedroom.blueprint(tuple(a[0] for a in sig))
    desk=[r for r in design["furniture"] if r["name"]=="writing_desk"]
    require(shape==(W,H,D) and (base.attrs["@width"],base.attrs["@height"])==(W,H) and
            exact==expected and len(desk)==1 and (desk[0]["x"],desk[0]["y"])==(6,3),
            "not the exact authored bedroom and desk")
    events=base.attrs["@events"]
    safe={bedroom.START,bedroom.STAIRS_APPROACH,(9,7)}
    require(safe=={(6,7),(9,7),(9,8)} and not safe & POS.keys() and len(events)==1 and
            {(e.attrs["@x"],e.attrs["@y"],text(e.attrs["@name"])) for e in events.values()}==
             {(9,8,"JH_HOME2F_TO_1F")} and scenario["spawn"]==[mapid,6,7],
            "existing bookmark, spawn or staircase event changed")
    routes=[d for d in scenario["doors"] if mapid in (d["source"],d["destination"])]
    require(len(routes)==2 and {(r["source"],r["destination"],tuple(r["threshold"]),tuple(r["arrival"])) for r in routes}==
            {(mapid,homeid,(9,8),(11,8)),(homeid,mapid,(11,9),(9,7))},
            "stairs are not the original reciprocal pair")
    png=overlay.read(game,"Graphics/Tilesets/Inside.png")
    require(sha(png)==INSIDE_SHA and not any(v and text(v.attrs["@tileset_name"])==GFX for v in table),
            "native stock sheet changed or new atlas name already occupied")
    # Preserve the occupied floor behavior, not the native empty overlay's
    # distinct metadata. Compose each authored rug swatch directly over its
    # exact original dry floor chip; don't alter empty layers or furniture.
    native_rug=rug_tiles((88,137,174),(53,92,133))
    require(len(native_rug)==9,"original authored rug producer changed")
    i0=Image.open(BytesIO(png)).convert("RGBA")
    chips=[]
    for (x,y),offset in POS.items():
        i=y*W+x
        t=cells[i]
        require(offset==len(chips) and t in (1088,1089) and sig[t]==(0,0,0) and cells[i+N]==0,
                "rug would replace other than the exact original dry floor")
        row,col=divmod(t-384,8)
        floor=i0.crop((col*32,row*32,col*32+32,row*32+32))
        rug=Image.frombytes("RGBA",(32,32),b"".join(native_rug[offset]))
        merged=Image.alpha_composite(floor,rug).tobytes()
        chips.append([merged[i:i+128] for i in range(0,len(merged),128)])
    modified_table=deepcopy(table)
    atlas,start=extend_tileset(modified_table,old_slot,GFX,png,chips,[(0,0,0)]*9)
    new_slot=len(table)
    added=modified_table[new_slot]
    sig2=signatures(added)
    require(modified_table[:new_slot]==table and added.attrs["@id"]==new_slot and
            sig2[:len(sig)]==sig and start==len(sig) and sig2[start:start+9]==((0,0,0),)*9 and
            added.attrs["@autotile_names"]==original.attrs["@autotile_names"],
            "scratch atlas altered a shared slot or prior native signature")
    after=list(cells)
    for (x,y),offset in POS.items():
        i=y*W+x
        require(cells[i] in (1088,1089) and cells[i+N]==0,"rug covers an original decorative overlay")
        after[i]=start+offset
    changed=deepcopy(base)
    changed.attrs["@tileset_id"]=new_slot
    changed.attrs["@data"].data=struct.pack("<5I",3,*shape,len(after))+struct.pack(f"<{len(after)}H",*after)
    classes,_,_,_,serialize,_=opening.gate.tools(ROOT)
    out=serialize(changed,classes)
    table_out=serialize(modified_table)
    room=loads(out);mounted_table=loads(table_out)
    actual,new=bedroom.table_values(room.attrs["@data"].data,dimensions=3)
    require(mounted_table[:new_slot]==table and actual==shape and
            all(base.attrs[k]==v for k,v in room.attrs.items() if k not in ("@data","@tileset_id")) and
            {i for i,(a,b) in enumerate(zip(cells,new,strict=True)) if a!=b}==
            {y*W+x for x,y in POS} and all(sig[a]==sig2[b] for a,b in zip(cells,new,strict=True)),
            "modified a protected layer, event or original palette data")
    w0,r0=passage_grid(base,table);w1,r1=passage_grid(room,mounted_table)
    require(all(w0(x,y)==w1(x,y) for x in range(W) for y in range(H)) and r0(safe)==r1(safe),
            "bedroom accessibility changed")
    i1=Image.open(BytesIO(atlas)).convert("RGBA")
    require(i1.crop((0,0,i0.width,i0.height)).tobytes()==i0.tobytes() and i1.height==i0.height+64,
            "stock shared atlas pixels changed")
    def draw(art,ids):
        frame=Image.new("RGBA",(W*32,H*32))
        for y in range(H):
            for x in range(W):
                for z in range(D):
                    t=ids[y*W+x+N*z]
                    if t:
                        require(t>=384,"unexpected non-native room tile")
                        r,c=divmod(t-384,8)
                        frame.alpha_composite(art.crop((32*c,32*r,32*(c+1),32*(r+1))),(32*x,32*y))
        return frame
    b,a=draw(i0,cells),draw(i1,new)
    changed_cells=set();pixels=0
    for y in range(b.height):
        for x in range(b.width):
            if b.getpixel((x,y))!=a.getpixel((x,y)):
                changed_cells.add((x//32,y//32));pixels+=1
    require(changed_cells<=POS.keys() and len(changed_cells)>=8 and pixels>=6000 and
            b.getchannel("A").tobytes()==a.getchannel("A").tobytes(), "substantial woven rug not visible")
    pair=Image.new("RGBA",(b.width*2,b.height));pair.paste(b);pair.paste(a,(b.width,0))
    to=BytesIO();pair.save(to,format="PNG")
    summary={"temporary_legacy_qa_slot":mapid,"appended_temporary_palette_slot":new_slot,
             "preserved_existing_palette_rows":new_slot,"rug_dimensions_tiles":[3,3],
             "rug_visible_cells":len(changed_cells),"visible_pixels_changed":pixels,
             "all_other_ground_and_furniture_tiles_unchanged":True,"native_behavior":[0,0,0],
             "unchanged_room_events":len(events),"preserved_stair_transfers":len(routes),
             "walkable_before":r0(safe),"walkable_after":r1(safe),
             "protected_anchors":len(safe),"baseline_room_sha256":sha(payload[rel]),
             "candidate_room_sha256":sha(out),"paired_render_size":list(pair.size),
             "paired_render_sha256":sha(to.getvalue()),"external_art_imported":False,
             "engine_run":False,"installed_maps_written":0}
    return {rel:out,overlay.TILES:table_out,ART:atlas},summary

def run(sandbox):
    root=sandbox.resolve(strict=True);tmp=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    require(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and
            os.getenv("RUNNER_OS")=="Linux" and os.getenv("GITHUB_REPOSITORY")==
            "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
            os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-johto-jv09-new-bark-bedroom-study" and
            root.is_relative_to(tmp) and root.name.startswith("blue-johto-native-"),
            "disposable Linux scratch only")
    base=root/"game"
    opening.check_base(base)
    snapshot=files(base)
    seven=Path(shutil.which("7z")).resolve(strict=True)
    read=lambda archive,names:geometry.sevenzip_reader(seven,archive,names)
    geometry.prepare(root/".blue-work",read=read,fetch=fetch_exact_author_archive)
    preview.prepare_preview(root,project=ROOT,compact_paths=True)
    stage,receipt=opening.prepare(root,project=ROOT,read=read,compact_paths=True)
    require(receipt["can_install"] is False,"expected disposable author preview")
    p,prior,scenario=overlay.build(base,stage,opening.canonical_pbs(root,ROOT,read=read),project=ROOT)
    delta,result=patch(base,p,prior,scenario)
    proposed={**p,**delta}
    require(ART not in p and ART not in snapshot and set(proposed)-set(p)=={ART} and
            len(delta)==3 and all(proposed[k]==v for k,v in p.items() if k not in delta),
            "non-bedroom files changed outside the dedicated atlas append")
    target=root/"native-game"
    shutil.copytree(base,target,ignore=shutil.ignore_patterns(".git"))
    overlay.apply_to_copy(base,target,proposed,{**prior,ART:None})
    mounted=files(target)
    require(all(mounted[k]==sha(v) for k,v in delta.items()) and snapshot==files(base) and
            all(mounted[k]==v for k,v in snapshot.items() if k not in proposed) and
            not set(snapshot).intersection(k for k in proposed if overlay.FILE.fullmatch(Path(k).name)),
            "source or stock map mutated")
    print("JOHTO_JV09_NEW_BARK_BEDROOM_STUDY_EXACT_SCRATCH_OK "+json.dumps(result,sort_keys=True),flush=True)


if __name__=="__main__":
    run(Path(sys.argv[1]))
