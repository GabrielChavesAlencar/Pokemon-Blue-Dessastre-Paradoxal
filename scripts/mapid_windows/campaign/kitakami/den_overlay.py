"""Emit a staged, append-only Windows Kitakami Den overlay from the signed walking proof."""
from pathlib import Path
from copy import deepcopy
import hashlib,io,json,re,struct,zipfile
from PIL import Image
from server.ruby_marshal import RubyData,RubyObject
from scripts.mapid_windows.celadon_windows import loads,serialize,replace_comp
from scripts.mapid_windows.poco_kanto_west_stage import EVENT_CLASSES

import os
w=Path(os.environ["MAPID_WORK"]).resolve(strict=True)
qa=w/"dot-windows-campaign-witness-20261215"
base=qa/"candidate"
src=w/"22d48a9d/qa/paldea_campaign"
geo=w/"dot-kitakami-den-geometry-20261215/routes-verified.json"
out=w/"dot-kitakami-den-overlay-20261215"
assert not out.exists()
zpath=w/"kitakami-den-approved-art-input-20261215.zip"
before=json.loads((qa/'east-mount-receipt.json').read_text())
g=json.loads(geo.read_text())
def sha(b):return hashlib.sha256(b).hexdigest()
def check(p,why):
 if not p:raise ValueError(why)
def read(key):return (base/key).read_bytes()
for key,stamp in before.items():check(sha(read(key))==stamp['after'],key)
I,T,P,C='Data/MapInfos.rxdata','Data/Tilesets.rxdata','Plugins/ZZZZ Blue Story and Presentation/RegionStart.rb','Data/PluginScripts.rxdata'
ip,tp=read(I),read(T)
idx,tiles=loads(ip),loads(tp)
check(len(idx)==1020 and sha(ip)==g["candidate_index_sha"],"Candidate cohort changed")
for mid in (8076,8078):
 check(mid not in idx and not (base/f"Data/Map{mid}.rxdata").exists(),"MapID already mounted")
 check(not any(t and t.attrs.get("@tileset_name")==f"PaldeaApprovedGeometry{mid}".encode() for t in tiles),"Tileset name owned")
for m in (8073,8076,8078):check(g["maps"][str(m)]["added"]=={8073:12,8076:103,8078:3}[m],"Signed dry-count drift")
hallblob=read("Data/Map8073.rxdata")
check(sha(hallblob)==g["hall_preimage_sha"],"Signed Hall changed")
hall=loads(hallblob); previous=deepcopy(hall.attrs["@events"])
check(set(previous)=={1,2},"Unexpected existing Hall actors")
mn={8073:hall,8076:deepcopy(hall),8078:deepcopy(hall)}
tiles_out=list(tiles); idx_out=dict(idx); files={}; raster={}
for mid in (8076,8078):
 a=mn[mid].attrs
 a["@tileset_id"]=len(tiles_out)
 a["@events"]={}
 a["@encounter_list"]=[]
 for k in ('bgm','bgs'):
  a["@autoplay_"+k]=False
  a["@"+k].attrs["@name"]=b""
 role=deepcopy(tiles[hall.attrs["@tileset_id"]]); key=f"PaldeaApprovedGeometry{mid}".encode()
 role.attrs.update({"@id":a["@tileset_id"],"@name":key,"@tileset_name":key})
 tiles_out.append(role)
 files[f"Graphics/Tilesets/{key.decode()}.png"]=read("Graphics/Tilesets/PaldeaApprovedGeometry8073.png")
 name="Oni Mountain [QA]" if mid==8076 else "Dreaded Den [QA]"
 idx_out[mid]=RubyObject("RPG::MapInfo",{"@name":name.encode(),"@order":max(v.attrs["@order"] for v in idx_out.values())+1,
  "@parent_id":0,"@expanded":False,"@scroll_x":0,"@scroll_y":0})

