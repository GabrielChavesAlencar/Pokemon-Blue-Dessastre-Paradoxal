"""Reauthor the approved single-storey Postwick home as three real RGSS layers."""
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
from PIL import Image,ImageDraw

import galar_postwick_v3_route1_pair as pair
import galar_postwick_pilot as gon
import galar_route01_v3_recipe as visual
from galar_postwick_pilot import check

W,H=39,14
START=(7,7)
ENTRY=(14,12)
EXIT=(14,13)
SECOND=(15,13)
BED=(32,8)
ATLAS="4676b506cd3b59014056e99ed8517cc9116a28a8c15f0728a4a0a8eeabedc440"
REFERENCE="b0de2f5cbc3f581b98915125be194ee40a7d667afb6b5311306e9c708a09a848"
RAR="48883c8217bcd9e7fa1b9446bddaa9db5f9715a7ba73ac02785b6660769e2683"
NAME="QA_Galar_Home_7021"
SLUG="01-postwick-casa-protagonista-v1"
SHA=lambda x:hashlib.sha256(x).hexdigest()

def blocked_rect(cells,x,y,w,h):
    cells.difference_update((a,b) for b in range(y,y+h) for a in range(x,x+w))

def home_topology():
    # Interpret the approved floor plan by semantics, not screenshot colors.
    cells={(x,y) for y in range(3,13) for x in range(1,38)}
    for column in (11,18,28):
        cells.difference_update((column,y) for y in range(3,13) if y not in (7,8,9))
    for block in ((2,3,8,3),(3,7,3,2),(4,10,4,2),(12,3,5,3),
                  (19,3,8,3),(22,8,5,3),(29,5,3,3),(33,3,5,3),(35,9,3,4)):
        blocked_rect(cells,*block)
    road=gon.reachable(START,cells)
    check({START,ENTRY,(15,12),BED,(24,7),(14,8),(11,8),(18,8),(28,8)}<=road and
          EXIT not in road and SECOND not in road and (14,2) not in road,
          "home actors or closed back threshold disagree with semantic layout")
    mask=[[15]*W for _ in range(H)]
    for x,y in road:
        mask[y][x]=sum(bit for bit,dx,dy,_ in pair.MASK_STEPS if (x+dx,y+dy) not in road)
    return mask,sorted(road)

