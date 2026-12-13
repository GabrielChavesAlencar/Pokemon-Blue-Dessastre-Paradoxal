"""Stage the approved Meetup Spot map as native layers, no outgoing warps.

Meetup Spot does not have an independent retail encounter table. Its classic
grass is visible scenery here; not a Rolling Fields encounter overlay.
"""
import json
import os
from pathlib import Path
from hashlib import sha256
import sys
from PIL import Image,ImageDraw
import numpy as np
import galar_g02_route2_v3_source_diagnostic as ref
import galar_route01_v3_recipe as recipe

W,H=24,20
SIZE=(W*32,H*32)
SLUG="26-meetup-spot-v2"
APPROVED_JSON="0eb3b4b299440e5c7a5e8b442a45331c23b806b3"
APPROVED_ART="1ad5029852b3f682dd0644d317aaebf6c827532a4f3e5a9f7b90f71e233a3b8c"
CAPS={"station":(14,12),"rolling_fields":(8,0)}
STANDS={"station":(13,12),"rolling_fields":(8,1)}
M=ref.gon

def need(ok,message):
    if not ok:raise ValueError(message)

def sha(b):return sha256(b).hexdigest()
def git_blob(b):return ref.lab.blob(b)
def rect(d,b,fill,outline=None,width=1):d.rectangle(b,fill=fill,outline=outline,width=width)