with zipfile.ZipFile(zpath) as z:
 for mid in (8073,8076,8078):
  entry=g["art"][str(mid)]; raw=z.read(entry["part"]+'.png');check(sha(raw)==entry['sha256'],("art",mid))
  art=Image.open(io.BytesIO(raw)).convert("RGBA")
  rec=g["maps"][str(mid)]
  x,y=rec["dimensions"];check(art.size==(x*32,y*32),"Raster no longer matches the map")
  floor={tuple(c) for c in rec["resulting_floor"]}
  cells=[385 if (i,j) in floor else 384 for j in range(y) for i in range(x)]+[0]*(2*x*y)
  mn[mid].attrs.update({"@width":x,"@height":y,
                    "@data": RubyData("Table",struct.pack("<5I",3,x,y,3,len(cells))+struct.pack(f"<{len(cells)}H",*cells))})
  if mid==8073:continue
  boxes=[]
  for yy in range(0,art.height,512):
   for xx in range(0,art.width,512):
    b=[xx,yy,min(xx+512,art.width),min(yy+512,art.height)]
    with io.BytesIO() as buf:
     art.crop(tuple(b)).save(buf,format="PNG")
     files[f"Graphics/Pictures/PaldeaApproved{mid}/{len(boxes):03}.png"]=buf.getvalue()
    boxes.append(b)
  raster[mid]=[x,y,boxes]

def cmd(code,indent,params):
 return RubyObject("RPG::EventCommand",{"@code":code,"@indent":indent,"@parameters":params})
records={}
for kind,rec in sorted(g["bindings"].items(),key=lambda row: (row[1]["mapid"],row[1]["id"])):
 mid=rec["mapid"]; a=mn[mid].attrs
 eid=max(a["@events"],default=0)+1
 # Donor identities: Ruby guards use the loaded event object, not a map guessed from the player.
 check(rec["id"]==eid,("unexpected event ID",kind,eid))
 v=deepcopy(previous[2 if kind=="kieran" else 1])
 page=deepcopy(v.attrs["@pages"][0]);page.attrs["@trigger"]=0;page.attrs["@through"]=False
 page.attrs["@graphic"].attrs["@character_name"]=b"PaldeaQAKieran" if kind=="kieran" else b""
 if rec["landing"]:
  dest,x,y,face=rec["landing"]; gcall=f"PaldeaKitakamiDen.on_pass?(@event_id,get_character(0),:{kind})"
  page.attrs["@list"]=[cmd(111,0,[12,gcall.encode()]),cmd(201,1,[0,dest,x,y,face,0]),cmd(412,0,[]),cmd(0,0,[])]
 else:
  call=f"PaldeaKitakamiDen.on_{kind}(@event_id,get_character(0))".encode()
  page.attrs["@list"]=[cmd(355,0,[call]),cmd(0,0,[])]
 x,y=rec["at"]
 v.attrs.update({"@id":eid,"@x":x,"@y":y,"@name":rec["label"].encode(),"@pages":[page]})
 a["@events"][eid]=v
 records[kind]=[mid,rec['stance'],rec['label']]
check(all(hall.attrs["@events"][k]==v for k,v in previous.items()),"Changed Hall return or second sign")
check(len(hall.attrs["@events"])==3,"Unexpected Hall event count")
for mid,m in mn.items():
 b=serialize(m,EVENT_CLASSES)
 check(loads(b)==m,("Marshal round trip",mid))
 files[f"Data/Map{mid}.rxdata"]=b
files[I],files[T]=serialize(idx_out),serialize(tiles_out)
new_index=loads(files[I]);new_roles=loads(files[T])
check(set(new_index)-set(idx)=={8076,8078} and all(new_index[k]==idx[k] for k in idx),"Index migration changed existing IDs")
check(len(new_roles)==len(tiles)+2 and new_roles[:len(tiles)]==tiles,"Touched old tileset roles")
def one(s,a,b):
 check(s.count(a)==1,("unexpected bootstrap pattern",a))
 return s.replace(a,b)
