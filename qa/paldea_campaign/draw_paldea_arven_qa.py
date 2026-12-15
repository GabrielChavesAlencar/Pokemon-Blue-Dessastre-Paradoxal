"""Original pixel art for the QA field and battle scenes; no external pixels."""
from PIL import Image, ImageDraw

INK="#262839"
HAIR="#cbbda9"
DARK="#786f71"
LIGHT="#e6d8bc"
SKIN="#e9ae88"
SHADE="#ba7c62"
COAT="#f0cc4a"
GOLD="#ad7d25"
SHIRT="#eeedf2"
PANTS="#544b88"
SOLE="#383646"
EYE="#326365"

def frame(direction,step):
    im=Image.new("RGBA",(24,32))
    d=ImageDraw.Draw(im)
    bob=1 if step in (0,2) else 0
    foot=(1 if step==0 else -1 if step==2 else 0)
    def p(points,fill,outline=INK,dy=bob):
        d.polygon([(x,y+dy) for x,y in points],fill,outline)
    def r(rect,fill,dy=bob):
        x,y,a,b=rect
        d.rectangle((x,y+dy,a,b+dy),fill=fill)
    # Squared yellow hiking backpack, outside the white uniform sleeves.
    if direction in (0,3):
        p([(5,14),(7,12),(17,12),(19,15),(18,24),(5,24)],GOLD)
    else:
        p([(13,13),(19,13),(20,16),(20,23),(14,24)],GOLD)
        r((17,15,19,20),COAT)
    p([(8,21),(15,21),(16,25),(14,29),(11,29),(10,26),(10,29),(7,29),(6,26)],PANTS)
    r((7,28+foot,10,29+foot),SOLE,0)
    r((12,28-foot,15,29-foot),SOLE,0)
    r((7,29+foot,10,29+foot),"#bfc0bf",0)
    r((12,29-foot,15,29-foot),"#bfc0bf",0)
    p([(7,15),(16,15),(18,20),(16,22),(7,22),(5,19)],SHIRT)
    if direction==0:
        p([(7,16),(9,16),(9,21),(7,21)],COAT,GOLD)
        p([(14,16),(16,16),(16,21),(14,21)],COAT,GOLD)
        p([(10,16),(13,16),(12,20),(11,20)],PANTS)
        r((5,20,6,21),SKIN)
        r((17,20,18,21),SKIN)
    elif direction==3:
        p([(8,15),(15,15),(17,18),(16,23),(7,23),(6,18)],COAT)
        r((8,17,15,18),"#fae085")
        r((8,21,15,22),GOLD)
    else:
        p([(9,15),(13,15),(14,21),(11,22),(8,20)],COAT)
        p([(7,17),(9,17),(11,20),(9,22),(7,20)],SHIRT)
        r((9,21,10,22),SKIN)
    # Long ash-blond fringe and nape, not a recolor of another character.
    if direction==0:
        p([(5,7),(7,4),(11,3),(15,4),(18,7),(19,12),(18,16),(14,17),(9,16),(5,15),(4,12)],DARK)
        p([(7,8),(13,7),(16,9),(16,13),(14,15),(10,15),(8,13)],SKIN)
        r((11,11,11,12),EYE)
        r((14,11,14,12),EYE)
        r((12,14,13,14),SHADE)
        p([(5,11),(6,6),(10,4),(14,5),(17,7),(16,10),(15,9),(13,8),(11,8),(10,12),(7,15),(5,14)],HAIR,DARK)
        r((8,6,11,6),LIGHT)
        p([(17,8),(18,10),(18,14),(16,16),(16,12)],HAIR,DARK)
    elif direction==3:
        p([(5,8),(7,5),(11,3),(14,4),(17,6),(18,9),(19,14),(17,16),(7,16),(5,14)],HAIR)
        p([(7,5),(11,4),(14,5),(15,7),(12,6),(9,7)],LIGHT,HAIR)
        p([(7,9),(8,12),(7,15),(12,16),(11,13),(12,10)],DARK,HAIR)
        p([(15,8),(16,11),(15,15),(17,15),(18,12)],LIGHT,HAIR)
    else:
        p([(5,7),(8,4),(13,4),(17,6),(19,10),(17,16),(12,17),(8,16),(7,14),(5,13),(4,10)],DARK)
        p([(5,8),(10,7),(14,9),(13,13),(10,15),(7,14),(6,12),(4,12),(4,11)],SKIN)
        r((6,10,7,11),EYE)
        p([(5,9),(5,7),(8,5),(14,5),(17,7),(18,11),(17,15),(14,16),(12,14),(12,9),(10,8),(7,9)],HAIR,DARK)
        r((8,6,12,6),LIGHT)
        if direction==2:
            return im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    return im

def generate(char_path,battle_path):
    sheet=Image.new("RGBA",(96,128))
    for y in range(4):
        for x in range(4):
            sheet.paste(frame(y,x),(x*24,y*32))
    sheet.save(char_path)
    # Larger battle art, not merely the overworld sprite scaled up.
    im=Image.new("RGBA",(56,72))
    d=ImageDraw.Draw(im)
    def p(points,color,outline=INK):
        d.polygon(points,color,outline)
    p([(12,31),(15,24),(37,24),(46,37),(45,55),(12,56),(8,46)],GOLD)
    p([(21,51),(39,51),(41,60),(36,70),(30,70),(29,62),(26,70),(17,70),(17,60)],PANTS)
    p([(17,29),(37,28),(42,39),(41,49),(38,54),(18,54),(13,49),(10,44),(12,35)],SHIRT)
    p([(13,35),(8,37),(5,34),(3,36),(3,42),(6,45),(13,44),(19,40)],SKIN)
    p([(4,34),(4,29),(9,27),(13,29),(13,33),(9,36),(6,36)],"#c84f46")
    p([(6,29),(7,26),(10,28),(12,26),(12,30)],"#729056","#55733b")
    p([(17,32),(22,32),(22,49),(19,51),(16,47)],COAT,GOLD)
    p([(35,31),(39,35),(38,51),(33,51),(34,38)],COAT,GOLD)
    p([(25,31),(31,31),(30,41),(27,45),(25,41)],PANTS)
    p([(42,39),(47,43),(43,48),(37,50),(34,47),(38,44)],SKIN)
    p([(12,20),(15,12),(21,6),(30,5),(37,8),(43,15),(43,28),(38,33),(16,33),(12,28)],DARK)
    p([(19,15),(31,12),(38,16),(38,22),(35,27),(31,30),(25,29),(20,25),(18,22)],SKIN)
    p([(32,18),(36,18),(36,20),(32,21)],EYE)
    p([(27,25),(32,25),(31,27),(28,27)],SHADE,SHADE)
    p([(14,21),(15,13),(20,8),(27,6),(34,8),(41,13),(42,23),(38,30),(37,27),(39,20),(37,16),
       (34,14),(29,12),(27,15),(27,20),(24,24),(20,25),(19,30),(15,31),(16,25)],HAIR,DARK)
    p([(18,17),(20,11),(25,8),(29,8),(25,11),(22,16),(20,22),(17,24)],LIGHT,HAIR)
    p([(34,10),(38,13),(41,17),(41,23),(39,27),(38,25),(39,20)],LIGHT,HAIR)
    im.resize((112,144),Image.Resampling.NEAREST).save(battle_path)
