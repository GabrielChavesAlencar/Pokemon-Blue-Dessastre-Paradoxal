"""Sealed post-ceremony Galar approach surfaces, only in GitHub QA scratch.

No chapter unlock, trainer, map connection or natural encounter is activated.
"""
from pathlib import Path
from hashlib import sha256
from collections import deque
import io
import json
import os
import sys

from PIL import Image
import numpy as np
import galar_g02_wedgehurst_lab_stage as lab
import galar_g02_route2_v3_source_diagnostic as gates

BOARDS={
 "r03":("03-rota-03-v2","route_03",7013,(58,36),
   "fd6a347d07c11eab3215f9a5fb04add271aae824","7000697aa08c6d57cfad434b431e5c7b6e5da41b",
   (56,28),(19,1),(1212,1093,117,64),((57,28),(19,0))),
 "mine":("10-galar-mine-v1","galar_mine",7026,(44,45),
   "9836ff8bf7a70386aa062721530897b969595c79","c74637dba6fa91c3b1fde79c40d53a03fcb3d904",
   (32,43),(16,1),(925,925,0,88),((32,44),(16,0))),
 "r04":("04-rota-04-v2","route_04",7014,(52,36),
   "cea591d828a22884ad936513d95c969c6f972890","49b96a88e8858fc95d74360bcc058f1027510fda",
   (35,34),(25,1),(1371,1086,285,43),((35,35),(25,0))),
 "turffield":("14-turffield-v3","turffield",7003,(62,46),
   "6537aa7671e02e10ef1c8454bb7f64b61217bc2a","a788dcb15ecb9da242a38e629c33ce588da80894",
   (26,44),(60,33),(427,427,0,51),((26,45),(61,33),(26,16),(37,34))),
}
def role_flags(board,w,h,source,im):
    if board=="turffield":
        doc=source["geometria"]
        lab.need(doc["scene_role_positions"]=="Rota 4:26,45;Rota 5:61,33" and
            doc["whole_trees"]==67 and source["integrado"] is False,
            "wrong Turffield signed art and travel faces")
        blocked={(x,y) for _,l,t,ww,hh,_ in doc["site_footprints"]
                 for y in range(t,t+hh) for x in range(l,l+ww)}
        colors=np.asarray(im,dtype=np.int16)[:,:,:3]
        base=np.asarray([223,189,134],dtype=np.int16)
        road=np.all(np.abs(colors-base)<=14,axis=2)
        candidate={(x,y) for y in range(1,h-1) for x in range(1,w-1)
                   if (x,y) not in blocked and np.count_nonzero(road[y*32:(y+1)*32,x*32:(x+1)*32])>=560}
        lab.need(len(candidate)==481 and (26,44) in candidate,"signed roads no longer match town artwork")
        cells=set(lab.distances((26,44),candidate))
        grass=set()
    elif board!="mine":
        diagram=source["geometria"]["visual_mask_rows"]
        lab.need(len(diagram)==h and all(len(r)==w and set(r)<=set("B.WRGPE") for r in diagram)
            and source["integrado"] is False,"wrong exact exterior terrain classification")
        cells={(x,y) for y,r in enumerate(diagram) for x,t in enumerate(r) if t in ".PG"}
        grass={(x,y) for y,r in enumerate(diagram) for x,t in enumerate(r) if t=="G"}
    else:
        lab.need(source["visual_only"] is True,"mine room approval changed scope")
        cells=set()
        for a,y,b in source["walkable_row_spans"]:
            lab.need(0<=a<=b<w and 0<=y<h and not any((x,y) in cells for x in range(a,b+1)),
                     "wrong mine signed geometry spans")
            cells.update((x,y) for x in range(a,b+1))
        grass=set()
    cells={p for p in cells if 0<p[0]<w-1 and 0<p[1]<h-1}
    return cells,grass&cells
def render_layers(im,dry,grass,w,h):
    source=np.asarray(im)
    floor=Image.new("RGBA",im.size)
    foliage=Image.new("RGBA",im.size)
    solid=Image.new("RGBA",im.size)
    # Three source-classified layers. Ground continues under blocked
    # scenery or grass using a neutral sampled center, while the approved
    # scene composite remains exact. No image-as-backdrop shortcut.
    pos=sorted(dry,key=lambda z:(z[1],z[0]))[0]
    plain=im.crop((pos[0]*32,pos[1]*32,pos[0]*32+32,pos[1]*32+32))
    for y in range(h):
        for x in range(w):
            px,py=32*x,32*y
            tile=im.crop((px,py,px+32,py+32))
            if (x,y) in grass:
                floor.paste(plain,(px,py))
                foliage.paste(tile,(px,py))
            elif (x,y) in dry:
                floor.paste(tile,(px,py))
            else:
                floor.paste(plain,(px,py))
                solid.paste(tile,(px,py))
    lab.need(lab.layer.assemble([floor,foliage,solid]).tobytes()==im.tobytes(),
             "exact approved visible map differs after decomposition")
    return floor,foliage,solid
