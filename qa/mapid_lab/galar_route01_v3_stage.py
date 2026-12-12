"""G01J: isolated RMXP data files from the approved route, not a packaged game."""
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
from collections import deque
from PIL import Image

import galar_approved_opening_b01 as opening
import galar_approved_opening_b01c_art as auth
import galar_postwick_pilot as gon
import galar_route01_v3_recipe as visual
from galar_postwick_pilot import check

MID,SLOT,NAME = 7011,1,"QA_Galar_R01_V3"
DIRS = ((1,0,1,8),(2,-1,0,4),(4,1,0,2),(8,0,-1,1))
SOUTH,NORTH = (14,25),(17,0)

import ctypes as C
LIB=C.CDLL("libarchive.so.13")
def function(n,args,r):
 f=getattr(LIB,n);f.argtypes=args;f.restype=r;return f
PTR=C.c_void_p; INT=C.c_int; CSTR=C.c_char_p
new=function("archive_read_new",[],PTR)
flt=function("archive_read_support_filter_all",[PTR],INT)
fmt=function("archive_read_support_format_all",[PTR],INT)
opn=function("archive_read_open_filename",[PTR,CSTR,C.c_size_t],INT)
nxt=function("archive_read_next_header",[PTR,C.POINTER(PTR)],INT)
path=function("archive_entry_pathname",[PTR],CSTR)
read=function("archive_read_data",[PTR,PTR,C.c_size_t],C.c_ssize_t)
skip=function("archive_read_data_skip",[PTR],INT)
free=function("archive_read_free",[PTR],INT)
def donor_inputs(archive):
 a=new(); selected={}
 assert flt(a)==fmt(a)==0 and opn(a,os.fsencode(archive),2**16)==0
 e=PTR(); buf=C.create_string_buffer(1<<16); wanted={b"Essentials FRLG/Graphics/Tilesets/Outside.png",b"Essentials FRLG/Data/Tilesets.rxdata",b"Essentials FRLG/Data/Map005.rxdata"}
 try:
  while nxt(a,C.byref(e))==0:
   p=path(e)
   if p not in wanted:
    skip(a);continue
   tmp=[]
   total=0
   while (n:=read(a,buf,len(buf)))>0:
    total+=n
    check(total<=8_000_000,'oversize pinned archive member')
    tmp.append(buf.raw[:n])
   assert n==0
   selected[p.split(b"/")[-1].decode()]=b"".join(tmp)
   if len(selected)==len(wanted): break
 finally:
  free(a)
 assert len(selected)==len(wanted), selected.keys()
 assert hashlib.sha256(selected["Outside.png"]).hexdigest()=="269d26248caa09c44596e0bfcdcd0034f9b39957288461a428875f8c1aca0650"
 return selected


def ident(obj):
    return hashlib.sha256(json.dumps(obj,separators=(",",":")).encode()).hexdigest()

def make_table(values):
    return gon.RubyData("Table",struct.pack("<5I",1,len(values),1,1,len(values)) +
                        struct.pack(f"<{len(values)}H",*values))

def palette_inputs(archive):
    check(not archive.is_symlink() and archive.is_file() and auth.hash_file(archive)==auth.FRLG_SHA,
          "wrong original FRLG archive digest")
    data = donor_inputs(archive)
    pallet,catalog = gon.loads(data["Map005.rxdata"]),gon.loads(data["Tilesets.rxdata"])
    check(pallet.name=="RPG::Map" and type(pallet.attrs.get("@tileset_id")) is int,"bad authenticated donor")
    slot=pallet.attrs["@tileset_id"]
    check(0<slot<len(catalog) and catalog[slot].name=="RPG::Tileset","missing donor role")
    outside=catalog[slot]
    check(outside.attrs["@id"]==slot and outside.attrs["@tileset_name"]==b"Outside" and
          all(gon.sha256(outside.attrs[k].data).hexdigest()==v for k,v in gon.TABLE_SHA.items()),"wrong donor tables")
    tables=[gon.table_values(outside.attrs[k])[1] for k in ("@passages","@priorities","@terrain_tags")]
    check([r[391] for r in tables]==[64,1,10],"classic Kanto grass role differs")
    return data["Outside.png"],outside,tables

