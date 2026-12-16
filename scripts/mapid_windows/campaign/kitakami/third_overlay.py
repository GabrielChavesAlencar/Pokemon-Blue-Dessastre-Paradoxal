
from pathlib import Path
from PIL import Image
from copy import deepcopy
from collections import deque
from server.ruby_marshal import RubyObject,RubyData
from scripts.mapid_windows.celadon_windows import loads,serialize,replace_comp
from scripts.mapid_windows.poco_kanto_west_stage import EVENT_CLASSES
import ast,hashlib,heapq,io,json,re,struct,zipfile
import os
w=Path(os.environ["MAPID_WORK"]).resolve(strict=True)
root=w/'dot-windows-campaign-witness-20261215'; base=root/'candidate'; src=w/'22d48a9d/qa/paldea_campaign'
out=w/'dot-kitakami-third-overlay-20261215'
def require(ok,why):
 if not ok:raise ValueError(why)
def read(k):return (base/k).read_bytes()
def sha(b):return hashlib.sha256(b).hexdigest()
def gs(b):return hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()
def source(n,pin):
 b=(src/n).read_bytes(); b=b.replace(b'\r\n',b'\n')
 require(gs(b)==pin,('Source drift',n,gs(b)))
 return b
third=source('stage_approved_kitakami_final_sign.py','aa7dd3ad91c3db15a2b6920781406596824e8d9b')
story=source('paldea_kitakami_final_sign.rb','24832580687612b560cb2f16db665470d4eb6297')
test=source('test_paldea_kitakami_final_sign.rb','8c94aa02abc86210e244d5529d2adb32b4cd0344')
APPLE,FIELDS,PARADISE=8065,8066,8069
DIRS=((1,0),(-1,0),(0,-1),(0,1))
def expr(n):
 if isinstance(n,ast.Constant):return n.value
 if isinstance(n,ast.Name) and n.id in {'APPLE','FIELDS','PARADISE','PATH','GRASS','TALL'}:return globals()[n.id]
 if isinstance(n,ast.Tuple):return tuple(map(expr,n.elts))
 if isinstance(n,ast.List):return list(map(expr,n.elts))
 if isinstance(n,ast.Set):return set(map(expr,n.elts))
 if isinstance(n,ast.Dict):return {expr(k):expr(v) for k,v in zip(n.keys,n.values)}
 if isinstance(n,ast.BinOp) and isinstance(n.op,ast.BitOr):return expr(n.left)|expr(n.right)
 raise TypeError(ast.dump(n))
def body(raw):return ast.parse(raw).body
def vars(raw,names):
 for node in body(raw):
  if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name) and node.targets[0].id in names:
   globals()[node.targets[0].id]=expr(node.value)
def use(raw,which):
 node,=[x for x in body(raw) if isinstance(x,ast.FunctionDef) and x.name==which]
 exec(compile(ast.Module(body=[node],type_ignores=[]),'<reviewed_recipe>','exec'),globals())
signs=(src/'stage_approved_kitakami_signs.py').read_bytes()
vars(signs,{'PATH','GRASS','TALL'});vars(third,{'EARTH','SITES','BIND'});use(signs,'route');use((src/'stage_approved_cove_descent.py').read_bytes(),'samples')
def connected(sea,start):
 found={start};q=deque([start])
 while q:
  x,y=q.popleft()
  for dx,dy in DIRS:
   p=(x+dx,y+dy)
   if p in sea and p not in found:found.add(p);q.append(p)
 return found if start in sea else set()

owners={"paldea:sv:apple_hills":{"owner":"paldea","id":8065,"state":"reserved","evidence":"regional:plan:6c9b3468ac42caf02382892f4627459843caf731","history":[["reserved","regional:plan:6c9b3468ac42caf02382892f4627459843caf731"]]},"paldea:sv:wistful_fields":{"owner":"paldea","id":8066,"state":"reserved","evidence":"regional:plan:6c9b3468ac42caf02382892f4627459843caf731","history":[["reserved","regional:plan:6c9b3468ac42caf02382892f4627459843caf731"]]},"paldea:sv:paradise_barrens":{"owner":"paldea","id":8069,"state":"reserved","evidence":"regional:plan:6c9b3468ac42caf02382892f4627459843caf731","history":[["reserved","regional:plan:6c9b3468ac42caf02382892f4627459843caf731"]]}}
for mid,(owner,*_) in SITES.items():
 require([k for k,v in owners.items() if v['id']==mid]==['paldea:sv:'+owner],('Wrong central owner',mid))
manifest=json.loads((root/'festival-mount-receipt.json').read_bytes())
for k,v in manifest['files'].items():
 require(sha(read(k))==v['after'],('Festival changed',k))
