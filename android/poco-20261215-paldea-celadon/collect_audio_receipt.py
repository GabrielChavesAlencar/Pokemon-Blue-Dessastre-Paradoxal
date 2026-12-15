# Usage: python collect_audio_receipt.py ADB ANDROID_CANONICAL_GAME_ROOT manifest.json AudioReceipt.tsv
# Reads only the signed Paldea BGM files on one USB device; writes a new local receipt.
from pathlib import Path
import json,math,hashlib,sys,subprocess,shlex,struct,re,datetime as dt
a,t,manifest,destination=sys.argv[1:];q=shlex.quote
s=subprocess.check_output([a,'-d','get-serialno'],timeout=8).decode().strip()
assert re.fullmatch(r'[A-Za-z0-9._-]+',s)
def raw(*p):return subprocess.check_output([a,'-s',s,*p],timeout=45)
def shell(st):return raw('shell',st).decode()
assert t.startswith('/storage/emulated/0/') and not re.search(r'[\x00-\x1f\x7f]',t)
assert shell('realpath '+q(t)).strip()==t
req=json.loads(Path(manifest).read_text())['required_applied_bgm_sha256']
ts=[3,4,7,9,10,11,15,19,21,26,27,28,32,39,40]
files={n:f'Audio/BGM/Blue_Paldea_SV_{n:03}.ogg' for n in ts}
for f in files.values(): assert re.fullmatch(r'[0-9a-f]{64}',req[f])
def stamps(st,epoch):
 r=re.fullmatch(r'(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\.(\d{9}) ([+-]\d{4})',st)
 assert r,(st,epoch)
 assert int(dt.datetime.strptime(r[1]+' '+r[3],'%Y-%m-%d %H:%M:%S %z').timestamp())==int(epoch)
 return epoch+'.'+r[2]
def observe():
 cond=' && '.join('test ! -L '+q(n) for n in files.values())
 row=shell('cd '+q(t)+' && test ! -L Audio && test ! -L Audio/BGM && '+cond+" && stat -c '%s|%y|%z|%Y|%Z' "+' '.join(q(n) for n in files.values())).splitlines()
 assert len(row)==len(ts),row
 dd=[]; plan=[];info={}
 for n,line in zip(ts,row):
  size,my,cy,me,ce=line.strip().split('|'); L=int(size)
  assert 5<=L<=100_000_000
  info[n]=(size,stamps(my,me),stamps(cy,ce))
  for i in dict.fromkeys((0,max(L//2-512,0),max(L-1024,0))):
   k=min(L-i,1024);plan.append((n,i,k))
   dd.append("dd if="+q(files[n])+" iflag=skip_bytes,count_bytes bs=4096 skip="+str(i)+" count="+str(k)+" status=none")
 dev=raw('exec-out','cd '+q(t)+' && '+' && '.join(dd))
 assert len(dev)==sum(k for _,_,k in plan),(len(dev),plan)
 samples={n:hashlib.sha256(b'PALDEA_AUDIO_SAMPLE_V1\x00') for n in ts}
 offset=0
 for n,i,k in plan:
  dat=dev[offset:offset+k];offset+=k
  samples[n].update(struct.pack('>II',i,k)+dat)
 return {n:(*info[n],samples[n].hexdigest()) for n in ts}
b=observe()
ans=shell('cd '+q(t)+' && sha256sum '+' '.join(q(n) for n in files.values())).splitlines()
actual={n:h for h,n in (x.split(maxsplit=1) for x in ans)}
assert len(actual)==15 and all(actual[files[n]]==req[files[n]] for n in ts),actual
assert b==observe()
rec='PALDEA_AUDIO_RECEIPT_V1\t'+t+'\n'+''.join(f'{n:03d}\t'+actual[files[n]]+'\t'+'\t'.join(b[n])+'\n' for n in ts)
with Path(destination).open('xb') as f: f.write(rec.encode('ascii'))
print(hashlib.sha256(rec.encode('ascii')).hexdigest())