def extend(source):
 match=r"(module BlueWindowsPaldeaPrologue\n  IDS = )(\[[0-9, ]+\])(\.freeze)"
 m,=re.findall(match,source)
 old=json.loads(m[1]);check(old==sorted(old) and len(old)==18 and not ({8076,8078}&set(old)),"Unreviewed Paldea provider")
 source=one(source,''.join(m),m[0]+','.join(map(str,sorted(old+[8076,8078]))).join(('[',']'))+m[2])
 marker="BLUE_PALDEA_RASTER_PLAN={"
 lines="\n".join(f"{k}=>{json.dumps(v)}," for k,v in sorted(raster.items()))
 return one(source,marker,marker+"\n"+lines)
files[P]=extend(read(P).decode("utf-8")).encode("utf-8")
files[C]=replace_comp(read(C),b"RegionStart.rb",extend)
k="Data/MapIDSchoolTrip.rb";old=read(k);origin=(src/"paldea_kitakami_den.rb").read_bytes()
check(b"module PaldeaKitakamiDen\n" not in old and b"def self.trainer_battle(_profile,roster,version:0,prompt:nil)" in old,"Wrong prerequisite")
table="BLUE_PALDEA_KITAKAMI_DEN={\n"+",\n".join(f"{k}:[{m},{json.dumps(p)}.freeze,{json.dumps(l)}.freeze].freeze"
    for k,(m,p,l) in sorted(records.items()))+"\n}.freeze\n"
files[k]=old.rstrip()+b"\n\n"+table.encode()+origin
k="Data/MapIDRegional.rb";s=read(k).decode("utf8")
s=one(s,sha(ip),sha(files[I]))
s=one(s,"(expansion ? 1020 : 1015)","(expansion ? 1022 : 1015)")
s=one(s,"[8063,8064,8065,8073,8074,8075].include?","[8063,8064,8065,8073,8074,8075,8076,8078].include?")
files[k]=s.encode()
k="Data/blue-windows-unova-native-receipt.json";before_receipt=read(k);r=json.loads(before_receipt)
check(all(sha(read(n))==h for n,h in r.items()),"An Unova preimage drifted")
check(set(files)&set(r)=={T},"Non-tileset overlap with Unova")
r[T]=sha(files[T]);files[k]=json.dumps(r,sort_keys=True,separators=(",",":")).encode()
old_seal=sha(before_receipt).encode().hex();new_seal=sha(files[k]).encode().hex()
key="Data/Scripts.rxdata"
def reseal(c):
 check(c.count('"UnovaNativeLateInit.rb"')==1,"Unexpected Windows boot")
 return one(c,old_seal,new_seal)
files[key]=replace_comp(read(key),b"Main",reseal)
p="Data/blue-windows-poco-preview-receipt.json"
check(not (set(files)&set(json.loads(read(p)))),"Preview receipt overlap")
out.mkdir()
plan={}
for n,b in files.items():
 target=out/"overlay"/n;target.parent.mkdir(parents=True,exist_ok=True)
 with target.open('xb') as f:f.write(b)
 was=sha(read(n)) if (base/n).is_file() else None
 plan[n]={"before":was,"after":sha(b)}
meta={"source_commit":"22d48a9d8f0e91f06ec96a52da510a208d7b4b98",
      "approved_art_commit":"e0634cace8f5f201a2d0552fda00ac2b610820cf","registered":[8073,8076,8078],
      "new_ids":[8076,8078],"files":plan,"geo_sha256":sha(geo.read_bytes()),"engine_tested":False,
      "candidate_changed":False,"festivals_enabled":False}
(out/"overlay-receipt.json").write_text(json.dumps(meta,sort_keys=True,indent=2)+"\n")
print("DEN_SIX_EVENTS_TWO_MAPS_STAGED_ONLY",len(plan))
