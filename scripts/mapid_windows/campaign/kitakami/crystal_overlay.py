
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
out=w/'dot-kitakami-crystal-overlay-20261215'
def require(ok,why):
 if not ok:raise ValueError(why)
def read(k):return (base/k).read_bytes()
def sha(b):return hashlib.sha256(b).hexdigest()
def gs(b):return hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()
def source(n,pin):
 b=(src/n).read_bytes(); b=b.replace(b'\r\n',b'\n')
 require(gs(b)==pin,('Source drift',n,gs(b)))
 return b

recipe=source('stage_approved_kitakami_crystal.py','af8e284c69869515f921841860848e3744025a50')
story=source('paldea_kitakami_crystal.rb','6073f1c0b2d77d6a1d04889a7dc11ee68080b319')
test=source('test_paldea_kitakami_crystal.rb','cd70b15d66322776e3771df0afbe7d7065602c0a')
ONI,POOL=8076,8080
DIRS=((1,0),(-1,0),(0,-1),(0,1))
def expr(n):
 if isinstance(n,ast.Constant):return n.value
 if isinstance(n,ast.Name) and n.id in {'ONI','POOL','STONE'}:return globals()[n.id]
 if isinstance(n,ast.Tuple):return tuple(map(expr,n.elts))
 if isinstance(n,ast.List):return list(map(expr,n.elts))
 if isinstance(n,ast.Set):return set(map(expr,n.elts))
 if isinstance(n,ast.Dict):return {expr(k):expr(v) for k,v in zip(n.keys,n.values)}
 raise TypeError(ast.dump(n))
for node in ast.parse(recipe).body:
 if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name) and node.targets[0].id in {'STONE','SITES','ACTORS'}:
  globals()[node.targets[0].id]=expr(node.value)
def use(raw,which):
 node,=[x for x in ast.parse(raw).body if isinstance(x,ast.FunctionDef) and x.name==which]
 exec(compile(ast.Module(body=[node],type_ignores=[]),'<reviewed_recipe>','exec'),globals())
use((src/'stage_approved_kitakami_signs.py').read_bytes(),'route')
use((src/'stage_approved_cove_descent.py').read_bytes(),'samples')
def connected(sea,start):
 found={start};q=deque([start])
 while q:
  x,y=q.popleft()
  for dx,dy in DIRS:
   p=(x+dx,y+dy)
   if p in sea and p not in found:found.add(p);q.append(p)
 return found if start in sea else set()
manifest=json.loads((root/'third-mount-receipt.json').read_bytes()); require(manifest['audit_after']['indexed']==1024,'Expected mounted third scene')
for k,v in manifest['files'].items():
 require(sha(read(k))==v['after'],('Third scene changed',k))
I,T,P,C='Data/MapInfos.rxdata','Data/Tilesets.rxdata','Plugins/ZZZZ Blue Story and Presentation/RegionStart.rb','Data/PluginScripts.rxdata'
ip,tp=read(I),read(T);idx,tiles=loads(ip),loads(tp)
require(len(idx)==1024 and ONI in idx and POOL not in idx and not (base/f'Data/Map{POOL}.rxdata').exists(),'Crystal Pool already owned')
for role in tiles:
 require(not role or role.attrs.get('@tileset_name')!=b'PaldeaApprovedGeometry8080','Pool geometry already owned')
d=w/'paldea/16922757498.zip'
require(sha(d.read_bytes())=='6cc0a716a7d4dfc746953503ba40e5996f5ba659cd362f4500389bc57490c4b4','Donor drift')
with zipfile.ZipFile(d) as z:
 receipt=json.loads(z.read('paldea-kitakami-crystal/kitakami-crystal-source.json'))
require(receipt['matching_inset_cells']==841 and not receipt['loyal_three_playable'] and not receipt['engine_tested'],'Wrong donor stage')
with zipfile.ZipFile(w/'kitakami-den-approved-art-input-20261215.zip') as z:oni=z.read('mountain.png')
pool=(w/'kitakami-crystal-approved-art-20261215.png').read_bytes()
require(sha(oni)=='ee03061ea284ce48242fa523264769856d3ffacfd7421b2a65c41ca3c2be7175' and
        sha(pool)=='5a628bd8962cfbae77af947d9c875fb321489fa71a2dddf6f9fe9b5a515ffdec','Artwork drift')
