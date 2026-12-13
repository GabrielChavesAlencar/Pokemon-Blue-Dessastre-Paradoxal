"""Layer the approved Motostoke exterior without installing any live doors.

Lower industrial streets and upper stadium frontage have separate walk
components. Artwork depicting a lift does not create a climb or a warp.
"""
import io,json,os,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageChops,ImageFilter
import numpy as np
import galar_postwick_pilot as m
import galar_g02_route2_v3_source_diagnostic as ref
import galar_wedgehurst_v1_opening_trio as wedge
import galar_route01_v3_recipe as color

W,H=72,62
SIZE=W*32,H*32
PIN_JSON="78245ed7ac45812b9de7bc6048decaf70d09ba4f"
PIN_PNG="44aaa6badd2f8a0912f422909917b49b6a560131fa2823a422fd4389266d3fe5"
ART="13-motostoke-v1"
# Independent coarse placement witnesses from the board (center, feet).
# Use the donor for opaque pixels; no cutout from the approved rendering.
TREE_FEET=[
 (105,85),(488,85),(1214,99),(1366,109),(571,217),(674,231),(824,190),(1191,262),
 (375,649),(804,641),(1604,663),(2055,623),(2228,714),(344,760),(475,769),(1511,803),(2050,773),(2128,832),(2157,916),
 (417,1034),(609,1023),(701,1067),(1374,946),(1421,1038),(1976,981),(2035,1097),(629,1200),(594,1323),(729,1355),
 (572,1624),(728,1584),(1006,1587),(1221,1581),(2113,1803),(1610,1836),(1420,1907),(1567,1918),(1943,1890),(2139,1892),
 (557,1936),(680,1866),(857,1863),(740,1950),(1232,1942)]
UPPER=(55,16)
LOWER=(55,22)
LOWER_ENTRY=(55,60)
CITY_EDGES={(0,13),(71,13),(55,61)}
LIFTS={(55,17),(55,21)}
NAMED={"lower_pokemon_center":(48,53),"inn":(45,12),"stadium":(64,13),
       "r03_closed_approach":(1,13),"outskirts_closed_approach":(70,13)}
def need(ok,detail):
    if not ok:raise ValueError(detail)
def repeat(piece):
    base=Image.new("RGBA",SIZE)
    for y in range(0,SIZE[1],32):
      for x in range(0,SIZE[0],32):base.paste(piece,(x,y))
    return base
def native_floor(atlas,art):
    # Named vegetation textures tint donor tiles but keep RGSS 32px grid.
    turf=color.tint(atlas.crop((32,0,64,32)),(112,200,160),(129,176,143),.22)
    dirt=color.tint(atlas.crop((0,3360,32,3392)),(208,192,128),(190,151,125),.22)
    base=repeat(turf)
    mask=Image.new("L",SIZE)
    d=ImageDraw.Draw(mask)
    river=[(0,768),(289,768),(412,1004),(360,1298),(379,1706),(580,1984),(0,1984)]
    d.polygon(river,fill=255)
    g=Image.new("RGBA",SIZE,"#3d8190")
    h=ImageDraw.Draw(g)
    for y in range(769,SIZE[1],20):
        for x in range((y*23)%123,620,61):
            h.line((x,y,x+19,y),fill="#599ea8",width=1)
    base.paste(g,(0,0),mask)
    d=ImageDraw.Draw(base)
    d.rectangle((0,0,SIZE[0]-34,352),fill="#8b7062",outline="#634e44",width=6)
    road=Image.new("L",SIZE)
    d=ImageDraw.Draw(road)
    for i,sequence in enumerate(art["roads"]):
        raw=[(x*32,y*32) for x,y in sequence]
        width=128 if i in (0,1) else 82
        d.line(raw,fill=255,width=width,joint="curve")
        for x,y in raw:
            q=width//2
            d.ellipse((x-q,y-q,x+q,y+q),fill=255)
    road=ImageChops.subtract(road,mask)
    deck=Image.new("RGBA",SIZE)
    edge=ImageChops.subtract(road.filter(ImageFilter.MaxFilter(7)),road)
    deck.paste("#64584c",(0,0),edge)
    deck.paste(repeat(dirt),(0,0),road)
    draw=ImageDraw.Draw(deck)
    # This art is only a lift hatch. Neither the 2D floor mask nor a
    # tall tile allows walking up through the south approach.
    draw.rectangle((53*32,17*32,57*32,22*32),fill="#977361",outline="#594139",width=5)
    for y in range(18*32,22*32,32):
        draw.line((53*32+5,y,57*32-4,y),fill="#664c40",width=4)
    return base,deck,road

