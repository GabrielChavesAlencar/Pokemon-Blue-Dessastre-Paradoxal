"""Mount reviewed Hau'oli Cemetery (6033) and the later Ilima visit."""
from hashlib import sha256
import json
from alola_primary_v01_altar_ceremony import page
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_opening import add_new,command,dry,ev,layout,need
from alola_primary_v01_route2_seam import ATLAS,portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

M,OWNER=6033,"alola:usum:hauoli_cemetery"
ART="020c265540030da86ea57fdf396f3d1b0c6aa6eea15d9fe7f9af5cc04bae8d4f"
MOD="BlueNPC_USUM_HauoliCemetery"
PORTS={
 "into_cemetery":(6011,31,(23,28),(22,28),M,(2,22),6,"Rota 2 para Cemitério de Hau’oli"),
 "into_route2":(M,1,(1,22),(2,22),6011,(22,28),4,"Cemitério de Hau’oli para Rota 2"),
}
ACTORS={
 "ilima":(2,(18,5),(18,6),"Ilima no cemitério","AlolaV01KukuiKanto"),
 "hau":(3,(3,21),(3,22),"Hau no cemitério depois de Mina","NPC_USUM_Hau"),
}
def source(raw,reg):
    b=raw.replace(b"\r\n",b"\n"); r=reg["maps"]
    need([k for k,v in r.items() if v["id"]==M]==[OWNER] and r[OWNER]["owner"]=="alola" and r[OWNER]["state"]=="reserved",
         "Cemetery map ownership conflict")
    need(sha256(b).hexdigest()==ART,"Cemetery matrix changed")
    j=json.loads(b)
    need(j["map_id"]==M and j["size"]==[34,28] and j["tileset_sha256"]==ATLAS and
         not j["functional_transfers"],"Cemetery wrong visual source or atlas")
    return j
def mount(raw,reg,t,index,files,route2,city):
    need(M not in index and f"map{M}.rxdata" not in {p.casefold() for p in files},"Cemetery cannot overwrite an installed map")
    r,c=loads(route2),loads(city); g=layout(r); old=dict(r.attrs["@events"])
    need(g[:2]==(40,36) and 1 in old and layout(c)[:2]==(86,51),"Cemetery needs approved R2 and Hau’oli")
    m=compile_map(source(raw,reg),t)
    maps={6011:r,M:m}
    floors={i:dry(x,t) for i,x in maps.items()}
    for k,(mid,i,xy,where,target,landing,face,label) in PORTS.items():
        need({xy,where}<=floors[mid] and landing in floors[target],"Cemetery traversal must be dry")
        add_new(maps[mid],{i:portal(i,"Alola V01: "+label,xy,target,landing,face,f"{MOD}.cross?(:{k})")})
    for k,(i,xy,where,label,art) in ACTORS.items():
        need({xy,where}<=floors[M],"Petal relay actor stands inside a wall")
        e=ev(i,"Alola V01: "+label,xy,[command(355,f"{MOD}.{k}".encode()),command(0)],art)
        blank=page(e,"","A")
        blank.attrs["@condition"].attrs["@self_switch_valid"]=False
        e.attrs["@pages"][0].attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":b"B"})
        e.attrs["@pages"].insert(0,blank)
        add_new(m,{i:e})
    def walkable(x):
        return dry(x,t)-{(e.attrs["@x"],e.attrs["@y"]) for e in x.attrs["@events"].values()}
    legs={"hauoli":path((84,29),(11,1),walkable(c)),
          "route2":path((13,34),(22,28),walkable(r)),
          "hau":path((2,22),(3,22),walkable(m)),
          "ilima":path((3,22),(18,6),walkable(m)),
          "to_exit":path((18,6),(2,22),walkable(m))}
    a,b=serialize(r,extra_classes=CLASSES),serialize(m,extra_classes=CLASSES)
    need(loads(a)==r and loads(b)==m and layout(r)==g and all(r.attrs["@events"][i]==old[i] for i in old),
         "Cemetery changed approved Route 2, beach, or trials")
    return a,b,legs
