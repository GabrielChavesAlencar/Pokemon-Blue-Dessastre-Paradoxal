"""G01K: source-derived Postwick layers and the approved Route 1 peer, for QA only."""
import hashlib
import json
from pathlib import Path
import sys
from PIL import Image,ImageDraw

import galar_approved_opening_b01 as approved
import galar_route01_v3_recipe as r01
import galar_route01_v3_stage as prior
import galar_postwick_pilot as gon
from galar_postwick_pilot import check

PALETTE_SHA=gon.PNG_SHA
HERO_CROP=(0,6144,160,6304)
HERO_POS=(227,416)
HOP_POS=(1315,320)
HERO_DOOR_PX=(307,576)
HOP_DOOR_PX=(1427,480)
HOP_RGBA="9e896ce4cd7cdcec764ee480097af50a7f18bdf2b496aef9237b851664d4dd9b"
# Exact authorized Kanto-gold crop assemblies. The independent 40 rectangles
# compose the approved Hoenn-inspired V3 facade, no image/reference fragments.
HOP_DONOR_CROPS=[
    [[16,20,144,84],[16,4]],
    [[0,70,160,91],[0,79]],
    [[130,100,160,160],[130,100]],
    [[63,113,98,160],[95,113]],
    [[2,136,64,160],[2,136]],
    [[18,78,142,89],[18,68]],
    [[96,124,127,160],[64,124]],
    [[18,91,62,115],[20,112]],
    [[0,37,160,64],[0,37]],
    [[2,100,20,160],[2,100]],
    [[22,16,138,84],[22,0]],
    [[62,100,98,112],[62,100]],
    [[62,100,96,112],[94,100]],
    [[64,100,98,112],[32,100]],
    [[144,28,160,91],[144,37]],
    [[0,28,16,91],[0,37]],
    [[2,100,32,112],[2,100]],
    [[18,99,93,103],[20,120]],
    [[32,116,56,120],[64,114]],
    [[64,100,95,102],[64,112]],
    [[64,128,92,130],[62,118]],
    [[10,33,150,64],[10,33]],
    [[94,116,137,117],[85,112]],
    [[94,116,99,124],[90,112]],
    [[128,100,160,113],[128,100]],
    [[10,22,150,24],[10,31]],
    [[18,18,142,84],[18,2]],
    [[6,35,154,64],[6,35]],
    [[142,20,144,91],[142,4]],
    [[16,20,18,91],[16,4]],
    [[144,26,158,91],[144,35]],
    [[2,26,16,91],[2,35]],
    [[130,24,154,55],[130,33]],
    [[6,24,28,55],[6,33]],
    [[142,66,160,91],[142,75]],
    [[0,66,18,91],[0,75]],
    [[144,20,146,91],[144,29]],
    [[14,20,16,91],[14,29]],
    [[32,132,58,134],[64,116]],
    [[42,116,68,118],[64,114]],
]
ROAD=[(0,452),(127,419),(207,411),(356,391),(485,289),(485,0),(540,0),(540,277),
      (770,277),(784,282),(795,291),(798,305),(794,318),(783,329),(770,333),(520,333),
      (379,442),(126,475),(0,508)]
HERO_SPUR=[(204,420),(180,396),(157,382),(146,351),(139,315),(137,301),(141,289),(151,280),
           (166,281),(178,290),(182,308),(187,336),(200,362),(214,375),(248,408)]
HOP_SPUR=[(647,284),(651,225),(655,213),(662,208),(685,208),(692,218),(694,284)]
HOP_WALK=[(660,241),(709,241),(714,237),(722,238),(721,260),(659,263)]
FIELDS=[(32,49,223,158),(273,81,384,239),(240,274,319,350),(560,49,703,112),(449,401,702,477)]
TREES=[(43,43),(245,38),(326,51),(392,38),(583,34),(648,38),(721,54),(790,44),
       (242,94),(240,141),(388,73),(428,101),(429,152),(444,194),(443,249),
       (423,301),(341,288),(350,363),(577,149),(575,194),(575,258),(757,85),
       (39,214),(35,255),(57,338),(38,386),(89,378),
       (210,513),(345,502),(422,481),(491,512),(582,509),(658,519),(700,505),
       (608,378),(660,382),(729,410),(766,392),(775,448),(756,487)]
WIRE_SEAMS=[[7000,b"N",32,7011,b"S",14]]
SEAMS=[[7000,32,0,7011,14,26]]
# Each egress uses a separate role table. Only Postwick north / Route 1 south
# are paired here. The Weald and the absent Wedgehurst remain sealed.
POSTWICK_RECIPE_RGBA="684d597f39611316eec4a44a3f18c9b6490dbe1a1ae51a4ac9b508863c5a193e"
IDS=(7000,7011)
MASK_STEPS=((1,0,1,8),(2,-1,0,4),(4,1,0,2),(8,0,-1,1))