def stage(approved,archive,out):
    ref.registry()
    r=json.loads(Path(__file__).with_name("extended_registry.json").read_bytes())["maps"]["galar:swsh:meetup_spot"]
    need((r["owner"],r["id"],r["state"])==("galar",7038,"reserved"),"wrong Meetup map identity")
    meta=(approved/(SLUG+".json")).read_bytes()
    raw_image=(approved/(SLUG+".png")).read_bytes()
    need(git_blob(meta)==APPROVED_JSON and sha(raw_image)==APPROVED_ART,"approved Meetup board changed")
    doc=json.loads(meta)
    draft=doc["geometria"]
    need(doc["dimensoes_grade"]==[W,H] and doc["integrado"] is False and
        draft["whole_tree_count"]==2 and [e["neighbor"] for e in draft["visual_neighbor_proposals"]]==
        ["rolling-fields","wild-area-station"],"approved tree/contact map differs")
    need(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and out.parent.is_dir() and
         not out.resolve().is_relative_to(M.ROOT),"requires fresh hosted scratch")
    source,rpg,tables=ref.core.prior.palette_inputs(archive)
    import io
    atlas=Image.open(io.BytesIO(source)).convert("RGBA")
    short=atlas.crop((224,0,256,32))
    pine=atlas.crop(recipe.TREE)
    pine=pine.crop(pine.getbbox()).resize((64,96),Image.Resampling.NEAREST)

    land=Image.new("L",SIZE)
    dl=ImageDraw.Draw(land)
    land_edge=[(0,0),(767,0),(767,242),(710,256),(707,289),(662,318),(579,349),
               (557,455),(532,472),(521,522),(226,522),(212,481),(200,426),(190,381),
               (170,344),(130,334),(0,287)]
    dl.polygon(land_edge,fill=255)
    floor=Image.new("RGBA",SIZE,"#435638")
    d=ImageDraw.Draw(floor)
    d.polygon(land_edge,fill="#93a655")
    for y in range(1,520,11):
        for x in range(8+(y*17)%42,768,41):
            if land.getpixel((x,y)):
                d.line((x,y,min(x+5,767),y),fill="#7c914d",width=1)
                if (x+y)%5==0: d.point((min(x+11,767),y-1),fill="#9db270")
    cliff=[([(33,250),(162,295),(198,314),(218,350),(247,496)],16),
           ([(543,420),(619,325),(767,261)],13)]
    for pts,width in cliff:
        d.line(pts,fill="#66664b",width=width*3+8,joint="curve")
        d.line([(x,y-7) for x,y in pts],fill="#968b63",width=width*2,joint="curve")
        d.line([(x,y-13) for x,y in pts],fill="#beb185",width=width//2,joint="curve")

    texture=Image.new("RGBA",SIZE)
    grass=Image.new("L",SIZE)
    g=ImageDraw.Draw(grass)
    for poly in ([(151,0),(202,0),(274,120),(237,131),(133,104)],
                 [(272,0),(403,0),(446,34),(428,104),(340,136)],
                 [(539,0),(767,0),(767,34),(671,29),(563,13)]):
        g.polygon(poly,fill=255)
    for y in range(0,160,32):
        for x in range(0,768,32):texture.alpha_composite(short,(x,y))
    texture.putalpha(grass)

    road=Image.new("RGBA",SIZE)
    rr=ImageDraw.Draw(road)
    spine=[(351,536),(355,441),(367,339),(353,231),(346,181),(300,91),(256,32),(238,-6)]
    east=[(347,182),(425,158),(559,106),(704,68),(769,63)]
    for shape,width in ((spine,93),(east,59)):
        rr.line(shape,fill="#99864e",width=width+17,joint="curve")
        rr.line(shape,fill="#d4b374",width=width,joint="curve")
    roads=np.asarray(road)
    sample=ImageDraw.Draw(road)
    for y in range(0,521,12):
      for x in range((y*21)%36,767,36):
        if tuple(roads[y,x,:3])==(212,179,116):
            sample.point((x,y),fill="#bd9d69")
    roadmask=Image.new("L",SIZE);dr=ImageDraw.Draw(roadmask)
    for shape,width in ((spine,93),(east,59)):
        dr.line(shape,fill=255,width=width,joint="curve")
    # Roads sit above decorative grass only where they cross.
    ga=np.asarray(grass).copy()
    ga[np.asarray(roadmask)>0]=0
    texture.putalpha(Image.fromarray(ga))
    # Stop path at the approved cliff instead of inventing a south exit.
    road.putalpha(Image.fromarray(np.minimum(np.asarray(road.getchannel("A")),np.asarray(land))))
    floor.alpha_composite(road)
    fixtures=Image.new("RGBA",SIZE)
    f=ImageDraw.Draw(fixtures)
    rect(f,(392,287,640,448),"#655842")
    rect(f,(399,295,637,441),"#af9d7b")
    f.polygon([(442,322),(514,176),(639,176),(690,318),(662,360),(467,360)],fill="#786854",outline="#5c5442",width=5)
    f.line([(512,175),(641,175),(686,314)],fill="#a79068",width=6)
    rect(f,(472,358,662,404),"#af704a","#5c4438",4)
    rect(f,(456,349,519,402),"#4e3c32")
    for l in (544,601):rect(f,(l,329,l+31,359),"#bfc1aa","#786f5a",2)
    for y in (392,410,431,453):rect(f,(624,y,695,y+7),"#746349")
    f.line((642,376,645,484),fill="#56564c",width=6)
    f.line((678,376,685,483),fill="#56564c",width=6)
    for left,right in ((139,246),(433,592)):
        for x in range(left,right,49):
            f.line((x,235,min(x+49,right),270),fill="#6a5d47",width=5)
            f.line((x,268,min(x+49,right),234),fill="#6a5d47",width=5)
            rect(f,(x,232,x+7,273),"#5f5947")
        rect(f,(right-7,232,right,273),"#5b5845")
    f.ellipse((23,40,74,91),fill="#81745a",outline="#615a48",width=3)
    f.ellipse((31,46,66,76),fill="#9b7971",outline="#6d5966",width=3)
    # Whole authenticated donor graphics; visual anchor and footprint were
    # reviewed independently. Their decoration never opens a map boundary.
    for cx,cy in draft["tree_positions_grid"]:
        x=int(cx*32)-32;y=int(cy*32)-84
        need(0<=x<=SIZE[0]-64 and 0<=y<=SIZE[1]-96,"truncated approved conifer")
        fixtures.alpha_composite(pine,(x,y))
    cells=set()
    for y in range(1,H-1):
      for x in range(1,W-1):
        px,py=x*32+16,y*32+16
        road_foot=roadmask.getpixel((px,py)) and land.getpixel((px,py))
        deck=(x,y) in {(12,11),(12,12),(13,11),(13,12),(12,13),(13,13)}
        if road_foot or deck:cells.add((x,y))
    cells.difference_update(CAPS.values())
    cells.update(STANDS.values())
    reach=ref.lab.distances(STANDS["station"],cells)
    steps=reach.get(STANDS["rolling_fields"])
    need(steps is not None and len(reach)>=25 and steps>=10 and not any(x==0 or y==0 or x==W-1 or y==H-1 for x,y in reach),
         "station exterior lacks a safe sealed dry pedestrian corridor")
    flags=[[15]*W for _ in range(H)]
    for x,y in reach:
        flags[y][x]=sum(bit for bit,dx,dy,_ in ref.lab.DIRS if (x+dx,y+dy) not in reach)
    # Render classic grass only as artwork; no terrain classification, table,
    # or event may turn this square into a wild battle producer.
    layers=[floor,texture,fixtures]
    body,role,pal=ref.core.materialize(layers,flags,set(),rpg,tables,1,"QA_Galar_Meetup_7038_V2")
    obj=M.loads(body).attrs
    dims,ids=M.table_values(obj["@data"])
    passage=M.table_values(role.attrs["@passages"])[1]
    tags=M.table_values(role.attrs["@terrain_tags"])[1]
    need(dims==(3,W,H,3) and not obj["@events"] and not obj["@encounter_list"] and
         all(passage[v]&15==flags[(i//W)%H][i%W] and tags[v]!=10 for i,v in enumerate(ids) if v),
         "unexpected map permissions or encounter flag")
    out.mkdir()
    (out/"meetup-candidate.rxdata").write_bytes(body)
    (out/"meetup-role.rxdata").write_bytes(M.serialize([None,role]))
    (out/"meetup-atlas.png").write_bytes(recipe.png(pal))
    delta=np.abs(np.asarray(ref.core.assemble(layers),dtype=np.int16)[:,:,:3]-
        np.asarray(Image.open(approved/(SLUG+".png")).convert("RGBA"),dtype=np.int16)[:,:,:3])
    info={"reserved_id":7038,"caps":CAPS,"stands":STANDS,"dry_steps":steps,"walkable":len(reach),
        "approved_art_sha256":APPROVED_ART,"map_sha256":sha(body),"whole_trees":2,
        "approximate_render_mean_rgb_error":round(float(delta.mean()),4),"encounters":0,"warps":0,"mounted":False,"installer":False}
    (out/"receipt.json").write_text(json.dumps(info,indent=2)+"\n",encoding="utf8")
    print(f"MAPID_GALAR_G02_MEETUP_STAGED_OK walkable={len(reach)} dry_steps={steps} whole_trees=2 encounter_tags=0 warps=0 mounted=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
