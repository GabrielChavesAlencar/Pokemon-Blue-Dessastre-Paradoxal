"""Approved USUM Route 12 and the Mudsdale-only passage."""
import json
from hashlib import sha256
from alola_primary_v01_opening import add_new, command, connected, dry, ev, layout, need
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

R,P=6021,6020
MOD="BlueAlolaV01MudsdaleTrail"
PIN="6de028a9ca841cf79b5d0d35fd5a9f33c5534b2cc34326fae3b3b669a7169eb1"
GATE={(19,16),(23,16),(24,16),(25,16)}
BLOCKS={(17,35),(10,48),(26,49)}
HAPU,STAND=(3,2),(2,2)
PORTS={
    "into_twelve":(P,16,(55,15),(54,15),R,(1,2),6,"Rota 11 para Rota 12"),
    "out_twelve":(R,1,(0,2),(1,2),P,(54,15),4,"Rota 12 para Rota 11"),
}

def source(raw,reg):
    b=raw.replace(b"\r\n",b"\n")
    rows=reg["maps"];k="alola:usum:route_12"
    need([key for key,v in rows.items() if v["id"]==R]==[k] and rows[k]["owner"]=="alola" and
         rows[k]["state"]=="reserved" and sha256(b).hexdigest()==PIN,"Route 12 art/owner mismatch")
    j=json.loads(b)
    need(j["map_id"]==R and j["size"]==[43,53] and not j["functional_transfers"] and
         [tuple(a["tile"]) for a in j["visual_anchors"][:5]]==[(0,2),(17,35),(10,48),(26,49),(28,14)],
         "Route 12 visual anchors changed")
    return j

def mount(raw,route11,reg,sheet,index,files):
    need(R not in index and "map6021.rxdata" not in {p.casefold() for p in files},"Route 12 ID occupied")
    p=loads(route11);r=compile_map(source(raw,reg),sheet)
    old=dict(p.attrs["@events"]);a=layout(p);b=layout(r)
    need(a[:2]==(56,22) and set(old)==set(range(1,16)),"Route 12 needs the authentic Route 11 gate")
    maps={P:p,R:r}
    for key,(mid,i,xy,_,target,land,dir,label) in PORTS.items():
        add_new(maps[mid],{i:portal(i,"Alola V01: "+label,xy,target,land,dir,f"{MOD}.{key}?")})
    add_new(r,{2:ev(2,"Alola V01: Hapu e Mudsdale",HAPU,
        [command(355,f"{MOD}.hapu".encode()),command(0)],"NPC_USUM_HAPU")})
    fp=dry(p,sheet)-{(e.attrs["@x"],e.attrs["@y"]) for e in p.attrs["@events"].values()}
    fr=dry(r,sheet)-{HAPU}-BLOCKS
    before=connected((1,2),fr-GATE)
    after=connected((1,2),fr)
    lower={(17,34),(10,47),(26,48),(19,17)}
    need(GATE<=fr and {(2,2),(19,15)}<=before and not lower.intersection(before) and lower<=after,
         "Mudsdale approach leaked around its gate or blocks all lower terrain")
    walks={
      "eleven-exit":(P,path((53,16),(54,15),fp)),
      "twelve-hapu":(R,path((1,2),STAND,fr)),
      "twelve-before":(R,path(STAND,(19,15),fr-GATE)),
      "twelve-cross":(R,path((19,15),(19,17),fr)),
      "twelve-lower":(R,path((19,17),(10,47),fr)),
      "twelve-reverse":(R,path((10,47),(19,15),fr)),
      "twelve-return":(R,path((19,15),(1,2),fr-GATE)),
    }
    out={i:serialize(m,extra_classes=CLASSES) for i,m in maps.items()}
    need(all(loads(v)==maps[i] for i,v in out.items()) and a==layout(p) and b==layout(r) and
         all(p.attrs["@events"][i]==e for i,e in old.items()),"Route 12 changed an approved map or prior event")
    return out,walks