def sha(data):
    return hashlib.sha256(data).hexdigest()

def scene_tile(target,src):
    for y in range(0,target.height,src.height):
        for x in range(0,target.width,src.width):
            target.alpha_composite(src,(x,y))
    return target

def points(seq):
    return [(x*2,y*2) for x,y in seq]

def paint_postwick(atlas_png):
    check(sha(atlas_png)==PALETTE_SHA,"outside source not authenticated")
    atlas=Image.open(__import__("io").BytesIO(atlas_png)).convert("RGBA")
    size=(51*32,33*32)
    base=scene_tile(Image.new("RGBA",size),r01.tint(atlas.crop((32,0,64,32)),(112,200,160),(137,185,119),.24))
    ground=Image.new("RGBA",size)
    d=ImageDraw.Draw(ground)
    dirt_tile=atlas.crop((0,3360,32,3392))
    dirt=r01.tint(dirt_tile,(208,192,128),(199,164,118),.13)
    textured=scene_tile(Image.new("RGBA",size),dirt)
    mask=Image.new("L",size)
    md=ImageDraw.Draw(mask)
    for p in (ROAD,HERO_SPUR,HOP_SPUR,HOP_WALK):
        md.polygon(points(p),fill=255)
    # Keep one coherent curb at the union perimeter, no false seam line.
    from PIL import ImageFilter,ImageChops
    outline=ImageChops.subtract(mask.filter(ImageFilter.MaxFilter(7)),mask)
    ground.paste((99,96,66,255),(0,0),outline)
    ground.paste(textured,(0,0),mask)
    for a,b,c,e in FIELDS:
        d.rectangle([a*2,b*2,c*2,e*2],fill=(139,131,88,255),outline=(91,117,71,255),width=4)
        for y in range(b+5,e-3,7):
            d.line((a*2+6,y*2,c*2-6,y*2),fill=(151,141,86,255),width=3)
            for x in range(a+8,c-3,9):
                d.line((x*2,y*2-2,x*2-3,y*2+1),fill=(112,125,72,255),width=2)
    for a,b,c in [(41,158,220),(602,111,783)]:
        d.line((a*2,b*2,c*2,b*2),fill=(239,228,175,255),width=5)
        for x in range(a+7,c,32):
            d.rectangle((x*2,b*2-7,x*2+4,b*2+12),fill=(243,231,181),outline=(159,148,103),width=1)
    props=Image.new("RGBA",size)
    tree0=atlas.crop((96,60*32,192,64*32))
    # The source's upper corner cells are editor swatches. Remove only their
    # pure red/white marker colors, never crop the canopy or tree shadow.
    tree0.putdata([((0,0,0,0) if a==255 and (r,g,b) in ((255,0,0),(255,255,255)) else (r,g,b,a))
                   for r,g,b,a in tree0.get_flattened_data()])
    check(tree0.getbbox() is not None,"missing authentic oak")
    tree0=tree0.crop(tree0.getbbox())
    factor=68/max(tree0.size)
    tree=tree0.resize((round(tree0.width*factor),round(tree0.height*factor)),Image.Resampling.NEAREST)
    tree=r01.tint(tree,(128,208,96),(113,151,69),.85)
    check(len(set(TREES))==40,"wrong whole tree count")
    for x,y in sorted(TREES,key=lambda p:p[1]):
        xx,yy=x*2-tree.width//2,y*2-tree.height
        check(0<=xx<xx+tree.width<=size[0] and 0<=yy<yy+tree.height<=size[1],"clipped approved tree")
        props.alpha_composite(tree,(xx,yy))
    gold=atlas.crop(HERO_CROP)
    check(sha(gold.tobytes())==
          "567295de0a74fbc4d2870c14d804564c3fa83505d8459abedeac75dcbc05a7ae","hero house donor changed")
    hop=Image.new("RGBA",(160,160))
    for box,xy in HOP_DONOR_CROPS:
        hop.paste(gold.crop(box),xy)
    check(sha(hop.tobytes())==HOP_RGBA,"Hop recipe changed")
    props.alpha_composite(gold,HERO_POS)
    props.alpha_composite(hop,HOP_POS)
    return [base,ground,props],mask,gold,hop

def assemble(layers):
    out=Image.new("RGBA",layers[0].size)
    for layer in layers:out.alpha_composite(layer)
    return out

