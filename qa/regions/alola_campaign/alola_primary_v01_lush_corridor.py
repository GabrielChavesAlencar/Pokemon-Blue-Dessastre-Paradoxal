"""Owner-checked link from Route 8 via the isolated north of Route 5 to Lush Jungle."""
import json
from hashlib import sha256
from alola_primary_v01_opening import add_new, command, connected, dry, ev, layout, need
from alola_primary_v01_route2_seam import portal
from alola_primary_v01_meadow_path import compile_map
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

R8,R5,LUSH=6017,6014,6048
LABEL="BlueAlolaV01LushCorridor"
ART="ee0ac06b618ddd51eb295ef46187e0b2878f79655e8b39c09bac9505a03a0255"
COLRESS,COLRESS_STAND=(41,10),(41,11)
MALLOW,MALLOW_STAND=(16,48),(16,49)
PORTS={
    "north_five":(R8,2,(21,28),(20,28),R5,(14,7),2,"Rota 8 para norte da Rota 5"),
    "into_eight":(R5,5,(14,6),(14,7),R8,(20,28),4,"Norte da Rota 5 para Rota 8"),
    "into_jungle":(R5,6,(28,0),(28,1),LUSH,(16,50),8,"Rota 5 para Lush Jungle"),
    "out_jungle":(LUSH,1,(16,51),(16,50),R5,(28,1),2,"Lush Jungle para Rota 5"),
}

def source(raw,reg):
    b=raw.replace(b"\r\n",b"\n")
    m=reg["maps"]
    key="alola:usum:lush_jungle"
    need([k for k,v in m.items() if v["id"]==LUSH]==[key] and m[key]["owner"]=="alola" and
         m[key]["state"]=="reserved" and sha256(b).hexdigest()==ART, "Lush Jungle ownership or approval changed")
    j=json.loads(b)
    need(j["map_id"]==LUSH and j["size"]==[72,52] and not j["functional_transfers"],
         "approved Lush Jungle is not the expected main exterior")
    return j

def mount(r8_blob,r5_blob,raw,reg,sheet,index,files):
    need(LUSH not in index and f"map{LUSH}.rxdata" not in {p.casefold() for p in files},
         "Lush Jungle MapID is occupied")
    maps={R8:loads(r8_blob),R5:loads(r5_blob),LUSH:compile_map(source(raw,reg),sheet)}
    g={k:layout(v) for k,v in maps.items()}
    old={k:dict(v.attrs["@events"]) for k,v in maps.items()}
    need(g[R8][:2]==(52,39) and g[R5][:2]==(44,40) and set(old[R8])=={1} and set(old[R5])=={1,2,3,4}
         and all(v.attrs["@tileset_id"]==sheet.attrs["@id"] for v in maps.values()),
         "Lush Jungle access must not replace prior Route 5/R8 work")
    for key,(mid,i,xy,_,target,arr,dir,label) in PORTS.items():
        add_new(maps[mid],{i:portal(i,"Alola V01: "+label,xy,target,arr,dir,f"{LABEL}.{key}?")})
    for mid,i,xy,label,c,sprite in [
        (R8,3,COLRESS,"Colress na Rota 8","colress","NPC_USUM_Colress"),
        (LUSH,2,MALLOW,"Mallow na entrada de Lush Jungle","mallow","AlolaV01LillieKanto"),
    ]:
        add_new(maps[mid],{i:ev(i,"Alola V01: "+label,xy,[command(355,f"{LABEL}.{c}".encode()),command(0)],sprite)})
    floor8=dry(maps[R8],sheet)-{COLRESS,(21,28),(50,14)}
    floor5=dry(maps[R5],sheet)-{(14,6),(28,0),(15,26),(14,26)}
    jungle=dry(maps[LUSH],sheet)-{MALLOW}
    upper=connected((14,7),floor5)
    need((28,1) in upper and (28,21) not in upper and (28,38) not in upper and
         COLRESS_STAND in connected((48,13),floor8) and MALLOW_STAND in connected((16,50),jungle),
         "Lush Jungle seam would bypass those levels on Rota 5")
    legs={
      "r8-colress":path((48,13),COLRESS_STAND,floor8),
      "r8-r5":path(COLRESS_STAND,(20,28),floor8),
      "r5-upper":path((14,7),(28,1),floor5),
      "r5-return":path((28,1),(14,7),floor5),
      "lush-mallow":path((16,50),MALLOW_STAND,jungle),
      "lush-return":path(MALLOW_STAND,(16,50),jungle),
    }
    out={k:serialize(m,extra_classes=CLASSES) for k,m in maps.items()}
    need(all(loads(v)==maps[k] and g[k]==layout(maps[k]) and
             all(maps[k].attrs["@events"][i]==e for i,e in old[k].items()) for k,v in out.items()),
         "Lush Jungle changed approved terrain or previous maps")
    return out,legs
