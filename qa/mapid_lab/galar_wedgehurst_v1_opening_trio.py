"""G01M: authored Wedgehurst V1-compatible peer and all three opening maps."""
import json
import hashlib
import io
from pathlib import Path
import sys
from PIL import Image,ImageDraw,ImageChops,ImageFilter

import galar_approved_opening_b01 as approved
import galar_postwick_v3_route1_pair as pair
import galar_route01_v3_recipe as visual
import galar_postwick_pilot as gon
from galar_postwick_pilot import check

IDS=(7000,7011,7001)
WIRE=[[7000,b"N",32,7011,b"S",14],[7011,b"N",17,7001,b"S",16]]
# Current revision footprint; these are visual authoring values, not native warps.
SITES=[
 ("boutique",(65,283,194,353),(129,353),(148,93,84),(210,164,149)),
 ("greengrocer",(241,269,389,353),(313,353),(148,93,84),(210,164,149)),
 ("center",(545,265,673,354),(609,353),(194,74,92),(238,216,184)),
 ("station",(95,553,353,656),(227,656),(129,84,75),(200,154,132)),
 ("lab",(625,457,835,577),(730,577),(128,161,167),(220,217,203))]
# Explicit logical scenario paths; authored from the signed exterior geometry.
MAIN=[(229,752),(229,693),(100,693),(86,686),(76,678),(73,669),(77,659),(89,649),
      (98,646),(438,646),(452,388),(197,375),(180,374),(59,420),(49,422),(40,419),(32,416),
      (27,408),(26,397),(31,388),(39,381),(93,361),(159,334),(205,334),(251,338),
      (450,347),(452,194),(382,169),(368,157),(343,115),(340,101),(341,91),(347,80),(359,73),
      (370,68),(382,72),(396,80),(419,123),(480,150),(509,109),(522,104),(615,53),(896,53),
      (896,109),(633,109),(549,150),(507,198),(507,361),(682,330),(737,300),(747,298),
      (758,301),(769,308),(774,320),(774,327),(768,335),(752,344),(696,373),(506,406),
      (494,645),(535,620),(771,620),(816,598),(821,577),(829,552),(834,535),(840,524),(856,524),
      (867,533),(871,547),(860,579),(854,609),(848,622),(837,633),(777,662),(550,662),
      (479,696),(459,699),(283,699),(283,752)]
# Individual positions transcribed from all 62 approved opaque tree contours.
TREES=[[565,40],[633,44],[706,45],[31,47],[510,48],[95,65],[433,83],[303,93],[195,100],[42,110],[463,113],[223,139],[133,140],[314,149],[165,164],[693,179],[281,182],[645,188],[338,196],[596,197],[736,203],[95,205],[171,207],[847,213],[127,225],[367,230],[684,229],[213,237],[559,237],[43,243],[808,248],[866,262],[707,269],[745,282],[830,284],[790,284],[420,300],[29,315],[848,320],[826,383],[768,413],[303,442],[225,456],[135,457],[395,466],[162,487],[337,491],[227,496],[588,499],[63,529],[140,531],[407,542],[581,547],[381,583],[581,598],[527,600],[52,623],[858,705],[41,714],[696,716],[779,727],[535,731]]
FOOTPRINTS=[["Butique",4,17,8,5,"b"],["Hortifruti",15,16,9,6,"b"],["Centro Pokémon",34,16,8,6,"p"],
            ["Estação",6,34,16,7,"e"],["Laboratório",39,28,13,8,"l"]]
TOWN_SIZE=(1792,1504)

def sha(x):
    return hashlib.sha256(x).hexdigest()

def empty():
    return Image.new("RGBA",TOWN_SIZE)

def pw(sh,x,y):
    return tuple(max(0,min(255,c+x+y)) for c in sh)+(255,)

