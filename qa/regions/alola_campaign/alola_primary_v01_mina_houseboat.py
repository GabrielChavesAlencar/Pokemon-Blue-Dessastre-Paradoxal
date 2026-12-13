"""Connect the approved Mina studio/Whiscash interior without replacing any Poni map."""
from hashlib import sha256
import json
from alola_primary_v01_aether_visit import ATLAS
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_opening import add_new,dry,layout,need
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

OWNER="alola:usum:mina_houseboat"
M=6111
ART="59432db23a03fc8f966d1e45d44477490bee8b619b8f8a48114fcc0ddf3acc93"
PORTS={"into_studio":(6009,6,(37,12),(37,13),M,(11,15),8,"Seafolk Village para casa-barco de Mina"),
       "into_village":(M,1,(11,16),(11,15),6009,(37,13),2,"Casa-barco de Mina para Seafolk Village")}
def source(raw,reg):
    b=raw.replace(b"\r\n",b"\n"); r=reg["maps"]
    need([k for k,v in r.items() if v["id"]==M]==[OWNER] and r[OWNER]["owner"]=="alola" and r[OWNER]["state"]=="reserved",
         "Mina houseboat ID is not reserved for this approved studio")
    need(sha256(b).hexdigest()==ART,"Mina studio approved matrix changed")
    doc=json.loads(b); s=doc["sectors"]
    need(doc["number"]==23 and doc["map_id"] is None and not doc["functional_transfers"] and len(s)==1 and
         s[0]["size"]==[23,18] and s[0]["atlas_sha256"]==ATLAS,"Mina houseboat wrong source or tileset")
    return s[0]
def mount(raw,reg,inside,outside,index,files,village):
    need(M not in index and f"map{M}.rxdata" not in {p.casefold() for p in files},"Mina studio would overwrite a map")
    v=loads(village); g=layout(v); old=dict(v.attrs["@events"])
    need(g[:2]==(52,43) and set(old)=={1,2,3,4,5},"Mina studio would hide the Seafolk or Exeggutor events")
    s=compile_map(source(raw,reg),inside)
    maps={6009:v,M:s}
    floors={6009:dry(v,outside),M:dry(s,inside)}
    for key,(mid,i,xy,where,target,land,face,label) in PORTS.items():
        need({xy,where}<=floors[mid] and land in floors[target],"Mina studio door is not on a dry seam")
        add_new(maps[mid],{i:portal(i,"Alola V01: "+label,xy,target,land,face,f"BlueAlolaV01MinaHouseboat.cross?(:{key})")})
    floors[6009]-={(e.attrs["@x"],e.attrs["@y"]) for e in v.attrs["@events"].values()}
    roads={"from_pier":path((16,38),(37,13),floors[6009]),"to_pier":path((37,13),(16,38),floors[6009])}
    a,b=serialize(v,extra_classes=CLASSES),serialize(s,extra_classes=CLASSES)
    need(loads(a)==v and loads(b)==s and layout(v)==g and all(v.attrs["@events"][i]==old[i] for i in old),
         "Mina studio modified approved Seafolk or ferry")
    return a,b,roads