donor=w/'paldea/16921314897.zip'
artzip=w/'kitakami-third-approved-art-20261215.zip'
require(sha(donor.read_bytes())=='0915b17c44e0aeef7e399eab1102e4a9bfa96993f4f6eee1776c4b105f5609ba','Donor drift')
require(sha(artzip.read_bytes())=='84dada91ef544eb90659f8e842180e554b9e13a99da434c36f3b093f5cfb2cfc','Art drift')
art={}; maps={}; rawdonor={}; files={}
I,T,P,C='Data/MapInfos.rxdata','Data/Tilesets.rxdata','Plugins/ZZZZ Blue Story and Presentation/RegionStart.rb','Data/PluginScripts.rxdata'
ip,tp=read(I),read(T);idx,tiles=loads(ip),loads(tp)
require(len(idx)==1022 and APPLE in idx and not {FIELDS,PARADISE}&set(idx),'Candidate registry drift')
old_roles=len(tiles); artboxes={}
with zipfile.ZipFile(donor) as d, zipfile.ZipFile(artzip) as z:
 receipt=json.loads(d.read('kitakami-final-sign-source.json'))
 require(receipt['requires_mask_handed_in'] and not receipt['crystal_pool_open'],'Wrong stage')
 prior=loads(read(f'Data/Map{APPLE}.rxdata'))
 for mid,key in [(APPLE,'apple'),(FIELDS,'fields'),(PARADISE,'paradise')]:
  art[mid]=Image.open(io.BytesIO(z.read(key+'.png'))).convert('RGBA')
  if mid==APPLE:
   maps[mid]=prior
   continue
  path=f'Data/Map{mid}.rxdata'; require(not (base/path).exists(),('Native body already owned',mid))
  raw=d.read(path); rawdonor[mid]=loads(raw)
  require(sha(raw)==receipt['maps'][str(mid)]['map_sha256'],'Different donor data')
  m=deepcopy(prior);a=m.attrs; o=rawdonor[mid].attrs
  a.update({'@width':o['@width'],'@height':o['@height'],'@tileset_id':len(tiles),'@events':{},'@encounter_list':[]})
  for kind in ('bgm','bgs'):
   a['@autoplay_'+kind]=False;a['@'+kind].attrs['@name']=b''
  role=deepcopy(tiles[prior.attrs['@tileset_id']]);keyname=f'PaldeaApprovedGeometry{mid}'
  role.attrs.update({'@id':len(tiles),'@name':keyname.encode(),'@tileset_name':keyname.encode()})
  tiles.append(role)
  path=f'Graphics/Tilesets/{keyname}.png'
  require(not (base/path).exists(),'Existing graphics')
  rb=d.read(path); require(Image.open(io.BytesIO(rb)).size==(256,32) and Image.open(io.BytesIO(rb)).convert('RGBA').tobytes()==Image.open(io.BytesIO(read('Graphics/Tilesets/PaldeaApprovedGeometry8065.png'))).convert('RGBA').tobytes(),'Unexpected donor geometry atlas')
  files[path]=rb
  name={FIELDS:'Wistful Fields [QA]',PARADISE:'Paradise Barrens [QA]'}[mid]
  idx[mid]=RubyObject("RPG::MapInfo",{"@name":name.encode(),"@order":max(v.attrs["@order"] for v in idx.values())+1,
     "@parent_id":0,"@expanded":False,"@scroll_x":0,"@scroll_y":0})
  maps[mid]=m
  im=art[mid]; boxes=[]
  for y in range(0,im.height,512):
   for x in range(0,im.width,512):
    b=[x,y,min(x+512,im.width),min(y+512,im.height)]
    buf=io.BytesIO();im.crop(tuple(b)).save(buf,format='PNG')
    files[f'Graphics/Pictures/PaldeaApproved{mid}/{len(boxes):03}.png']=buf.getvalue();boxes.append(b)
  artboxes[mid]=[a['@width'],a['@height'],boxes]

# The old Apple events and collision are owned by the newer Windows build.
# The two new maps only import the donor's checked geometry, not its runtime/table indices.
proof=[]; added={}; old_events={}; reachable={}
for large,small,(dx,dy),want,total in receipt['portal_alignment']:
 a,b=art[large],art[small]
 pts=[(x,y) for x in range(13,b.width,32) for y in range(19,b.height,32)
      if 0<=x+32*dx<a.width and 0<=y+32*dy<a.height]
 hits=sum(b.getpixel(p)==a.getpixel((p[0]+32*dx,p[1]+32*dy)) for p in pts)
 require((hits,len(pts))==(want,total),'Seam drift')
 proof.append([hits,total])
