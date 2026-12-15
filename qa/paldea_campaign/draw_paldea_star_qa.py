"""Original pixel art for the Paldea QA staircase scenes, not extracted sprites."""
from PIL import Image,ImageDraw

INK="#302c3c"
PALE="#e8e4da"
TRIM="#b3b1b1"
SKIN="#d79972"
HILITE="#f1bd8b"
BLACK="#494454"
GOLD="#ffc85c"
LENS="#524268"
RED="#bf515a"
BLUE="#5470b0"
BAG="#b08a5c"

def person(kind,side,step,sz):
    im=Image.new("RGBA",sz)
    d=ImageDraw.Draw(im)
    # Coordinates refer to a 24 by 32 pose; scale the paths, not the PNG.
    sx=sz[0]/24;sy=sz[1]/32
    bob=int(step in (0,2))
    lag=1 if step==0 else -1 if step==2 else 0
    def p(points,c,o=INK,b=bob):
        d.polygon([(round(x*sx),round((y+b)*sy)) for x,y in points],c,o)
    def line(points,c,b=bob):
        d.line([(round(x*sx),round((y+b)*sy)) for x,y in points],fill=c,width=max(1,round(sx)))
    rear=side==3
    profile=side in (1,2)
    penny=kind=="PENNY"
    coat="#596c96" if penny else PALE
    hair=BLUE if penny else ("#b47757" if kind=="STAR_F" else "#796b69")
    tie=RED if kind=="STAR_F" else BLUE
    # Bag silhouette and body.
    if penny:
        p([(6,18),(5,13),(7,11),(9,14),(12,14),(15,11),(17,13),(18,19),(15,23),(7,22)],BAG)
        if rear:
            p([(6,17),(8,14),(11,16),(14,14),(17,17),(16,21),(13,23),(7,22)],"#e9c286")
            line([(7,19),(16,19)],"#f3ddb3")
    p([(7,15),(15,15),(18,18),(17,22),(7,23),(5,20),(5,18)],coat)
    if not penny:
        p([(8,15),(10,16),(10,19),(8,20)],TRIM)
        p([(14,16),(16,15),(17,19),(15,20)],TRIM)
    if not rear:
        p([(10,16),(13,16),(13,17),(12,20),(11,20),(10,18)],tie)
        if sz[0]>=48 and not penny:
            p([(6,18),(3,21),(2,20),(2,17),(4,16),(6,17)],HILITE)
        else:
            line([(6,20),(5,21)],SKIN)
        line([(16,20),(17,21)],SKIN)
    p([(8,22),(15,22),(16,27),(13,28),(11,26),(10,28),(7,27)],BLACK)
    p([(7,27+lag),(10,27+lag),(10,30+lag),(6,30+lag)],INK,INK,0)
    p([(12,27-lag),(15,27-lag),(16,30-lag),(12,30-lag)],INK,INK,0)
    line([(6,30+lag),(9,30+lag)],TRIM,0)
    line([(13,30-lag),(15,30-lag)],TRIM,0)
    # Head designs: Penny's two-tone bob and glasses; both helmets and star goggles.
    p([(6,9),(7,6),(10,4),(14,4),(17,6),(18,9),(17,13),(14,15),(9,15),(6,12)],hair)
    if not rear:
        p([(7,9),(15,8),(17,10),(16,13),(14,15),(9,14),(7,12)],SKIN)
    if penny:
        p([(6,10),(6,7),(8,5),(12,4),(12,9),(10,10),(8,13),(6,13)],RED)
        p([(12,4),(15,5),(17,6),(18,9),(16,13),(14,13),(15,9),(12,8)],BLUE)
        if not rear:
            line([(8,11),(10,10),(12,11),(14,10),(16,11)],INK)
            line([(9,12),(10,12)],"#d1eadc")
            line([(14,12),(15,12)],"#d1eadc")
    else:
        p([(5,9),(5,7),(7,5),(10,3),(14,3),(17,5),(19,8),(17,10),(7,10)],PALE)
        line([(7,6),(9,5),(14,5),(17,7)],"#fff9eb")
        if rear:
            line([(6,8),(17,8)],TRIM)
        else:
            p([(6,10),(8,9),(10,10),(11,9),(13,9),(15,10),(17,9),(17,11),(15,13),(13,12),
               (11,11),(10,12),(8,13),(6,12)],GOLD)
            line([(8,11),(10,11)],LENS)
            if not profile:
                line([(14,11),(16,11)],LENS)
            line([(11,14),(14,14)],"#8f553f")
    return im.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if side==2 else im

def render(chars,trainers):
    sprites=[]
    for role,alias in [("STAR_F","trainer_PALDEA_QA_STAR_F"),("STAR_M","trainer_PALDEA_QA_STAR_M"),("PENNY","PaldeaQAPenny")]:
        sheet=Image.new("RGBA",(96,128))
        for y in range(4):
            for x in range(4):
                sheet.paste(person(role,y,x,(24,32)),(x*24,y*32))
        p=chars/(alias+".png")
        if p.exists(): raise ValueError("Trainer alias already used")
        sheet.save(p)
        sprites.append(p)
        if role!="PENNY":
            p=trainers/(f"PALDEA_QA_{role}.png")
            if p.exists(): raise ValueError("Trainer portrait alias already used")
            person(role,0,1,(112,144)).save(p)
            sprites.append(p)
    return sprites
