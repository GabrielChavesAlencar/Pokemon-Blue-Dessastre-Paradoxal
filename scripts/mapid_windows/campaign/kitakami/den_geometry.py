"""Compute only signed Dreaded Den walking cells from the reviewed art and Hall preimage."""
import ast,heapq,hashlib,json,struct,io,zipfile
from collections import deque
from pathlib import Path
from PIL import Image
from scripts.mapid_windows.celadon_windows import loads

import os
root=Path(os.environ["MAPID_WORK"]).resolve(strict=True)
src=root/"22d48a9d/qa/paldea_campaign/stage_approved_kitakami_den.py"
qa=root/"dot-windows-campaign-witness-20261215"
current=qa/"candidate"
inp=root/"kitakami-den-approved-art-input-20261215.zip"
out=root/"dot-kitakami-den-geometry-20261215"
assert (qa.parent/"dot-kitamaki-east-native-r2-20261215/witness.txt").read_text().strip().endswith("DOT_KITAKAMI_EAST_NATIVE_MAPS_OK_NO_SAVE")

def sha(raw):return hashlib.sha256(raw).hexdigest()
def need(x,msg):
 if not x:raise ValueError(msg)
def connected(available,start):
 if start not in available:return set()
 done={start};q=deque([start])
 while q:
  x,y=q.popleft()
  for p in [(x-1,y),(x+1,y),(x,y-1),(x,y+1)]:
   if p in available and p not in done:done.add(p);q.append(p)
 return done
def shade(lo,hi,rg,gb):
 return {(r,r-d,r-d-e) for r in range(lo,hi+1) for d in range(rg[0],rg[1]+1)
         for e in range(gb[0],gb[1]+1) if 0<=r-d<=255 and 0<=r-d-e<=255}
module=ast.parse(src.read_text(encoding='utf8'))
# Evaluate only the known literal definitions and palette constructor from the reviewed recipe.
want={'EARTH','COURT','TRAIL','CAVERN','SITES','ACTORS'}
namespace={'HALL':8073,'MOUNTAIN':8076,'DEN':8078,'shade':shade}
def constant(n):
 if isinstance(n,ast.Constant):return n.value
 if isinstance(n,ast.Tuple):return tuple(map(constant,n.elts))
 if isinstance(n,ast.Set):return set(map(constant,n.elts))
 if isinstance(n,ast.Dict):return {constant(k):constant(v) for k,v in zip(n.keys,n.values)}
 if isinstance(n,ast.Name) and n.id in namespace:return namespace[n.id]
 if isinstance(n,ast.BinOp) and isinstance(n.op,ast.BitOr):return constant(n.left)|constant(n.right)
 if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='shade' and not n.keywords:return shade(*map(constant,n.args))
 raise ValueError(type(n).__name__)
for node in module.body:
 if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name) and node.targets[0].id in want:
  namespace[node.targets[0].id]=constant(node.value)
need(want<=set(namespace),"Missing signed geometry roles")
sites,actors,trail=[namespace[n] for n in ('SITES','ACTORS','TRAIL')]
with zipfile.ZipFile(inp) as z, zipfile.ZipFile(root/'paldea/16922757498.zip') as donors:
 expected={
  8073:('hall','cb7bcf8d4ce3bf96dc638df2532ba7dc319684f014561b9653b0d03c0a1e542e'),
  8076:('mountain','ee03061ea284ce48242fa523264769856d3ffacfd7421b2a65c41ca3c2be7175'),
  8078:('den','c23c743bffcf913f7753946f22fa2aa9f8ad37f635d3becfdfd6baaaa857fc63'),
 }
 art={}
 for mid,(name,pin) in expected.items():
  raw=z.read(name+'.png');need(sha(raw)==pin,"Wrong signed artwork")
  art[mid]=Image.open(io.BytesIO(raw)).convert('RGB')
 place='paldea-kitakami-den/kitakami-first-den-source.json'
 raw=donors.read(place)
 receipt=json.loads(raw)
need(not receipt["engine_tested"] and not receipt["festival_unlocked_by_cave_visit"],"Unexpected source receipt")
need(set(receipt['events'])==set(actors),"Wrong six bindings")
def samples(im,xy):
 x,y=xy
 return [im.getpixel((32*x+a,32*y+b)) for a in range(6,27,4) for b in range(6,27,4)]
def seed(mid,rect,palette,minimum,anchor,goal,count):
 l,r,t,b=rect
 im=art[mid]
 opts={(x,y) for x in range(l,r+1) for y in range(t,b+1) if sum(c in palette for c in samples(im,(x,y)))>=minimum}
 floor=connected(opts,anchor)
 need(len(floor)==count and goal in floor,(mid,"seed",len(floor),count))
 return floor
seeds={8076:seed(8076,(50,64,48,54),{(210,193,161),(241,234,213),(234,224,199),(220,206,177)},28,(50,48),(63,48),90),
       8078:seed(8078,(8,12,7,10),shade(65,128,(10,18),(17,32)),27,(9,7),(12,10),20)}
