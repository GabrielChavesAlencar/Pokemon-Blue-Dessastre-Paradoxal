"""Build only Kofu on the signed 1025-map disposable Windows predecessor."""
import ast, hashlib, json, re, struct, zipfile, io, os, sys
from pathlib import Path
from copy import deepcopy
from PIL import Image,ImageDraw
from server.ruby_marshal import RubyObject,RubyData
from scripts.mapid_windows.celadon_windows import loads,serialize,replace_comp
from scripts.mapid_windows.poco_kanto_west_stage import EVENT_CLASSES
D=Path(os.environ["MAPID_WORK"]).resolve(strict=True)/"dot-kofu-windows-static-20261215"
w=D.parent
p=w/'dot-kofu-source-proof-20261215'
h=w/'dot-windows-campaign-witness-20261215'
c=h/'candidate'
qa=w/'22d48a9d/qa/paldea_campaign'
late=w/'cdee73ff/qa/paldea_campaign'
I,T,P,C,S,R,U,V='Data/MapInfos.rxdata','Data/Tilesets.rxdata','Plugins/ZZZZ Blue Story and Presentation/RegionStart.rb','Data/PluginScripts.rxdata','Data/Scripts.rxdata','Data/MapIDRegional.rb','Data/blue-windows-unova-native-receipt.json','Data/blue-windows-poco-preview-receipt.json'
IDS=(8006,8007,8034)
def sha(b):return hashlib.sha256(b).hexdigest()
def gitblob(b):return hashlib.sha1(b'blob %d\0'%len(b)+b).hexdigest()
def read(k):return (c/k).read_bytes()
def check(ok,msg):
 if not ok:raise ValueError(msg)
def pin(path,digest):
 b=path.read_bytes()
 check(sha(b)==digest,path)
 return b
def one(s,a,b):
 check(s.count(a)==1,a)
 return s.replace(a,b)
def cells(x):return set(map(tuple,x))
def sample(image,x,y,values):
 return sum(image.getpixel((32*x+i,32*y+j)) in values for i in range(2,31,4) for j in range(2,31,4))
def flood(walk,origin):
 check(origin in walk,('blocked',origin))
 dist={origin:0};q=[origin]
 for x,y in q:
  for v in [(x-1,y),(x+1,y),(x,y-1),(x,y+1)]:
   if v in walk and v not in dist:dist[v]=dist[x,y]+1;q.append(v)
 return dist
def command(code,indent,params):
 return RubyObject("RPG::EventCommand",{"@code":code,"@indent":indent,"@parameters":params})
def add(k,raw):
 check(k not in files and not (c/k).exists() and not (c/k).is_symlink(),k)
 files[k]=raw
def src(name,key):
 path=(qa/name if (qa/name).is_file() else late/name)
 data=path.read_bytes().replace(b'\r\n',b'\n')
 check(gitblob(data)==key,path)
 sources[name]=key
 return data.decode('utf8')
def zip_pin(path,digest):
 return zipfile.ZipFile(io.BytesIO(pin(path,digest)))
sources={}; files={}
pre={I:"a6c5e0fa1582c03160f8ea04804a39406d0b5d35b1aab9c573bd2d97f5ff28ef",T:"83028ea03fcda773315e4145c0708a385db96050f0a742c59aea9afddbad3cbb",
 P:"7aed3d5797fc09e2cd4464534ff02c94a2c6ba7d988bf54c19cbc6ad179accfd",C:"936c44336fc18e9dd79025b3ef7d35d43412db15dbffafa7d669b7ea43590307",
 S:"015d983c512e6323fdb2c6bdd8bb9a13ee1785a57f991202111896e5b37ada82",R:"b363f0940386fb34e33f4cfce64272b3966c234244380ea9a12e484200108ae6",
 U:"c31095ed7577a78231da753270ac1f4eefeec2b729cee5f84a86f7f8f5e05de0",V:"578f34d24d22b5c3e077d3c82f022044c76354ce19dd32fa392b138fd34b6e51"}