art={m:Image.open(io.BytesIO(b)).convert('RGBA') for m,b in [(ONI,oni),(POOL,pool)]}
a,b=art[ONI],art[POOL]
match=sum(a.getpixel((x+51*32,y+50*32))==b.getpixel((x,y)) for x in range(13,b.width,32) for y in range(19,b.height,32))
require(match==841,'Wrong overlap')
oni=loads(read('Data/Map8076.rxdata'))
old_oni=deepcopy(oni)
pm=deepcopy(oni);a=pm.attrs
a.update({'@width':29,'@height':29,'@events':{},'@tileset_id':len(tiles),'@encounter_list':[]})
for k in ('bgm','bgs'):
 a['@autoplay_'+k]=False;a['@'+k].attrs['@name']=b''
role=deepcopy(tiles[oni.attrs['@tileset_id']]);key=b'PaldeaApprovedGeometry8080'
role.attrs.update({'@id':len(tiles),'@name':key,'@tileset_name':key});tiles.append(role)
idx[POOL]=RubyObject('RPG::MapInfo',{'@name':b'Crystal Pool [QA]','@order':max(v.attrs['@order'] for v in idx.values())+1,
 '@parent_id':0,'@expanded':False,'@scroll_x':0,'@scroll_y':0})
im=art[POOL].convert('RGB')
seed={(x,y) for x in range(9,20) for y in range(20,23)
      if sum(c in {(241,234,213),(255,250,229)} for c in samples(im,(x,y)))>=28}
seed=connected(seed,(9,20))
require(len(seed)==28 and (19,20) in seed,'Wrong starting shore')
cells=[385 if (x,y) in seed else 384 for y in range(29) for x in range(29)]+[0]*(29*29*2)
def grid(c,w,h):return RubyData('Table',struct.pack('<5I',3,w,h,3,len(c))+struct.pack(f'<{len(c)}H',*c))
a['@data']=grid(cells,29,29)
maps={ONI:oni,POOL:pm}; reached={}; add={}
for mid,m in maps.items():
 a=m.attrs;w0,h=a['@width'],a['@height'];plane=w0*h
 require(art[mid].size==(w0*32,h*32),'Wrong certified dimensions')
 cells=list(struct.unpack_from(f'<{3*plane}H',a['@data'].data,20))
 im=art[mid].convert('RGB')
 _,_,(l,r,t,b),start,targets,lim=SITES[mid]
 existing={(e.attrs['@x'],e.attrs['@y']) for e in a['@events'].values()}
 new={pos for m,pos,*_ in ACTORS.values() if m==mid}
 require(not new&existing,'Prior actor overwritten')
 old={(x,y) for y in range(h) for x in range(w0) if cells[y*w0+x]==385}
 dry={(x,y) for x in range(l,r+1) for y in range(t,b+1) if sum(c in STONE for c in samples(im,(x,y)))>=28}
 extra=set()
 for dest in targets:extra|=route((old|dry)-new-existing,start,dest,old|extra)
 reached[mid]=connected((old|extra)-new-existing,start)
 needed=set(targets)|({(105,73),(95,49),(97,49)} if mid==ONI else set())
 require(needed<=reached[mid] and len(extra-old)==receipt['maps'][str(mid)]['new'],('Path or dry-count changed',mid,len(extra-old),needed-reached[mid]))
 for x,y in extra-old:
  i=y*w0+x
  require((cells[i],cells[i+plane],cells[i+plane*2])==(384,0,0),'Unexpected layer')
  cells[i]=385
 a['@data']=grid(cells,w0,h)
 add[mid]=len(extra-old)

def cmd(c,d,p):return RubyObject('RPG::EventCommand',{'@code':c,'@indent':d,'@parameters':p})
rows={};files={}
for k,(mid,at,stance,title,dest,sprite) in ACTORS.items():
 a=maps[mid].attrs;events=a['@events'];eid=max(events,default=0)+1;label='Paldea: '+title+' [QA]'
 require(receipt['events'][k]=={'mapid':mid,'id':eid,'at':list(at),'stance':list(stance),'title':label,
                             'dest':list(dest) if dest else None},('Binding drift',k))
 e=deepcopy(old_oni.attrs['@events'][2]); page=deepcopy(e.attrs['@pages'][0]);p=page.attrs
 for x in ('switch1','switch2','variable','self_switch'):
  key='@'+x+'_valid'
  if key in p['@condition'].attrs:p['@condition'].attrs[key]=False
 p.update({'@trigger':0,'@through':False,'@move_type':0,'@always_on_top':False,'@direction_fix':False,'@step_anime':False})
 p['@graphic'].attrs.update({'@tile_id':0,'@character_name':sprite.encode(),'@character_hue':0,'@direction':2,'@pattern':0,'@opacity':255,'@blend_type':0})
 if dest:
  to,x,y,f=dest;require((x,y) in reached[to],'Bad landing')
  guard=f'PaldeaKitakamiCrystal.pass?(@event_id,get_character(0),:{k})'.encode()
  s=[(111,0,[12,guard]),(201,1,[0,*dest,0]),(412,0,[]),(0,0,[])]
 else:
  call={'collect':'on_scene(@event_id,get_character(0),:collect)','carmine':'on_carmine(@event_id,get_character(0))'}[k]
  s=[(355,0,[f'PaldeaKitakamiCrystal.{call}'.encode()]),(0,0,[])]
 p['@list']=[cmd(*c) for c in s]
 e.attrs.update({'@id':eid,'@x':at[0],'@y':at[1],'@name':label.encode(),'@pages':[page]});events[eid]=e
 rows[k]=[mid,stance,label]