h,m=art[8073],art[8076]
points=[(x,y) for x in range(13,h.width,32) for y in range(19,h.height,32) if x+104*32<m.width and y+71*32<m.height]
matched=sum(h.getpixel((x,y))==m.getpixel((x+104*32,y+71*32)) for x,y in points)
need([matched,len(points)]==receipt['alignment'],("Hall/Mountain alignment",matched,len(points)))
need(samples(m,(95,48)).count((44,42,49))>=16 and sum(c in trail for c in samples(m,(95,49)))>=26,"Cave frontage mismatch")
def route(can,start,end,preferred):
 need(start in can and end in can,("unsigned route anchor",start,end))
 best={start:0}; parent={start:None};q=[(0,start)]
 while q:
  c,p=heapq.heappop(q)
  if c!=best[p]:continue
  if p==end:
   path=set()
   while p is not None:path.add(p);p=parent[p]
   return path
  for x,y in ((p[0]-1,p[1]),(p[0]+1,p[1]),(p[0],p[1]-1),(p[0],p[1]+1)):
   pair=x,y;new=c+(1 if pair in preferred else 4)
   if pair in can and new<best.get(pair,10**9):best[pair]=new;parent[pair]=p;heapq.heappush(q,(new,pair))
 raise ValueError(("no signed path",start,end))
hall_raw=(current/'Data/Map8073.rxdata').read_bytes()
mount_receipt=json.loads((qa/'east-mount-receipt.json').read_text())
need(sha(hall_raw)==mount_receipt["Data/Map8073.rxdata"]["after"],"Existing Hall changed since native witness")
hall=loads(hall_raw).attrs
w,h=hall['@width'],hall['@height']
need((w,h)==(26,26),"Wrong Hall geometry")
rawgrid=hall['@data'].data
cells=struct.unpack_from(f'<{3*w*h}H',rawgrid,20)
need(set(cells[:w*h])<={384,385} and not any(cells[w*h:]),"Hall is not sealed floor")
seeds[8073]={(x,y) for y in range(h) for x in range(w) if cells[y*w+x]==385}
oldactors={}
for e in hall["@events"].values():oldactors[(e.attrs["@x"],e.attrs["@y"])]=e.attrs["@name"].decode()
need(len(oldactors)==2 and any("Second sign" in name for name in oldactors.values()),"Hall bindings drifted")
info=loads((current/'Data/MapInfos.rxdata').read_bytes())
need(len(info)==1020 and 8073 in info and 8076 not in info and 8078 not in info,"Candidate ID overlap")
final={};report={}
for mid,(rect,start,colors,cap) in sites.items():
 l,r,t,b=rect;im=art[mid]
 dimensions=(im.width//32,im.height//32)
 need(im.size==(dimensions[0]*32,dimensions[1]*32),"Non-native raster dimensions")
 used=set(oldactors) if mid==8073 else set()
 future={ev[1] for ev in actors.values() if ev[0]==mid}
 target={ev[2] for ev in actors.values() if ev[0]==mid}
 if mid==8076:target.add((63,48))
 if mid==8073:target|={(13,23),(7,9)}
 need(not future&used,"New actor overlaps old actor")
 dry={(x,y) for x in range(l,r+1) for y in range(t,b+1) if sum(c in colors for c in samples(im,(x,y)))>=28}
 preferred={p for p in dry if sum(v in trail for v in samples(im,p))>=28}
 old=seeds[mid];available=(dry|old)-future-used
 selected=set()
 for p in sorted(target):
  selected|=route(available,start,p,old|preferred|selected)
 actual=connected((old|selected)-used-future,start)
 added=selected-old
 need(target<=actual and 0<len(added)<=cap,(mid,"unverified route",len(added)))
 # Preserve every existing walkable tile; open only geometrically reviewed cells.
 final[mid]=actual; report[mid]=dict(dimensions=dimensions,old=len(old),added=len(added),
    resulting_floor=sorted(old|selected),new_floor=sorted(added),required_stances=sorted(target),
    prior_actors={str(k):v for k,v in oldactors.items()} if mid==8073 else {})
for key,(mid,at,stance,label,go) in actors.items():
 number=receipt['events'][key]
 need((number["mapid"],number["at"],number["stance"],number["landing"])==(mid,list(at),list(stance),list(go) if go else None),("event drift",key))
 if go:need(tuple(go[1:3]) in final[go[0]],("blocked reciprocal landing",key))
out.mkdir(exist_ok=False)
data=dict(art={mid: {'part':name,'sha256':pin} for mid,(name,pin) in expected.items()},
          manifest_sha=sha(raw),candidate_index_sha=sha((current/"Data/MapInfos.rxdata").read_bytes()),
          hall_preimage_sha=sha(hall_raw),aligned=[matched,len(points)],maps=report,bindings=receipt['events'],
          festival_open=False,engine_tested=False)
(out/'routes-verified.json').write_text(json.dumps(data,sort_keys=True,indent=2)+"\n",encoding='utf8')
print("SIGNED_DEN_TOPOLOGY",data['aligned'],[(mid,r["old"],r["added"]) for mid,r in report.items()],len(actors),"NO_MOUNT")