def render(atlas):
    size=(W*32,H*32)
    floor=Image.new("RGBA",size,(21,29,37,255))
    decor=Image.new("RGBA",size)
    above=Image.new("RGBA",size)
    b=ImageDraw.Draw(floor); d=ImageDraw.Draw(decor); f=ImageDraw.Draw(above)
    specs=((24,360,(200,125,108),(229,190,158),(195,152,129)),
           (376,576,(161,110,78),(141,178,179),(85,119,124)),
           (608,896,(239,194,151),(231,178,141),(187,137,115)),
           (928,1220,(50,121,114),(90,158,162),(62,132,140)))
    for i,(l,r,ground,wall,shade) in enumerate(specs):
        b.rectangle((l,30,r,415),ground)
        b.rectangle((l,29,r,93),wall)
        b.rectangle((l,85,r,95),shade)
        b.rectangle((l,94,r,98),(101,65,55))
        for x in range(l+4,r-4,16):b.rectangle((x,58,x+4,83),shade)
        if i in (0,3):
            for y in range(102,413,11):
                for x in range(l+(y%13),r,17):
                    b.rectangle((x,y,x+1,y+1),tuple(min(255,c+10) for c in ground))
        else:
            step=16 if i==1 else 32
            for y in range(97,415,step):
                b.line((l,y,r,y),fill=shade if i==2 else (130,84,61),width=3)
                b.line((l,y+4,r,y+4),fill=tuple(min(255,c+24) for c in ground))
            for x in range(l+32,r,32):
                b.line((x,101,x,416),fill=shade if i==2 else (122,78,57),width=2)
    for l,r in ((0,31),(352,383),(576,607),(896,927),(1216,1247)):
        spans=((36,225),(320,413)) if l not in (0,1216) else ((36,414),)
        for t,z in spans:
            b.rectangle((l,t,r,z),(194,150,127))
            b.rectangle((l+2,t,l+7,z),(225,181,151))
            b.rectangle((r-8,t,r,z),(118,79,61))
        if l not in (0,1216):
            b.rectangle((l,226,r,319),(184,134,91))
            for y in range(229,320,8):b.line((l,y,r,y),fill=(217,170,120),width=2)
    for x in (54,714,1012):
        width=111 if x==714 else (87 if x==1012 else 71)
        d.rectangle((x,36,x+width,81),(125,103,87))
        d.rectangle((x+4,40,x+width-4,77),(232,219,194))
        d.rectangle((x+8,44,x+width-8,73),(141,189,191))
        for z in range(x+24,x+width-10,16):d.line((z,43,z,73),fill=(201,224,217),width=2)
        d.line((x+7,57,x+width-7,57),fill=(204,225,209),width=2)
    def box(rect,front,edge,top):
        x,y,X,Y=rect
        f.rectangle((x,y+8,X,Y),fill=front,outline=edge,width=3)
        f.polygon(((x,y+8),(x+10,y),(X-6,y),(X,y+8)),fill=top,outline=edge,width=2)
    def rug(rect,col,edge,print_col):
        a,y,z,Y=rect
        d.rectangle(rect,fill=col,outline=edge,width=3)
        for j in range(y+14,Y-6,14):
            for i in range(a+15,z-6,18):
                d.polygon(((i,j-3),(i+4,j),(i,j+4),(i-4,j)),fill=print_col)
    rug((47,217,321,367),(206,154,139),(135,86,71),(225,179,154))
    rug((401,242,555,352),(75,115,133),(63,87,100),(125,163,170))
    rug((454,386,509,441),(174,100,83),(115,71,62),(210,146,112))
    # Donor couch, calibrated against 4,392 exact approved nontransparent pixels.
    couch=atlas.crop((64,157*32,160,159*32))
    couch=couch.crop(couch.getbbox())
    check(couch.size==(96,46),"wrong couch atlas entry")
    above.alpha_composite(couch,(98,244))
    f.rectangle((114,262,127,269),(220,194,133))
    f.rectangle((164,262,177,269),(209,121,100))
    box((72,95,163,178),(107,68,53),(79,53,47),(141,91,65))
    f.rectangle((88,116,147,159),(76,48,45),outline=(153,91,60),width=5)
    f.polygon(((111,150),(118,141),(126,148),(128,157),(111,157)),fill=(211,127,62))
    box((164,127,240,177),(60,78,91),(74,53,45),(127,91,70))
    f.rectangle((174,139,231,166),(47,61,73),outline=(89,106,117),width=3)
    box((236,86,314,175),(102,67,52),(73,46,43),(145,98,73))
    for y,c in ((107,(203,161,103)),(132,(121,158,150)),(153,(164,104,87))):
        for x in range(244,307,6):f.rectangle((x,y,x+4,y+13),fill=c)
    box((126,326,251,364),(132,84,63),(96,59,49),(173,123,92))
    f.ellipse((241,324,289,355),(188,134,109),outline=(124,78,68),width=3)
    f.rectangle((456,47,504,138),(143,160,157),outline=(82,105,107),width=4)
    f.rectangle((467,61,496,83),(195,205,195))
    f.line((491,100,498,100),fill=(94,98,90),width=3)
    for x,c in ((394,(182,126,125)),(413,(148,174,171)),(433,(208,175,128))):
        f.line((x,112,x-3,138),fill=c,width=6)
    f.line((418,111,418,171),fill=(105,132,121),width=3)
    box((502,148,566,187),(131,79,57),(92,62,52),(164,108,78))
    def plant(x,y):
        f.polygon(((x-13,y+17),(x+12,y+17),(x+9,y+31),(x-8,y+31)),fill=(162,110,78),outline=(108,71,57))
        for dx,dy,c in ((-8,10,(133,164,95)),(6,8,(102,145,92)),(-4,0,(152,178,116))):
            f.ellipse((x+dx-8,y+dy-6,x+dx+8,y+dy+6),fill=c)
    plant(309,140);plant(534,116);plant(1185,201)
    box((614,117,868,181),(192,182,162),(98,76,65),(235,221,183))
    for x in range(624,856,38):
        f.rectangle((x,138,x+29,170),(215,203,180),outline=(164,147,130),width=3)
        f.line((x+8,147,x+17,147),fill=(133,115,101),width=3)
    f.rectangle((741,123,792,146),(139,156,155),outline=(121,140,145),width=4)
    f.rectangle((837,120,856,135),(70,68,76))
    f.rectangle((615,153,668,226),(159,170,166),outline=(93,102,104),width=3)
    f.rectangle((621,156,662,176),(191,196,180))
    f.line((644,165,644,179),fill=(97,104,103),width=4)
    box((719,272,859,345),(129,86,70),(83,61,53),(178,122,94))
    f.ellipse((766,290,790,307),(120,134,83))
    f.ellipse((806,280,824,295),(199,161,107))
    box((934,151,1033,234),(151,119,82),(85,64,52),(194,160,111))
    f.rectangle((954,160,981,187),(116,160,165),outline=(64,83,86),width=3)
    box((1065,114,1145,166),(65,76,90),(86,59,48),(116,101,85))
    f.rectangle((1075,124,1133,153),(46,58,72))
    box((1137,116,1190,210),(139,108,75),(86,63,53),(188,147,108))
    f.line((1169,145,1169,160),fill=(228,189,124),width=3)
    d.ellipse((1000,236,1138,342),fill=(236,224,165),outline=(141,141,98),width=3)
    d.pieslice((1003,239,1135,339),180,360,fill=(212,116,103))
    d.line((1003,285,1135,285),fill=(90,111,111),width=9)
    d.ellipse((1054,273,1082,303),fill=(240,226,175))
    box((1111,287,1204,391),(148,104,71),(88,66,58),(190,147,104))
    f.rectangle((1127,298,1188,356),(164,185,122))
    for y in range(305,351,14):
        for x in range(1132,1188,16):f.ellipse((x,y,x+7,y+7),fill=(227,225,164))
    for y in range(415,427,5):b.line((0,y,1247,y),fill=(143,101,80),width=4)
    return [floor,decor,above]

