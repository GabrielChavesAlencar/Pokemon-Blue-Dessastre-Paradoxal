"""Approved Galar R01 V3 donor-only rebuild. The V2 reference raster is never sampled."""
import io,math,hashlib
from collections import deque
from PIL import Image,ImageDraw
import numpy as np
SIZE=(480,416); W,H=30,26; ATLAS="269d26248caa09c44596e0bfcdcd0034f9b39957288461a428875f8c1aca0650"
GRASS=(224,0,256,32)
TREE=(0,1760,96,1856)
FIELDS=[[(60,65),(130,58),(148,76),(148,119),(126,130),(55,123),(48,104)],
        [(33,310),(104,312),(153,327),(173,358),(174,390),(153,406),(31,404),(24,385)],
        [(283,349),(327,346),(360,334),(405,336),(427,359),(438,391),(418,408),(281,406)]]
WALLS=[[(166,78),(174,86),(184,89),(196,87),(210,83),(223,70),(233,53),(239,42)],
       [(316,35),(335,47),(352,54),(374,60),(396,70),(423,74),(441,68)],
       [(194,188),(195,195),(189,209),(189,233),(187,254),(181,271),(175,272)],
       [(45,314),(68,315),(87,312),(105,313),(125,319),(147,327),(169,346),(180,370),(192,400)],
       [(283,403),(283,377),(291,366),(315,357),(338,354),(362,345),(382,337),(420,336)]]
# Anchor at bottom-center of each full tree (no clipped canopies).
TREES=[(35,69),(69,57),(104,60),(147,54),(182,53),(375,56),(411,56),(446,61),
       (31,128),(456,112),(455,159),(28,184),(67,184),(114,181),(139,200),
       (35,224),(83,249),(148,250),(42,288),(98,297),(132,305),(166,304),
       (305,219),(348,211),(454,263),(455,294),(443,332),(454,387)]
def sha(x):return hashlib.sha256(x).hexdigest()
def png(im):
 f=io.BytesIO();im.save(f,format="PNG",optimize=True);return f.getvalue()
def blank():return Image.new("RGBA",SIZE)
def poly(xs,scale=1,dx=0,dy=0):return [(round(x*scale+dx),round(y*scale+dy)) for x,y in xs]
def mask(polygons,scale=1):
 m=Image.new("L",SIZE);d=ImageDraw.Draw(m)
 for ps in polygons:d.polygon(poly(ps,scale),fill=255)
 return m
