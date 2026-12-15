"""Small original field-only QA sprites for the Academy orientation."""
from PIL import Image, ImageDraw

def render(out):
    for char,hair,accent,skin in (
        ("Jacq","#51415c","#7960a0","#cf906d"),
        ("Clavell","#d4d3d5","#b74f46","#f0b991"),
    ):
        sheet=Image.new("RGBA",(96,128))
        for y in range(4):
            for x in range(4):
                im=Image.new("RGBA",(24,32))
                d=ImageDraw.Draw(im); ink="#292837"
                bob=1 if x in (0,2) else 0
                def p(points,fill):
                    d.polygon([(a,b+bob) for a,b in points],fill=fill,outline=ink)
                foot={0:1,2:-1}.get(x,0)
                d.rectangle((7,24,10,29+foot),fill=ink)
                d.rectangle((13,24,16,29-foot),fill=ink)
                p([(7,14),(16,14),(19,20),(17,25),(6,25),(4,20)],"#eeebde")
                p([(9,15),(14,15),(14,22),(12,24),(10,22)],accent)
                p([(6,8),(8,5),(15,5),(18,8),(18,12),(15,16),(9,16),(6,12)],skin)
                p([(5,9),(5,6),(7,4),(10,3),(13,4),(16,3),(19,6),(19,9),(16,10),(12,7),(7,11)],hair)
                if y==3:
                    p([(6,7),(9,4),(16,4),(18,7),(18,13),(15,15),(8,14),(6,12)],hair)
                    p([(8,16),(15,16),(16,23),(8,23)],"#eeebde")
                else:
                    glasses="#6a445e" if char=="Jacq" else "#715750"
                    d.line((7,10+bob,15 if y==0 else 11,10+bob),fill=glasses,width=2)
                    if y==0:
                        d.point((9,11+bob),fill=ink)
                        d.point((14,11+bob),fill=ink)
                    if char=="Clavell":
                        d.line((9,13+bob,14 if y==0 else 11,13+bob),fill="#f6efe1",width=2)
                    if y==2:
                        im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                sheet.paste(im,(x*24,y*32))
        path=out/f"PaldeaQA{char}.png"
        if path.exists(): raise ValueError("Academy QA sprite collision")
        sheet.save(path)
        yield path