for mid,m in maps.items():
 a=m.attrs;width,height=a['@width'],a['@height']; plane=width*height
 require(art[mid].size==(width*32,height*32),'Dimensions drift')
 old_events[mid]=deepcopy(a['@events'])
 used={(v.attrs['@x'],v.attrs['@y']) for v in a['@events'].values()}
 new={coord for owner,coord,*_ in BIND.values() if owner==mid}
 _,_,(l,r,t,b),start,lim,extra=SITES[mid]
 goals={stance for owner,_,stance,*_ in BIND.values() if owner==mid}|set(extra)
 require(not used&new,'Old actor overwritten')
 palette=EARTH|PATH|GRASS|TALL
 im=art[mid].convert('RGB')
 if mid==APPLE:
  hdr=a['@data'].data[:20]
  cells=list(struct.unpack_from(f'<{plane*3}H',a['@data'].data,20))
  old={(x,y) for y in range(height) for x in range(width) if cells[y*width+x]==385}
  dry={(x,y) for x in range(l,r+1) for y in range(t,b+1) if sum(c in palette for c in samples(im,(x,y)))>=27}
  preferred={p for p in dry if sum(c in PATH for c in samples(im,p))>=21}
  allowed=(old|dry)-new-used; floor=set()
  for p in sorted(goals):floor|=route(allowed,start,p,old|floor|preferred)
  reachable[mid]=connected((old|floor)-new-used,start)
  for x,y in floor-old:
   u=y*width+x
   require((cells[u],cells[u+plane],cells[u+2*plane])==(384,0,0),'Apple layer changed')
   cells[u]=385
  addition=floor-old
  require(len(addition)==receipt['maps'][str(mid)]['added'],'Apple floor count drift')
  hab=sorted(list(p) for p in addition if min(abs(p[0]-q[0])+abs(p[1]-q[1]) for q in new|goals|used)>=2)
  require(hab==receipt['maps'][str(mid)]['dry_habitat_candidate_cells'],'Apple habitat proposal drift')
  added[mid]=len(addition)
  a['@data']=RubyData('Table',hdr+struct.pack(f'<{len(cells)}H',*cells))
 else:
  raw=rawdonor[mid].attrs['@data'].data; cells=struct.unpack_from(f'<{plane*3}H',raw,20)
  require(set(cells[:plane])=={384,385} and set(cells[plane:])=={0},('Non-local geometry',mid))
  floor={(x,y) for y in range(height) for x in range(width) if cells[y*width+x]==385}
  reachable[mid]=connected(floor-new,start)
  require(all(tuple(p) in reachable[mid] for p in receipt['maps'][str(mid)]['dry_habitat_candidate_cells']),('Donor habitat drift',mid))
  added[mid]=receipt['maps'][str(mid)]['added'];a['@data']=RubyData('Table',raw)
 require(goals <= reachable[mid],('Unreachable actor',mid,goals-reachable[mid]))

def cmd(c,d,p):return RubyObject('RPG::EventCommand',{'@code':c,'@indent':d,'@parameters':p})
rows={}
for kind,(mid,xy,stance,label,dest) in BIND.items():
 m=maps[mid];a=m.attrs;k=a['@events'];eid=max(k,default=0)+1
 title=f'Paldea: {label} [QA]'
 spec={'mapid':mid,'id':eid,'stance':list(stance),'title':title,'at':list(xy),'destination':list(dest) if dest else None}
 require(spec==receipt['bindings'][kind],('Actor proof differs',kind))
 template=deepcopy(next(iter(old_events[APPLE].values())))
 page=deepcopy(template.attrs['@pages'][0])
 cond=page.attrs['@condition'].attrs
 for flag in ('switch1','switch2','variable','self_switch'):
  if '@'+flag+'_valid' in cond:cond['@'+flag+'_valid']=False
 page.attrs.update({'@trigger':0,'@through':False,'@move_type':0,'@always_on_top':False,'@direction_fix':False,'@step_anime':False})
 sprite=b'' if dest else (b'PaldeaQAKieran' if kind=='kieran' else b'PaldeaQAKitakamiSign')
 page.attrs['@graphic'].attrs.update({'@tile_id':0,'@character_name':sprite,'@character_hue':0,'@direction':2,'@pattern':0,'@opacity':255,'@blend_type':0})
 if dest:
  to,x,y,face=dest;require((x,y) in reachable[to],'Unsafe landing')
  guard=f'PaldeaKitakamiFinalSign.pass?(@event_id,get_character(0),:{kind})'.encode()
  sequence=[(111,0,[12,guard]),(201,1,[0,to,x,y,face,0]),(412,0,[]),(0,0,[])]
 else:
  require((base/f'Graphics/Characters/{sprite.decode()}.png').exists(),'Missing signed sprite')
  call='battle_here(@event_id,get_character(0))' if kind=='kieran' else 'story(@event_id,get_character(0),:photo)'
  sequence=[(355,0,[f'PaldeaKitakamiFinalSign.{call}'.encode()]),(0,0,[])]
 page.attrs['@list']=[cmd(*p) for p in sequence]
 template.attrs.update({'@id':eid,'@x':xy[0],'@y':xy[1],'@name':title.encode(),'@pages':[page]});k[eid]=template
 rows[kind]=(mid,stance,title)
