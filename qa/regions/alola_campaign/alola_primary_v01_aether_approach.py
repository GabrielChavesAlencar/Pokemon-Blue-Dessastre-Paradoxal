"""Mount Route 15's landward approach and the approved Aether House courtyard."""
import json
from hashlib import sha256
from alola_primary_v01_opening import add_new, command, connected, dry, ev, layout, need
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

V,R,H=6007,6024,6067
MOD="BlueAlolaV01AetherApproach"
ART={
    R:("route_15",[48,48],"d9cd72af35bef4c772e0e0d51179b66a22ca4783c39f676b338682a6bd771719"),
    H:("aether_house",[50,42],"0b67af0050411a714912ade1341e2d75803141b20804418e7d15595ebac2389a"),
}
PORTS={
    "into_route":(V,5,(13,12),(13,13),R,(38,38),8,"Tapu Village para Rota 15"),
    "out_route":(R,1,(38,39),(38,38),V,(13,13),2,"Rota 15 para Tapu Village"),
    "into_yard":(R,2,(43,29),(43,30),H,(25,40),8,"Rota 15 para Aether House"),
    "out_yard":(H,1,(25,41),(25,40),R,(43,30),2,"Aether House para Rota 15"),
}
HOUSE_DOOR,HOUSE_LAND=(36,16),(36,17)
SHORE,ISLAND=(34,31),(17,7)
COAST_EXIT=(14,1)

def source(raw,reg):
    out={}
    rows=reg["maps"]
    for mid,(name,shape,digest) in ART.items():
        k="alola:usum:"+name
        b=raw[mid].replace(b"\r\n",b"\n")
        need([a for a,v in rows.items() if v["id"]==mid]==[k] and rows[k]["owner"]=="alola" and
             rows[k]["state"]=="reserved" and sha256(b).hexdigest()==digest,"Aether approach art/owner mismatch")
        v=json.loads(b)
        need(v["size"]==shape and v["map_id"]==mid and not v["functional_transfers"],"Aether approach matrix changed")
        out[mid]=v
    need([j["tile"] for j in out[R]["visual_anchors"][:3]]==[[38,39],[14,0],[43,29]] and
         out[H]["visual_anchors"][-1]["tile"]==[36,16],"Aether House approach anchors moved")
    return out

def mount(raw,village,reg,sheet,index,files):
    known={p.casefold() for p in files}
    need(all(mid not in index and f"map{mid}.rxdata" not in known for mid in ART),"Aether approach IDs occupied")
    maps={k:compile_map(j,sheet) for k,j in source(raw,reg).items()}
    c=maps[V]=loads(village)
    old=dict(c.attrs["@events"]); geometry=layout(c)
    need(geometry[:2]==(78,42) and set(old)=={1,2,3,4},"Aether House approach must follow authentic Tapu Village")
    for key,(mid,i,xy,_,dst,land,dir,label) in PORTS.items():
        add_new(maps[mid],{i:portal(i,"Alola V01: "+label,xy,dst,land,dir,f"{MOD}.{key}?")})
    add_new(maps[H],{2:ev(2,"Alola V01: Porta frontal de Aether House",HOUSE_DOOR,
       [command(355,f"{MOD}.door".encode()),command(0)],"")})
    floor={mid:dry(m,sheet)-{(e.attrs["@x"],e.attrs["@y"]) for e in m.attrs["@events"].values()} for mid,m in maps.items()}
    lower=connected((38,38),floor[R])
    need({(43,30),SHORE}<=lower and not {ISLAND,COAST_EXIT}.intersection(lower),"Route 15 bypasses the water gate")
    need(HOUSE_LAND in connected((25,40),floor[H]),"no approved exterior access to Aether House")
    legs={}
    for tag,m,p,q in [
        ("tapu-west",V,(16,25),(13,13)),("east-yard",R,(38,38),(43,30)),
        ("yard-door",H,(25,40),HOUSE_LAND),("yard-return",H,HOUSE_LAND,(25,40)),
        ("east-return",R,(43,30),(38,38)),
    ]:
        legs[tag]=(m,path(p,q,floor[m]))
    out={i:serialize(m,extra_classes=CLASSES) for i,m in maps.items()}
    need(all(loads(v)==maps[i] for i,v in out.items()) and geometry==layout(c) and
         all(c.attrs["@events"][i]==e for i,e in old.items()),"Aether approach rewrote earlier Tapu geometry/actors")
    return out,legs
