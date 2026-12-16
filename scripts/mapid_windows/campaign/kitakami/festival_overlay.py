
"""Stage a Windows Mask Festival overlay, without touching the candidate."""
import ast, hashlib, heapq, io, json, re, struct, zipfile
from copy import deepcopy
from collections import deque
from pathlib import Path
from PIL import Image,ImageDraw
from server.ruby_marshal import RubyData,RubyObject
from scripts.mapid_windows.celadon_windows import loads,serialize
from scripts.mapid_windows.poco_kanto_west_stage import EVENT_CLASSES

import os
w=Path(os.environ["MAPID_WORK"]).resolve(strict=True)
root=w/"dot-windows-campaign-witness-20261215"; base=root/"candidate"
src=w/"22d48a9d/qa/paldea_campaign"
out=w/"dot-kitakami-festival-overlay-20261215"
def sha(blob):return hashlib.sha256(blob).hexdigest()
def check(test,reason):
 if not test:raise ValueError(reason)
def read(rel):return (base/rel).read_bytes()
def require(cond,msg):check(cond,msg)
TOWN,HALL=8063,8073
DIRS=[(0,-1),(-1,0),(1,0),(0,1)]
def expr(n):
 if isinstance(n,ast.Constant):return n.value
 if isinstance(n,ast.Name) and n.id in {'TOWN','HALL','PATH','GRASS'}:return globals()[n.id]
 if isinstance(n,ast.Tuple):return tuple(map(expr,n.elts))
 if isinstance(n,ast.Set):return set(map(expr,n.elts))
 if isinstance(n,ast.Dict):return {expr(k):expr(v) for k,v in zip(n.keys,n.values)}
 if isinstance(n,ast.BinOp) and isinstance(n.op,ast.BitOr):return expr(n.left)|expr(n.right)
 raise TypeError(ast.dump(n))
def nodes(filename):return ast.parse((src/filename).read_text(encoding='utf8')).body
def getvars(filename,names):
 for node in nodes(filename):
  if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name) and node.targets[0].id in names:
   globals()[node.targets[0].id]=expr(node.value)
def loadfunc(filename,which):
 node,=[x for x in nodes(filename) if isinstance(x,ast.FunctionDef) and x.name==which]
 node=deepcopy(node)
 if which=='draw':node.args.defaults=[]
 exec(compile(ast.Module(body=[node],type_ignores=[]),filename,'exec'),globals())

getvars("stage_approved_kitakami_signs.py",{"PATH","GRASS"})
getvars("stage_approved_kitakami_festival.py",{"SITES","ACTORS"})
loadfunc("stage_approved_kitakami_signs.py","route")
loadfunc("stage_approved_cove_descent.py","samples")
loadfunc("stage_approved_blueberry_opening.py","draw")
loadfunc("stage_approved_kitakami_festival.py","figures")

prior=json.loads((root/'den-mount-receipt.json').read_text())['files']
for name,stamps in prior.items():
 check(sha(read(name))==stamps['after'],("Den preimage",name))
check(len(loads(read('Data/MapInfos.rxdata')))==1022,"Wrong candidate map index")
with zipfile.ZipFile(w/'paldea/16922757498.zip') as z:
 donor=json.loads(z.read("paldea-kitakami-festival/kitakami-festival-source.json"))
check(not donor['engine_tested'] and not donor['third_board_open'] and len(donor['events'])==8,"Wrong donor receipt")
art={}
with zipfile.ZipFile(w/"kitakami-den-approved-art-input-20261215.zip") as z:
 blob=z.read('hall.png')
 check(sha(blob)=="cb7bcf8d4ce3bf96dc638df2532ba7dc319684f014561b9653b0d03c0a1e542e","Hall artwork")
 art[HALL]=Image.open(io.BytesIO(blob)).convert("RGB")
art[TOWN]=Image.new("RGB",(960,1024))
for k,x,y in [(0,0,0),(1,512,0),(4,0,512),(5,512,512)]:
 im=Image.open(io.BytesIO(read(f'Graphics/Pictures/PaldeaApproved8063/{k:03d}.png'))).convert("RGB")
 check(im.size==(512,512),"Mossui chunk shape")
 art[TOWN].paste(im,(x,y))

def connected(allowed,start):
 q=deque([start]);visited={start}
 while q:
  x,y=q.popleft()
  for i,j in DIRS:
   nxt=x+i,y+j
   if nxt in allowed and nxt not in visited:visited.add(nxt);q.append(nxt)
 return visited if start in allowed else set()
