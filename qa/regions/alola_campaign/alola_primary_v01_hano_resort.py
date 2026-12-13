"""Bind Hano's approved exterior, beach and Mansion-palette child lobby."""
import json
from hashlib import sha256
from alola_primary_v01_opening import add_new, command, connected, dry, ev, layout, need
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

HEAHEA,RESORT,BEACH,LOBBY=6002,6054,6055,6101
MOD="BlueAlolaV01HanoResort"
ATLAS="a8a6876f9693d174dfd879cdb0d2e04267543538087f8e974ec86cdfddbe6865"
ART={
    RESORT:("hano_grand_resort",[60,55],"dd521596536eb6ca06cd4b8bb12d83d17b70bd1522f79710e77f215220cf9385"),
    BEACH:("hano_beach",[59,72],"528a29db93ecc6f690a32cdd4936eb7779a7cb633775f356f1af9b89a1bfbc88"),
    LOBBY:("hano_resort_lobby",[36,21],"708b86bc4959e5eaaff7c3b89e05e0d41148922a7abdee5d2dfdc1025bdb049d"),
}
PORTS={
    "into_resort":(HEAHEA,13,(87,22),RESORT,(1,40),6,"Heahea para Hano Grand Resort"),
    "into_heahea":(RESORT,1,(0,40),HEAHEA,(86,22),4,"Hano Grand Resort para Heahea"),
    "into_beach":(RESORT,2,(59,28),BEACH,(1,49),6,"Hano Resort para Hano Beach"),
    "out_beach":(BEACH,1,(0,49),RESORT,(58,28),4,"Hano Beach para Hano Resort"),
    "into_lobby":(RESORT,3,(28,16),LOBBY,(18,19),8,"Hano Resort para o saguão"),
    "out_lobby":(LOBBY,1,(18,20),RESORT,(28,17),2,"Saguão para o Hano Resort"),
}
NPCS={
    "faba":(2,(18,7),"Faba no saguão de Hano","NPC_USUM_Aether_Foundation_Employee_Man"),
    "hau":(3,(16,7),"Hau no saguão de Hano","NPC_USUM_Hau"),
}
def source(raw,reg):
    all_maps=reg["maps"]
    out={}
    for mid,(name,shape,digest) in ART.items():
        k="alola:usum:"+name
        b=raw[mid].replace(b"\r\n",b"\n")
        need([a for a,v in all_maps.items() if v["id"]==mid]==[k] and all_maps[k]["owner"]=="alola" and
             all_maps[k]["state"]=="reserved" and sha256(b).hexdigest()==digest,"Hano asset or MapID owner differs")
        j=json.loads(b)
        need(not j["functional_transfers"],"Hano approved reference has unexpected runtime transfer")
        if mid==LOBBY:
            need(j["number"]==13 and j["map_id"]==RESORT and len(j["sectors"])==1 and
                 j["sectors"][0]["atlas_sha256"]==ATLAS,"invalid approved hotel interior")
            j=j["sectors"][0]
        else:
            need(j["map_id"]==mid,"Hano exterior MapID differs")
        need(j["size"]==shape,"wrong approved Hano size")
        out[mid]=j
    return out

def mount(city_blob,raw,reg,outside,mansion,index,files):
    known={p.casefold() for p in files}
    need(all(mid not in index and f"map{mid}.rxdata" not in known for mid in ART),"Hano ID already occupied")
    j=source(raw,reg)
    c=loads(city_blob)
    g=layout(c)
    prev=dict(c.attrs["@events"])
    need(g[:2]==(88,40) and 12 in prev and 13 not in prev,"Hano must follow the owned Heahea entrances")
    maps={k:compile_map(v,mansion if k==LOBBY else outside) for k,v in j.items()}
    maps[HEAHEA]=c
    need(layout(maps[RESORT])[2][1][16*60+28]==2241,"resort canopy entrance differs")
    for key,(m,i,at,target,land,dir,name) in PORTS.items():
        add_new(maps[m],{i:portal(i,"Alola V01: "+name,at,target,land,dir,f"{MOD}.{key}?")})
    for key,(i,at,name,sprite) in NPCS.items():
        add_new(maps[LOBBY],{i:ev(i,"Alola V01: "+name,at,[command(355,f"{MOD}.{key}".encode()),command(0)],sprite)})
    f={i:dry(m,mansion if i==LOBBY else outside)-{at for k,_,at,*_ in PORTS.values() if k==i}
       for i,m in maps.items()}
    f[HEAHEA]-={(e.attrs["@x"],e.attrs["@y"]) for e in prev.values()}
    f[LOBBY]-={v[1] for v in NPCS.values()}
    need({(28,17),(58,28)}<=connected((1,40),f[RESORT]) and {(18,8),(16,8)}<=connected((18,19),f[LOBBY]),
         "Hano path is not physically traversable")
    walks={}
    for label,i,a,b in [
       ("heahea-bridge",HEAHEA,(47,22),(86,22)),("resort-beach",RESORT,(1,40),(58,28)),
       ("beach-sand",BEACH,(1,49),(17,46)),("beach-return",BEACH,(17,46),(1,49)),
       ("resort-facade",RESORT,(58,28),(28,17)),("lobby-faba",LOBBY,(18,19),(18,8)),
       ("lobby-return",LOBBY,(18,8),(18,19))
    ]:
        walks[label]=path(a,b,f[i])
    out={i:serialize(m,extra_classes=CLASSES) for i,m in maps.items()}
    need(all(loads(b)==maps[i] for i,b in out.items()) and g==layout(c) and
        all(c.attrs["@events"][i]==v for i,v in prev.items()),"Hano modified prior Heahea or its art")
    return out,walks
