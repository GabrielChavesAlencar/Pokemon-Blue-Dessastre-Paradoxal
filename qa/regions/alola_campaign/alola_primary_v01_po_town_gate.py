"""Approved Po Town exterior, the genuine Route 17 checkpoint, and Nanu."""
from copy import deepcopy
from hashlib import sha256
import json
from alola_primary_v01_opening import add_new,command,connected,dry,ev,layout,need
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

P,R=6008,6026
MOD="BlueAlolaV01PoTownGate"
PIN="d83888ebc3b9ad1dbb7a7c12d3b86cb6e86adbd65f0cbe16835333ee39ec8bcf"
PORTS={
    "into_town":(R,2,(25,5),(25,6),P,(26,41),8,"Portão de Po Town"),
    "out_town":(P,1,(26,42),(26,41),R,(25,6),2,"Po Town para Rota 17"),
}
GUARDS={
    "left_guard":(4,(24,7),(24,8),8,"Recruta Pawniard no portão","NPC_USUM_Skull_Grunt_Man"),
    "right_guard":(5,(26,7),(26,8),8,"Recruta Scraggy no portão","NPC_USUM_Skull_Grunt_Woman"),
    "nanu":(6,(27,7),(27,8),8,"Nanu abre Po Town","NPC_USUM_Nanu"),
}
SHADY=(26,9)

def source(raw,reg):
    b=raw.replace(b"\r\n",b"\n");rows=reg["maps"];k="alola:usum:po_town"
    need([a for a,v in rows.items() if v["id"]==P]==[k] and rows[k]["owner"]=="alola" and
         rows[k]["state"]=="reserved" and sha256(b).hexdigest()==PIN,"Po Town visual provenance or owner changed")
    j=json.loads(b)
    need(j["map_id"]==P and j["size"]==[52,43] and not j["functional_transfers"] and
         [x["tile"] for x in j["visual_anchors"]]==[[26,42],[26,18],[26,9]],"Po Town geometry anchor mismatch")
    return j

def mount(raw,road,reg,sheet,index,files):
    need(P not in index and "map6008.rxdata" not in {p.casefold() for p in files},"Po Town already occupied")
    r=loads(road);p=compile_map(source(raw,reg),sheet)
    geo=layout(r);old=dict(r.attrs["@events"])
    need(geo[:2]==(48,38) and set(old)=={1,2,3} and (old[2].attrs["@x"],old[2].attrs["@y"])==(25,5),
         "Po Town must replace exactly the approved closed gate")
    del r.attrs["@events"][2]
    maps={R:r,P:p}
    for key,(m,i,xy,_,to,land,d,label) in PORTS.items():
        add_new(maps[m],{i:portal(i,"Alola V01: "+label,xy,to,land,d,f"{MOD}.{key}?")})
    for key,(i,xy,_,_,label,sprite) in GUARDS.items():
        v=ev(i,"Alola V01: "+label,xy,[command(355,f"{MOD}.{key}".encode()),command(0)],sprite,repeats=False)
        if key=="nanu":
            pages=v.attrs["@pages"]
            blank=deepcopy(pages.pop());blank.attrs["@condition"].attrs["@self_switch_valid"]=False
            pages[0].attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":b"B"})
            pages.insert(0,blank)
        add_new(r,{i:v})
    add_new(p,{2:ev(2,"Alola V01: Porta de Shady House",SHADY,[command(355,f"{MOD}.shady".encode()),command(0)],"")})
    land={m:dry(x,sheet)-{(e.attrs["@x"],e.attrs["@y"]) for e in x.attrs["@events"].values()} for m,x in maps.items()}
    need({(25,6),*[x[2] for x in GUARDS.values()]}<=connected((2,35),land[R]) and
         {(26,10),(26,18)}<=connected((26,41),land[P]),"Po gate guards or house unreachable on approved terrain")
    legs={}
    for k,m,a,b in [
       ("left",R,(25,6),(24,8)),("nanu",R,(24,8),(27,8)),("gate",R,(27,8),(25,6)),
       ("shady",P,(26,41),(26,10)),("town-return",P,(26,10),(26,41)),
    ]:
        legs[k]=(m,path(a,b,land[m]))
    out={i:serialize(m,extra_classes=CLASSES) for i,m in maps.items()}
    need(all(loads(b)==maps[i] for i,b in out.items()) and layout(r)==geo and
         all(r.attrs["@events"][i]==old[i] for i in (1,3)),"Po gate rewrote prior Route 17 art or events")
    return out,legs
