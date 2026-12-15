from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
from collections import deque
import json, random
random.seed(910)
W,H,T=62,42,8
terrain=Image.new("L",(W,H),0)
d=ImageDraw.Draw(terrain)
sea,shoal,sand,grass,path,rock,high,wood=range(8)
land=[(14,0),(57,0),(59,5),(56,11),(58,17),(59,23),(56,30),(52,33),(45,33),(36,36),(27,40),(16,40),(10,37),(5,36),(2,32),(4,27),(10,25),(13,20),(15,16),(13,11),(15,7)]
d.polygon(land,fill=shoal)
d.polygon([(x+1 if x<24 else x-1,max(0,y-1) if y>20 else y) for x,y in land],fill=sand)
d.polygon([(16,0),(55,0),(57,5),(54,11),(56,17),(57,23),(54,29),(47,30),(43,32),(34,31),(28,35),(21,35),(16,32),(12,32),(9,29),(15,26),(18,20),(19,16),(17,10)],fill=grass)
d.polygon([(16,0),(24,0),(24,6),(22,10),(23,14),(20,18),(18,22),(16,23),(16,20),(19,15),(16,10),(17,6)],fill=rock)
d.polygon([(17,0),(24,0),(24,4),(22,8),(20,10),(17,10),(18,6)],fill=high)
d.polygon([(47,0),(55,0),(57,5),(54,11),(56,17),(54,20),(51,19),(51,14),(49,11),(48,7),(45,4)],fill=rock)
d.polygon([(49,0),(55,0),(56,5),(53,10),(50,9),(49,5),(46,2)],fill=high)
d.polygon([(30,30),(33,28),(40,28),(43,31),(40,34),(34,34),(31,33)],fill=rock)
d.polygon([(32,29),(37,28),(40,29),(41,31),(36,32),(32,31)],fill=high)
d.line([(12,33),(20,32),(24,29),(25,25),(30,22),(34,22),(37,19),(38,14),(37,10),(37,1)],fill=path,width=4)
d.line([(35,22),(40,23),(45,23),(50,21)],fill=path,width=3)
d.line([(11,34),(9,35),(7,37),(6,38),(4,38)],fill=wood,width=2)
marks={"cais":(8,36),"chegada":(12,33),"campo":(46,23),"portao":(37,2)}
passable={sand,grass,path,wood}
q=deque([marks["chegada"]]);dist={marks["chegada"]:0}
while q:
 x,y=q.popleft()
 for u,v in [(x-1,y),(x+1,y),(x,y-1),(x,y+1)]:
  if 0<=u<W and 0<=v<H and (u,v) not in dist and terrain.getpixel((u,v)) in passable:
   dist[u,v]=dist[x,y]+1;q.append((u,v))
assert all(p in dist for p in marks.values())
pal=["#325a83","#538d9d","#e4c083","#79a764","#c3ad76","#926a50","#85a361","#a47a4e"]
im=Image.new("RGB",(W*T,H*T))
p=ImageDraw.Draw(im)
for y in range(H):
 for x in range(W):
  n=terrain.getpixel((x,y));i,j=x*T,y*T
  p.rectangle((i,j,i+7,j+7),fill=pal[n])
  if n in (sea,shoal):
   if (x*7+y*3)%5<2:
    p.line((i+1,j+3,i+4,j+3),fill="#77aeb0" if n==shoal else "#476f96")
    p.point((i+5,j+2),fill="#77aeb0" if n==shoal else "#476f96")
   if n==shoal and any(0<=x+dx<W and 0<=y+dy<H and terrain.getpixel((x+dx,y+dy))==sand for dx,dy in [(1,0),(0,-1),(-1,0),(0,1)]):
    p.point((i+4,j+5),fill="#a8c6b6");p.line((i+1,j+6,i+3,j+6),fill="#9dbbb1")
  elif n in (sand,grass,path,high):
   opts={sand:("#c6a371","#f2d59c"),grass:("#5e8f54","#8eb575"),path:("#aa9466","#d5bf82"),high:("#648a54","#a3b679")}[n]
   for _ in range(4 if n==sand else 3):p.point((i+random.randrange(8),j+random.randrange(8)),fill=random.choice(opts))
  elif n==wood:
   for k in (1,5):
    p.line((i,j+k,i+7,j+k),fill="#6e513d")
    p.line((i,j+k+1,i+7,j+k+1),fill="#caa06c")
  elif n==rock:
   p.line((i+1,j+2,i+5,j+2),fill="#b58b62")
   p.line((i+3,j+5,i+6,j+5),fill="#6c5548")
   p.point((i+6,j+3),fill="#bd916d")
