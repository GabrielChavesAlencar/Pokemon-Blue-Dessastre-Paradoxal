"""Open the owned S.S. Magikarp dock and approved Exeggutor Island after Hapu."""
import json
from hashlib import sha256
from alola_primary_v01_aether_garden import ATLAS
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_opening import add_new,command,dry,ev,layout,need
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

MID,OWNER=6078,"alola:usum:exeggutor_island"
ART="b4f0be67ebfcc5743d7e325cfa4ec94496d0006c2c4df8a774f6642a98070a8b"
MOD="BlueAlolaV01ExeggutorFerry"
ACTORS={
    "chief":(6009,5,(47,24),(47,25),"Chefe de Seafolk no S.S. Magikarp","NPC_USUM_Veteran_Man"),
    "sailor":(MID,1,(50,35),(50,36),"Condutor do S.S. Magikarp","NPC_USUM_Veteran_Man"),
    "lillie":(MID,2,(48,34),(48,35),"Lillie na praia de Exeggutor Island","AlolaV01LillieKanto"),
}
def source(raw,reg):
    b=raw.replace(b"\r\n",b"\n");r=reg["maps"]
    need([k for k,v in r.items() if v["id"]==MID]==[OWNER] and r[OWNER]["owner"]=="alola" and r[OWNER]["state"]=="reserved",
         "Exeggutor island has another MapID owner")
    need(sha256(b).hexdigest()==ART,"approved Exeggutor island artwork changed")
    j=json.loads(b)
    need(j["map_id"]==MID and j["size"]==[52,43] and j["tileset_sha256"]==ATLAS and not j["functional_transfers"] and
         [a["tile"] for a in j["visual_anchors"]]==[[51,36],[23,24],[19,5]],
         "approved Exeggutor island dock and plateau mismatch")
    return j

def mount(raw,reg,t,index,files,village):
    need(MID not in index and f"map{MID}.rxdata" not in {p.casefold() for p in files},"Exeggutor island cannot replace installed map")
    v=loads(village);g=layout(v);old=dict(v.attrs["@events"])
    need(g[:2]==(52,43) and set(old)=={1,2,3,4},"Exeggutor ferry requires Seafolk's genuine wharf and exits")
    m=compile_map(source(raw,reg),t); maps={6009:v,MID:m}
    d={i:dry(q,t) for i,q in maps.items()}
    for k,(mid,i,xy,st,label,sprite) in ACTORS.items():
        need({xy,st}<=d[mid],"Exeggutor passage actor in a wall")
        add_new(maps[mid],{i:ev(i,"Alola V01: "+label,xy,[command(355,f"{MOD}.{k}".encode()),command(0)],sprite)})
    f={i:d[i]-{(e.attrs["@x"],e.attrs["@y"]) for e in q.attrs["@events"].values()} for i,q in maps.items()}
    legs={"to_chief":path((16,38),(47,25),f[6009]),"to_lillie":path((50,36),(48,35),f[MID]),
          "to_sailor":path((48,35),(50,36),f[MID]),"from_chief":path((48,24),(47,25),f[6009])}
    a,b=serialize(v,extra_classes=CLASSES),serialize(m,extra_classes=CLASSES)
    need(loads(a)==v and loads(b)==m and layout(v)==g and all(v.attrs["@events"][i]==old[i] for i in old),
         "Exeggutor ferry changed older Seafolk events")
    return a,b,legs
