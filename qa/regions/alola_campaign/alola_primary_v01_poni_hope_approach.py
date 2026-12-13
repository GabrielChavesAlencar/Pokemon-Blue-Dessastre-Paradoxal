"""Connect approved Poni Breaker Coast and the exterior of Ruins of Hope."""
import json
from hashlib import sha256
from alola_primary_v01_aether_garden import ATLAS
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_opening import add_new,command,dry,ev,layout,need
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

A,C,R=6075,6076,6077
MOD="BlueAlolaV01PoniHopeApproach"
ART={
    C:("alola:usum:poni_breaker_coast","e6d491a307f1e35d6e4af80bea59f972d0b463ca4c96561df1ccc43344beb06b",[(22,7),(51,15),(10,16)]),
    R:("alola:usum:ruins_of_hope","31ddb8b9478b6d96159419fca5d7e692ae147fa6ab29e6398fe4a6986b150746",[(0,21),(30,31),(28,11)]),
}
PORTS={
    "into_coast":(A,5,(27,41),(27,40),C,(22,8),2,"Ancient Poni Path para Breaker Coast"),
    "back_to_path":(C,1,(22,7),(22,8),A,(27,40),8,"Breaker Coast para Ancient Poni Path"),
    "into_ruins":(C,2,(50,15),(49,15),R,(2,21),6,"Breaker Coast para Ruínas da Esperança"),
    "back_to_coast":(R,1,(1,21),(2,21),C,(49,15),4,"Ruínas da Esperança para Breaker Coast"),
}
ACTORS={
    "lillie":(2,(28,24),(28,25),"Lillie espera nas Ruínas da Esperança","AlolaV01LillieKanto"),
    "mudsdale":(3,(27,24),(27,25),"Mudsdale na entrada das ruínas","Followers/MUDSDALE"),
}

def source(raw,reg,mid):
    key,pin,anchors=ART[mid]
    r=reg["maps"]
    need([k for k,v in r.items() if v["id"]==mid]==[key] and r[key]["owner"]=="alola" and r[key]["state"]=="reserved",
         "Poni coast/ruins owner conflict")
    b=raw.replace(b"\r\n",b"\n")
    need(sha256(b).hexdigest()==pin,"approved Poni coast/ruins asset changed")
    j=json.loads(b)
    need(j["map_id"]==mid and j["size"]==[52,43] and j["tileset_sha256"]==ATLAS and not j["functional_transfers"] and
         [tuple(p["tile"]) for p in j["visual_anchors"]]==anchors,"Poni coast anchor differs from review")
    return j

def mount(coast,ruins,reg,t,index,files,ancient):
    need(all(mid not in index and f"map{mid}.rxdata" not in {s.casefold() for s in files} for mid in (C,R)),
         "Poni coast/ruins cannot replace live maps")
    a=loads(ancient); shape=layout(a); old=dict(a.attrs["@events"])
    need(shape[:2]==(52,43) and set(old)==set(range(1,5)),"Coast requires Hapu and her grandmother in Ancient Poni Path")
    maps={A:a,C:compile_map(source(coast,reg,C),t),R:compile_map(source(ruins,reg,R),t)}
    d={mid:dry(m,t) for mid,m in maps.items()}
    for k,(mid,i,xy,st,to,land,face,label) in PORTS.items():
        need({xy,st}<=d[mid] and land in d[to],"Poni coast portal needs an actual dry seam")
        add_new(maps[mid],{i:portal(i,"Alola V01: "+label,xy,to,land,face,f"{MOD}.cross?(:{k})")})
    for k,(i,xy,st,label,art) in ACTORS.items():
        need({xy,st}<=d[R],"Lillie/Mudsdale is standing in the wrong ruin tile")
        add_new(maps[R],{i:ev(i,"Alola V01: "+label,xy,[command(355,f"{MOD}.{k}".encode()),command(0)],art)})
    f={mid:d[mid]-{(e.attrs["@x"],e.attrs["@y"]) for e in m.attrs["@events"].values()} for mid,m in maps.items()}
    legs={"coast_east":path((22,8),(49,15),f[C]),"coast_west":path((49,15),(22,8),f[C]),
          "lillie":path((2,21),(28,25),f[R]),"ruin_door":path((28,25),(28,12),f[R]),
          "ruin_back":path((28,12),(2,21),f[R])}
    out={mid:serialize(m,extra_classes=CLASSES) for mid,m in maps.items()}
    need(all(loads(out[mid])==m for mid,m in maps.items()) and layout(a)==shape and
         all(a.attrs["@events"][i]==v for i,v in old.items()),"Poni coast changed approved Ancient Path")
    return out,legs