def stage(interior,archive,out):
    ref=(interior/f"{SLUG}.png").read_bytes()
    design=json.loads((interior/f"{SLUG}.json").read_bytes())
    check(SHA(ref)==REFERENCE and design["art_sha256"]==REFERENCE and design["revision"]=="V1" and
          design["mapid"] is None and design["dimensions_cells"]==[W,H] and
          design["room_order_west_to_east"]==["sala","entrada","cozinha","quarto"] and
          design["south_exit_span"]==[list(EXIT),list(SECOND)] and
          design["native_interior_atlas_sha256"]==ATLAS,"approved home identity or art changed")
    tar=Path(os.environ["WINDIR"])/"System32"/"tar.exe"
    arc=pair.prior.palette_inputs(archive)
    p=subprocess.run([str(tar),"-xOf",str(archive),"Essentials FRLG/Graphics/Tilesets/Interior general.png"],
                     check=True,capture_output=True,timeout=120)
    check(not p.stderr and SHA(p.stdout)==ATLAS,"invalid authenticated interior source")
    layers=render(Image.open(io.BytesIO(p.stdout)).convert("RGBA"))
    original=Image.open(io.BytesIO(ref)).convert("RGBA")
    couch=layers[2].crop((98,244,194,290))
    agree=[(a,b) for a,b in zip(couch.get_flattened_data(),original.crop((98,244,194,290)).get_flattened_data()) if a[3]]
    check(len(agree)==4392 and all(a==b for a,b in agree),"donor couch and approved pillows differ")
    flags,halls=home_topology()
    raw,role,palette=pair.materialize(layers,flags,set(),arc[1],arc[2],1,NAME)
    return raw,role,visual.png(palette),{"recipe_rgba":SHA(pair.assemble(layers).tobytes()),
           "reference_sha":REFERENCE,"art_reconstruction":True,"atlas_sha":ATLAS,"exact_couch_pixels":len(agree),
           "dry_cells":len(halls),"rooms":design["room_order_west_to_east"],"dimensions":[W,H]}
