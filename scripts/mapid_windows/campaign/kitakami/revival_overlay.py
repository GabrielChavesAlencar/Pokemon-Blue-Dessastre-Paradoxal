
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
out=w/'dot-kitakami-revival-overlay-20261215'
def require(ok,why):
 if not ok:raise ValueError(why)
def read(k):return (base/k).read_bytes()
def sha(b):return hashlib.sha256(b).hexdigest()
def gs(b):return hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()
def source(n,pin):
 b=(src/n).read_bytes(); b=b.replace(b'\r\n',b'\n')
 require(gs(b)==pin,('Source drift',n,gs(b)))
 return b


recipe=source('stage_approved_kitakami_revival.py','0a195a2aa357781950b9918fb8bd3a2d6efc12b6')
story=source('paldea_kitakami_revival.rb','031453839927d7f833badf9c56fc3dc8091a9082')
test=source('test_paldea_kitakami_revival.rb','5c1bec30bd68f39984dc84a06e726b5565308f28')
Plaza,Hall=8075,8073
m=json.loads((root/'crystal-mount-receipt.json').read_bytes())
require(m['audit_after']['indexed']==1025 and all(sha(read(k))==v['after'] for k,v in m['files'].items()),'Missing exact Crystal prerequisite')
z=w/'paldea/16922757498.zip';require(sha(z.read_bytes())=='6cc0a716a7d4dfc746953503ba40e5996f5ba659cd362f4500389bc57490c4b4','Donor drift')
with zipfile.ZipFile(z) as a:receipt=json.loads(a.read('paldea-kitakami-revival/kitakami-revival-source.json'))
require(receipt['memorial_awakens'] and not receipt['masks_hunt_mounted'] and receipt['added_signed_cells']=={'8075':0,'8073':0},'Donor stage not exact')
images={}; files={}; maps={i:loads(read(f'Data/Map{i}.rxdata')) for i in (Plaza,Hall)}
stage=json.loads((root/'festival-mount-receipt.json').read_bytes())
require(sha(read('Data/Map8073.rxdata'))==stage['files']['Data/Map8073.rxdata']['after'],'Festival Hall departed')
staged={}
sprite={'kieran':'PaldeaQAKieran','memorial':'','hall':'PaldeaQAMossuiCaretaker'}
def command(code,arg):return RubyObject('RPG::EventCommand',{'@code':code,'@parameters':arg,'@indent':0})
for key,r in receipt['bindings'].items():
 mid=r['mapid']; a=maps[mid].attrs;events=a['@events'];i=max(events)+1
 require(i==r['id'] and tuple(r['pos']) not in {(e.attrs['@x'],e.attrs['@y']) for e in events.values()},('Event collision',key))
 champ=deepcopy(next(iter(events.values()))); p=deepcopy(champ.attrs['@pages'][0]);pa=p.attrs
 for flag in ('switch1','switch2','variable','self_switch'):
  cond='@'+flag+'_valid'
  if cond in pa['@condition'].attrs:pa['@condition'].attrs[cond]=False
 pa.update({'@trigger':0,'@through':False,'@move_type':0,'@always_on_top':False,'@direction_fix':False,'@step_anime':False})
 pa['@graphic'].attrs.update({'@tile_id':0,'@character_name':sprite[key].encode(),'@character_hue':0,'@direction':2,'@pattern':0,'@opacity':255,'@blend_type':0})
 if sprite[key]:require((base/f'Graphics/Characters/{sprite[key]}.png').exists(),('Missing checked actor image',key))
 pa['@list']=[command(355,[f'PaldeaKitakamiRevival.on_act(@event_id,get_character(0),:{key})'.encode()]),command(0,[])]
 champ.attrs.update({'@name':r['label'].encode(),'@id':i,'@x':r['pos'][0],'@y':r['pos'][1],'@pages':[p]})
 staged[key]=[mid,r['stance'],r['label']];events[i]=champ
def connected(floor,start):
 reached={start};q=deque([start])
 while q:
  x,y=q.popleft()
  for k in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
   if k in floor and k not in reached:reached.add(k);q.append(k)
 return reached if start in floor else set()
for mid,m in maps.items():
 a=m.attrs; wi,hi=a['@width'],a['@height']; plane=wi*hi
 cells=struct.unpack_from(f'<{3*plane}H',a['@data'].data,20)
 prior=loads(read(f'Data/Map{mid}.rxdata')).attrs
 require(all(a[k]==v for k,v in prior.items() if k!='@events'),'Prior geometry changed')
 require(all(a['@events'][k]==v for k,v in prior['@events'].items()),'Prior scene changed')
 floor={(x,y) for x in range(wi) for y in range(hi) if cells[y*wi+x]==385}
 occupied={(e.attrs['@x'],e.attrs['@y']) for e in a['@events'].values()}
 start,known={Plaza:((5,7),{(13,9),(14,11)}),Hall:((11,22),{(13,23),(7,9),(1,3),(9,12),(12,19)})}[mid]
 want=known|{tuple(p) for m,p,_ in staged.values() if m==mid}
 reach=connected(floor-occupied,start)
 require(want<=reach,('Unverified approaches',mid,want-reach))
 raw=serialize(m,EVENT_CLASSES);require(loads(raw)==m,'Marshal drift')
 files[f'Data/Map{mid}.rxdata']=raw
k='Data/MapIDSchoolTrip.rb';old=read(k)
require(b'module PaldeaKitakamiCrystal' in old and b'module PaldeaKitakamiRevival' not in old,'Runtime order drift')
table="BLUE_PALDEA_KITAKAMI_REVIVAL={\n"+",\n".join(f"{k}:[{mid},{json.dumps(p)}.freeze,{json.dumps(l)}.freeze].freeze" for k,(mid,p,l) in staged.items())+"\n}.freeze\n"
files[k]=old.rstrip()+b'\n\n'+table.encode()+story
for seal in ('Data/blue-windows-unova-native-receipt.json','Data/blue-windows-poco-preview-receipt.json'):
 require(not (set(files)&set(json.loads(read(seal)))),('Protected file',seal))
out.mkdir();p={}
for k,b in files.items():
 dest=out/'overlay'/k;dest.parent.mkdir(parents=True,exist_ok=True)
 with dest.open('xb') as o:o.write(b)
 p[k]={'before':sha(read(k)),'after':sha(b)}
(out/'overlay-receipt.json').write_text(json.dumps({'files':p,'events':receipt['bindings'],'terrain_changed':False},indent=2))
(out/'test-donor.rb').write_bytes(test)
print('KITAKAMI_REVIVAL_THREE_ACTORS_STAGED_ONLY')
