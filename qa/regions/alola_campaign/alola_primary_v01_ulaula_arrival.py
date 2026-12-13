"""Approved Malie ferry landing, city, garden, and Outer Cape access."""
import json
from hashlib import sha256
from alola_primary_v01_opening import add_new, command, connected, dry, ev, layout, need
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

CITY,GARDEN,CAPE=6006,6057,6058
BASE="BlueAlolaV01UlaulaArrival"
ART={
    CITY:("malie_city",[94,52],"dc2a6fd714b88e887d2c17338c27d272df665e44b4112db0b6aba1b7335e9475"),
    GARDEN:("malie_garden",[75,64],"e5b0a5ad40022ad1d98f11fbf5e82ab6b0a726279ec0d4e6d51571429eba18c1"),
    CAPE:("outer_cape",[54,54],"c3e5a5cf6b0ecc09b9c0cad1e0b08bed7a489ed562d135fe116299e7c3624130"),
}
PORTS={
    "into_garden":(CITY,1,(51,33),GARDEN,(37,61),8,"Malie para o jardim"),
    "out_garden":(GARDEN,1,(37,62),CITY,(51,34),2,"Jardim de Malie para a cidade"),
    "into_cape":(CITY,2,(2,7),CAPE,(25,52),8,"Malie para Outer Cape"),
    "out_cape":(CAPE,1,(25,53),CITY,(3,7),6,"Outer Cape para Malie"),
}

def source(raw,reg):
    out={}
    for i,(name,shape,digest) in ART.items():
        k="alola:usum:"+name
        rows=reg["maps"]
        b=raw[i].replace(b"\r\n",b"\n")
        need([key for key,v in rows.items() if v["id"]==i]==[k] and rows[k]["owner"]=="alola" and
             rows[k]["state"]=="reserved" and sha256(b).hexdigest()==digest,"Ula'ula approved asset/owner mismatch")
        j=json.loads(b)
        need(j["map_id"]==i and j["size"]==shape and not j["functional_transfers"],"Malie exterior shape differs")
        out[i]=j
    return out

def mount(raw,reg,sheet,index,files):
    known={p.casefold() for p in files}
    need(all(mid not in index and f"map{mid}.rxdata" not in known for mid in ART),"Malie exteriors already occupied")
    maps={i:compile_map(v,sheet) for i,v in source(raw,reg).items()}
    for key,(m,i,tile,target,land,dir,label) in PORTS.items():
        add_new(maps[m],{i:portal(i,"Alola V01: "+label,tile,target,land,dir,f"{BASE}.{key}?")})
    add_new(maps[CITY],{
       3:ev(3,"Alola V01: Hau na chegada de Malie",(55,42),
         [command(355,f"{BASE}.hau".encode()),command(0)],"NPC_USUM_Hau"),
    })
    add_new(maps[GARDEN],{
       2:ev(2,"Alola V01: Kukui no jardim de Malie",(50,27),
         [command(355,f"{BASE}.kukui".encode()),command(0)],"AlolaV01KukuiKanto"),
    })
    fc=dry(maps[CITY],sheet)-{(55,42),(51,33),(2,7)}
    fg=dry(maps[GARDEN],sheet)-{(50,27),(37,62)}
    fo=dry(maps[CAPE],sheet)
    need({(55,43),(51,34),(3,7)}<=connected((82,47),fc) and (50,28) in connected((37,61),fg) and
         (25,51) in connected((25,52),fo),"Malie journey not possible on approved terrain")
    walks={}
    for k,x,a,b in [
       ("city-hau",fc,(82,47),(55,43)),("city-garden",fc,(55,43),(51,34)),
       ("garden-kukui",fg,(37,61),(50,28)),("garden-return",fg,(50,28),(37,61)),
       ("city-cape",fc,(51,34),(3,7)),("cape-one",fo,(25,52),(25,51)),
       ("cape-return",fo,(25,51),(25,52)),("city-return",fc,(3,7),(51,34))
    ]:
        walks[k]=path(a,b,x)
    out={k:serialize(m,extra_classes=CLASSES) for k,m in maps.items()}
    need(all(loads(p)==maps[i] for i,p in out.items()),"Malie changed during compilation")
    return out,walks