def postwick_topology(design,coverage):
    cells=set()
    reserved=set()
    for _,left,top,w,h,_ in design["site_footprints"]:
        reserved.update((x,y) for x in range(left,left+w) for y in range(top,top+h))
    for y in range(1,32):
        for x in range(1,50):
            if coverage.getpixel((x*32+16,y*32+16)) and (x,y) not in reserved:
                cells.add((x,y))
    cells.add((32,0))
    yard=(42,16)
    check({yard,(42,15),(32,1),(44,15),(9,18)}<=cells and (0,30) not in cells,"visual arrival/yard point not reachable")
    # Keep only the lane component containing the approved opening seam.
    reachable=gon.reachable((32,1),cells)
    check({(32,0),yard,(42,15),(44,15),(9,18)}<=reachable,"Postwick physical corridor failed")
    flags=[[15]*51 for _ in range(33)]
    for x,y in reachable:
        mask=0
        for bit,dx,dy,opp in MASK_STEPS:
            if (x+dx,y+dy) not in reachable and ((x,y),bit)!=((32,0),8):mask|=bit
        flags[y][x]=mask
    return flags,sorted(reachable)

def route_layers(art,atlas_src):
    arrays,atlas,preview,passdoc,trees,n=r01.recipe(art,atlas_src)
    check(prior.ident(arrays)==r01.APPROVED_LAYER_GRID_SHA256 and
          prior.ident(passdoc["blocked_masks"])==r01.APPROVED_PASSAGE_GRID_SHA256 and
          sha(preview.resize((960,832),Image.Resampling.NEAREST).tobytes())==r01.APPROVED_RGBA_NATIVE,
          "the linked route no longer matches approved V3")
    layers=[]
    for z in arrays:
        layer=Image.new("RGBA",(960,832))
        for y,row in enumerate(z):
            for x,s in enumerate(row):
                if s:
                    sx,sy=(s-384)%8*32,(s-384)//8*32
                    layer.paste(atlas.crop((sx,sy,sx+32,sy+32)),(x*32,y*32))
        layers.append(layer)
    masks=passdoc["blocked_masks"]
    masks[0][17]|=8   # No Wedgehurst in this stage.
    check(masks[25][14]&1==0,"R01 south is not paired")
    return layers,masks,{tuple(xy) for xy in passdoc["grass_xy"]}

