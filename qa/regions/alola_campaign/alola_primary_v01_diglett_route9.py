"""Mount the approved Diglett's Tunnel and Route 9 without opening Konikoni early."""
import json
from hashlib import sha256
from alola_primary_v01_opening import add_new, command, connected, dry, ev, layout, need
from alola_primary_v01_meadow_path import compile_map, CAVES
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

HEAHEA,CAVE,R9,LAB=6002,6050,6018,6099
MOD="BlueAlolaV01DiglettRoute9"
ART={
   CAVE:("digletts_tunnel","b5e4647e243c2d3a5a9609d2e63774752027e58b665a5b7f80e8c1414e50e9f6"),
   R9:("route_09","105c535506d604295ca077e0e94b2b65d8455401498807f5c2561a9db3ce6cb3"),
}
CITY_EDGE,CITY_STAND=(52,38),(52,37)
OLIVIA,OLIVIA_STAND=(12,14),(12,15)
SKULL,SKULL_STAND=(40,20),(40,21)
PARTNER,SECOND=(39,21),(39,20)
LOOKER,LOOKER_STAND=(33,3),(34,3)

def source(raw,reg):
    out={}
    for mid,(name,digest) in ART.items():
        own=reg["maps"]
        k="alola:usum:"+name
        b=raw[mid].replace(b"\r\n",b"\n")
        need([q for q,v in own.items() if v["id"]==mid]==[k] and own[k]["owner"]=="alola" and
             own[k]["state"]=="reserved" and sha256(b).hexdigest()==digest,"Diglett/Route 9 needs original art and owner")
        j=json.loads(b)
        need(j["map_id"]==mid and not j["functional_transfers"],"Diglett/Route 9 art has invalid metadata")
        if mid==CAVE:
            need(j["number"]==11 and len(j["sectors"])==1 and j["sectors"][0]["size"]==[45,28] and
                 j["sectors"][0]["atlas_sha256"]==CAVES,"wrong Diglett's Tunnel approved cave sector")
            j=j["sectors"][0]
        else:
            need(j["size"]==[36,28],"wrong approved Route 9 exterior")
        out[mid]=j
    return out

def mount(city_blob,tunnel_raw,route_raw,reg,outside,caves,index,files):
    known={p.casefold() for p in files}
    need(all(mid not in index and f"map{mid}.rxdata" not in known for mid in ART),
         "Diglett's Tunnel or Route 9 occupied")
    assets=source({CAVE:tunnel_raw,R9:route_raw},reg)
    city=loads(city_blob)
    g=layout(city)
    old=dict(city.attrs["@events"])
    need(g[:2]==(88,40) and 11 in old and 12 not in old and
         [old[11].attrs["@x"],old[11].attrs["@y"]]==[67,24],"Diglett must follow the Dimensional Lab")
    tunnel=compile_map(assets[CAVE],caves)
    r9=compile_map(assets[R9],outside)
    def gate(i,text,at,dest,land,face,key):
        return portal(i,"Alola V01: "+text,at,dest,land,face,f"{MOD}.{key}?")
    def actor(i,label,at,method,sprite,repeat=True):
        return ev(i,"Alola V01: "+label,at,[command(355,f"{MOD}.{method}".encode()),command(0)],
                  sprite,repeats=repeat)
    add_new(city,{12:gate(12,"Heahea para Túnel do Diglett",CITY_EDGE,CAVE,(5,1),2,"into_tunnel")})
    add_new(tunnel,{
      1:gate(1,"Túnel do Diglett para Heahea",(5,0),HEAHEA,CITY_STAND,8,"into_city"),
      2:gate(2,"Túnel do Diglett para Rota 9",(23,27),R9,LOOKER_STAND,4,"into_nine"),
      3:actor(3,"Olivia no Túnel do Diglett",OLIVIA,"olivia","NPC_USUM_Olivia"),
      4:actor(4,"Dupla Skull no Túnel do Diglett",SKULL,"skull","NPC_USUM_Skull_Grunt_Woman",False),
      5:actor(5,"Segundo recruta Skull no túnel",SECOND,"skull_hint","NPC_USUM_Skull_Grunt_Man",False),
      6:actor(6,"Hau no Túnel do Diglett",PARTNER,"hau","NPC_USUM_Hau"),
    })
    add_new(r9,{
      1:gate(1,"Rota 9 para Túnel do Diglett",(35,3),CAVE,(23,26),8,"out_nine"),
      2:actor(2,"Looker na Rota 9",LOOKER,"looker","NPC_DPP_Looker"),
    })
    floor_c=dry(city,outside)-{CITY_EDGE}-{(e.attrs["@x"],e.attrs["@y"]) for e in old.values()}
    f=dry(tunnel,caves)-{OLIVIA,SKULL,SECOND,PARTNER}
    need({OLIVIA_STAND,SKULL_STAND,(23,26)}<=connected((5,1),f),"Diglett story is not reachable on approved cave terrain")
    walks={
      "city-tunnel":path((67,25),CITY_STAND,floor_c),
      "tunnel-olivia":path((5,1),OLIVIA_STAND,f),
      "tunnel-skull":path(OLIVIA_STAND,SKULL_STAND,f),
      "skull-exit":path(SKULL_STAND,(23,26),f),
    }
    maps={HEAHEA:city,CAVE:tunnel,R9:r9}
    out={k:serialize(m,extra_classes=CLASSES) for k,m in maps.items()}
    need(all(loads(b)==maps[k] for k,b in out.items()) and layout(city)==g and
         all(city.attrs["@events"][i]==e for i,e in old.items()),"Diglett modified pre-existing Heahea")
    return out,walks