def facade(props,foot):
    label,x,y,w,h,kind=foot
    l,t,p,b=x*32,y*32,(x+w)*32,(y+h)*32
    d=ImageDraw.Draw(props)
    d.rectangle((l+8,t+12,p+13,b+9),fill=(83,67,55,229))
    if kind=="g":
        d.rectangle((l,t+18,p,b),fill="#b4c3bf",outline="#4b5957",width=5)
        d.ellipse((l-9,t-5,p+8,t+211),fill="#718d90",outline="#374950",width=4)
        d.ellipse((l+62,t+14,p-61,t+189),fill="#51686a",outline="#3f514f",width=4)
        for k in (l+44,l+109,p-141,p-72):
            d.rectangle((k,t+206,k+9,b-4),fill="#d6ded3",outline="#657774")
        mx=(l+p)//2
        d.rectangle((mx-60,t+207,mx+60,b),fill="#3e5456",outline="#485750",width=4)
        return
    wall="#f0d9bd" if kind=="p" else "#cda092"
    roof="#ae4e59" if kind=="p" else "#80534e"
    eave=t+round(h*32*.55)
    d.rectangle((l,eave-5,p,b),fill=wall,outline="#50423b",width=4)
    shape=[(l-7,eave),(l+8,t+9),((l+p)//2,t-5),(p-14,t+9),(p+7,eave)]
    d.polygon(shape,fill=roof,outline="#5a403a",width=4)
    hatch=Image.new("L",SIZE);ImageDraw.Draw(hatch).polygon(shape,fill=255)
    strokes=Image.new("RGBA",SIZE)
    ds=ImageDraw.Draw(strokes)
    for y in range(t+13,eave-3,8):
        ds.line((l-6,y,p+6,y),fill="#5e3a39" if kind!="p" else "#983d49",width=2)
    props.paste(strokes,(0,0),ImageChops.multiply(hatch,strokes.getchannel("A")))
    for a in (l+w*6,p-w*6):
        d.rectangle((a-11,eave+13,a+11,eave+35),fill="#91aeb3",outline="#506571",width=3)
        d.line((a,eave+15,a,eave+34),fill="#c9d1c7",width=2)
    mx=(l+p)//2
    d.rectangle((mx-17,b-38,mx+16,b),fill="#554239",outline="#493d35",width=3)
    if kind=="p":
        d.ellipse((mx-20,eave-19,mx+20,eave+20),fill="#eecfb5",outline="#604855",width=3)
        d.line((mx-18,eave,mx+18,eave),fill="#6c4c4d",width=3)

def stage(art,rar,out):
    ref.registry()
    meta=(art/(ART+".json")).read_bytes();ref_png=(art/(ART+".png")).read_bytes()
    need(ref.lab.blob(meta)==PIN_JSON and ref.sha(ref_png)==PIN_PNG,"wrong approved city board")
    approved=json.loads(meta)
    geom=approved["geometria"]
    need(approved["dimensoes_grade"]==[W,H] and approved["integrado"] is False and
         geom["whole_trees"]==len(TREE_FEET)==44 and len(geom["site_footprints"])==9 and
         geom["scene_role_positions"]=="Rota 3:0,13;Motostoke Outskirts:71,13;Wild Area:55,61",
         "city artwork or reserved boundaries changed")
    ids=json.loads(Path(__file__).with_name("extended_registry.json").read_bytes())["maps"]["galar:swsh:motostoke"]
    need((ids["owner"],ids["id"],ids["state"])==("galar",7002,"reserved"),"Motostoke must remain the reserved role")
    need(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and out.parent.is_dir() and
         not out.resolve().is_relative_to(m.ROOT),"draft only in fresh hosted scratch")
    raw,template,tables=ref.core.prior.palette_inputs(rar)
    atlas=Image.open(io.BytesIO(raw)).convert("RGBA")
    base,deck,road=native_floor(atlas,geom)
    props=Image.new("RGBA",SIZE)
    tree=wedge.oak(atlas)
    for x,y in TREE_FEET:
        l,t=x-tree.width//2,y-tree.height
        need(0<=l<=SIZE[0]-tree.width and 0<=t<=SIZE[1]-tree.height,"tree clipped")
        props.alpha_composite(tree,(l,t))
    footprints=geom["site_footprints"]
    for row in footprints:facade(props,row)
    block=set()
    for _,left,top,u,v,_ in footprints:
        block.update((x,y) for y in range(top,top+v) for x in range(left,left+u))
    block.update((x//32,y//32-1) for x,y in TREE_FEET)
    dry={(x,y) for y in range(1,H-1) for x in range(1,W-1) if road.getpixel((x*32+16,y*32+16))}
    dry-=block|LIFTS|CITY_EDGES
    # A continuous approved streetskin does not imply legal elevation.
    # Leave both edges of the plateau closed until a genuine lift witness.
    upper=ref.lab.distances(UPPER,{p for p in dry if p[1]<=16})
    low=ref.lab.distances(LOWER_ENTRY,{p for p in dry if p[1]>=17 and not (53<=p[0]<=57 and 17<=p[1]<=21)})
    need(UPPER in upper and LOWER in low and len(upper)>100 and len(low)>100 and
         not (upper.keys()&low.keys()),"native tiers could not be isolated")
    need(NAMED["lower_pokemon_center"] in low and
      all(NAMED[k] in upper for k in ("inn","stadium","r03_closed_approach","outskirts_closed_approach")),
      "one mandatory city area is unreachable without inventing an approach")
    flags=[[15]*W for _ in range(H)]
    for cohort in (upper,low):
        for x,y in cohort:
            flags[y][x]=sum(bit for bit,dx,dy,_ in ref.lab.DIRS if (x+dx,y+dy) not in cohort)
    layers=[base,deck,props]
    body,role,pal=ref.core.materialize(layers,flags,set(),template,tables,1,"QA_Galar_Motostoke_7002_V1")
    native=m.loads(body).attrs
    dims,tiles=m.table_values(native["@data"])
    passage=m.table_values(role.attrs["@passages"])[1]
    tags=m.table_values(role.attrs["@terrain_tags"])[1]
    need(dims==(3,W,H,3) and not native["@events"] and not native["@encounter_list"] and
      all((passage[t]&15)==flags[(i//W)%H][i%W] and tags[t]!=10 for i,t in enumerate(tiles) if t),
      "unreviewed native tier link or encounter tag")
    out.mkdir()
    for name,bytes_ in (("city-candidate.rxdata",body),("city-role.rxdata",m.serialize([None,role])),
                        ("city-atlas.png",color.png(pal))):(out/name).write_bytes(bytes_)
    diff=np.abs(np.asarray(ref.core.assemble(layers),dtype=np.int16)[:,:,:3]-
        np.asarray(Image.open(io.BytesIO(ref_png)).convert("RGBA"),dtype=np.int16)[:,:,:3])
    (out/"receipt.json").write_text(json.dumps({"reserved_map":7002,"approved_art_hash":PIN_PNG,
       "candidate_map_hash":ref.sha(body),"geometry_only":True,"lower_cells":len(low),"upper_cells":len(upper),
       "lower_stair_foot":LOWER,"upper_stair_foot":UPPER,"named_approaches":NAMED,
       "visual_comparison_mean_error":round(float(diff.mean()),4),"whole_tree_count":44,
       "native_lift":False,"warps":0,"story":False,"installer":False},indent=2)+"\n",encoding="utf8")
    print("MAPID_GALAR_G02_MOTOSTOKE_TWO_TIERS_STAGED_OK lower=%d upper=%d whole_oaks=44 no_lift_bypass=true installed=false"%(len(low),len(upper)))

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
