"""Authored skate/ledge graphics; evaluated with a hash-pinned Kanto atlas only."""
from PIL import Image, ImageDraw, ImageEnhance

PARK=(42,5,56,12)

def skate():
    """Authored tile blocks: cyan park lot, U learning ramp, split bowl and coping."""
    img=Image.new('RGBA',(15*32,8*32),'#69a5ac');d=ImageDraw.Draw(img)
    d.rectangle((4,4,475,250),fill='#627986',outline='#3d5662',width=6)
    d.rectangle((10,10,468,242),fill='#80b6b4',outline='#bed5c6',width=5)
    # Left-hand U ramp with curved upper platform and a distinct flat warm-up deck.
    d.rounded_rectangle((24,31,170,213),radius=47,fill='#59472e',outline='#354f55',width=4)
    d.rounded_rectangle((29,31,166,205),radius=43,fill='#bc8549',outline='#e8b169',width=5)
    d.rounded_rectangle((52,47,145,186),radius=30,fill='#cf9d63',outline='#71553e',width=5)
    d.rectangle((56,84,141,145),fill='#c18b53')
    for y in (57,65,73,153,162,171,180):
        d.line((65,y,133,y),fill='#92704b',width=2)
        d.line((67,y-1,131,y-1),fill='#edb775',width=1)
    # Right-hand bowl has two levels and a side shelf rather than a rooftop.
    outlines=[[(226,25),(457,25),(457,206),(419,228),(235,228),(202,195),(202,50)],
              [(233,38),(441,38),(441,193),(407,216),(243,216),(214,186),(214,58)],
              [(257,64),(418,64),(418,169),(392,190),(261,190),(240,168),(240,80)]]
    for pts,fill,stroke in zip(outlines,('#674e3d','#aa7549','#d6995d'),('#314c4f','#e5b475','#784e37')):
        d.polygon(pts,fill=fill)
        d.line(pts+[pts[0]],fill=stroke,width=5)
    d.rectangle((268,85,385,164),fill='#c48851',outline='#edbb82',width=3)
    d.polygon([(385,85),(418,64),(418,168),(392,190),(385,164)],fill='#a06640',outline='#815637')
    for x in (392,400,407):
        d.line((x,86-(x-385)//2,x,166+(x-385)//2),fill='#c28a58',width=2)
    d.line((177,51,183,196),fill='#446e78',width=5)
    d.line((176,50,182,195),fill='#d3dbcb',width=2)
    for x,y in ((37,70),(36,152),(155,73),(154,150),(185,66),(186,176),(244,44),(426,207)):
        d.rectangle((x-3,y-2,x+3,y+3),fill='#54453d',outline='#e8be86')
    # Painted access breaks; preserve path instead of creating a warp.
    d.rectangle((83,238,121,255),fill='#70818a')
    d.rectangle((328,240,366,255),fill='#70818a')
    for y in range(16,237,32):
        for x in (17,192,463):
            d.point((x,y),fill='#a8c4ba')
    return img

def authored_tiles(atlas):
    park={(x,y) for x in range(42,57) for y in range(5,13)}
    cache={}
    def at(t):
        if t not in cache:
            ry,cx=divmod(t-384,8);cache[t]=atlas.crop((cx*32,ry*32,cx*32+32,ry*32+32))
        return cache[t]
    parkimage=skate()
    for x,y in park:
        xp,yp=(x-PARK[0])*32,(y-PARK[1])*32
        cache[5000+(x-PARK[0])+15*(y-PARK[1])]=parkimage.crop((xp,yp,xp+32,yp+32))
    # City approach/cutaway tiles retain the RGB source art; shaded lawns
    # are a reusable native-resolution variant of the Kanto terrain.
    for i in range(5):
        im=at(385+i)
        cache[5140+i]=ImageEnhance.Color(ImageEnhance.Brightness(im).enhance(.81)).enhance(1.16)
    berry=Image.new('RGBA',(32,64)); bd=ImageDraw.Draw(berry)
    bd.ellipse((3,43,30,57),fill='#386648')
    bd.polygon([(13,24),(20,24),(19,53),(15,54)],fill='#795336')
    for box in ((2,11,29,37),(0,19,21,44),(12,15,31,43),(6,3,25,32)):
        bd.ellipse(box,fill='#49884e',outline='#335d3f',width=2)
    for x,y in ((6,22),(12,14),(21,13),(25,24),(17,29),(10,33),(23,33)):
        bd.ellipse((x-2,y-2,x+2,y+2),fill='#ce7734',outline='#8b522d',width=1)
        bd.point((x-1,y-1),fill='#eab45e')
    cache[5148]=berry.crop((0,0,32,32))
    cache[5149]=berry.crop((0,32,32,64))
    cache[5150]=ImageEnhance.Color(ImageEnhance.Brightness(at(390)).enhance(.66)).enhance(.65)
    def cliff(t):
        if t in cache:return
        code=t-5120;cliff=Image.new('RGBA',(32,32));d=ImageDraw.Draw(cliff)
        choices=[[(-5,17),(6,15),(16,16)],[(16,-5),(14,6),(16,16)],
                 [(36,17),(27,19),(16,16)],[(16,36),(18,24),(16,16)]]
        paths=[a for i,a in enumerate(choices) if code&(1<<i)] or [[(8,16),(16,15),(24,17)]]
        for ox,oy,w,c in [(2,5,16,'#496a48'),(1,4,14,'#654c3b'),(0,2,12,'#8f6545'),
                          (-1,-1,8,'#aa8358'),(-1,-3,4,'#b79a6c'),(-1,-5,3,'#6c9951')]:
            for points in paths:
                d.line([(x+ox,y+oy) for x,y in points],fill=c,width=w,joint='curve')
        for y in range(2,30):
            for x in range(2,30):
                c=cliff.getpixel((x,y))
                if c[:3] in ((143,101,69),(170,131,88)) and (x*y+code+x*7+y*11)%29 in (3,4,5):
                    d.point((x,y),fill='#c4a16a' if (x+y)%3 else '#73583f')
        cache[t]=cliff
    for i in range(5120,5136): cliff(i)
    return {i:tile for i,tile in cache.items() if i>=5000}
