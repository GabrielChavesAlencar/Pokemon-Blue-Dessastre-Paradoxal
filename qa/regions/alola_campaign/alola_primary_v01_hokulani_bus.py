"""Approved Route 10, two stops, and Mount Hokulani's summit approaches."""
from hashlib import sha256
import json
from alola_primary_v01_opening import add_new, command, connected, dry, ev, layout, need
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

CITY,R10,MOUNT=6006,6019,6059
MOD="BlueAlolaV01HokulaniBus"
ART={
    R10:("route_10",[49,33],"9137c2c7f8cae3fedc0cbdae66ec29c1486b08ee3de2a9074c65e0a33802dfe1"),
    MOUNT:("mount_hokulani",[66,95],"318bafd426550250fbf1c9e6b5ac1659f8eeef2dc8205e4c670b179d38b92a04"),
}
PORTS={
    "into_ten":(CITY,6,(0,49),R10,(47,25),4,"Malie para Rota 10"),
    "into_city":(R10,1,(48,25),CITY,(1,49),6,"Rota 10 para Malie"),
    "bus_up":(R10,2,(5,4),MOUNT,(14,15),2,"Ônibus para Monte Hokulani"),
    "bus_top":(MOUNT,1,(14,14),R10,(5,5),2,"Ônibus do cume para Rota 10"),
    "bus_lower":(MOUNT,2,(49,85),R10,(5,5),2,"Ônibus da base para Rota 10"),
}
EVENTS={
    "hound":[R10,3,(6,5),"Recruta Houndour no ponto","NPC_USUM_Skull_Grunt_Man",False],
    "golbat":[R10,4,(7,5),"Recruta Golbat no ponto","NPC_USUM_Skull_Grunt_Woman",False],
    "kukui_bus":[R10,5,(4,5),"Kukui no ponto da Rota 10","AlolaV01KukuiKanto",True],
    "kukui_top":[MOUNT,3,(16,14),"Kukui no Monte Hokulani","AlolaV01KukuiKanto",True],
    "molayne":[MOUNT,4,(20,11),"Molayne diante do Observatório","AlolaV01KukuiKanto",True],
}
def source(raw,reg):
    out={}
    for mid,(n,shape,digest) in ART.items():
        k="alola:usum:"+n
        rows=reg["maps"];b=raw[mid].replace(b"\r\n",b"\n")
        need([key for key,v in rows.items() if v["id"]==mid]==[k] and rows[k]["owner"]=="alola" and
             rows[k]["state"]=="reserved" and sha256(b).hexdigest()==digest,"Hokulani area invalid")
        j=json.loads(b)
        need(j["map_id"]==mid and j["size"]==shape and not j["functional_transfers"],"Hokulani visual provenance failed")
        out[mid]=j
    return out

def mount(city_blob,raw,reg,sheet,index,files):
    known={p.casefold() for p in files}
    need(all(mid not in index and f"map{mid}.rxdata" not in known for mid in ART),"Route 10 or Hokulani ID occupied")
    c=loads(city_blob);g=layout(c);old=dict(c.attrs["@events"])
    need(g[:2]==(94,52) and set(old)==set(range(1,6)),"Route 10 requires Malie Library exterior")
    maps={i:compile_map(j,sheet) for i,j in source(raw,reg).items()};maps[CITY]=c
    for key,(m,i,xy,dest,land,face,label) in PORTS.items():
        add_new(maps[m],{i:portal(i,"Alola V01: "+label,xy,dest,land,face,f"{MOD}.{key}?")})
    for key,(m,i,xy,label,sprite,repeat) in EVENTS.items():
        add_new(maps[m],{i:ev(i,"Alola V01: "+label,xy,[command(355,f"{MOD}.{key}".encode()),command(0)],
                               sprite,repeats=repeat)})
    f={i:dry(m,sheet)-{xy for m,_,xy,*_ in PORTS.values() if m==i}-
         {xy for m,_,xy,*_ in EVENTS.values() if m==i} for i,m in maps.items()}
    f[CITY]-={(e.attrs["@x"],e.attrs["@y"]) for e in old.values() if e.attrs["@id"]!=5}
    need({(5,5),(6,6),(7,6),(4,6)}<=connected((47,25),f[R10]) and
         {(16,15),(20,12),(49,84)}<=connected((14,15),f[MOUNT]),"Hokulani trail or bus physically blocked")
    steps={}
    for key,m,p,q in [
      ("malie-west",CITY,(20,11),(1,49)),
      ("ten-hound",R10,(47,25),(6,6)),("ten-golbat",R10,(6,6),(7,6)),("ten-kukui",R10,(7,6),(4,6)),
      ("ten-bus",R10,(4,6),(5,5)),("summit-kukui",MOUNT,(14,15),(16,15)),
      ("summit-molayne",MOUNT,(16,15),(20,12)),("summit-return",MOUNT,(20,12),(14,15)),
    ]:
        steps[key]=path(p,q,f[m])
    out={i:serialize(m,extra_classes=CLASSES) for i,m in maps.items()}
    need(all(loads(b)==maps[i] for i,b in out.items()) and g==layout(c) and
        all(c.attrs["@events"][i]==e for i,e in old.items()),"Route 10 changed previous Malie scenery")
    return out,steps
