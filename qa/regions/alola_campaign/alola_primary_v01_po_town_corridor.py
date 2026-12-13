"""Approved Ula'ula Meadow, Faba, and Route 17's path to Po Town."""
import json
from hashlib import sha256
from alola_primary_v01_opening import add_new,command,connected,dry,ev,layout,need
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

S,M,R=6025,6068,6026
MOD="BlueAlolaV01PoTownCorridor"
ART={
    M:("ulaula_meadow",[52,43],"b9b143e7a1dbc27409e49ac606e81e4fa4f093ec132a6fb577fe69ac1e19b29d"),
    R:("route_17",[48,38],"12756fa3e26d9df2c33dc20f9a412c3c9239b9ed99d8d9a28831c3b1cca4122a"),
}
PORTS={
    "into_meadow":(S,2,(11,0),(11,1),M,(16,41),8,"Rota 16 para o prado de Ula'ula"),
    "out_meadow":(M,1,(16,42),(16,41),S,(11,1),2,"Prado de Ula'ula para Rota 16"),
    "into_seventeen":(M,2,(21,8),(21,9),R,(2,35),8,"Prado de Ula'ula para Rota 17"),
    "out_seventeen":(R,1,(2,36),(2,35),M,(21,9),2,"Rota 17 para prado de Ula'ula"),
}
FABA=(17,36)
GATE=(25,5)
POLICE=(8,29)
ITEMS={4:("REPEATBALL",(33,26),(33,27),8),5:("ADRENALINEORB",(16,11),(16,10),2)}

def source(raw,reg):
    out={}
    rows=reg["maps"]
    for mid,(name,shape,digest) in ART.items():
        key="alola:usum:"+name
        b=raw[mid].replace(b"\r\n",b"\n")
        need([k for k,v in rows.items() if v["id"]==mid]==[key] and rows[key]["owner"]=="alola" and
             rows[key]["state"]=="reserved" and sha256(b).hexdigest()==digest,"Po corridor source or owner mismatch")
        j=json.loads(b)
        need(j["map_id"]==mid and j["size"]==shape and not j["functional_transfers"],
             "Po corridor approved source shape changed")
        out[mid]=j
    need([j["tile"] for j in out[M]["visual_anchors"][:3]]==[[16,42],[21,8],[51,10]] and
         [j["tile"] for j in out[R]["visual_anchors"][:3]]==[[2,36],[25,5],[8,29]],
         "Po corridor approved portals changed")
    return out

def mount(raw,sixteen,reg,sheet,index,files):
    known={p.casefold() for p in files}
    need(all(i not in index and f"map{i}.rxdata" not in known for i in ART),"Po corridor IDs already occupied")
    maps={i:compile_map(j,sheet) for i,j in source(raw,reg).items()}
    st=maps[S]=loads(sixteen)
    g=layout(st); old=dict(st.attrs["@events"])
    need(g[:2]==(44,27) and set(old)=={1},"Po corridor must start on approved Route 16")
    for k,(m,i,xy,_,dst,land,face,name) in PORTS.items():
        add_new(maps[m],{i:portal(i,"Alola V01: "+name,xy,dst,land,face,f"{MOD}.{k}?")})
    add_new(maps[M],{3:ev(3,"Alola V01: Faba no prado de Ula'ula",FABA,[command(355,f"{MOD}.faba".encode()),command(0)],
              "NPC_USUM_Aether_Foundation_Employee_Man")})
    for i,(item,xy,*_) in ITEMS.items():
        add_new(maps[M],{i:ev(i,"Alola V01: Prado "+item,xy,[command(111,12,f"pbItemBall(:{item})".encode()),
            command(123,b"A",0,indent=1),command(412),command(0)],"AlolaV01ItemBallKanto",repeats=False)})
    add_new(maps[R],{
      2:ev(2,"Alola V01: Portão fechado de Po Town",GATE,[command(355,f"{MOD}.gate".encode()),command(0)],""),
      3:ev(3,"Alola V01: Posto da Rota 17",POLICE,[command(355,f"{MOD}.police".encode()),command(0)],""),
    })
    walk={mid:dry(m,sheet)-{(e.attrs["@x"],e.attrs["@y"]) for e in m.attrs["@events"].values()} for mid,m in maps.items()}
    meadow=connected((16,41),walk[M]); route=connected((2,35),walk[R])
    need({(21,9),(17,37),(50,10),*(j[2] for j in ITEMS.values())}<=meadow and {(25,6),(8,30)}<=route,
         "Po approach paths or Faba are physically blocked")
    w,h,l=layout(maps[M])
    flower={p for p in meadow if [v[p[0]+p[1]*w] for v in l]==[415,0,0]}
    need(len(flower)>=12,"flower patches absent in the approved atlas")
    legs={}
    for key,mid,a,b in [
       ("meadow-faba",M,(16,41),(17,37)),("meadow-item",M,(17,37),(33,27)),
       ("meadow-north",M,(33,27),(21,9)),("meadow-return",M,(21,9),(16,41)),
       ("road-police",R,(2,35),(8,30)),("road-gate",R,(8,30),(25,6)),("road-return",R,(25,6),(2,35)),
    ]:
        legs[key]=(mid,path(a,b,walk[mid]))
    out={i:serialize(m,extra_classes=CLASSES) for i,m in maps.items()}
    need(all(loads(b)==maps[i] for i,b in out.items()) and layout(st)==g and
         all(st.attrs["@events"][i]==b for i,b in old.items()),"Po corridor rewrote approved art or Route 16")
    return out,legs,flower
