"""Route 14 and the distinct outdoor approach to Acerola's Megamart trial."""
import json
from hashlib import sha256
from alola_primary_v01_opening import add_new, command, connected, dry, ev, layout, need
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

V,R,M=6007,6023,6066
MOD="BlueAlolaV01MegamartApproach"
ART={
    R:("route_14",[48,29],"d66c9dd577808760d1fe18bbdde50e73140451a27e37fdce4439f52c7ed2321c"),
    M:("abandoned_thrifty_megamart",[58,45],"f3ee510471362201f0c0021150a27131fc19399aa74ff4b8ee102bff1efeec8a"),
}
PORTS={
    "into_route":(V,6,(33,39),(33,38),R,(18,1),2,"Tapu Village para Rota 14"),
    "out_route":(R,1,(18,0),(18,1),V,(33,38),8,"Rota 14 para Tapu Village"),
    "into_mart":(R,2,(36,7),(36,8),M,(28,43),8,"Rota 14 para o Megamart"),
    "out_mart":(M,1,(28,44),(28,43),R,(36,8),2,"Megamart para a Rota 14"),
}
GUIDE=(18,3)
DOOR=(28,17)
POTION=(40,12)

def source(raw,reg):
    out={}
    rows=reg["maps"]
    for mid,(name,shape,digest) in ART.items():
        key="alola:usum:"+name
        b=raw[mid].replace(b"\r\n",b"\n")
        need([k for k,v in rows.items() if v["id"]==mid]==[key] and rows[key]["owner"]=="alola" and
             rows[key]["state"]=="reserved" and sha256(b).hexdigest()==digest,"Megamart route owner or matrix mismatch")
        j=json.loads(b)
        need(j["map_id"]==mid and j["size"]==shape and not j["functional_transfers"],"Megamart route has different visual assets")
        out[mid]=j
    need([a["tile"] for a in out[R]["visual_anchors"][:2]]==[[18,0],[36,7]] and
         out[M]["visual_anchors"][3]["tile"]==list(DOOR),"Megamart approach changed authentic anchors")
    return out

def mount(raw,tapu,reg,sheet,index,files):
    known={p.casefold() for p in files}
    need(all(i not in index and f"map{i}.rxdata" not in known for i in ART),"Megamart route id occupied")
    maps={i:compile_map(j,sheet) for i,j in source(raw,reg).items()}
    t=maps[V]=loads(tapu); old=dict(t.attrs["@events"]);g=layout(t)
    need(g[:2]==(78,42) and set(old)==set(range(1,6)),"Megamart approach follows authentic Tapu Village and Route 15")
    for key,(m,i,xy,_,to,land,dir,label) in PORTS.items():
        add_new(maps[m],{i:portal(i,"Alola V01: "+label,xy,to,land,dir,f"{MOD}.{key}?")})
    add_new(maps[R],{
      3:ev(3,"Alola V01: Acerola orienta a prova",GUIDE,[command(355,f"{MOD}.acerola".encode()),command(0)],"NPC 28"),
      4:ev(4,"Alola V01: Rota 14 Max Potion",POTION,[command(111,12,b"pbItemBall(:MAXPOTION)"),
           command(123,b"A",0,indent=1),command(412),command(0)],"AlolaV01ItemBallKanto",repeats=False),
    })
    add_new(maps[M],{2:ev(2,"Alola V01: Porta do Megamart",DOOR,[command(355,f"{MOD}.door".encode()),command(0)],"")})
    drys={i:dry(m,sheet) for i,m in maps.items()}
    floor={i:drys[i]-{(e.attrs["@x"],e.attrs["@y"]) for e in m.attrs["@events"].values()} for i,m in maps.items()}
    shore=connected((18,1),floor[R])
    need({GUIDE,POTION}<=drys[R] and {(18,2),(36,8),(40,13)}<=shore and (10,12) in drys[R] and (10,12) not in shore,
         "Route 14 main coast broken or offshore Frillish area reachable without water ride")
    need((28,18) in connected((28,43),floor[M]),"Megamart exterior stairs blocked")
    legs={}
    for k,m,p,q in [
      ("tapu-south",V,(13,13),(33,38)),("route-acerola",R,(18,1),(18,2)),
      ("route-pot",R,(18,2),(40,13)),("route-mart",R,(40,13),(36,8)),
      ("mart-door",M,(28,43),(28,18)),("mart-return",M,(28,18),(28,43)),
      ("route-return",R,(36,8),(18,1)),
    ]:
        legs[k]=(m,path(p,q,floor[m]))
    out={i:serialize(m,extra_classes=CLASSES) for i,m in maps.items()}
    need(all(loads(b)==maps[i] for i,b in out.items()) and layout(t)==g and all(t.attrs["@events"][i]==e for i,e in old.items()),
         "Route 14 changed prior Tapu actors or land geometry")
    return out,legs
