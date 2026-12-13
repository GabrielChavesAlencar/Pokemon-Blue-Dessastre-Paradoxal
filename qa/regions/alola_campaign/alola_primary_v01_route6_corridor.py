"""Join approved Route 6 and Royal Avenue after the true Brooklet receipt."""
import json
from hashlib import sha256
from alola_primary_v01_opening import add_new, command, connected, dry, ev, layout, need
from alola_primary_v01_route2_seam import portal
from alola_primary_v01_meadow_path import compile_map
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

RANCH,ROUTE,ROYAL=6043,6015,6004
ART={
    ROUTE:([32,40],"route_06","00a75fcd24c5c2ac805ff171968547f53e8d3e79d691f353c6e0b936fdc57f17"),
    ROYAL:([68,43],"royal_avenue","f5b9489a6907aa0c4bf49ceae3363f57a756d60036db1269e4d8b8cab15f94c6"),
}
R_EDGE,R_STAND=(47,35),(47,34)
N_EDGE,N_STAND=(17,0),(17,1)
E_EDGE,E_STAND=(26,19),(25,19)
W_EDGE,W_STAND=(0,32),(1,32)
HAPU,HAPU_STAND=(23,18),(23,19)
GRUNT,GRUNT_STAND=(24,18),(24,19)
SECOND=(27,20)
MODULE="BlueAlolaV01Route6Corridor"


def source(raw,registry):
    data={}
    for mid,(size,label,digest) in ART.items():
        key="alola:usum:"+label
        rows=registry["maps"]
        need([k for k,r in rows.items() if r["id"]==mid]==[key] and
             rows[key]["owner"]=="alola" and rows[key]["state"]=="reserved","wrong Akala MapID owner")
        blob=raw[mid].replace(b"\r\n",b"\n")
        need(sha256(blob).hexdigest()==digest,"approved Route 6/Royal asset changed")
        j=json.loads(blob)
        need(j["map_id"]==mid and j["size"]==size and not j["functional_transfers"],"invalid approved Akala matrix")
        data[mid]=j
    return data


def actor(i,label,xy,action,sprite,repeats=True):
    return ev(i,"Alola V01: "+label,xy,[command(355,f"{MODULE}.{action}".encode()),command(0)],sprite,repeats=repeats)


def mount(ranch_blob,brooklet_blob,route5_blob,r6_raw,royal_raw,registry,tiles,index,files):
    f={p.casefold() for p in files}
    need(all(mid not in index and f"map{mid}.rxdata" not in f for mid in ART),"Route 6 or Royal already occupied")
    j=source({ROUTE:r6_raw,ROYAL:royal_raw},registry)
    ranch=loads(ranch_blob)
    old=dict(ranch.attrs["@events"])
    geom=layout(ranch)
    need(geom[:2]==(56,38) and ranch.attrs["@tileset_id"]==tiles.attrs["@id"] and set(old)==set(range(1,7)),
         "Unexpected Rancho state before Sudowoodo")
    route=compile_map(j[ROUTE],tiles)
    royal=compile_map(j[ROYAL],tiles)
    closed=actor(7,"Sudowoodo no sul do Rancho",R_EDGE,"sudowoodo","object_SUDOWOODO")
    open_=portal(7,"Alola V01: Sudowoodo no sul do Rancho",R_EDGE,ROUTE,N_STAND,2,f"{MODULE}.into_route6?")
    page=open_.attrs["@pages"][0]
    con=page.attrs["@condition"].attrs
    con["@self_switch_valid"]=True
    con["@self_switch_ch"]=b"A"
    closed.attrs["@pages"].append(page)
    add_new(ranch,{7:closed,8:actor(8,"Segundo Sudowoodo no sul do Rancho",(48,35),"forest_hint","object_SUDOWOODO",False)})
    add_new(route,{
      1:portal(1,"Alola V01: Rota 6 para Rancho",N_EDGE,RANCH,R_STAND,8,f"{MODULE}.out_route6?"),
      2:portal(2,"Alola V01: Rota 6 para Royal Avenue",E_EDGE,ROYAL,W_STAND,6,f"{MODULE}.into_royal?"),
      3:actor(3,"Hapu na Rota 6",HAPU,"hapu","NPC_USUM_HAPU"),
      4:actor(4,"Recruta Skull na Rota 6",GRUNT,"grunt","AlolaV01SkullGrunt",False),
      5:actor(5,"Segundo recruta Skull na Rota 6",SECOND,"grunt_hint","AlolaV01SkullGrunt",False)
    })
    add_new(royal,{
      1:portal(1,"Alola V01: Royal Avenue para Rota 6",W_EDGE,ROUTE,E_STAND,4,f"{MODULE}.out_royal?"),
      2:actor(2,"Fachada do Domo de Batalha",(28,16),"dome_hint",""),
    })
    floor_r=dry(ranch,tiles)-{R_EDGE,(48,35),(19,15),(47,1)}
    floor_6=dry(route,tiles)-{HAPU,GRUNT,SECOND,E_EDGE}
    floor_a=dry(royal,tiles)-{(28,16),(63,1)}
    need(R_STAND in connected((47,2),floor_r) and {GRUNT_STAND,HAPU_STAND,E_STAND}<=connected(N_STAND,floor_6) and
         {(28,17),(63,2)}<=connected(W_STAND,floor_a),"Akala main corridor is not walkable on approved terrain")
    hill,route5=loads(brooklet_blob),loads(route5_blob)
    need(layout(hill)[:2]==(58,48) and layout(route5)[:2]==(44,40),"bad returning Brooklet/Route 5 terrain")
    floor_hill=dry(hill,tiles)-{(36,20),(27,46),(21,41),(20,42)}
    floor_route5=dry(route5,tiles)-{(15,26),(14,26)}
    legs={
      "from-lana":path((27,45),(56,8),floor_hill),
      "route5-south":path((1,25),(28,38),floor_route5),
      "ranch-south":path((47,2),R_STAND,floor_r),
      "route6-gate":path(N_STAND,E_STAND,floor_6),
      "route6-hapu":path(E_STAND,HAPU_STAND,floor_6),
      "route6-grunt":path(HAPU_STAND,GRUNT_STAND,floor_6),
      "route6-royal":path(GRUNT_STAND,E_STAND,floor_6),
      "royal-dome":path(W_STAND,(28,17),floor_a),
      "royal-return":path((28,17),W_STAND,floor_a),
    }
    maps={RANCH:ranch,ROUTE:route,ROYAL:royal}
    buf={k:serialize(m,extra_classes=CLASSES) for k,m in maps.items()}
    need(layout(ranch)==geom and all(ranch.attrs["@events"][i]==e for i,e in old.items()) and
         all(loads(b)==maps[i] for i,b in buf.items()),"Rota 6 changed prior Ranch events or art")
    return buf,legs