def tree(tx,ty):
 x,y=tx*T,ty*T
 poly=[(-9,5),(-12,1),(-10,-3),(-7,-4),(-8,-8),(-4,-10),(-2,-12),(3,-11),(5,-9),(9,-8),(9,-4),(12,-2),(11,3),(8,7),(-6,7)]
 p.ellipse((x-9,y+4,x+12,y+10),fill="#507348")
 p.rectangle((x-1,y+2,x+2,y+10),fill="#65503a")
 p.polygon([(x+a,y+b) for a,b in poly],fill="#3c734c",outline="#34553e")
 p.polygon([(x-8,y+1),(x-7,y-3),(x-3,y-4),(x-4,y-7),(x,y-10),(x+5,y-7),(x+4,y-5),(x+8,y-3),(x+8,y+1),(x+3,y+3),(x-2,y+1),(x-4,y+4)],fill="#5c9250")
 p.line((x-3,y-7,x+2,y-8),fill="#89ae5e")
 p.line((x-7,y-2,x-4,y-3),fill="#89ae5e")
trees=[(19,3),(21,6),(27,4),(29,7),(31,3),(42,3),(44,6),(48,3),(52,5),(20,11),(24,12),(27,14),(30,11),(32,15),(22,16),(23,19),(28,18),(32,18),(43,9),(45,12),(48,15),(55,17),(52,20),(55,24),(53,27),(50,29),(47,27),(47,16),(44,17),(45,25),(25,35),(21,36),(25,20),(34,9)]
for xy in sorted(trees,key=lambda e:e[1]):tree(*xy)
for cx,cy in [(42,18),(46,20),(48,25),(43,26),(50,25),(40,25),(30,26),(26,16),(44,14)]:
 for _ in range(17):
  x=cx*T+random.randrange(-10,11);y=cy*T+random.randrange(-7,8)
  if terrain.getpixel((x//T,y//T))!=grass:continue
  p.line((x,y,x+1,y-2),fill="#56894e")
  p.line((x,y,x-1,y-1),fill="#60994e")
  if random.randrange(8)==0:p.point((x,y-2),fill="#eadd9a")
def hut(tx,ty):
 x,y=tx*T,ty*T
 p.polygon([(x-18,y+12),(x+13,y+12),(x+24,y+19),(x-15,y+19)],fill="#5d7848")
 p.rectangle((x-13,y-2,x+13,y+14),fill="#795a41",outline="#473e31")
 for yy in range(0,14,3):p.line((x-12,y+yy,x+12,y+yy),fill="#9f7850")
 p.rectangle((x-3,y+3,x+4,y+13),fill="#493d30")
 p.polygon([(x-17,y+1),(x-13,y-12),(x+11,y-12),(x+16,y+1)],fill="#b29458",outline="#695436")
 for yy in range(-10,2,3):p.line((x-13-(yy+10)//4,y+yy,x+12+(yy+10)//4,y+yy),fill="#8d7344")
 for xx in (x+17,x+22):
  p.rectangle((xx,y+9,xx+3,y+14),fill="#8d6040",outline="#5b4936")
def boat(x,y):
 p.polygon([(x-12,y+1),(x+10,y-2),(x+16,y-6),(x+13,y+4),(x-9,y+5)],fill="#a87649",outline="#644a39")
 p.line((x-9,y+2,x+11,y),fill="#d7a76c")
 p.line((x+1,y,x+1,y-16),fill="#695440",width=2)
 p.polygon([(x+2,y-16),(x+2,y-3),(x+11,y-5)],fill="#e1cf9c",outline="#b8a67a")
hut(17,28);boat(38,300)
for x,y in [(21,29),(36,24),(53,23),(14,29),(29,34),(27,21)]:
 x*=8;y*=8;p.polygon([(x-4,y+1),(x-2,y-4),(x+3,y-4),(x+5,y-1),(x+3,y+3),(x-2,y+3)],fill="#8f8470",outline="#645c50")
 p.line((x-2,y-3,x+3,y-3),fill="#b7ab8c")
x,y=37*T,2*T
p.rectangle((x-49, y-7,x-13,y+1),fill="#71583d",outline="#453e31")
p.rectangle((x+13,y-7,x+49,y+1),fill="#71583d",outline="#453e31")
for xx in list(range(x-48,x-13,5))+list(range(x+15,x+50,5)):
 p.line((xx,y-9,xx,y+2),fill="#b3905d",width=2)
for xx in (x-12,x+10):
 p.rectangle((xx,y-13,xx+3,y+10),fill="#987049",outline="#513e2c")
p.polygon([(x-17,y-9),(x-13,y-15),(x+14,y-15),(x+18,y-9)],fill="#886544",outline="#4f432f")
p.rectangle((x-6,y-12,x+6,y-8),fill="#b29562",outline="#574631")
art=im.resize((W*T*2,H*T*2),Image.Resampling.NEAREST)
art.save("prelude-beach-v01.png",optimize=True)
font=lambda n,b=False: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans"+("-Bold" if b else "")+".ttf",n)
sheet=Image.new("RGB",(1504,842),"#1b292b")
g=ImageDraw.Draw(sheet)
g.text((30,20),"HISUI / Prelude Beach e campo de prática",font=font(37,True),fill="#f0f3db")
g.text((32,72),"Pokémon Legends: Arceus  ·  estudo 2D  ·  v01",font=font(19),fill="#b4cfc1")
g.text((30,111),"Redesenho em grade",font=font(22,True),fill="#e0e7cb")
sheet.paste(art,(30,147))
for i,(name,(xx,yy)) in enumerate(marks.items(),1):
 px=30+xx*T*2+8;py=147+yy*T*2+8
 g.ellipse((px-12,py-12,px+12,py+12),fill="#283a32",outline="#ffedb3",width=2)
 g.text((px,py),str(i),font=font(14,True),fill="#ffedb3",anchor="mm")
g.text((1050,111),"Detalhes do mapa",font=font(22,True),fill="#e0e7cb")
g.text((1050,145),"Píer e cabana",font=font(16,True),fill="#b4cfc1")
def inset(box,xy):
 section=im.crop(box).resize(((box[2]-box[0])*3,(box[3]-box[1])*3),Image.Resampling.NEAREST)
 sheet.paste(section,xy)
inset((19,217,154,263),(1050,170))
g.text((1050,321),"Portão costeiro",font=font(16,True),fill="#b4cfc1")
inset((230,1,365,44),(1050,345))
for k,line in enumerate(["1   Píer e barco","2   Chegada na praia","3   Campo de prática","4   Portão costeiro"]):
 g.text((1052,488+44*k),line,font=font(21),fill="#e7edcf")
g.text((1050,688),"N ↑  Vila ao norte",font=font(19,True),fill="#b4cfc1")
g.text((1050,724),"Tiles provisórios autorais.",font=font(17),fill="#b4cfc1")
g.text((1050,752),"Sem integração no jogo.",font=font(17),fill="#b4cfc1")
sheet.save("hisui-prelude-beach-previa-v01.png",optimize=True)
json.dump({"name":"Prelude Beach / Practice Field","revision":"v01","size":[W,H],"tile_px":T,"map_id":None,"tileset":"prototype_original","functional_transfers":False,"anchors":marks,"terrain_codes":["sea","shoal","sand","grass","path","rock","high","wood"],"terrain":[list(terrain.crop((0,y,W,y+1)).getdata()) for y in range(H)],"geometry_only_distances":{k:dist[p] for k,p in marks.items()}},open("prelude-beach-v01.json","w"),ensure_ascii=False)
print(W,H,{k:dist[p] for k,p in marks.items()})