def compile_layers(arrays,atlas,masks,grass,outside,roles):
    table = [[],[],[]]
    new,raw_cells,patches={},[],[]
    for z,layer in enumerate(arrays):
        for y,row in enumerate(layer):
            for x,s in enumerate(row):
                if not s:
                    raw_cells.append(0)
                    continue
                check(384<=s and atlas.width==256 and (s-384)//8<atlas.height//32,"unknown authored tile")
                gr=(x,y) in grass and z==1
                mask=masks[y][x] | (64 if gr else 0)
                # All layers respect the fixed movement mask. Preserve donor tall
                # grass priority/bush/terrain, and mark original props foreground.
                priority=int(gr or z==2)
                tag=10 if gr else 0
                k=(s,mask,priority,tag)
                if k not in new:
                    new[k]=384+len(patches)
                    cx,cy=(s-384)%8*32,(s-384)//8*32
                    patches.append(atlas.crop((cx,cy,cx+32,cy+32)))
                    for seq,val in zip(table,(mask,priority,tag)):
                        seq.append(val)
                raw_cells.append(new[k])
    check(len(raw_cells)==30*26*3 and len(patches)<8192,"native role overflow")
    out=Image.new("RGBA",(256,32*((len(patches)+7)//8)))
    for i,im in enumerate(patches):
        out.paste(im,((i%8)*32,(i//8)*32))
    role=dict(outside.attrs)
    role.update({"@id":SLOT,"@name":NAME.encode(),"@tileset_name":NAME.encode(),"@autotile_names":[b""]*7})
    for key,seq,src in zip(("@passages","@priorities","@terrain_tags"),table,roles):
        role[key]=make_table(list(src[:384])+seq)
    return raw_cells,out,gon.RubyObject("RPG::Tileset",role),len(patches)

def steps(graph,start,goal):
    q=deque([(start,0)]);seen={start}
    while q:
        (x,y),n=q.popleft()
        if (x,y)==goal:return n
        for bit,dx,dy,opp in DIRS:
            p=(x+dx,y+dy)
            if p in graph and p not in seen and not graph[x,y]&bit and not graph[p]&opp:
                seen.add(p);q.append((p,n+1))
    raise ValueError("sealed map lost dry route")

def verify_wire(mapraw,roleraw,atlas,rgba,masks,grass,design):
    m=gon.loads(mapraw)
    check(m.name=="RPG::Map" and [m.attrs[k] for k in ("@width","@height","@tileset_id")]==[30,26,SLOT]
          and m.attrs["@events"]=={} and m.attrs["@encounter_list"]==[],"unexpected native map data")
    roles=gon.loads(roleraw)
    check(len(roles)==2 and roles[0] is None and roles[SLOT].name=="RPG::Tileset","wrong QA-only role catalog")
    r=roles[SLOT].attrs
    check(r["@tileset_name"]==NAME.encode() and not any(r["@autotile_names"]),"unrelated role in scratch")
    dims,cells=gon.table_values(m.attrs["@data"])
    check(dims==(3,30,26,3),"native grid dimensions changed")
    ps,pr,tg=[gon.table_values(r[k])[1] for k in ("@passages","@priorities","@terrain_tags")]
    test=Image.new("RGBA",(960,832))
    found=set()
    for y in range(26):
        for x in range(30):
            stack=[cells[x+y*30+z*780] for z in range(3)]
            check(stack[0]>=384,"missing base tile")
            for t in stack:
                if t:
                    check(384<=t<min(len(ps),len(pr),len(tg)) and (t-384)//8<atlas.height//32 and
                          ps[t]&15==masks[y][x],"native directional mask or tile source differs")
                    sx,sy=(t-384)%8*32,(t-384)//8*32
                    test.alpha_composite(atlas.crop((sx,sy,sx+32,sy+32)),(x*32,y*32))
            tags=[tg[t] for t in stack if t and tg[t]]
            if tags:
                check(tags==[10] and stack[1] and ps[stack[1]]&0x40==64 and pr[stack[1]]==1,
                      "native bush bit or priority differs")
                found.add((x,y))
    check(found==grass and gon.sha256(test.tobytes()).hexdigest()==rgba and rgba==visual.APPROVED_RGBA_NATIVE,
          "native tile data cannot reconstruct the approved image or is tagging grass improperly")
    dry={(x,y):masks[y][x] for y,row in enumerate(design["rows"]) for x,c in enumerate(row) if c=="P"}
    check(steps(dry,(14,24),(17,1))==steps(dry,(17,1),(14,24))==26,"dry path changed")
    return sorted(dry)

def stage(ref,archive,out):
    opening.registry()
    design=opening.geometry(ref)[MID]
    src,outside,roles=palette_inputs(archive)
    arrays,atlas,logical,passdoc,boxes,count=visual.recipe(design,src)
    rgba=gon.sha256(logical.resize((960,832),Image.Resampling.NEAREST).tobytes()).hexdigest()
    check(rgba==visual.APPROVED_RGBA_NATIVE and ident(arrays)==visual.APPROVED_LAYER_GRID_SHA256 and
          ident(passdoc["blocked_masks"])==visual.APPROVED_PASSAGE_GRID_SHA256 and
          gon.sha256(atlas.tobytes()).hexdigest()==visual.APPROVED_CANDIDATE_ATLAS_RGBA and
          count==1479 and len(boxes)==28,"authored route differs from approved V3 Library artifact")
    grass={tuple(xy) for xy in passdoc["grass_xy"]}
    masks=[r[:] for r in passdoc["blocked_masks"]]
    # Native peers are purposely absent: permit internal approach, seal outbound.
    masks[SOUTH[1]][SOUTH[0]]|=1
    masks[NORTH[1]][NORTH[0]]|=8
    for y,row in enumerate(masks):
        for x,v in enumerate(row):
            for bit,dx,dy,opp in DIRS:
                q=x+dx,y+dy
                if 0<=q[0]<30 and 0<=q[1]<26:
                    check(bool(v&bit)==bool(masks[q[1]][q[0]]&opp),"nonreciprocal passage")
                else:check(v&bit,"open outward cap without peer")
    cells,natlas,role,tile_count=compile_layers(arrays,atlas,masks,grass,outside,roles)
    mapraw=gon.map_bytes(30,26,cells,SLOT)
    roleraw=gon.serialize([None,role])
    dry=verify_wire(mapraw,roleraw,natlas,rgba,masks,grass,design)
    check(not out.exists() and out.parent.is_dir() and not out.resolve().is_relative_to(gon.ROOT),"need new runner scratch")
    (out/"Data").mkdir(parents=True)
    gfx=out/"Graphics"/"Tilesets"
    gfx.mkdir(parents=True)
    (out/"Data"/"Map7011.rxdata").write_bytes(mapraw)
    (out/"Data"/"Tilesets.rxdata").write_bytes(roleraw)
    png=visual.png(natlas)
    (gfx/f"{NAME}.png").write_bytes(png)
    (out/"fixture-input.json").write_text(json.dumps({"sealed_masks":masks,"dry_points":dry,
        "grass_cells":sorted(grass),"name":NAME}),encoding="utf8")
    data={"schema":"galar-g01j-route01-approved-v3-wire-receipt","map":MID,"mounted":False,
          "native_format":"RPG::Map and RPG::Tileset Marshal, QA-only one-map scratch",
          "native_game_tested":False,"events":0,"encounters":0,"saves_changed":0,
          "closed_frontiers":[list(NORTH),list(SOUTH)],"physical_peer_maps":[],
          "approved_library_sha256":visual.APPROVED_LIBRARY_ZIP_SHA256,
          "approved_rgba_sha256":rgba,"map_sha256":gon.sha256(mapraw).hexdigest(),
          "role_sha256":gon.sha256(roleraw).hexdigest(),"atlas_png_sha256":gon.sha256(png).hexdigest(),
          "geometry_blob":opening.PINS[MID][1],"dry_steps_per_direction":26,"grass_cells":len(grass),
          "trees_whole_visual":28,"tile_role_variants":tile_count}
    (out/"receipt.json").write_text(json.dumps(data,indent=2)+"\n",encoding="utf8")
    print(f"MAPID_GALAR_G01J_ROUTE01_APPROVED_V3_WIRE_OK map=7011 tile_role_variants={tile_count} "
          "dry_steps_each_way=26 grass=42 borders_sealed=2 events=0 installer=false")

if __name__=="__main__":
    if len(sys.argv)!=4:
        raise SystemExit("usage: galar_route01_v3_stage.py APPROVED_REF ORIGINAL_RAR QA_SCRATCH")
    stage(*map(Path,sys.argv[1:]))
