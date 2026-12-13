"""Bind Sharpedo's native water lane and the separate approved Route 16."""
import json
from hashlib import sha256
from alola_primary_v01_opening import add_new,command,connected,dry,ev,layout,masks,need
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

S,R=6024,6025
MOD="BlueAlolaV01SharpedoJet"
PIN="15abea1d9fa8d742e7cddf98c774029a5a6f2bd468332f5dd96d4ca18edb7707"
LOW_DOCK,LOW_WATER=(34,27),(34,26)
HIGH_DOCK,HIGH_WATER=(17,7),(17,8)
ROCK=(23,24)
PORTS={
    "into_sixteen":(S,4,(14,0),(14,1),R,(10,19),8,"Rota 15 para Rota 16"),
    "out_sixteen":(R,1,(10,20),(10,19),S,(14,1),2,"Rota 16 para Rota 15"),
}

def source(raw,reg):
    b=raw.replace(b"\r\n",b"\n");rows=reg["maps"];k="alola:usum:route_16"
    need([h for h,v in rows.items() if v["id"]==R]==[k] and rows[k]["owner"]=="alola" and
         rows[k]["state"]=="reserved" and sha256(b).hexdigest()==PIN,"Route 16 source/ownership mismatch")
    j=json.loads(b)
    need(j["map_id"]==R and j["size"]==[44,27] and not j["functional_transfers"] and
         [a["tile"] for a in j["visual_anchors"][:2]]==[[10,20],[11,0]],"Route 16 authentic anchors changed")
    return j

def mount(raw,lower,reg,sheet,index,files):
    need(R not in index and "map6025.rxdata" not in {p.casefold() for p in files},"Route 16 ID already occupied")
    s=loads(lower);p=compile_map(source(raw,reg),sheet)
    old=dict(s.attrs["@events"]);g=layout(s);pg=layout(p)
    need(g[:2]==(48,48) and set(old)=={1,2,3} and (old[3].attrs["@x"],old[3].attrs["@y"])==(34,31),
         "Route 16 must follow original Route 15 and Grimsley")
    maps={S:s,R:p}
    for key,(mid,i,xy,_,dst,land,dir,label) in PORTS.items():
        add_new(maps[mid],{i:portal(i,"Alola V01: "+label,xy,dst,land,dir,f"{MOD}.{key}?")})
    add_new(s,{5:ev(5,"Alola V01: Rocha quebrável de Sharpedo",ROCK,[command(355,f"{MOD}.rock_hint".encode()),command(0)],
                   "Object_RockSmash",repeats=False)})
    w,h,l=g
    need(masks(sheet,"@terrain_tags",48)==7,"Route 15 base water not native Water")
    sea={(x,y) for y in range(1,h-1) for x in range(1,w-1) if l[0][x+y*w]==48 and l[2][x+y*w]==0 and
         (l[1][x+y*w]==0 or masks(sheet,"@terrain_tags",l[1][x+y*w])==13)}
    land=dry(s,sheet)-{(38,39),(43,29),(34,31)}
    route16=dry(p,sheet)-{(10,20)}
    need({LOW_DOCK}<=connected((34,32),land) and HIGH_DOCK not in connected((34,32),land) and
         {(14,1),HIGH_DOCK}<=connected(HIGH_DOCK,land) and HIGH_WATER in connected(LOW_WATER,sea) and
         ROCK in sea and not sea.intersection(land),"Sharpedo itinerary leaked to land or shore")
    need({(18,14),(32,16),(5,12),(11,1)}<=connected((10,19),route16),"Route 16 approved path unusable")
    marine=path(LOW_WATER,HIGH_WATER,sea)
    need(ROCK in {tuple(t[1:]) for t in marine},"Sharpedo first marine probe no longer charges the rock")
    out={i:serialize(m,extra_classes=CLASSES) for i,m in maps.items()}
    need(all(loads(b)==maps[i] for i,b in out.items()) and layout(s)==g and layout(p)==pg and
         all(s.attrs["@events"][i]==b for i,b in old.items()),"Sharpedo rewrote prior art or story")
    walks={
       "shore":(S,path((34,32),LOW_DOCK,land)),
       "water":(S,marine),
       "upper":(S,path(HIGH_DOCK,(14,1),land)),
       "upper-back":(S,path((14,1),HIGH_DOCK,land)),
       "water-back":(S,path(HIGH_WATER,LOW_WATER,sea)),
       "sixteen-north":(R,path((10,19),(11,1),route16)),
       "sixteen-back":(R,path((11,1),(10,19),route16)),
    }
    return out,walks
