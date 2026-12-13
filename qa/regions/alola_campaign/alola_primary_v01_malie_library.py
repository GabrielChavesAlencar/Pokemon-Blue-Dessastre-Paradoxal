"""Approved Malie library floors, attached to the real façade."""
from hashlib import sha256
import json
from alola_primary_v01_opening import add_new, command, connected, dry, ev, layout, masks, need
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

CITY,LIB=6006,6102
KEY="alola:usum:malie_library"
MOD="BlueAlolaV01MalieLibrary"
ART="eccd1e9c8ddfc4e4af502d3603de2b793d2a0b5086afd8eec33ed9f82f85c8b5"
ATLAS="4676b506cd3b59014056e99ed8517cc9116a28a8c15f0728a4a0a8eeabedc440"
SHAPE=(28,37)
DOOR,PLAZA=(20,10),(20,11)
LILLIE,LILLIE_STAND=(22,11),(22,12)
F1,F2=(13,15),(22,34)
STAIR_UP,STAIR_DOWN=(22,12),(22,35)
ACEROLA,READ=(14,30),(14,31)

def source(raw,reg):
    b=raw.replace(b"\r\n",b"\n")
    r=reg["maps"]
    need([k for k,v in r.items() if v["id"]==LIB]==[KEY] and r[KEY]["owner"]=="alola" and
         r[KEY]["state"]=="reserved" and str(LIB) not in reg["quarantine"] and sha256(b).hexdigest()==ART,
         "Malie Library ID or approval differs")
    j=json.loads(b);s=j["sectors"]
    need(j["number"]==14 and j["map_id"] is None and not j["functional_transfers"] and
         [v["size"] for v in s]==[[25,17],[28,17]] and all(v["atlas_sha256"]==ATLAS for v in s),
         "wrong Malie library floors")
    return s

def composite(s,t):
    w,h=SHAPE
    need(masks(t,"@passages",425)&15==15,"library floor separation not solid")
    out=[[425]*(w*h),[0]*(w*h),[0]*(w*h)]
    for (dx,dy),a in zip([(1,0),(0,20)],s):
        mw,mh=a["size"]
        for z in range(3):
            for y in range(mh):
                o=(dy+y)*w+dx
                out[z][o:o+mw]=a["layers"][z][y*mw:(y+1)*mw]
    return compile_map({"size":list(SHAPE),"layers":out},t)

def mount(city_blob,raw,reg,outside,inside,index,files):
    need(LIB not in index and f"map{LIB}.rxdata" not in {p.casefold() for p in files},"Malie Library occupied")
    city=loads(city_blob)
    old=dict(city.attrs["@events"])
    g=layout(city)
    need(g[:2]==(94,52) and g[2][2][10*94+20]==1817 and set(old)=={1,2,3},
         "library foyer needs the correct Malie exterior")
    lib=composite(source(raw,reg),inside)
    def gate(i,name,at,dest,land,face,key):
        return portal(i,"Alola V01: "+name,at,dest,land,face,f"{MOD}.{key}?")
    def actor(i,name,p,key,sprite,repeat=True):
        return ev(i,"Alola V01: "+name,p,[command(355,f"{MOD}.{key}".encode()),command(0)],
                  sprite,repeats=repeat)
    add_new(city,{
      4:gate(4,"Malie para a biblioteca",DOOR,LIB,F1,8,"into_library"),
      5:actor(5,"Lillie na fachada da biblioteca",LILLIE,"lillie","AlolaV01LillieKanto",False),
    })
    add_new(lib,{
      1:gate(1,"Biblioteca para Malie",(13,16),CITY,PLAZA,2,"out_library"),
      2:gate(2,"Biblioteca para sala de leitura",STAIR_UP,LIB,F2,8,"into_study"),
      3:gate(3,"Sala de leitura para térreo",STAIR_DOWN,LIB,(22,13),2,"out_study"),
      4:actor(4,"Acerola na sala de leitura",ACEROLA,"acerola","AlolaV01LillieKanto"),
      5:actor(5,"Lillie no andar da biblioteca",(12,30),"book","AlolaV01LillieKanto"),
    })
    fc=dry(city,outside)-{DOOR,LILLIE,(51,33),(2,7),(55,42)}
    fl=dry(lib,inside)-{STAIR_UP,STAIR_DOWN,ACEROLA,(12,30)}
    need({PLAZA,LILLIE_STAND}<=connected((51,34),fc) and (22,13) in connected(F1,fl) and
         READ in connected(F2,fl) and not connected(F1,fl).intersection(connected(F2,fl)),
         "Library or route through Malie not reachable in approved geometry")
    steps={}
    for key,f,a,b in [
        ("city-lillie",fc,(51,34),LILLIE_STAND),("city-entrance",fc,LILLIE_STAND,PLAZA),
        ("first-floor",fl,F1,(22,13)),("upper-library",fl,F2,READ),
        ("upper-return",fl,READ,F2),("lower-return",fl,(22,13),F1),
    ]:
        steps[key]=path(a,b,f)
    maps={CITY:city,LIB:lib}
    out={m:serialize(a,extra_classes=CLASSES) for m,a in maps.items()}
    need(all(loads(buf)==maps[m] for m,buf in out.items()) and layout(city)==g and
         all(city.attrs["@events"][i]==e for i,e in old.items()),"Library modified earlier Malie")
    return out,steps