for mid,m in maps.items():
 raw=serialize(m,EVENT_CLASSES)
 require(loads(raw)==m and all(m.attrs['@events'][k]==v for k,v in old_events[mid].items()),'Marshal/events drift')
 files[f'Data/Map{mid}.rxdata']=raw
files[I],files[T]=serialize(idx),serialize(tiles)
require(loads(files[T])[:old_roles]==loads(tp),'Changed a shared tileset role')
require(set(loads(files[I]))-set(loads(ip))=={FIELDS,PARADISE} and all(idx[k]==v for k,v in loads(ip).items()),'Existing map index entry changed')
def one(s,a,b):
 require(s.count(a)==1,('Bootstrap pattern',a))
 return s.replace(a,b)
def extend(s):
 reg=r'(module BlueWindowsPaldeaPrologue\n  IDS = )(\[[0-9, ]+\])(\.freeze)'
 item,=re.findall(reg,s);old=json.loads(item[1])
 require(old==sorted(old) and len(old)==20 and not {FIELDS,PARADISE}&set(old),'Wrong provider preimage')
 new=sorted(old+[FIELDS,PARADISE])
 s=one(s,''.join(item),item[0]+json.dumps(new)+item[2])
 marker='BLUE_PALDEA_RASTER_PLAN={'
 return one(s,marker,marker+'\n'+'\n'.join(f'{k}=>{json.dumps(v)},' for k,v in artboxes.items()))
files[P]=extend(read(P).decode('utf8')).encode()
files[C]=replace_comp(read(C),b'RegionStart.rb',extend)
s='Data/MapIDSchoolTrip.rb';old=read(s)
for k in [b'module PaldeaKitakamiFestival',b'PaldeaKitakamiFinalSign.story(id,event,:rest)',b'PaldeaKitakamiFinalSign.story(id,event,:hint)',b'def self.trainer_battle(_profile,roster,version:0,prompt:nil)']:
 require(k in old,('Missing Festival dependency',k))
require(b'module PaldeaKitakamiFinalSign' not in old,'Already staged')
table="BLUE_PALDEA_KITAKAMI_FINAL_SIGN={\n"+",\n".join(f"{k}:[{mid},{json.dumps(p)}.freeze,{json.dumps(l)}.freeze].freeze" for k,(mid,p,l) in rows.items())+"\n}.freeze\n"
files[s]=old.rstrip()+b'\n\n'+table.encode()+story
s='Data/MapIDRegional.rb';text=read(s).decode()
text=one(text,sha(ip),sha(files[I]))
text=one(text,'(expansion ? 1022 : 1015)','(expansion ? 1024 : 1015)')
text=one(text,'[8063,8064,8065,8073,8074,8075,8076,8078].include?','[8063,8064,8065,8066,8069,8073,8074,8075,8076,8078].include?')
files[s]=text.encode()
s='Data/blue-windows-unova-native-receipt.json';seal=read(s);r=json.loads(seal)
require(set(files)&set(r)=={T} and all(sha(read(k))==v for k,v in r.items()),'Unova preimage/overlap')
r[T]=sha(files[T]);files[s]=json.dumps(r,sort_keys=True,separators=(',',':')).encode()
k='Data/Scripts.rxdata'; files[k]=replace_comp(read(k),b'Main',lambda src:one(src,sha(seal).encode().hex(),sha(files[s]).encode().hex()))
s='Data/blue-windows-poco-preview-receipt.json';require(not (set(files)&set(json.loads(read(s)))),'Preview seal overlap')
out.mkdir()
plan={}
for k,b in files.items():
 p=out/'overlay'/k;p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write(b)
 plan[k]={'before':sha(read(k)) if (base/k).exists() else None,'after':sha(b)}
(out/'overlay-receipt.json').write_text(json.dumps({'files':plan,'seams':proof,'added':added,'events':receipt['bindings'],'habitat_candidates':{k:v['dry_habitat_candidate_cells'] for k,v in receipt['maps'].items()},'habitat_installed':False,'candidate_changed':False},indent=2))
(out/'test-donor.rb').write_bytes(test)
print('KITAKAMI_THIRD_SIX_EVENTS_TWO_MAPS_STAGED_ONLY',len(files),added)