def stage(exteriors,interiors,archive,out):
    gates.registry()
    ids=json.loads(Path(__file__).with_name("extended_registry.json").read_bytes())["maps"]
    lab.need(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and out.parent.is_dir() and
            not out.resolve().is_relative_to(lab.gon.ROOT),"require fresh hosted scratch only")
    _,seed,tables=lab.donor_interior(archive)
    out.mkdir()
    rows={}
    for board,(slug,key,mid,(w,h),meta_blob,art_blob,entry,exit,expected,caps) in BOARDS.items():
        f=interiors if board=="mine" else exteriors
        b=(f/(slug+".json")).read_bytes()
        p=(f/(slug+".png")).read_bytes()
        lab.need(lab.blob(b)==meta_blob and lab.blob(p)==art_blob,"approved corridor art/layout changed")
        m=json.loads(b)
        im=Image.open(io.BytesIO(p)).convert("RGBA")
        lab.need(im.size==(w*32,h*32) and im.getchannel("A").getextrema()==(255,255),"bad exact art dimensions")
        r=ids["galar:swsh:"+key]
        lab.need((r["owner"],r["id"],r["state"])==("galar",mid,"reserved"),"role no longer reserved")
        cells,grass=role_flags(board,w,h,m,im)
        witness=lab.distances(entry,cells)
        dry=lab.distances(entry,cells-grass)
        lab.need(len(cells)==len(witness) and (len(witness),len(dry),len(grass),dry.get(exit))==expected and
                 not (cells&set(caps)), "alternate geometry bypass, lost original dry road, or open cap")
        flags=[[15]*w for _ in range(h)]
        for x,y in cells:
            flags[y][x]=sum(bit for bit,dx,dy,_ in lab.DIRS if (x+dx,y+dy) not in cells)
        body,role,atlas=lab.layer.materialize(render_layers(im,cells-grass,grass,w,h),flags,set(),seed,tables,1,"QA_Galar03_"+board)
        map_=lab.gon.loads(body).attrs
        dims,vals=lab.gon.table_values(map_["@data"])
        bits=lab.gon.table_values(role.attrs["@passages"])[1]
        tags=lab.gon.table_values(role.attrs["@terrain_tags"])[1]
        lab.need(dims==(3,w,h,3) and not map_["@events"] and not map_["@encounter_list"] and all(
            bits[t]&15==flags[(i//w)%h][i%w] and tags[t]!=10 for i,t in enumerate(vals) if t),
            "native-format layer wrong or premature encounters enabled")
        if board=="turffield":
            lab.need([dry.get(p) for p in ((26,17),(37,35),(6,36))]==[27,20,28],
                 "Turffield stadium/Center/geoglyph approaches no longer match")
        if board=="mine":
            for a in m["landmarks"]:lab.need(dry.get(tuple(a["xy"])) is not None,"named mine contact unreachable")
        (out/(board+".rxdata")).write_bytes(body)
        (out/(board+"-role.rxdata")).write_bytes(lab.gon.serialize([None,role]))
        (out/(board+"-atlas.png")).write_bytes(lab.visual.png(atlas))
        rows[board]=dict(id=mid,map_hash=sha256(body).hexdigest(),exact_board_art=art_blob,arrival=entry,far=exit,
                  doors_sealed=caps,reachable=len(witness),dry_steps=dry[exit],visual_grass_candidates=len(grass),
                  field_contacts=({"stadium":[26,17],"lower_center":[37,35],"geoglyph":[6,36]} if board=="turffield" else
                  {a["name"]:a["xy"] for a in m.get("landmarks",[])}))
    (out/"receipt.json").write_text(json.dumps(dict(maps=rows,warps=0,story=False,native=False,installer=False),sort_keys=True)+"\n",encoding="utf8")
    print("MAPID_GALAR_POST_CEREMONY_FOUR_SEALED_SOURCE_BOARDS_OK boards=4 dry_steps=64,88,43,51 grass_candidates=117,0,285,0 installer=false")

if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