for k,v in pre.items():pin(c/k,v)
z=zip_pin(w/'paldea/16919072549.zip','18b9b8d68551952d6f0c53f601d7ea1e17cc95d4d6671c93d73b089b97db0d95')
donor=zip_pin(w/'paldea/16922514507.zip','a30f7d03eaa46d213fab7d746ae5e2fd6569d34aa188b1aa6eb6fa470bb6d192')
art=zip_pin(p/'mapid-paldea-artes-verificadas-kofu-blueberry.zip','eea3be7d70f1f7b1c331f4a2665e2089f8584fc4bce643babbe81806de21a456')
g=json.loads(pin(p/'sealed-exterior-geometry.json','e456f8091a65c094e3379a06fa780d17e65f0d611555408ca8b0fb4ab156ab3d'))
proof=json.loads(pin(p/'proof.json','5ea59be37e46779b9d9765dbdd784efb3a1a8158ee9eb03d18208dd802e49470'))
def receipt(name):return json.loads(z.read('paldea-kofu-'+name+'/kofu-'+('road-links' if name=='links' else name)+'-receipt.json'))
for t,l in [('gym','gym'),('market','market'),('roads','links')]:check(proof['receipts'][t]==receipt(l),t)
actors=receipt('market')['actors']; edges=receipt('links')['transfers']
index=loads(read(I));slots=loads(read(T)); oldslots=len(slots)
check(len(index)==1025 and oldslots==263,'candidate')
meta=loads(read('Data/map_metadata.dat'))
check(not set(IDS).intersection(set(index)|set(meta)),'MapID collision')
for k,v in {'moves':'WATERGUN BITE SWIFT AQUAJET FLAIL SMACKDOWN HONECLAWS SLASH PLUCK AQUACUTTER MUDSLAP WATERPULSE HEADBUTT CRABHAMMER ROCKSMASH SLAM CHILLINGWATER','species':'FLOATZEL CLAUNCHER VELUZA WUGTRIO CRABOMINABLE','abilities':'MOLDBREAKER GOOEY IRONFIST','items':'BICYCLE TM021 TERAORB'}.items():
 db=loads(read('Data/'+k+'.dat'));check(set(v.split())<=db.keys(),k)
check(not {'PALDEA_KOFU_WALLET','PALDEA_TM022_CHILLING_WATER'} & set(db),'items')
check(not {'PALDEA_QA_HUGO','PALDEA_QA_KOFU'} & set(loads(read('Data/trainer_types.dat'))),'trainers')
for name,hash_ in {'Pokemon SV Gym Leader Battle.ogg':'ea118f459f9aa0a14d9af5d0b2d600565d5b0cd64b50560bf19884c9a0dc8c21','Pokemon SV Gym Leader Victory.ogg':'030bc2c475561ac51deea65dc24126d8659a206ea25832e2407bcdc648fcd44a','Blue_Paldea_SV_039.ogg':'60bbb248f5ef87091b10fcd45105d6a5f5440989faa5a2f81dcff31a6c395811','Blue_Paldea_SV_040.ogg':'7f2674c379cb53307b6f20d6a5a34cab5ddddfbbbd2e9e8399374de3f6c456b2'}.items():
 pin(c/'Audio/BGM'/name,hash_)
spec=src('stage_approved_kofu_market.py','1195451d20d5f65ad46eee696513e6f4f4d9e2f3')
links=src('stage_approved_kofu_links.py','c6a69fe53ee685cd14b6e2ed4750266cf4aecc7b')
gym=src('stage_approved_kofu_gym.py','8a5efc324f94cd4a8483950b48ce401d84a45aa2')
market=src('paldea_kofu_market.rb','e7e3210ffdbcbe2b61b52aa9faec913e1d543c03')
leader=src('paldea_cascarrafa_kofu.rb','fc2ad2820399d674a0d7f2fccd237c8c9f094442')
auction=src('paldea_kofu_test.rb','d0e4840d7f87465d7d1a6da698f6675345f0ed3c')
transit=src('paldea_kofu_transit.rb','3acd367eeb565c33b18c22c50296d552286689e4')
src('test_paldea_kofu_quest.rb','b9f904eacaf4aea5d1fb34d67858bb4c92ffd655')
src('test_paldea_cascarrafa_kofu.rb','3d69f5481dce84d279b2fd2028c8929ca89493d6')
check(auction.strip() in (p/'proof.rb').read_text(encoding='utf8'),'auction proof')
# Only the signed, project-owned drawing function is used to reproduce the existing QA figures.
figures={}
exec(compile(spec[spec.index('FIGURES='):spec.index('def stage(')],'Kofu QA sprites','exec'),{'Image':Image,'ImageDraw':ImageDraw},figures)
figures['draw'].__globals__['FIGURES']=figures['FIGURES']
D.mkdir(exist_ok=False)
assets=D/'sprites'
(assets/'Graphics/Characters').mkdir(exist_ok=True,parents=True)
figures['draw'](assets)
with Image.open(assets/'Graphics/Characters/PaldeaQAKofuHost.png') as im:
 im.crop((0,0,28,36)).resize((112,144),Image.Resampling.NEAREST).save(assets/'Graphics/Trainers/PALDEA_QA_KOFU.png')