def oak(atlas):
    src=atlas.crop((96,60*32,192,64*32))
    src.putdata([(0,0,0,0) if a==255 and (r,g,b) in ((255,0,0),(255,255,255)) else (r,g,b,a)
                 for r,g,b,a in src.get_flattened_data()])
    src=src.crop(src.getbbox())
    k=72/max(src.size)
    small=src.resize((round(src.width*k),round(src.height*k)),Image.Resampling.NEAREST)
    return visual.tint(small,(128,208,96),(106,141,80),.68)

def facade(layer,role,rect,door,roof,wall):
    d=ImageDraw.Draw(layer)
    l,t,r,b=rect
    hy={"boutique":36,"center":48,"station":57,"lab":67}.get(role,45)
    eave=t+hy
    outer=(64,62,52)
    side=tuple(max(0,c-24) for c in wall)
    d.rectangle((l*2,(t+7)*2,(r+5)*2,(b+3)*2),fill=(82,76,62,190))
    d.polygon(pair.points([(l,eave-2),(r,eave-2),(r+2,b),(l,b)]),fill=wall,outline=outer,width=4)
    d.polygon(pair.points([(r-5,eave),(r,eave),(r+1,b-1),(r-4,b)]),fill=side)
    style=(l-4,r+3,l+7,r-10,l+(r-l)//2)
    q1,q2,p1,p2,center=style
    d.polygon(pair.points([(q1,eave+1),(p1,t+1),(center,t-8),(p2,t+1),(q2,eave+1)]),
              fill=roof,outline=outer,width=4)
    mask=Image.new("1",layer.size)
    ImageDraw.Draw(mask).polygon(pair.points([(q1+2,eave),(p1+2,t+2),(center,t-7),(p2-2,t+2),(q2-2,eave)]),fill=1)
    seams=empty(); ds=ImageDraw.Draw(seams)
    for y in range(t,eave,5):
        ds.line((q1*2,y*2,q2*2,y*2),fill=pw(roof,-11,0),width=1)
        ds.line((q1*2,y*2+2,q2*2,y*2+2),fill=pw(roof,7,0),width=1)
    layer.paste(seams,(0,0),ImageChops.multiply(mask.convert("L"),seams.getchannel("A")))
    d=ImageDraw.Draw(layer)
    d.line((q1*2,(eave+1)*2,q2*2,(eave+1)*2),fill=(64,55,48),width=4)
    mx,my=door
    d.rectangle(((mx-8)*2,(my-21)*2,(mx+8)*2,my*2),fill=(86,65,57),outline=(62,58,48),width=3)
    d.line(((mx-5)*2,(my-18)*2,(mx-5)*2,(my-1)*2),fill=(141,108,91),width=2)
    for sx in (l+(r-l)//5,r-(r-l)//5):
        oy=min(b-21,max(eave+5,b-24))
        d.rectangle(((sx-6)*2,oy*2,(sx+6)*2,(oy+12)*2),fill=(89,133,148),outline=(237,230,205),width=3)
        d.line((sx*2,oy*2+3,sx*2,(oy+12)*2-3),fill=(194,210,196),width=2)
    if role=="center":
        yy=eave
        d.ellipse(((mx-11)*2,(yy-11)*2,(mx+11)*2,(yy+11)*2),fill=(241,224,197),outline=outer,width=2)
        d.line(((mx-9)*2,yy*2,(mx+9)*2,yy*2),fill=outer,width=2)
        d.ellipse(((mx-2)*2,(yy-2)*2,(mx+2)*2,(yy+2)*2),fill=(239,220,195),outline=outer,width=2)

def render(atlas_raw):
    check(sha(atlas_raw)==gon.PNG_SHA,"unapproved donor role")
    atlas=Image.open(io.BytesIO(atlas_raw)).convert("RGBA")
    grass=visual.tint(atlas.crop((32,0,64,32)),(112,200,160),(130,181,127),.19)
    base=pair.scene_tile(empty(),grass)
    road=visual.tint(atlas.crop((0,3360,32,3392)),(208,192,128),(201,175,135),.14)
    lc=Image.new("L",TOWN_SIZE)
    d=ImageDraw.Draw(lc)
    d.polygon(pair.points(MAIN),fill=255)
    # Keep the station road in front of the long facade, plus a small
    # source-faithful curb below Sonia's laboratory; no door is enabled.
    d.rectangle((210*2,642*2,251*2,685*2),fill=255)
    d.polygon(pair.points([(711,574),(747,574),(747,601),(780,628),(725,628),(711,607)]),fill=255)
    soil=empty()
    o=ImageChops.subtract(lc.filter(ImageFilter.MaxFilter(7)),lc)
    soil.paste((92,83,71,255),(0,0),o)
    soil.paste(pair.scene_tile(empty(),road),(0,0),lc)
    draw=ImageDraw.Draw(soil)
    draw.line((56*2,519*2,447*2,519*2),fill=(140,123,90),width=4)
    for x in range(63,448,32):
        draw.rectangle((x*2,510*2,(x+2)*2,534*2),fill=(154,141,108),outline=(117,112,78),width=1)
    props=empty()
    tree=oak(atlas)
    check(len({tuple(p) for p in TREES})==62,"tree count/placement changed")
    for x,y in sorted(TREES,key=lambda p:p[1]):
        a,b=x*2-tree.width//2,y*2-tree.height
        check(a>=0 and b>=0 and a+tree.width<=props.width and b+tree.height<=props.height,"whole tree clipped")
        props.alpha_composite(tree,(a,b))
    for role,b,d,r,w in SITES:facade(props,role,b,d,r,w)
    return [base,soil,props],lc

def topology(design,mask):
    check(design["site_footprints"]==FOOTPRINTS and design["whole_trees"]==62 and
          design["scene_role_positions"]=="Rota 1:16,46;Rota 2:55,5","Wedgehurst signed footprints shifted")
    w,h=56,47
    reserve=set()
    for sig,xx,yy,c,r,_ in FOOTPRINTS:
        reserve.update((x,y) for x in range(xx,xx+c) for y in range(yy,yy+r))
    cells={(x,y) for x in range(1,w-1) for y in range(1,h-1) if (x,y) not in reserve and
           mask.getpixel((32*x+16,32*y+16))}
    cells.add((16,46))
    road=gon.reachable((16,45),cells)
    check({(14,41),(14,42),(16,45),(16,46),(54,5)}<=road and (55,5) not in road,
          "station approach or sealed R02 did not agree")
    m=[[15]*w for _ in range(h)]
    for x,y in road:
        m[y][x]=sum(b for b,dx,dy,_ in pair.MASK_STEPS
                    if (x+dx,y+dy) not in road and ((x,y),b)!=((16,46),1))
    return m,sorted(road)

def stage(art,archive,out):
    approved.registry()
    designs=approved.geometry(art)
    original,template,source_role=pair.prior.palette_inputs(archive)
    post,postroad,hero,hop=pair.paint_postwick(original)
    ref=Image.open(art/"11-postwick-v3.png").convert("RGBA")
    check(pair.verify_facades(ref,hero,hop)==47016 and
          sha(pair.assemble(post).tobytes())==pair.POSTWICK_RECIPE_RGBA,"unchanged previous town lost provenance")
    pf,pwalk=pair.postwick_topology(designs[7000],postroad)
    r,rf,rg=pair.route_layers(designs[7011],original)
    rf[0][17]&=~8  # The real south Wedgehurst peer can now receive this cap.
    w,mask=render(original)
    check(sha(pair.assemble(w).tobytes())=="b445a248f8e537d020ccc3b08ab690ff58d0c646fffea1a457d1862b9e8d4c46",
          "Wedgehurst reconstruction no longer matches the reviewed comparison bytes")
    wf,wwalk=topology(designs[7001],mask)
    inputs=[(post,pf,set()),(r,rf,rg),(w,wf,set())]
    files={}
    pos_role=[None]
    sprites={}
    expected_open={(7000,32,0,8),(7011,14,25,1),(7011,17,0,8),(7001,16,46,1)}
    real_open=set()
    for i,(mid,(layers,flags,g)) in enumerate(zip(IDS,inputs),1):
        mw,mh=layers[0].width//32,layers[0].height//32
        for y,row in enumerate(flags):
            for x,v in enumerate(row):
                for bit,dx,dy,opp in pair.MASK_STEPS:
                    q=x+dx,y+dy
                    if 0<=q[0]<mw and 0<=q[1]<mh:
                        check(bool(v&bit)==bool(flags[q[1]][q[0]]&opp),"bad reciprocal land edge")
                    elif not v&bit:real_open.add((mid,x,y,bit))
        # Preserve QA role names as used in the actual G01L engine run.
        name=f"QA_Galar_Peer_{mid}"
        raw,role,pal=pair.materialize(layers,flags,g,template,source_role,i,name)
        files[mid]=raw;pos_role.append(role);sprites[name]=pal
    check(real_open==expected_open,"sealed perimeter crossed outside of intended pair")
    check(not out.exists() and out.parent.is_dir() and not out.resolve().is_relative_to(gon.ROOT),"need new native stage scratch")
    (out/"Data").mkdir(parents=True)
    gfx=out/"Graphics"/"Tilesets";gfx.mkdir(parents=True)
    for mid,raw in files.items():(out/"Data"/f"Map{mid}.rxdata").write_bytes(raw)
    roles=gon.serialize(pos_role)
    conn=gon.serialize(WIRE)
    check(gon.loads(conn)==WIRE and [c.attrs["@id"] for c in gon.loads(roles)[1:]]==[1,2,3],"damaged native catalog")
    (out/"Data"/"Tilesets.rxdata").write_bytes(roles)
    (out/"Data"/"map_connections.dat").write_bytes(conn)
    for name,img in sprites.items():(gfx/f"{name}.png").write_bytes(visual.png(img))
    report={"schema":"galar-g01m-wedgehurst-peer-wire","maps":list(IDS),"game_exe":False,
            "artwork_source":{"wedgehurst_reference_png":approved.PINS[7001][2],
               "wedgehurst_recipe_rgba":sha(pair.assemble(w).tobytes()),"R01_exact":visual.APPROVED_RGBA_NATIVE,
               "postwick_exact_to_G01K":pair.POSTWICK_RECIPE_RGBA},"town_whole_oaks":62,
            "map_sha256":{k:sha(v) for k,v in files.items()},"role_sha256":sha(roles),"connections_sha256":sha(conn),
            "caps":{"wedgehurst_south":[16,46],"route01_north":[17,0],"sealed_wedgehurst_east":[55,5],
                    "closed_weald":[0,30]},"wedgehurst_station":{"actor_survey":[14,41],"standing":[14,42],
                    "events":0,"warp":False},"saves_changed":0,"events":0,"mounted":False}
    (out/"three-wire-receipt.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
    (out/"fixture-input.json").write_text(json.dumps({"masks":[pf,rf,wf],"wedgehurst_road":wwalk,
        "grass":[list(p) for p in rg],"postwick_road":pwalk},separators=(",",":")),encoding="utf8")
    print("MAPID_GALAR_G01M_WEDGEHURST_THREE_MAP_WIRE_OK maps=3 connections=2 whole_oaks=62 r02_sealed=true "
          "weald_sealed=true station_events=0 native_game=false installed=false")

if __name__=="__main__":
    if len(sys.argv)!=4:
        raise SystemExit("usage: galar_wedgehurst_v1_opening_trio.py APPROVED_REF ORIGINAL_RAR QA_SCRATCH")
    stage(*map(Path,sys.argv[1:]))
