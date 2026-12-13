"""Build independent layered trail drafts for Rolling Fields and East Lake.

Read the approved views for terrain masks, donor-placement checks and
comparison only. No approved flattened pixels are emitted as native tiles.
Projected contacts are probed, never installed as guessed warps.
"""
from pathlib import Path
from hashlib import sha256
import io
import json
import os
import sys

import numpy as np
from PIL import Image,ImageDraw
import galar_g02_route2_v3_source_diagnostic as r
import galar_route01_v3_recipe as native

MAPS = {
 "rolling": dict(slug="27-rolling-fields-v2", key="rolling_fields", mid=7039, size=(92,49), trees=24,
     meta="6ace0afc85d532a3fd963f7ed843b0e763620639",
     art="f81aa4967eb4cc75f7fe765c3ab688389c162f843b665f972054088d89ee63cd",
     approach={"meetup":(47,47), "east_lake":(30,19)},
     wood=[(580,60,638,500),(2296,46,2858,116)], stairs=None),
 "east": dict(slug="31-east-lake-axewell-v2", key="east_lake_axewell", mid=7042, size=(58,66), trees=13,
     meta="9ec2c0b5f81f1b3534513f837d01fef4addbf651",
     art="920cc08e7c7405b235551f60e75ec20a36798331f95ca8db309c0e90e1a9a559",
     approach={"rolling_fields":(11,55), "motostoke_stair":(22,9)},
     wood=[(1456,40,1568,314),(0,1220,38,1655),(1696,1204,1855,1283)], stairs=(672,193,793,362))
}
GRASS_SHA="3dd31ea45686468130d84032106e80ec905db5b4067b820706678f8b4733a039"
PALETTE={
  "ground":((146,165,87),(141,160,84),"flecks"),
  "road":((211,180,115),(201,172,107),"flecks"),
  "sand":((166,159,105),(155,151,94),"flecks"),
  "deep":((55,109,133),(65,124,146),"waves"),
  "water":((70,131,149),(83,147,160),"waves"),
  "shallow":((106,169,170),(123,180,174),"waves"),
  "void":((69,87,60),(69,87,60),"flat"),
}
GO=r.gon
def need(ok,reason):
    if not ok:raise ValueError(reason)
def sha(raw):return sha256(raw).hexdigest()
def mask_image(mask):return Image.fromarray(np.uint8(mask)*255)
def paint(shape,base,accent,style):
    tile=Image.new("RGBA",(32,32),base)
    d=ImageDraw.Draw(tile)
    if style=="waves":
        d.line((6,21,13,21),fill=accent,width=1)
        d.line((20,9,24,9),fill=accent,width=1)
    elif style=="flecks":
        for x,y in ((1,20),(9,12),(23,6),(19,27),(27,16),(5,5)):
            d.point((x,y),fill=accent)
    out=Image.new("RGBA",shape)
    for y in range(0,shape[1],32):
      for x in range(0,shape[0],32):out.paste(tile,(x,y))
    return out

def masks(reference):
    a,b,c=map(lambda z:z.astype(np.int16),np.moveaxis(reference[:,:,:3],-1,0))
    water=(c>a+17)&(b>a+12)&(c>100)&(a<137)&(b<184)&(c>b-9)
    shoreline=(a>=128)&(a<=185)&(b>=129)&(b<=181)&(c>=73)&(c<=123)&(abs(a-b)<23)&(~water)
    road=(a>=176)&(b>=127)&(b<=199)&(c>=74)&(c<=157)&(a>b+8)&(b>c+23)
    # Match the outer scene background hue, preserving ordinary dark fences
    # and genuine donor shadow as separate prop/obstruction.
    void=(a>=50)&(a<85)&(b>=69)&(b<105)&(c>=44)&(c<80)&(abs(b-a-17)<10)&(~water)
    eligible=(b>a+20)&(c>=a-18)&(c>=87)&(b>117)&(~water)&(~void)
    return water,shoreline,road,void,eligible

