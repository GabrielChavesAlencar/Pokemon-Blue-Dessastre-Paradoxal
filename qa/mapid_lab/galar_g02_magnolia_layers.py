"""Scratch render/geometry of approved Magnolia interior V1 using donor props."""
import json,sys
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np
import galar_g02_wedgehurst_lab_stage as lab
import galar_g02_route2_v3_source_diagnostic as routes

W,H=24,18
SIZE=(W*32,H*32)
PIN=("05-magnolia-v1","13a8fd02df0852328707a2de11015a454744df4f",
     "c8377924a7a8d4f5f6975595725ac0b353b21adf9bb2976ff767187d04fe09b5",W,H)
ROLE="QA_Galar_Magnolia_7025_V1"
CAP=(11,17)
ARRIVE=(11,16)
ANCHORS={"chegada_visual":0,"frente_mesa":4,"lado_leon_magnolia":11,"lado_hop_jogador":12}

def scenery(meta,atlas,ref):
    ground=Image.new("RGBA",SIZE,"#18262c")
    d=ImageDraw.Draw(ground)
    d.rectangle((0,0,767,559),fill="#5d6154")
    d.rectangle((32,12,735,548),fill="#dce0b4")
    d.rectangle((38,18,729,96),fill="#aab69d")
    d.rectangle((38,80,729,91),fill="#879077")
    for x in (4,740):
        d.rectangle((x,22,x+17,541),fill="#879077")
        d.rectangle((x+2,22,x+11,537),fill="#aab69d")
    for y in range(3,17):
      for x in range(1,23):
        l,t=x*32,y*32
        d.rectangle((l,t,l+31,t+31),fill="#edb19a" if (x+y)%2==1 else "#d89a83",outline="#a86e60",width=2)
        d.point((l+9+(x*y)%13,t+13+(x+2*y)%7),fill="#c68b76")
    d.rectangle((32,96,735,101),fill="#5d6154")
    d.rectangle((32,544,735,547),fill="#dce0b4")

    furniture=Image.new("RGBA",SIZE);d=ImageDraw.Draw(furniture)
    for xx in (172,458):
        d.rectangle((xx,30,xx+106,85),fill="#6b584e")
        d.rectangle((xx+6,35,xx+101,83),fill="#91c2c5")
        for x in range(xx+18,xx+101,16):d.line((x,38,x,82),fill="#edf1d8",width=2)
        d.line((xx+6,66,xx+101,66),fill="#f1ebcb",width=2)
        d.rectangle((xx+73,38,xx+100,46),fill="#69958b")
        d.rectangle((xx-4,85,xx+112,90),fill="#b59675")
    d.rectangle((357,20,376,54),fill="#969991")
    d.polygon(((356,55),(377,55),(393,73),(340,73)),fill="#c3c3b5",outline="#879077")
    d.polygon(((654,44),(664,35),(719,35),(720,82),(712,86),(654,86)),fill="#54443e")
    d.rectangle((658,44,710,82),fill="#8b776c")
    d.line((659,42,716,40),fill="#c29776",width=4)
    for x in (296,530):
        d.line((x,20,x,35),fill="#879077",width=2)
        d.ellipse((x-6,34,x+6,47),fill="#8faa69",outline="#6b8950")
    d.polygon(((650,107),(659,102),(686,102),(689,172),(684,181),(649,181)),fill="#54443e")
    d.rectangle((654,110,683,173),fill="#f2f0de",outline="#969991",width=2)
    d.line((657,132,679,132),fill="#969991",width=2)
    d.line((656,138,656,147),fill="#5d6154",width=2)
    def cabinet(x0,y0,x1,y1):
        d.polygon(((x0,y0+8),(x0+9,y0),(x1,y0),(x1+6,y0+9),(x1+6,y1-6),(x1,y1),(x0,y1)),fill="#54443e")
        d.rectangle((x0+2,y0+10,x1-2,y1-4),fill="#5d9b89")
        d.polygon(((x0+2,y0+8),(x0+10,y0+2),(x1-2,y0+2),(x1,y0+8)),fill="#c29776")
        for x in range(x0+29,x1-3,28):
            d.line((x,y0+11,x,y1-4),fill="#47776d",width=3)
            d.line((x+5,y0+13,x+11,y0+13),fill="#c1b294",width=2)
    cabinet(158,131,638,181);cabinet(580,137,678,243)
    d.rectangle((348,112,393,156),fill="#969991")
    d.rectangle((351,114,390,153),fill="#575557")
    d.polygon(((64,173),(72,164),(132,164),(136,193),(133,197),(64,197)),fill="#54443e")
    d.rectangle((68,174,130,193),fill="#aab69d")
    for x in range(72,131,6):d.line((x,174,x,192),fill="#dce0b4",width=2)
    d.rectangle((114,138,149,163),fill="#6b584e")
    d.rectangle((118,142,145,159),fill="#c1b294")
    d.ellipse((124,146,139,156),fill="#47776d")
    for x in (270,490):d.rectangle((x,338,x+4,370),fill="#4c3836")
    d.ellipse((255,271,505,357),fill="#4c3836")
    d.ellipse((255,271,505,352),fill="#69483e")
    d.ellipse((256,264,504,347),fill="#a97959",outline="#69483e",width=2)
    d.line((293,298,477,298),fill="#69483e",width=2)
    d.line((306,326,469,326),fill="#69483e",width=2)
    d.rectangle((370,305,383,312),fill="#69483e")
    d.rectangle((374,307,381,310),fill="#cdc28a")
    d.rectangle((377,296,384,300),fill="#6c8958")
    d.rectangle((312,452,455,503),fill="#b28880",outline="#7e5358",width=2)
    d.rectangle((316,456,451,500),fill="#c2968d")
    for x in range(324,452,16):
        d.polygon(((x,469),(x+5,473),(x,478),(x-5,473)),fill="#d4aa9e")
    d.rectangle((350,524,417,553),fill="#715850",outline="#54443e",width=2)
    d.rectangle((354,530,413,549),fill="#947265")
    for x in range(356,411,13):d.line((x,532,x+3,546),fill="#ae9175",width=2)

    props=Image.new("RGBA",SIZE)
    witness={}
    rgb=np.asarray(ref)
    for n,entry in enumerate(meta["native_atlas_props"],1):
        sprite=atlas.crop(tuple(entry["crop_rgba"]))
        a=np.asarray(sprite);keep=a[:,:,3]==255
        x,y=(round(v*32) for v in entry["position_tiles"])
        hits=[]
        for xx in range(x-3,x+4):
          for yy in range(y-3,y+4):
            window=rgb[yy:yy+sprite.height,xx:xx+sprite.width]
            if window.shape!=a.shape:continue
            hits.append((int(np.count_nonzero(np.all(window[keep]==a[keep],axis=1))),
                         -abs(xx-x)-abs(yy-y),xx,yy))
        pre,bias,xx,yy=max(hits)
        lab.need(pre>0 and keep.any(),"missing approved furniture donor witness")
        props.alpha_composite(sprite,(xx,yy))
        witness[str(n)]={"type":entry["sprite"],"xy":[xx,yy],"matching_opaque":pre,"all_opaque":int(keep.sum())}
    return [ground,furniture,props],witness