for path in assets.rglob('*.png'):add(path.relative_to(assets).as_posix(),path.read_bytes())
check(len(files)==6,'unexpected sprites')
def ART(k):
 data=art.read(k);row=json.loads(art.read('manifest.json'))[k[:-4]]
 check(sha(data)==row['sha256'] and gitblob(data)==row['git_blob_sha'],k)
 return Image.open(io.BytesIO(data)).convert('RGBA')
city=ART('cascarrafa.png')
hall=Image.open(io.BytesIO(pin(p/'cascarrafa-verified-reception.png','70372a28b9e757b5c0e87a485cf19ce3cbeb6520e173082d307a26dee242e2c2'))).convert('RGBA')
combined=Image.open(io.BytesIO(pin(p/'cascarrafa-exterior-reception-composite.png','51f73d2392672b4741d19ccbead1c04fa9138605b647a1d4b34beb6be5145ea9'))).convert('RGBA')
for im,offset in [(city,(0,0)),(hall,(70*32,2*32))]:
 x,y=offset;check(combined.crop((x,y,x+im.width,y+im.height)).tobytes()==im.tobytes(),'Cascarrafa sector')
sector={(x,y) for x in range(37,42) for y in range(38,42)}
court=sector-{(40,38),(37,41)}
score=min(sample(city.convert('RGB'),x,y,{(105,166,183),(223,215,167),(225,232,230)}) for x,y in sector)
check(score>=38,'water instead of court')
for y in [17,18]:check(sample(hall.convert('RGB'),16,y,{(171,177,169),(172,173,162),(164,166,151),(207,213,198)})>=26,'hall')
check(sample(hall.convert('RGB'),16,19,{(164,166,151)})>=30,'hall exit')
maps={};floors={};geometry={};lines=[]
catalog=loads(donor.read(I));roles=loads(donor.read(T))
for mid in IDS:
 k=str(mid); info=g['maps'][k];m=loads(donor.read(f'Data/Map{mid}.rxdata'));a=m.attrs
 check(not a['@events'] and not a['@encounter_list'] and not a['@autoplay_bgm'] and not a['@bgm'].attrs['@name'],'pre-owned map')
 W,H=a['@width'],a['@height']
 ref=combined if mid==8006 else ART(info['art'])
 check(ref.size==(W*32,H*32) and info['art_sha256']==sha(art.read(info['art'])),'art source')
 line,=[l for l in donor.read('raster.rb').decode().splitlines() if l.startswith(k+'=>')]
 width,height,boxes=json.loads(line.split('=>')[1].rstrip(','))
 check((W,H)==(width,height),'raster grid')
 canvas=Image.new('RGBA',ref.size)
 for j,box in enumerate(boxes):
  name=f'Graphics/Pictures/PaldeaApproved{mid}/{j:03}.png'
  raw=donor.read(name)
  canvas.paste(Image.open(io.BytesIO(raw)).convert('RGBA'),tuple(box));add(name,raw)
 check(canvas.tobytes()==ref.tobytes(),'raster pixels')
 lines.append(k+'=>'+json.dumps([W,H,boxes])+',')
 label=f'PaldeaApprovedGeometry{mid}'
 role=roles[a['@tileset_id']]
 check(role.attrs['@tileset_name']==label.encode() and not any(t and t.attrs['@tileset_name']==label.encode() for t in slots),'tileset owner')
 for j,expect in [(384,15),(385,0)]:check(struct.unpack_from('<H',role.attrs['@passages'].data,20+j*2)[0]&15==expect,'passage direction')
 name='Graphics/Tilesets/'+label+'.png';add(name,donor.read(name))
 a['@tileset_id']=role.attrs['@id']=len(slots);slots.append(role)
 index[mid]=catalog[mid]
 check(index[mid].attrs['@parent_id']==0,'parent')
 index[mid].attrs['@order']=max(row.attrs['@order'] for row in index.values())+1
 data=list(struct.unpack('<%dH'%(W*H*3),a['@data'].data[20:]))
 floor={(i%W,i//W) for i,v in enumerate(data[:W*H]) if v==385}
 initial=cells(info['exterior_corridor_cells'])
 check(len(initial)=={8006:42,8007:116,8034:61}[mid],'initial floor')
 mh=g['market_and_hall']
 if mid==8006:initial|=cells(mh['hall_seed'])
 check(initial==floor,'unexpected donor geometry')
 approach=set()
 if mid!=8034:
  paths=receipt('approaches')['maps'][k]
  for key,path in zip(['city','hall'] if mid==8006 else ['port'],paths['paths'],strict=True):
   points=mh[key];check(points[0]==path['anchor'] and points[-1]==path['stance'] and len(points)==path['steps']+1,'approach')
   check(all(abs(x-a1)+abs(y-b1)==1 for (x,y),(a1,b1) in zip(points,points[1:])),'jump')
   approach.update(cells(points))
  check(len(approach-floor)==paths['added'],'approach drift')
 floor|=approach
 road=g['road'][k]; specroad=receipt('transit')['routes'][k]
 extension=cells(road['cells'])
 check(not extension&floor and len(extension)==specroad['added'] and road['edge_markers']==specroad['edges'],'road edges')
 floor|=extension
 distance=flood(floor,tuple(specroad['start']))[tuple(specroad['end'])]
 check(distance==specroad['length']==road['steps'],('road length',mid,distance))
 if mid==8006:
  added=(court|{(86,19),(86,20)})-floor
  check(not floor&sector and len(court)==receipt('gym')['court_cells']==18 and len(added)==receipt('gym')['added_cells']==19,'court changed')
  floor|=added
  check(set(flood(floor,(37,40)))==court and (87,10) in flood(floor,(86,20)) and (86,20) not in flood(floor,(33,42)),'unwanted connection')
 for x,y in floor-initial:
  n=x+y*W
  check(0<x<W-1 and 0<y<H-1 and data[n::W*H]==[384,0,0],('occupied',mid,x,y))
  data[n]=385
 a['@data']=RubyData('Table',struct.pack('<5I',3,W,H,3,len(data))+struct.pack('<%dH'%len(data),*data))
 geometry[k]=dict(slot=a['@tileset_id'],grid=[W,H],pages=len(boxes),initial=len(initial),approach=len(approach-initial),road=len(extension),steps=distance,floor=len(floor),pixels=True)
 maps[mid]=m;floors[mid]=floor
templates=loads(read('Data/Map8003.rxdata')).attrs['@events']
events={}
def put(mid,pos,title,script=None,sprite='',guard=None,warp=None):
 es=maps[mid].attrs['@events']; eid=len(es)+1
 e=deepcopy(templates[3 if sprite else 1]);page=e.attrs['@pages'][0];t=page.attrs
 check(len(e.attrs['@pages'])==1 and not any(v for a,v in t['@condition'].attrs.items() if a.endswith('_valid')),'page')
 check(not t['@through'] and t['@trigger']==0,'interaction')
 t['@graphic'].attrs['@character_name']=sprite.encode()
 entries=[]
 if guard:entries+=[(111,0,[12,guard.encode()]),(201,1,[0,*warp,0])]
 if script:
  if guard:entries.append((411,0,[]))
  entries.append((355,int(bool(guard)),[script.encode()]))
 if guard:entries.append((412,0,[]))
 t['@list']=[command(*r) for r in entries+[(0,0,[])]]
 e.attrs.update({'@x':pos[0],'@y':pos[1],'@id':eid,'@name':('Paldea: '+title+' [QA]').encode()})
 check(pos not in {(v.attrs['@x'],v.attrs['@y']) for v in es.values()},'overlap')
 es[eid]=e
 events[f'{mid}/{eid}']=[pos,title,guard,warp,script]
 return eid
for mid,rows in figures['SPECS'].items():
 for phase,stance,pos,label,sprite in rows:
  a=actors[phase];check(a['mapid']==mid and tuple(a['pos'])==pos and tuple(a['stance'])==stance,'market role')
  opts={}
  if phase=='desk':opts=dict(guard='PaldeaCascarrafaKofu.lobby?(@event_id,get_character(0))',warp=(8006,86,20,8))
  check(put(mid,pos,label,f'PaldeaKofuMarket.run(@event_id,get_character(0),:{phase})',sprite,**opts)==a['event'],'actor id')
EDGE=ast.literal_eval(links.split('EDGES=')[1].split('def stage')[0].replace('CITY','8006').replace('PORT','8007').replace('ASADO','8034').strip())
for edge,mid,stance,pos,dest,land,face,title in EDGE:
 check(list(pos) in g['road'][str(mid)]['edge_markers'] and pos not in floors[mid],'portal')
 eid=put(mid,pos,title,guard=f'PaldeaKofuTransit.guard?(@event_id,get_character(0),:{edge})',warp=(dest,*land,face))
 check(edges[edge]==dict(from_map=mid,stance=list(stance),event=eid,to_map=dest,landing=list(land)),'transfer receipt')
 check(any((d,l,m,s)==(mid,stance,dest,land) for _,m,s,_,d,l,_,_ in EDGE),'reverse gate')
for pos,title,method,dest in [((86,21),'Exit Cascarrafa reception','leave_lobby',(86,20,33,42,4)),((87,9),"Reception escort to Kofu's court",'court',(87,10,37,40,6)),((37,41),"Exit Kofu's court",'leave_court',(37,40,87,10,2))]:
 put(8006,pos,title,sprite='PaldeaQACascarrafaDesk' if method=='court' else '',guard=f'PaldeaCascarrafaKofu.{method}?(@event_id,get_character(0))',warp=(8006,*dest[2:]))
put(8006,(40,38),'Kofu at the Cascarrafa battle court','PaldeaCascarrafaKofu.match(@event_id,get_character(0))','PaldeaQAKofuHost')
for mid,m in maps.items():
 live=floors[mid]-{(e.attrs['@x'],e.attrs['@y']) for e in m.attrs['@events'].values()}
 for origin,dests in {8006:[((1,39),[(33,42)]),((86,20),[(87,10)]),((37,40),[(40,39)])],8007:[((52,16),[(29,40),(31,40),(33,40)])],8034:[((1,22),[(80,31)])]}[mid]:
  dist=flood(live,origin)
  check(all(t in dist for t in dests),'blocked return')
  geometry[str(mid)].setdefault('paths',[]).append([origin,[[d,dist[d]] for d in dests]])
 blob=serialize(m,EVENT_CLASSES);check(loads(blob)==m,'map roundtrip');add(f'Data/Map{mid}.rxdata',blob)
files[I]=serialize(index);files[T]=serialize(slots)
check(loads(files[I])==index and loads(files[T])==slots and slots[:oldslots]==loads(read(T)),'table roundtrip')
check({k:v for k,v in index.items() if k not in IDS}==loads(read(I)),'other maps')
def extend(s):
 row,=re.findall(r'(module BlueWindowsPaldeaPrologue\n  IDS = )(\[[0-9, ]+\])(\.freeze)',s)
 old=json.loads(row[1])
 check(old==sorted(i for i in loads(read(I)) if 8000<=i<9000) and len(old)==23,'id list')
 s=one(s,''.join(row),row[0]+json.dumps(sorted(old+list(IDS)))+row[2])
 marker='BLUE_PALDEA_RASTER_PLAN={'
 return one(s,marker,marker+'\n'+'\n'.join(lines)+'\n')
files[P]=extend(read(P).decode('utf8')).encode()
files[C]=replace_comp(read(C),b'RegionStart.rb',extend)
market=one(market,'answer=TrainerBattle.start_core(trainer)','answer=MapIDKofuScore.playing(8007) { TrainerBattle.start_core(trainer) }')
leader=one(leader,'with_water_foe(water_foe) { TrainerBattle.start_core(trainer) }','with_water_foe(water_foe) { MapIDKofuScore.playing(8006) { TrainerBattle.start_core(trainer) } }')
add('Data/MapIDKofu.rb','\n'.join([auction,market,transit,leader,Path(__file__).with_name('windows.rb').read_text(encoding='utf8')]).encode())
files[R]=(one(one(read(R).decode(),pre[I],sha(files[I])),'(expansion ? 1025 : 1015)','(expansion ? 1028 : 1015)').rstrip()+'\nload "Data/MapIDKofu.rb"\n').encode()
for rel in [U,V]:
 proof=json.loads(read(rel))
 check(all(sha(read(k))==v for k,v in proof.items()),'receipt before')
 check(set(files)&set(proof)==({T} if rel==U else set()),'receipt collision')
 if rel==U:
  proof[T]=sha(files[T]);files[U]=json.dumps(proof,sort_keys=True,separators=(',',':')).encode()
files[S]=replace_comp(read(S),b'Main',lambda b:one(b,pre[U].encode().hex(),sha(files[U]).encode().hex()))
plan={}
for k,raw in files.items():
 dst=D/'overlay'/k;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(raw)
 plan[k]={'before':pre.get(k),'after':sha(raw)}
check(set(k for k in plan if (c/k).exists())=={I,T,C,P,S,R,U},'overwrites')
(D/'plan.json').write_text(json.dumps(dict(files=plan,sources=sources,maps=geometry,events=events,court_min_samples=score,court_cells=18,added_gym=19,gameplay=False),indent=2),encoding='utf8')
print('STAGED',len(plan),geometry,score)