require(all(oni.attrs[k]==val for k,val in old_oni.attrs.items() if k!='@events') and
        all(oni.attrs['@events'][k]==e for k,e in old_oni.attrs['@events'].items()),'Oni terrain/Den drift')
for mid,m in maps.items():
 blob=serialize(m,EVENT_CLASSES);require(loads(blob)==m,'Map Marshal drift')
 files[f'Data/Map{mid}.rxdata']=blob
files[I],files[T]=serialize(idx),serialize(tiles)
require(loads(files[T])[:-1]==loads(tp) and set(loads(files[I]))-set(loads(ip))=={POOL},'Global tables changed')
files['Graphics/Tilesets/PaldeaApprovedGeometry8080.png']=read('Graphics/Tilesets/PaldeaApprovedGeometry8076.png')
im=art[POOL];boxes=[]
for y in range(0,im.height,512):
 for x in range(0,im.width,512):
  box=[x,y,min(x+512,im.width),min(y+512,im.height)]
  buf=io.BytesIO();im.crop(tuple(box)).save(buf,format='PNG')
  files[f'Graphics/Pictures/PaldeaApproved8080/{len(boxes):03}.png']=buf.getvalue();boxes.append(box)
artboxes={POOL:[29,29,boxes]}
def one(s,a,b):
 require(s.count(a)==1,('Bootstrap pattern',a))
 return s.replace(a,b)
def extend(s):
 reg=r'(module BlueWindowsPaldeaPrologue\n  IDS = )(\[[0-9, ]+\])(\.freeze)'
 item,=re.findall(reg,s);old=json.loads(item[1])
 require(old==sorted(old) and len(old)==22 and not {POOL}&set(old),'Wrong provider preimage')
 new=sorted(old+[POOL])
 s=one(s,''.join(item),item[0]+json.dumps(new)+item[2])
 marker='BLUE_PALDEA_RASTER_PLAN={'
 return one(s,marker,marker+'\n'+'\n'.join(f'{k}=>{json.dumps(v)},' for k,v in artboxes.items()))
files[P]=extend(read(P).decode('utf8')).encode()
files[C]=replace_comp(read(C),b'RegionStart.rb',extend)
s='Data/MapIDSchoolTrip.rb';old=read(s)
for k in [b'module PaldeaKitakamiFinalSign',b'PaldeaKitakamiCrystal.on_scene(id,event,:family)',b'PaldeaKitakamiCrystal.ready?(ctx[:global],ctx[:bag])']:
 require(k in old,('Missing departure dependency',k))
require(b'module PaldeaKitakamiCrystal' not in old,'Already staged')
table="BLUE_PALDEA_KITAKAMI_CRYSTAL={\n"+",\n".join(f"{k}:[{mid},{json.dumps(p)}.freeze,{json.dumps(l)}.freeze].freeze" for k,(mid,p,l) in rows.items())+"\n}.freeze\n"
files[s]=old.rstrip()+b'\n\n'+table.encode()+story
s='Data/MapIDRegional.rb';text=read(s).decode()
text=one(text,sha(ip),sha(files[I]))
text=one(text,'(expansion ? 1024 : 1015)','(expansion ? 1025 : 1015)')
text=one(text,'[8063,8064,8065,8066,8069,8073,8074,8075,8076,8078].include?','[8063,8064,8065,8066,8069,8073,8074,8075,8076,8078,8080].include?')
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
(out/'overlay-receipt.json').write_text(json.dumps({'files':plan,'dry_new':add,'bindings':receipt['events'],'matching_inset':match,'candidate_changed':False},indent=2))
(out/'test-donor.rb').write_bytes(test)
print('KITAKAMI_CRYSTAL_FOUR_EVENTS_STAGED_ONLY',len(files),add)