def materialize(pictures,masks,grass,template,source_roles,slot,name):
    w,h=pictures[0].width//32,pictures[0].height//32
    ids,variants,packed,tables={},[],[],[[],[],[]]
    for z,layer in enumerate(pictures):
        for y in range(h):
            for x in range(w):
                q=layer.crop((x*32,y*32,(x+1)*32,(y+1)*32))
                if not q.getbbox():
                    packed.append(0);continue
                gr=(x,y) in grass and z==1
                collision=masks[y][x] | (64 if gr else 0)
                flags=(collision,int(gr or z==2),10 if gr else 0)
                token=(q.tobytes(),flags)
                if token not in ids:
                    ids[token]=384+len(variants)
                    variants.append(q)
                    for d,v in zip(tables,flags):d.append(v)
                packed.append(ids[token])
    check(len(variants)<3700,"approved layered scene exceeded compatible role atlas height")
    palette=Image.new("RGBA",(256,32*((len(variants)+7)//8)))
    for i,im in enumerate(variants):palette.paste(im,(32*(i%8),32*(i//8)))
    role=dict(template.attrs)
    role.update({"@id":slot,"@name":name.encode(),"@tileset_name":name.encode(),"@autotile_names":[b""]*7})
    for key,vals,pre in zip(("@passages","@priorities","@terrain_tags"),tables,source_roles):
        role[key]=prior.make_table(list(pre[:384])+vals)
    raw=gon.map_bytes(w,h,packed,slot)
    yes=gon.loads(raw)
    check(yes.name=="RPG::Map" and yes.attrs["@tileset_id"]==slot and not yes.attrs["@events"] and
          not yes.attrs["@encounter_list"],"unexpected event/mount state")
    after,p=gon.table_values(yes.attrs["@data"])
    check(after==(3,w,h,3) and list(p)==packed,"native map did not round trip")
    rebuilt=Image.new("RGBA",(w*32,h*32))
    for i,t in enumerate(p):
        if t:
            j=t-384; x=i%w; y=(i//w)%h
            tx,ty=(j%8)*32,(j//8)*32
            rebuilt.alpha_composite(palette.crop((tx,ty,tx+32,ty+32)),(x*32,y*32))
    check(rebuilt.tobytes()==assemble(pictures).tobytes(),"QA map palette changed approved layer rendering")
    return raw,gon.RubyObject("RPG::Tileset",role),palette

def verify_facades(ref,gold,hop):
    for sprite,at,total,name in [(gold,HERO_POS,22624,"hero"),(hop,HOP_POS,24392,"Hop")]:
        compare=ref.crop((at[0],at[1],at[0]+160,at[1]+160))
        pairs=[(a,b) for a,b in zip(sprite.get_flattened_data(),compare.get_flattened_data()) if a[3]==255]
        check(len(pairs)==total and all(a==b for a,b in pairs),f"approved {name} visible facade differs")
    return 22624+24392

def stage(art,archive,out):
    approved.registry()
    designs=approved.geometry(art)
    src,role,role_tables=prior.palette_inputs(archive)
    post,pmask,gold,hop=paint_postwick(src)
    ref=Image.open(art/"11-postwick-v3.png").convert("RGBA")
    match=verify_facades(ref,gold,hop)
    check(sha(assemble(post).tobytes())==POSTWICK_RECIPE_RGBA,"Postwick comparator reference and candidate drifted")
    postflags,path=postwick_topology(designs[7000],pmask)
    route,rflags,grass=route_layers(designs[7011],src)
    maps,tilesets,atlases=[None,None],[None],[]
    for j,(mid,imgs,flags,ga) in enumerate([(7000,post,postflags,set()),(7011,route,rflags,grass)],1):
        w,h=imgs[0].width//32,imgs[0].height//32
        for y,row in enumerate(flags):
            for x,v in enumerate(row):
                for bit,dx,dy,reverse in MASK_STEPS:
                    q=x+dx,y+dy
                    if 0<=q[0]<w and 0<=q[1]<h:
                        check(bool(v&bit)==bool(flags[q[1]][q[0]]&reverse),"non-reciprocal mask")
                    elif (mid,x,y,bit) not in [(7000,32,0,8),(7011,14,25,1)]:
                        check(v&bit,"open edge other than the owned seam")
        name=f"QA_Galar_Peer_{mid}"
        m,t,p=materialize(imgs,flags,ga,role,role_tables,j,name)
        maps[j-1]=m;tilesets.append(t);atlases.append((name,p))
    roles=gon.serialize(tilesets)
    actual=gon.loads(roles)
    check([r.attrs["@id"] for r in actual[1:]]==[1,2] and
          [r.attrs["@tileset_name"].decode() for r in actual[1:]]==[name for name,_ in atlases],"wrong roles roundtrip")
    conn=gon.serialize(WIRE_SEAMS)
    check(gon.loads(conn)==WIRE_SEAMS,"wrong MapConnections payload")
    check(not out.exists() and out.parent.is_dir() and not out.resolve().is_relative_to(gon.ROOT),"need new runner scratch")
    (out/"Data").mkdir(parents=True)
    gfx=out/"Graphics"/"Tilesets"; gfx.mkdir(parents=True)
    for mid,raw in zip(IDS,maps):(out/"Data"/f"Map{mid}.rxdata").write_bytes(raw)
    (out/"Data"/"Tilesets.rxdata").write_bytes(roles)
    (out/"Data"/"map_connections.dat").write_bytes(conn)
    for name,atlas in atlases:(gfx/f"{name}.png").write_bytes(r01.png(atlas))
    report={"schema":"galar-g01k-postwick-route1-pair-wire","native_game":False,"mounted":False,
            "maps":list(IDS),"postwick_footprints_from":approved.PINS[7000][1],
            "postwick_recipe_assembled_render_sha256":sha(assemble(post).tobytes()),
            "route1_exact_approved_render_sha256":r01.APPROVED_RGBA_NATIVE,
            "matched_visible_facade_pixels":match,"whole_trees":40,
            "map_sha256":{mid:sha(raw) for mid,raw in zip(IDS,maps)},
            "role_sha256":sha(roles),"connections_sha256":sha(conn),"connections_path":"Data/map_connections.dat",
            "caps":{"postwick":[32,0],"route1_south":[14,25],"weald_sealed":[0,30],"wedgehurst_sealed":[17,0]},
            "actual_peers":2,"event_count":0,"saves_changed":0,
            "hops_yard_standing":[42,16],"hero_door_threshold_px":HERO_DOOR_PX,"hop_door_threshold_px":HOP_DOOR_PX}
    (out/"wire-receipt.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
    (out/"fixture-input.json").write_text(json.dumps({"masks":[postflags,rflags],"postwick_road":path,
        "grass":[list(x) for x in grass],"conn":SEAMS},separators=(",",":")),encoding="utf8")
    print("MAPID_GALAR_G01K_POSTWICK_ROUTE1_STAGE_OK maps=2 connections=1 exact_facade_pixels=47016 "
          "route01_approved_pixels=true whole_trees=40 events=0 installed=false")

if __name__=="__main__":
    if len(sys.argv)!=4:
        raise SystemExit("usage: galar_postwick_v3_route1_pair.py APPROVED_REF ORIGINAL_RAR QA_SCRATCH")
    stage(*map(Path,sys.argv[1:]))