def overlay(dest,src,coverage=None):
 if coverage is not None:
  src=src.copy()
  src.putalpha(Image.fromarray((np.asarray(src.getchannel("A"),dtype=np.uint16)*np.asarray(coverage,dtype=np.uint16)//255).astype("uint8")))
 dest.alpha_composite(src)
def portion(im,b):
 exact=im.crop(b)
 half=exact.resize((exact.width//2,exact.height//2),Image.Resampling.NEAREST)
 return half
def tint(im,origin,dest,factor):
 data=np.array(im,dtype=np.int16)
 data[:,:,:3]=np.clip(np.rint((data[:,:,:3]-np.array(origin))*factor+np.array(dest)),0,255).astype(np.int16)
 return Image.fromarray(data.astype("uint8"))
def paper(im,share=0):
 out=blank()
 for y in range(0,SIZE[1],im.height):
  for x in range(0,SIZE[0],im.width):
   out.alpha_composite(im,(x,y))
 if share:
  data=np.array(out,dtype=np.int16)
  rng=np.random.default_rng(0x7011+share)
  yy,xx=np.mgrid[:SIZE[1],:SIZE[0]]
  mottling=np.rint(1.35*np.cos(xx/37+yy/47)+.9*np.sin(xx/17-yy/31)).astype(np.int16)
  delta=rng.choice([-2,-1,0,1,2],SIZE[::-1],p=[.04,.13,.65,.15,.03])+mottling
  data[:,:,:3]=np.clip(data[:,:,:3]+delta[:,:,None],0,255)
  out=Image.fromarray(data.astype("uint8"))
 return out
def line_path(points):
 # Equal-length stone sections with short end caps, no path-crossing support.
 res=[]
 for (x0,y0),(x,y) in zip(points,points[1:]):
  n=math.hypot(x-x0,y-y0)
  k=max(1,round(n/6))
  for i in range(k):
   res.append((x0+(x-x0)*(i+.5)/k,y0+(y-y0)*(i+.5)/k,x-x0,y-y0,n/k))
 return res
def dark_shelf(ob,top,sh):
 d=ImageDraw.Draw(ob)
 d.polygon(poly(top,16,3,21),fill=(55,62,33,190),outline=(61,62,31,225),width=2)
 d.polygon(poly(top,16,2,16),fill=(112,104,75,255),outline=(87,86,55,255),width=2)
 d.polygon(poly(top,16,1,12),fill=(136,125,95,255))
 d.polygon(poly(top,16,0,3),fill=(158,148,99,255),outline=(86,95,56,255),width=2)
 overlay(ob,sh,mask([top],16))
 d=ImageDraw.Draw(ob)
 d.line(poly(top+[top[0]],16),fill=(97,113,60,255),width=2,joint="curve")
 d.line(poly([(17.3,15.6),(17.8,16.3),(18.8,16.35),(20.2,15.9),(21.3,15.6),(22.4,15.2),(23.0,14.4)] ,16,0,15),fill=(184,168,118,255),width=2)
 for x,y in [(310,231),(354,214),(369,237),(315,259),(293,248)]:
  d.polygon([(x-4,y),(x-3,y-4),(x,y-6),(x+3,y-3),(x+4,y),(x+1,y+2)],fill=(133,128,95),outline=(97,95,68))
  d.line([(x-2,y-3),(x,y-4),(x+2,y-3)],fill=(188,177,130))
def pass_grid(rows):
 caps={(17,0):("N",7001,16,46),(14,25):("S",7000,32,0)}
 p={(x,y) for y,r in enumerate(rows) for x,c in enumerate(r) if c=="P"}
 e={(x,y) for y,r in enumerate(rows) for x,c in enumerate(r) if c=="R"}
 g={(x,y) for y,r in enumerate(rows) for x,c in enumerate(r) if c=="G"}
 dims={(x,y) for y in range(H) for x in range(W)}
 assert len(p)==76 and len(g)==42
 steps={"S":(0,1,1),"W":(-1,0,2),"E":(1,0,4),"N":(0,-1,8)}
 active=p|e|g|set(caps)
 blocks={}
 for x,y in dims:
  b=0
  for direction,(dx,dy,bit) in steps.items():
   goal=x+dx,y+dy
   if (x,y) not in active or goal not in active:
    if (x,y) not in caps or caps[x,y][0]!=direction: b|=bit
   elif abs(dx)+abs(dy)==1:
    assert goal in dims
  blocks[x,y]=b
 boundary={(x,y) for x,y in dims if y in (0,H-1) or x in (0,W-1)}
 assert active & boundary == set(caps)
 for x,y in dims:
  for opposite,(d,(dx,dy,bit)) in zip((8,4,2,1),steps.items()):
   q=x+dx,y+dy
   if q in dims:assert bool(blocks[x,y]&bit)==bool(blocks[q]&opposite)
 def path(start,end):
  q=deque([(start,0)]);closed={start}
  while q:
   (x,y),t=q.popleft()
   if (x,y)==end:return t
   for dx,dy,bit in steps.values():
    dst=(x+dx,y+dy)
    if dst in p and not blocks[x,y]&bit and dst not in closed:
     closed.add(dst);q.append((dst,t+1))
  raise ValueError("dry path disconnected")
 a,b=(14,24),(17,1)
 assert path(a,b)==path(b,a)==26
 return {"schema":"candidate_direction_masks","sealed_exterior":True,"engine_witnessed":False,
         "direction_order_and_bits":{"south":1,"west":2,"east":4,"north":8},"blocked_masks":[[blocks[x,y] for x in range(W)] for y in range(H)],
         "caps":[{"xy":[x,y],"depart":v[0],"peer":v[1],"peer_arrival":list(v[2:]),"enabled":False}
                 for (x,y),v in caps.items()],"dry_bidirectional_steps_between_stands":26,
         "native_transfers":[],"grass_xy":sorted(g),"terrain_markers":rows}
def bake(layers):
 rt,arrays,ordered, pix=[],[],[],{}
 for layer in layers:
  ws=[]
  for y in range(H):
   rs=[]
   for x in range(W):
    crop=layer.crop((x*16,y*16,(x+1)*16,(y+1)*16))
    b=crop.tobytes()
    if not crop.getbbox():rs.append(0);continue
    if b not in pix:pix[b]=384+len(ordered);ordered.append(crop)
    rs.append(pix[b])
   ws.append(rs)
  arrays.append(ws)
 for layer in arrays:
  stage=blank()
  for y, row in enumerate(layer):
   for x, tid in enumerate(row):
    if tid:stage.paste(ordered[tid-384],(x*16,y*16))
  rt.append(stage)
 assert all(x.tobytes()==y.tobytes() for x,y in zip(layers,rt))
 atlas=Image.new("RGBA",(256,32*((len(ordered)+7)//8)))
 for i,im in enumerate(ordered):
  atlas.paste(im.resize((32,32),Image.Resampling.NEAREST),((i%8)*32,(i//8)*32))
 preview=blank()
 for lay in rt:overlay(preview,lay)
 return arrays,atlas,preview,len(ordered)
APPROVED_LIBRARY_ZIP_SHA256 = "565f34fcc4b9f2057e28b1a09675aed0ff5d18014df368d8eb5d820f06786fab"
APPROVED_RGBA_NATIVE = "65c611d843bd7d12aa5e8966969b00c7092a933f8f5c04f8da6d1ef835d944bf"
APPROVED_CANDIDATE_ATLAS_RGBA = "f2420d455760770718f6bf4d532d8de3647df661b7b3125b29149f0c752c0ac1"
APPROVED_LAYER_GRID_SHA256 = "6fc4fbf3fb7f8feeeb51b892e2095be982c6bd98a6c0f1a48f67439d3bb26b24"
APPROVED_PASSAGE_GRID_SHA256 = "049993a04bbb81aab3804a247ce56e884802d1339e6109c764b6cfaaf78f54fa"

def recipe(g,raw):
 if not __debug__ or sha(raw)!=ATLAS:
  raise ValueError('identity checks and authenticated original donor are required')
 atlas=Image.open(io.BytesIO(raw)).convert("RGBA")
 dirt=(0,3360,32,3392); turf=(32,0,64,32)
 base=paper(tint(portion(atlas,turf),(112,200,160),(126,157,79),.18),1)
 terrain=blank()
 # Keep only the interior soil grains; this removes the donor boundary stripe from road repeats.
 road_soil=portion(atlas,dirt)
 px=np.array(road_soil)
 mark=np.isin(px[:,:,:3].reshape(-1,3)[:,0],[208,192,224,168]).reshape(16,16)
 tonal=(px[:,:,:3].astype("int16")-np.array([208,192,128]))*.11+np.array([202,163,108])
 tonal[~mark]=[202,163,108]
 px[:,:,:3]=np.clip(tonal,0,255).astype("uint8")
 road=paper(Image.fromarray(px),2)
 geom=g["visual_path_polygons"]
 shape=mask([geom["main"],geom["east_loop"]],16)
 # One subtle darker dirt shoulder behind the actual polygon, no collision derivation from color.
 edge=blank(); d=ImageDraw.Draw(edge)
 for name in ["main","east_loop"]:
  p=poly(geom[name],16);d.line(p+[p[0]],fill=(144,126,76,130),width=2,joint="curve")
 overlay(terrain,edge)
 overlay(terrain,road,shape)
 field=paper(tint(portion(atlas,dirt),(208,192,128),(180,134,98),.19),0)
 d=ImageDraw.Draw(field)
 for k in range(-SIZE[0],SIZE[1]+8,9):
  d.line([(0,k),(SIZE[0],k+SIZE[0]*0.12)],fill=(144,99,69,255),width=3)
  d.line([(0,k+3),(SIZE[0],k+3+SIZE[0]*0.12)],fill=(198,152,111,255),width=1)
 for p in FIELDS:
  im=blank();d=ImageDraw.Draw(im);d.line(p+[p[0]],fill=(116,103,68,175),width=2,joint="curve")
  overlay(terrain,im);overlay(terrain,field,mask([p]))
 backdrop=blank();d=ImageDraw.Draw(backdrop)
 for p in geom["grass_bands"]:d.polygon(poly(p,16),fill=(112,200,160,255),outline=(96,130,53,255))
 overlay(terrain,backdrop)
 exact_grass=atlas.crop(GRASS)
 assert sha(exact_grass.tobytes())=="3dd31ea45686468130d84032106e80ec905db5b4067b820706678f8b4733a039"
 overlay(terrain,paper(portion(atlas,GRASS)),mask(geom["grass_bands"],16))
 props=blank()
 dark_shelf(props,geom["rock_shelf"],paper(tint(portion(atlas,turf),(112,200,160),(139,159,93),.09),3))
 dr=ImageDraw.Draw(props)
 for p in WALLS:
  dr.line(p,fill=(76,84,47,255),width=11,joint="curve")
  dr.line([(x,y-1) for x,y in p],fill=(169,155,103,255),width=8,joint="curve")
  dr.line([(x,y-3) for x,y in p],fill=(195,181,125,255),width=3,joint="curve")
  for i,(x,y,dx,dy,span) in enumerate(line_path(p)):
   dist=math.hypot(dx,dy); sx,sy=dy/dist,-dx/dist
   dr.line([(round(x-sx*3),round(y-sy*3)),(round(x+sx*3),round(y+sy*3))],fill=(135,130,80,255),width=1)
 dr.rectangle((191,315,193,332),fill=(99,104,70));dr.ellipse((185,306,199,320),fill=(58,83,85),outline=(39,54,40))
 dr.ellipse((187,308,197,318),outline=(142,168,147));dr.line((191,311,191,315,194,315),fill=(213,218,177),width=1)
 tree=portion(atlas,TREE);box=tree.getbbox();tree=tree.crop(box)
 trim_positions=[]
 for x,y in sorted(TREES,key=lambda p:p[1]):
  a,b=x-tree.width//2,y-tree.height
  assert 0<=a and a+tree.width<=SIZE[0] and 0<=b and y<=SIZE[1]
  props.alpha_composite(tree,(a,b));trim_positions.append([a,b,tree.width,tree.height])
 assert len(trim_positions)==28
 # Only the changed candidate's own source layers are baked. The approved RGB never enters the compiler.
 arrays,new_atlas,preview,n=bake([base,terrain,props])
 passdoc=pass_grid(g["rows"])
 return arrays,new_atlas,preview,passdoc,trim_positions,n
