"""Compile the two approved Galar railway halls as separately layered maps.

Map 7023 is a documented reservation. Wild Area Station remains numberless.
The approved PNGs are comparison targets, never tile sources.
"""
from pathlib import Path
import json
import os
import sys
from PIL import Image,ImageDraw
import numpy as np

import galar_g02_wedgehurst_lab_stage as lab
import galar_g02_route2_v3_source_diagnostic as gates

PINS={
 "wedgehurst":("06-wedgehurst-estacao-v1","081653f1c5bc74bd4d2aa5b5b102720609f22987",
 "3a1334ead30fb5416968414c1da5946648ece7d1ccfe32ee1ede3296ff12d6ca",27,17,(14,16)),
 "wild_area":("07-wild-area-estacao-v1","756954e8d08d6d93ec54d287df5719a4e48aaca5",
 "0917a0a452ccda0c3f3e527ca44b1bc068f50adf41afda787ce0e1e78614c6db",29,17,(13,16)),
}
CFG={
 "wedgehurst":dict(window=234,sign=258,banner=587,counter=577,turns=[276,336,397,457],
     frames=[186,509],machines=[779],seats=[(131,327,3),(345,386,3),(656,385,2)],
     floor=("#a7adb1","#d0d6d4"),rug="#8589a6",barrel=537,side_box=True),
 "wild_area":dict(window=181,sign=205,banner=618,counter=607,turns=[222,282,343,403],
     frames=[132,455],machines=[821,870],seats=[(105,375,3),(262,374,3)],
     floor=("#a5a990","#babfa8"),rug="#9e9b7f",barrel=567,side_box=False),
}
DIRS=lab.DIRS