def cmd(code,params):return RubyObject("RPG::EventCommand",{"@code":code,"@indent":0,"@parameters":params})
maps={}; files={}; openedmeta={}
for mid,(_, (left,right,top,bottom),start,palette) in SITES.items():
 name=f'Data/Map{mid}.rxdata';m=loads(read(name));a=m.attrs
 width,height=a["@width"],a["@height"];raw=a["@data"].data
 check(struct.unpack_from("<5I",raw)==(3,width,height,3,width*height*3),"Wrong table")
 check(art[mid].size==({TOWN:960,HALL:832}[mid],height*32),"Wrong raster")
 cells=list(struct.unpack_from(f"<{width*height*3}H",raw,20))
 used={(e.attrs["@x"],e.attrs["@y"]) for e in a["@events"].values()}
 new={xy for mp,xy,*_ in ACTORS.values() if mp==mid}
 goals={stance for mp,_,stance,*_ in ACTORS.values() if mp==mid}
 check(not used&new,("festival actor overlap",mid,used&new))
 old={(x,y) for y in range(height) for x in range(width) if cells[y*width+x]==385}
 dry={(x,y) for x in range(left,right+1) for y in range(top,bottom+1) if sum(c in palette for c in samples(art[mid],(x,y)))>=26}
 allowed=(old|dry)-used-new
 opened=set()
 for goal in sorted(goals):
  opened|=route(allowed,start,goal,old|opened)
 free=connected((old|opened)-used-new,start)
 keep={(15,16),(16,18),(2,12)} if mid==TOWN else {(13,23),(7,9),(1,3)}
 check(goals|keep<=free,("old approaches no longer reachable",mid, (goals|keep)-free))
 extra=opened-old
 check(len(extra)==donor['signed_dry_opened'][str(mid)],("donor walking-count drift",mid,len(extra),sorted(extra)))
 openedmeta[mid]=sorted(extra)
 plane=width*height
 for x,y in extra:
  i=y*width+x
  check(cells[i]==384 and cells[i+plane]==cells[i+2*plane]==0,"Underlying tile changed")
  cells[i]=385
 a["@data"]=RubyData("Table",raw[:20]+struct.pack(f"<{len(cells)}H",*cells))
 maps[mid]=(m,deepcopy(a["@events"]))
bindings={}
for key,(mid,pos,stance,title,sprite) in ACTORS.items():
 m,past=maps[mid];events=m.attrs["@events"]
 eid=max(events)+1;label=f'Paldea: {title} [QA]'
 want=donor['events'][key]
 check((eid,mid,list(stance),label,list(pos))==tuple(want[x] for x in ('id','mapid','stance','label','coord')),("Actor drift",key,eid))
 template=deepcopy(next(iter(past.values())))
 page=deepcopy(template.attrs["@pages"][0])
 # Use a neutral action-button event page, with no inherited page prerequisites or move route.
 cond=page.attrs["@condition"].attrs
 for flag in ("switch1","switch2","variable","self_switch"):
  if "@"+flag+"_valid" in cond:cond["@"+flag+"_valid"]=False
 page.attrs.update({"@trigger":0,"@through":False,"@move_type":0,"@always_on_top":False,"@direction_fix":False,"@step_anime":False})
 g=page.attrs["@graphic"].attrs
 g.update({"@tile_id":0,"@character_name":sprite.encode(),"@character_hue":0,"@direction":2,"@pattern":0,"@opacity":255,"@blend_type":0})
 call=f"PaldeaKitakamiFestival.scene(@event_id,get_character(0),:{key})".encode()
 page.attrs["@list"]=[cmd(355,[call]),cmd(0,[])]
 template.attrs.update({"@id":eid,"@x":pos[0],"@y":pos[1],"@name":label.encode(),"@pages":[page]})
 events[eid]=template; bindings[key]=[mid,stance,label]
 for reused in ('trainer_PALDEA_QA_CARMINE','PaldeaQAKitakamiSign'):
  if sprite==reused:check((base/f'Graphics/Characters/{reused}.png').is_file(),('Missing prior sprite',reused))
for mid,(m,prior_events) in maps.items():
 raw=serialize(m,EVENT_CLASSES)
 check(loads(raw)==m and all(m.attrs["@events"][k]==v for k,v in prior_events.items()),("Map cannot rehydrate",mid))
 files[f'Data/Map{mid}.rxdata']=raw
k="Data/MapIDSchoolTrip.rb";old=read(k)
check(b"module PaldeaKitakamiDen\n" in old.replace(b"\r\n",b"\n") and b"module PaldeaKitakamiFestival\n" not in old and b"def self.battle(_profile,roster,version:0,prompt:nil)" in old,"Destination runtime mismatch")
table="BLUE_PALDEA_KITAKAMI_FESTIVAL={\n"+",\n".join(f"{k}:[{m},{json.dumps(p)}.freeze,{json.dumps(l)}.freeze].freeze" for k,(m,p,l) in bindings.items())+"\n}.freeze\n"
files[k]=old.rstrip()+b"\n\n"+table.encode()+ (src/"paldea_kitakami_festival.rb").read_bytes()
for p in ('Data/blue-windows-poco-preview-receipt.json','Data/blue-windows-unova-native-receipt.json'):
 check(not set(files)&set(json.loads(read(p))),("Existing receipt overlap",p))
(out/'overlay/Graphics/Characters').mkdir(parents=True)
figures(out/'overlay')
for p in sorted((out/'overlay/Graphics/Characters').glob('*.png')):
 rel=p.relative_to(out/'overlay').as_posix()
 check(not (base/rel).exists(),('Existing sprite',rel))
 files[rel]=p.read_bytes()
for rel,blob in files.items():
 p=out/'overlay'/rel;p.parent.mkdir(parents=True,exist_ok=True)
 if not p.exists():
  with p.open('xb') as h:h.write(blob)
 else:check(p.read_bytes()==blob,rel)
plan={k:{"before":sha(read(k)) if (base/k).exists() else None,"after":sha(v)} for k,v in files.items()}
(out/'overlay-receipt.json').write_text(json.dumps({"files":plan,"dry":openedmeta,"events":donor['events'],"candidate_changed":False,"third_board_open":False},indent=2))
print('KITAKAMI_FESTIVAL_EIGHT_EVENTS_STAGED_ONLY',len(plan),{m:len(d) for m,d in openedmeta.items()})
