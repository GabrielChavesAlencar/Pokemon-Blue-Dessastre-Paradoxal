"""Source-generated generic QA sprites; no original Hop art or copyrighted binary."""
import io
from PIL import Image, ImageDraw

def colors():
    return (("#283b48","#557387","#b58660","#36a3a3","#25565a","#121e2a"),
            ("#304047","#72969c","#cca47b","#539ea7","#2f666e","#23313d"))

def render():
    sheet=Image.new("RGBA",(128,128))
    front=Image.new("RGBA",(128,128))
    d=ImageDraw.Draw(sheet)
    for direction in range(4):
        for step in range(4):
            x,y=step*32,direction*32
            k=step%2
            hair,light,skin,jacket,pants,boots=colors()[direction==2]
            d.rectangle((x+10,y+4,x+21,y+10),fill=hair)
            d.rectangle((x+9,y+7,x+22,y+11),fill=hair)
            d.rectangle((x+11,y+9,x+20,y+14),fill=skin if direction!=3 else light)
            d.rectangle((x+8,y+15,x+23,y+23),fill=jacket)
            d.rectangle((x+11,y+22,x+20,y+26),fill=pants)
            d.rectangle((x+11,y+27-k,x+14,y+29-k),fill=boots)
            d.rectangle((x+17,y+26+k,x+20,y+28+k),fill=boots)
            if direction!=3:
                if direction!=2:d.point((x+13,y+11),fill=boots)
                if direction!=1:d.point((x+18,y+11),fill=boots)
                d.rectangle((x+15,y+16,x+16,y+21),fill=light)
    d=ImageDraw.Draw(front)
    hair,light,skin,jacket,pants,boots=colors()[0]
    d.ellipse((37,8,88,48),fill=hair,outline=boots,width=3)
    d.polygon(((41,30),(49,23),(78,20),(84,33),(81,52),(67,59),(49,52)),fill=skin)
    d.rectangle((53,39,55,42),fill=boots);d.rectangle((77,38,79,41),fill=boots)
    d.polygon(((40,54),(58,54),(65,61),(79,56),(95,71),(101,103),(87,108),(79,89),(50,90),(43,105),(34,103),(30,79)),fill=jacket,outline=boots,width=3)
    d.line((64,62,67,88),fill=light,width=5)
    d.polygon(((49,88),(80,88),(87,115),(69,119),(63,106),(55,120),(42,116)),fill=pants,outline=boots,width=3)
    d.rectangle((36,115,55,123),fill=boots);d.rectangle((68,116,91,123),fill=boots)
    results=[]
    for im in (sheet,front):
        b=io.BytesIO();im.save(b,format="PNG");results.append(b.getvalue())
    return results
