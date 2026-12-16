"""Transactional Kofu overlay. Target is fixed to the disposable Windows witness only."""
from pathlib import Path
import sys,os,json,hashlib,shutil,zlib,subprocess
from server.ruby_marshal import loads
D=Path(os.environ["MAPID_WORK"]).resolve(strict=True)/"dot-kofu-windows-static-20261215"
h=D.parent/'dot-windows-campaign-witness-20261215'
c=h/'candidate'
backup=h/'prior-kofu-mount'
receipt=h/'kofu-mount-receipt.json'
def check(v,why):
 if not v:raise ValueError(why)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def dig(path):return sha(path.read_bytes()) if path.is_file() else None
def store(path,value):
 path.parent.mkdir(exist_ok=True,parents=True)
 tmp=path.with_name(path.name+'.kofu-pending')
 with tmp.open('xb') as f:f.write(value)
 os.replace(tmp,path)
plan=json.loads((D/'plan.json').read_bytes())
files=plan['files']
check(c.resolve()==c and c.parent==h and c.is_dir() and c.name=='candidate','wrong target')
for name,v in files.items():
 check((c/name).resolve()==c/name and (c/name).is_relative_to(c) and not (c/name).is_symlink() and
       name.startswith(('Data/','Plugins/ZZZZ Blue Story and Presentation/','Graphics/')) and
       '..' not in name and name.endswith(('.rb','.rxdata','.json','.png')),'unsafe path')
 check(dig(D/'overlay'/name)==v['after'],name)
check(len(files)==99 and sum(v['before'] is not None for v in files.values())==7,'delta size')
from scripts.mapid_windows.audit_regional_candidate import audit
def proofs(base,prior):
 def read(key):return (base/key).read_bytes()
 def old(key):return (prior/key).read_bytes()
 for k,v in files.items():
  check(sha(read(k))==v['after'] and dig(prior/k)==v['before'],k)
 I='Data/MapInfos.rxdata';T='Data/Tilesets.rxdata'
 before=loads(old(I));after=loads(read(I))
 check(set(after)-set(before)=={8006,8007,8034} and all(after[k]==v for k,v in before.items()),'index')
 tiles=loads(read(T));original=loads(old(T))
 check(len(original)==263 and tiles[:263]==original and len(tiles)==266,'palette isolation')
 for id,n in ((8006,263),(8007,264),(8034,265)):
  obj=loads(read(f'Data/Map{id}.rxdata')).attrs
  check(obj['@tileset_id']==n and tiles[n].attrs['@id']==n and tiles[n].attrs['@tileset_name']==f'PaldeaApprovedGeometry{id}'.encode(),'tileset binding')
  check(not obj['@encounter_list'] and not obj['@autoplay_bgm'] and not obj['@bgm'].attrs['@name'],'unverified field cue')
  for eid,event in obj['@events'].items():
   pos,title,guard,warp,script=plan['events'][f'{id}/{eid}']
   a=event.attrs
   check(eid==a['@id'] and [a['@x'],a['@y']]==pos and a['@name']==f'Paldea: {title} [QA]'.encode(),'event ownership')
   page,=a['@pages'];pg=page.attrs
   check(pg['@trigger']==0 and not pg['@through'],'event trigger')
   act=[(n.attrs['@code'],n.attrs['@indent'],n.attrs['@parameters']) for n in pg['@list']]
   if guard:
    check(act[:2]==[(111,0,[12,guard.encode()]),(201,1,[0,*warp,0])] and act[-2:]==[(412,0,[]),(0,0,[])],'unguarded warp')
    if script:check(act[2:-2]==[(411,0,[]),(355,1,[script.encode()])],'wallet fallback')
    else:check(len(act)==4,'unexpected gate action')
   else:check(act==[(355,0,[script.encode()]),(0,0,[])],'script mismatch')
   name=pg['@graphic'].attrs['@character_name'].decode()
   if name:check((base/'Graphics/Characters'/(name+'.png')).is_file(),name)
 U='Data/blue-windows-unova-native-receipt.json'
 check(json.loads(read(U))==dict(json.loads(old(U)),**{T:sha(read(T))}),'Unova reseal')
 def main(blob):return next(zlib.decompress(v) for _,k,v in loads(blob)if k==b'Main')
 oldmain=main(old('Data/Scripts.rxdata'));newmain=main(read('Data/Scripts.rxdata'))
 check(oldmain.replace(sha(old(U)).encode().hex().encode(),sha(read(U)).encode().hex().encode())==newmain,'boot edits')
 check(oldmain!=newmain,'unchanged boot seal')
 check(read('Data/MapIDRegional.rb').count(b'load "Data/MapIDKofu.rb"')==1,'load')
 plugins=loads(read('Data/PluginScripts.rxdata'))
 text=b'\n'.join(zlib.decompress(row[-1]) for plugin in plugins for row in plugin[2])
 for key in (b'pbRegisterEnemySpecialAction',b'pbRegisteredTerastallize?',b'pbCanTerastallize?',b'pbRegisterTerastallize',b'pbUnregisterTerastallize'):
  check(b'def '+key in text,key)
 check(sha(read('Data/MapIDRegionMusic.rb'))=='cdac7779b4e26c8522976439b5d970d9570d60858ae38289c5597c1a7c2835af','music owner')