def stage(approved,rar,out):
    routes.registry()
    raw_meta=(approved/(PIN[0]+".json")).read_bytes()
    lab.need(lab.blob(raw_meta)==PIN[1],"wrong exact pinned metadata blob")
    meta,ref=lab.verified_interior(approved,(PIN[0],lab.sha(raw_meta),*PIN[2:]))
    rows=meta["visual_rows"]
    lab.need(len(rows)==H and all(len(row)==W and set(row)<=set(".#FE") for row in rows),"approved room grid differs")
    paths={(x,y) for y,row in enumerate(rows) for x,v in enumerate(row) if v=="."}
    caps={(x,y) for y,row in enumerate(rows) for x,v in enumerate(row) if v=="E"}
    d=lab.distances(ARRIVE,paths)
    lab.need(len(paths)==len(d)==226 and caps=={CAP,(12,17)} and
             all(d.get(tuple(meta["visual_anchor_positions"][key]))==value for key,value in ANCHORS.items()),
             "native landing, table, dialogue approaches or the closed unused threshold drifted")
    flags=[[15]*W for _ in range(H)]
    for x,y in paths:
        flags[y][x]=sum(bit for bit,dx,dy,_ in lab.DIRS if (x+dx,y+dy) not in paths)
    atlas,template,tables=lab.donor_interior(rar)
    pictures,props=scenery(meta,atlas,ref)
    raw,role,palette=lab.layer.materialize(pictures,flags,set(),template,tables,1,ROLE)
    m=lab.gon.loads(raw)
    dims,ids=lab.gon.table_values(m.attrs["@data"])
    passable=lab.gon.table_values(role.attrs["@passages"])[1]
    lab.need(dims==(3,W,H,3) and m.attrs["@events"]=={} and m.attrs["@encounter_list"]==[] and
             all((passable[t]&15)==flags[(i//W)%H][i%W] for i,t in enumerate(ids) if t),
             "native geometry changed or activated gameplay")
    delta=np.abs(np.asarray(lab.layer.assemble(pictures),dtype=np.int16)[:,:,:3]-np.asarray(ref,dtype=np.int16)[:,:,:3])
    ma=round(float(delta.mean()),4)
    lab.need(not out.exists() and out.parent.is_dir() and not out.resolve().is_relative_to(lab.gon.ROOT),"need fresh Actions scratch")
    out.mkdir()
    (out/"magnolia-candidate.rxdata").write_bytes(raw)
    (out/"magnolia-role.rxdata").write_bytes(lab.gon.serialize([None,role]))
    (out/"magnolia-atlas.png").write_bytes(lab.visual.png(palette))
    report={"schema":"mapid-galar-g02-magnolia-layer-stage-v1","reserved_source_map_id":7025,"size":[W,H],
       "connects_to":7012,"approved_arrival":ARRIVE,"closed_source_door":CAP,"walkable":len(d),"anchor_steps":ANCHORS,
       "role_map_sha256":lab.sha(raw),"approved_art_sha256":PIN[2],"mean_rgb_error":ma,"source_props":props,
       "native_game":False,"warps":0,"events":0,"story_activation":False,"installer":False}
    (out/"receipt.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
    print(f"MAPID_GALAR_G02_MAGNOLIA_LAYER_STAGE_OK map=7025 walk=226 mean_rgb_error={ma} events=0 story=false")

if __name__=="__main__":
    if len(sys.argv)!=4:raise SystemExit("usage: magnolia-stage APPROVED_DIR DONOR_RAR NEW_QA_SCRATCH")
    stage(*map(Path,sys.argv[1:]))