def draw_hall(which,w,h,cap,meta,atlas,ref):
    c=CFG[which]
    W,H=w*32,h*32
    floor=Image.new("RGBA",(W,H),"#542e2a")
    d=ImageDraw.Draw(floor)
    d.rectangle((32,12,W-34,101),fill="#9b574e")
    for i,y in enumerate(range(18,101,12)):
        for x in range(39+(i%2)*24,W-35,48):
            end=min(x+46,W-37)
            d.rectangle((x,y,end,min(y+9,100)),fill="#854942" if (i+x//48)%3 else "#68362f")
            d.line((x+2,y+2,end-1,y+2),fill="#a7675a",width=1)
    for x in (4,W-25):
        d.rectangle((x,22,x+17,H-37),fill="#7b473e")
        d.rectangle((x+2,23,x+10,H-39),fill="#9b5c51")
    for y in range(3,16):
        for x in range(1,w-1):
            a,b=x*32,y*32
            d.rectangle((a,b,a+31,b+31),fill=c["floor"][(x+y)%2],outline="#919589")
            d.point((a+8+(x*y)%13,b+12+(x+2*y)%9),fill="#929c8c")
    d.rectangle((32,96,W-33,101),fill="#613930")
    d.rectangle((0,H-16,W,H),fill="#18272d")
    d.rectangle((32,H-32,W-33,H-17),fill="#854d43")

    room=Image.new("RGBA",(W,H))
    d=ImageDraw.Draw(room)
    x=c["window"]
    for left,width in ((x,66),(x+72,153),(x+232,52)):
        d.rounded_rectangle((left,12,left+width,85),radius=width//2,fill="#9fb9ba",outline="#66564b",width=4)
        for pos in range(left+17,left+width-7,16):
            d.line((pos,27,pos,73),fill="#e3e2ca",width=2)
        d.line((left+5,58,left+width-3,58),fill="#e3e2ca",width=2)
        d.rectangle((left,58,left+width,85),fill="#997b6d")
    def board(x,y,width,height,secondary=False):
        d.rectangle((x,y,x+width,y+height),fill="#233d54",outline="#283038",width=3)
        d.rectangle((x+6,y+6,x+width-5,y+height-4),fill="#355b80")
        for yy in range(y+13,y+min(height,38)-10,7):
            for xx in range(x+11,width+x-12,11):
                if (xx+yy)%4!=0:d.line((xx,yy,xx+2+((xx+yy)%5),yy),fill="#98bdd0",width=2)
        if secondary:
            d.rectangle((x+12,y+38,x+width-14,y+64),fill="#292936")
            for yy in (y+44,y+51):
                for xx in range(x+20,width+x-24,15):d.line((xx,yy,xx+5,yy),fill="#ded089",width=2)
            for yy in (y+68,y+84): d.line((x+9,yy,x+width-6,yy),fill="#d0b982",width=3)
    board(c["sign"],68,240,89,True)
    board(c["banner"],61,172,34)
    for x,f in zip(c["frames"],("#587492","#b35c54")):
        d.rectangle((x,105,x+63,176),fill="#ded8c2",outline="#584e4a",width=4)
        d.ellipse((x+8,114,x+58,166),fill=f)
    for i,x in enumerate(c["turns"]):
        d.polygon([(x,165),(x+8,157),(x+24,157),(x+21,166),(x+21,193),(x+16,199),(x,199)],fill="#aa8e60",outline="#594b40",width=2)
        d.rectangle((x+7,158,x+14,163),fill="#b8795b" if i in (1,2) else "#86945f")
        if i in (0,2):d.rectangle((x+33,180,x+50,185),fill="#364047")
    x=c["counter"]
    d.polygon([(x,173),(x+11,165),(x+184,165),(x+194,169),(x+194,231),(x,231)],fill="#5d4f4e",outline="#453b3e",width=4)
    d.rectangle((x+2,168,x+190,173),fill="#ab9877")
    for g in range(3):
        a=x+14+59*g
        d.rectangle((a,101,a+33,163),fill="#b1b3ac",outline="#737783",width=3)
        d.rectangle((a+2,109,a+31,140),fill="#535c6d")
    for g in range(5):
        a=x+8+35*g
        d.line((a,178,a,224),fill="#4d4042",width=2)
    for x in c["machines"]:
        d.polygon([(x,169),(x+22,162),(x+42,162),(x+42,230),(x+34,237),(x,237)],fill="#bf9b51",outline="#564748",width=2)
        d.rectangle((x+7,177,x+26,196),fill="#557479",outline="#9da48d",width=2)
        d.rectangle((x+15,207,x+21,212),fill="#493f3c")
    for x,y,n in c["seats"]:
        for i in range(n):
            a=x+34*i
            d.polygon([(a,y+9),(a+11,y),(a+32,y),(a+29,y+35),(a+23,y+42),(a,y+42)],fill="#5d7c98",outline="#4d4544",width=2)
            d.rectangle((a+3,y+12,a+20,y+25),fill="#95aabc")
            d.line((a+2,y+43,a+2,y+47),fill="#584844",width=2)
    x=c["barrel"]
    d.ellipse((x,169,x+28,229),fill="#977e65",outline="#634c40",width=2)
    for y in (183,197,211):d.line((x+2,y,x+26,y),fill="#867c58",width=4)
    if c["side_box"]:
        d.polygon([(78,160),(91,152),(127,152),(128,191),(121,200),(78,200)],fill="#806760",outline="#52433d",width=2)
    a=cap[0]*32-33
    d.rectangle((a,H-75,a+100,H-41),fill=c["rug"],outline="#594b51",width=3)
    for x in range(a+12,a+93,16):d.line((x,H-60,x+7,H-60),fill="#b0a8a0",width=2)
    d.rectangle((a+2,H-48,a+94,H-18),fill="#7f6150",outline="#5c4840",width=3)
    d.line((a+9,H-30,a+90,H-30),fill="#ae8a6b",width=2)
    props=Image.new("RGBA",(W,H))
    comparison=np.asarray(ref)
    witnessed=[]
    for e in meta["native_atlas_props"]:
        src=atlas.crop(tuple(e["crop_rgba"]))
        rgb=np.asarray(src)
        mask=rgb[:,:,3]==255
        x,y=(round(i*32) for i in e["position_tiles"])
        scores=[]
        for a in range(x-3,x+4):
          for b in range(y-3,y+4):
            sub=comparison[b:b+src.height,a:a+src.width]
            if sub.shape==rgb.shape:
                scores.append((int(np.all(sub[mask]==rgb[mask],axis=1).sum()),a,b))
        hits,a,b=max(scores)
        lab.need(hits>0 and mask.any(),"donor furniture identity/position drift")
        props.alpha_composite(src,(a,b))
        witnessed.append(dict(sprite=e["sprite"],xy=[a,b],opaque_hits=hits))
    return [floor,room,props],witnessed

def stage(approved,archive,out):
    gates.registry()
    ids=json.loads(Path(__file__).with_name("extended_registry.json").read_bytes())["maps"]
    row=ids["galar:swsh:wedgehurst_station"]
    lab.need((row["owner"],row["id"],row["state"])==("galar",7023,"reserved") and
      not any("wild_area_station" in k for k in ids),"station reservation changed; Wild Area hall must stay numberless")
    lab.need(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and out.parent.is_dir() and
             not out.resolve().is_relative_to(lab.gon.ROOT),"cannot stage into an installation")
    out.mkdir()
    atlas,seed,tables=lab.donor_interior(archive)
    rows={}
    for which,(slug,blob,im,w,h,cap) in PINS.items():
        meta_raw=(approved/(slug+".json")).read_bytes()
        lab.need(lab.blob(meta_raw)==blob,"wrong exact approved station geometry")
        meta,ref=lab.verified_interior(approved,(slug,lab.sha(meta_raw),im,w,h))
        visual=meta["visual_rows"]
        lab.need(len(visual)==h and all(len(row)==w and set(row)<=set(".#FE") for row in visual),"bad station diagram")
        caps={(x,y) for y,row in enumerate(visual) for x,ch in enumerate(row) if ch=="E"}
        land=(cap[0],cap[1]-1)
        path={(x,y) for y,row in enumerate(visual) for x,ch in enumerate(row) if ch=="."}
        reach=lab.distances(land,path)
        published=meta["visual_anchor_positions"]
        watch={n:reach.get(tuple(xy)) for n,xy in published.items() if tuple(xy)!=cap}
        lab.need(caps=={(cap[0]+i,h-1) for i in (-1,0,1)} and len(reach)==len(path) and
                 watch and all(v is not None and v>0 for v in watch.values()),"disconnected public approach or unsealed border")
        rail_key="frente_catracas" if which=="wedgehurst" else "chegada_das_catracas"
        stand=tuple(published[rail_key])
        platform=(stand[0],stand[1]-1)
        landing=stand
        expected=((11,5),(11,6),(11,6)) if which=="wedgehurst" else ((10,5),(10,6),(10,6))
        lab.need((platform,stand,landing)==expected and stand in reach and landing in reach and
                 platform not in path and visual[platform[1]][platform[0]]=="F",
                 "train contact no longer matches the proven catraca and dry approach")
        lab.need(land in lab.distances(landing,path),"arrival is trapped behind the train Action cell")
        rail={'gate':platform,'interact_from':stand,'interact_facing':8,'arrival':landing,
              'arrival_facing':2,'gate_active':False,'binding_live':False}
        flags=[[15]*w for _ in range(h)]
        for x,y in path:
            flags[y][x]=sum(bit for bit,dx,dy,_ in DIRS if (x+dx,y+dy) not in path)
        layers,props=draw_hall(which,w,h,cap,meta,atlas,ref)
        body,role,pal=lab.layer.materialize(layers,flags,set(),seed,tables,1,"QA_Galar_Rail_"+which)
        native=lab.gon.loads(body).attrs
        dims,ids=lab.gon.table_values(native["@data"])
        passage=lab.gon.table_values(role.attrs["@passages"])[1]
        lab.need(dims==(3,w,h,3) and not native["@events"] and not native["@encounter_list"] and
          all(passage[tile]&15==flags[(i//w)%h][i%w] for i,tile in enumerate(ids) if tile),
          "native tile flags or inactive map fields changed")
        (out/(which+".rxdata")).write_bytes(body)
        (out/(which+"-role.rxdata")).write_bytes(lab.gon.serialize([None,role]))
        (out/(which+"-atlas.png")).write_bytes(lab.visual.png(pal))
        rgb=np.asarray(lab.layer.assemble(layers),dtype=np.int16)
        diff=np.abs(rgb[:,:,:3]-np.asarray(ref,dtype=np.int16)[:,:,:3])
        rows[which]=dict(reserved_map_id=7023 if which=="wedgehurst" else None,approved_art_sha256=im,
            data_sha256=lab.sha(body),xy=land,door=cap,conditioned_service_anchors=watch,
            connected_floor=len(path),rail_action=rail,visual_mean_error=round(float(diff.mean()),4),source_props=props)
    (out/"receipt.json").write_text(json.dumps(dict(halls=rows,warps=0,trains=0,native=False,installer=False),indent=2)+"\n",encoding="utf8")
    print("MAPID_GALAR_G02_FIRST_RAIL_CONTACTS_OK approaches=2 arrivals_face_away=2 wild_area_id=false native=false")
    print("MAPID_GALAR_G02_RAIL_TWO_HALLS_STAGED_OK halls=2 visual_only_bounds_sealed=true wild_area_numberless=true trains=0 installer=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