def render_art(art,meta,cfg,atlas):
    h,w=art.shape[:2];shape=(w,h)
    water,shore,road,void,grass_colors=masks(art)
    need(water.mean()>.25 and road.mean()>.045 and void.mean()>.015,"visual terrain palette was not independently recognizable")
    layers={k:paint(shape,*v) for k,v in PALETTE.items()}
    floor=layers["ground"]
    floor.paste(layers["void"],(0,0),mask_image(void))
    floor.paste(layers["road"],(0,0),mask_image(road))
    floor.paste(layers["sand"],(0,0),mask_image(shore))
    a=art[:,:,0]
    for k,m in (("deep",water&(a<64)),("water",water&(a>=64)&(a<100)),("shallow",water&(a>=100))):
        floor.paste(layers[k],(0,0),mask_image(m))
    grass=np.zeros((h,w),bool)
    short=atlas.crop((224,0,256,32))
    # Select encounter ground cells conservatively by independent exact
    # sector, colour coverage and adjacency. No spawn table is active.
    grass_cells=set()
    exact_grass=set()
    donor_center=np.asarray(short)[12:20,12:20,:3]
    for y in range(1,h//32-1):
      for x in range(1,w//32-1):
        k=np.s_[y*32:(y+1)*32,x*32:(x+1)*32]
        if grass_colors[k].mean()>=.24 and water[k].mean()<.02 and road[k].mean()<.05:
            grass_cells.add((x,y))
            local=art[y*32+12:y*32+20,x*32+12:x*32+20,:3]
            if np.all(local==donor_center,axis=-1).sum()>=36:exact_grass.add((x,y))
            grass[k]=True
    need(len(grass_cells)>35,"signed grass candidate footprint unexpectedly missing")
    flora=Image.new("RGBA",shape)
    for x,y in grass_cells: flora.alpha_composite(short,(x*32,y*32))
    props=Image.new("RGBA",shape)
    d=ImageDraw.Draw(props)
    broken=np.zeros((h,w),bool)
    for x,y,b,c in cfg["wood"]:
        d.rectangle((x,y,b,c),fill="#a98461",outline="#5a4739",width=6)
        wide=(b-x)>(c-y)
        for j in range((x if wide else y)+11,(b if wide else c)-5,17):
            edge=(j,y+5,j,c-5) if wide else (x+5,j,b-5,j)
            d.line(edge,fill="#c5a47a",width=5)
        broken[y:c+1,x:b+1]=True # adjacent bridge sectors remain sealed
    wood=np.zeros((h,w),bool)
    if cfg["stairs"]:
        x,y,b,c=cfg["stairs"]
        d.rectangle((x,y,b,c),fill="#a57e5d",outline="#74543e",width=5)
        for j in range(y+12,c-2,24):d.line((x+2,j,b-2,j),fill="#cfac88",width=5)
        wood[y:c+1,x:b+1]=True
    donor=atlas.crop(native.TREE)
    donor=donor.crop(donor.getbbox())
    whole=[]
    for cx,cy in meta["geometria"]["tree_positions_grid"]:
        try_at=[]
        for sx,sy in ((64,96),(96,96),(96,92),(60,92)):
            q=donor.resize((sx,sy),Image.Resampling.NEAREST)
            pixels=np.asarray(q)
            alpha=pixels[:,:,3]==255
            for bias in (-6,0,6):
                x=round(cx*32-sx/2);y=round(cy*32-sy+9+bias)
                if not(0<=x<=w-sx and 0<=y<=h-sy): continue
                actual=art[y:y+sy,x:x+sx]
                hit=int(np.count_nonzero(np.all(pixels[:,:,:3]==actual[:,:,:3],axis=2)&alpha))
                try_at.append((hit,x,y,sx,sy,q))
        need(try_at,"approved whole tree crosses the canvas")
        hit,x,y,sx,sy,q=max(try_at,key=lambda a:a[0])
        props.alpha_composite(q,(x,y))
        broken[y+sy//2:y+sy,x+sx//5:x+4*sx//5]=True
        whole.append({"xy":[x,y],"size":[sx,sy],"literal_donor_pixels":hit})
    if cfg["mid"]==7039:
        # Building at the visual overlap with Meetup is not another station
        # entrance. Preserve a backdrop footprint, no public event.
        d.polygon([(1594,1393),(1661,1252),(1799,1252),(1843,1395),(1810,1433),(1619,1433)],
                  fill="#786954",outline="#5c5040",width=6)
        d.rectangle((1608,1428,1809,1473),fill="#a86d4c",outline="#59453a",width=4)
        broken[1248:1504,1550:1844]=True
    need(len(whole)==cfg["trees"],"approved whole tree count changed")
    return [floor,flora,props],water,void,broken,wood,exact_grass,whole

def locate(c,draft,radius):
    x,y=draft
    cand=sorted(c,key=lambda p:(abs(p[0]-x)+abs(p[1]-y),abs(p[0]-x),p[1],p[0]))
    return cand[0] if cand and abs(cand[0][0]-x)+abs(cand[0][1]-y)<=radius else None

def stage(approved,archive,out):
    r.registry()
    ids=json.loads(Path(__file__).with_name("extended_registry.json").read_bytes())["maps"]
    need(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and out.parent.is_dir() and
         not out.resolve().is_relative_to(GO.ROOT),"requires fresh hosted work area")
    out.mkdir()
    original,template,tables=r.core.prior.palette_inputs(archive)
    atlas=Image.open(io.BytesIO(original)).convert("RGBA")
    need(sha(atlas.crop((224,0,256,32)).tobytes())==GRASS_SHA,"classic grass donor identity differs")
    record={}
    for name,cfg in MAPS.items():
        registry=ids["galar:swsh:"+cfg["key"]]
        need((registry["owner"],registry["id"],registry["state"])==("galar",cfg["mid"],"reserved"),"MapID lost reservation")
        b=(approved/(cfg["slug"]+".json")).read_bytes()
        raw=(approved/(cfg["slug"]+".png")).read_bytes()
        need(r.lab.blob(b)==cfg["meta"] and sha(raw)==cfg["art"],"wrong approved terrain revision")
        doc=json.loads(b)
        w,h=cfg["size"]
        need(doc["dimensoes_grade"]==[w,h] and doc["integrado"] is False,"wrong approved footprint")
        art=np.asarray(Image.open(io.BytesIO(raw)).convert("RGBA"))
        graphics,water,void,obstacles,stairs,grass,trees=render_art(art,doc,cfg,atlas)
        safe=set()
        for y in range(1,h-1):
          for x in range(1,w-1):
            k=np.s_[y*32:(y+1)*32,x*32:(x+1)*32]
            if (water[k].mean()<.06 and void[k].mean()<.18 and obstacles[k].mean()<.12) or stairs[k].mean()>.67:
                safe.add((x,y))
        keys=list(cfg["approach"])
        # Only first visit's supported land component. No island, water or
        # unused bridge is connected just because its artwork is visible.
        # Use the north Motostoke stair as the East Lake seed; a nearer
        # projected southern coordinate on a detached shore is refused.
        main=keys[0] if name=="rolling" else keys[1]
        seed=locate(safe,cfg["approach"][main],3)
        need(seed,"expected approved corridor anchor has no safe adjacent footprint")
        reached=r.lab.distances(seed,safe)
        need(len(reached)>80,"visual reconstruction lost most of the first dry corridor")
        proposals={k:locate(reached,xy,8 if name=="east" else 5) for k,xy in cfg["approach"].items()}
        flags=[[15]*w for _ in range(h)]
        for x,y in reached:
            flags[y][x]=sum(bit for bit,dx,dy,_ in r.lab.DIRS if (x+dx,y+dy) not in reached)
        body,role,pal=r.core.materialize(graphics,flags,grass&reached.keys(),template,tables,1,"QA_Galar_Lake_Walk_"+name)
        v=GO.loads(body).attrs
        need(not v["@events"] and not v["@encounter_list"],"draft must have no real events or encounters")
        (out/(name+".rxdata")).write_bytes(body)
        (out/(name+"-role.rxdata")).write_bytes(GO.serialize([None,role]))
        (out/(name+"-atlas.png")).write_bytes(native.png(pal))
        made=np.asarray(r.core.assemble(graphics),dtype=np.int16)
        diff=np.abs(made[:,:,:3]-art[:,:,:3].astype(np.int16))
        record[name]=dict(reserved_map=cfg["mid"],approved_art=cfg["art"],native_draft_sha=sha(body),
           candidate_land_component=len(reached),linked_land_cells=proposals,
           candidate_tall_grass_inside=len(grass&reached.keys()),whole_trees=trees,
           visual_comparison_mean_error=round(float(diff.mean()),4),unresolved=[k for k,v in proposals.items() if v is None])
    (out/"receipt.json").write_text(json.dumps(dict(boards=record,active_warps=0,
       enabled_encounters=0,native_game=False,installer=False),indent=2)+"\n",encoding="utf8")
    points=sum(len(v["linked_land_cells"])-len(v["unresolved"]) for v in record.values())
    print(f"MAPID_GALAR_G02_AXEWELL_LAND_GEOMETRY_OK maps=2 dry_candidates={points}/4 no_active_warps=true installer=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