def restore(target,saved,keys):
 for k in keys:
  check(dig(target/k) in (files[k]['before'],files[k]['after']) and dig(saved/k)==files[k]['before'],'rollback conflict '+k)
 for k in reversed(keys):
  path=target/k
  if files[k]['before'] is None:
   if path.is_file():path.unlink()
  else:store(path,(saved/k).read_bytes())
 check(all(dig(target/k)==files[k]['before'] for k in keys),'rollback check')
def mount(target,saved):
 check(not saved.exists(),'existing backup')
 check(all(dig(target/k)==v['before'] for k,v in files.items()),'preimage')
 saved.mkdir(parents=True)
 for k,v in files.items():
  if v['before']:
   dest=saved/k
   dest.parent.mkdir(parents=True,exist_ok=True)
   shutil.copy2(target/k,dest)
   check(dig(dest)==v['before'],k)
 shutil.copy2(D/'plan.json',saved/'plan.json')
 touched=[]
 try:
  for k in sorted(files,key=lambda x:(x=='Data/Scripts.rxdata',files[x]['before'] is not None)):
   check(dig(target/k)==files[k]['before'],'racing owner '+k)
   store(target/k,(D/'overlay'/k).read_bytes());touched.append(k)
  proofs(target,saved)
  if target==c:
   after=audit(c)
   check(after['indexed']==1028 and after['verified_receipts']==2 and after['counts'][8]==26,'after audit')
   result=subprocess.run([sys.executable,'-B',str(Path(__file__).with_name('test.py')),'mounted'],capture_output=True,text=True)
   check(result.returncode==0 and 'KOFU_WINDOWS_STATIC_OK' in result.stdout,(result.stdout,result.stderr))
   pre=json.loads((D/'before.json').read_text(encoding='utf-8-sig'))
   check(pre['indexed']==1025 and pre['verified_receipts']==2,'baseline')
   evidence=dict(plan,audit_before=pre,audit_after=after,static_checks={'auction':21,'gym':28,'windows':40,'ruby_compilation':4},rollback_rehearsed=True,backup=str(backup),external_link=False,game_executed=False)
   store(receipt,json.dumps(evidence,ensure_ascii=False,indent=2).encode())
   print('MOUNTED KOFU',after)
 except BaseException:
  restore(target,saved,touched)
  raise
if __name__=='__main__':
 mode=sys.argv[1]
 if mode=='rehearse':
  rehearsal=D/'rollback-verification'
  rehearsal.mkdir()
  for k,v in files.items():
   if v['before']:
    (rehearsal/k).parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(c/k,rehearsal/k)
  shutil.copy2(c/'Data/MapIDRegionMusic.rb',rehearsal/'Data/MapIDRegionMusic.rb')
  saved=D/'sandbox-before'
  mount(rehearsal,saved)
  restore(rehearsal,saved,list(files))
  print('ROLLBACK VERIFIED',len(files))
  (D/'rollback-ok.txt').write_text(sha((D/'plan.json').read_bytes()))
 elif mode=='mount':
  check(not receipt.exists() and (D/'rollback-ok.txt').read_text()==sha((D/'plan.json').read_bytes()),'untested')
  mount(c,backup)
 elif mode=='rollback':
  check((backup/'plan.json').read_bytes()==(D/'plan.json').read_bytes(),'different package')
  check(all(dig(c/k)==v['after'] for k,v in files.items()),'later change')
  restore(c,backup,list(files))
  print('ROLLBACK',audit(c))
 else:raise ValueError(mode)
