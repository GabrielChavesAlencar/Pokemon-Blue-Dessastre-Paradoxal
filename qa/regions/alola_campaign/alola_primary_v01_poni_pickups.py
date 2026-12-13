"""Bind the USUM one-time items and sticker in Poni's two approved exteriors."""
from alola_primary_v01_opening import add_new,command,dry,ev,layout,need
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

MOD="BlueAlolaV01PoniPickups"
PICKUPS={
    "candy":(6074,10,(10,8),(10,9),"Rare Candy junto às pedras",""),
    "potion":(6074,11,(45,26),(45,27),"Max Potion na grama nordeste","Object ball"),
    "dusk":(6074,12,(22,32),(22,33),"Dusk Stone acima da rampa","Object ball"),
    "sticker":(6074,13,(48,39),(48,40),"Adesivo no muro de Poni Wilds",""),
    "repel":(6073,2,(38,5),(38,6),"Max Repel de Poni Beach","Object ball"),
}

def mount(w,b,t):
    maps={6074:loads(w),6073:loads(b)}; old={i:dict(m.attrs["@events"]) for i,m in maps.items()}
    shapes={i:layout(m) for i,m in maps.items()}
    need(all(x[:2]==(52,43) for x in shapes.values()) and set(old[6074])==set(range(1,10)) and set(old[6073])=={1},
         "Poni pickups require trainers on 6074 and the existing beach seam")
    d={i:dry(m,t) for i,m in maps.items()}
    for key,(mid,i,at,st,label,sprite) in PICKUPS.items():
        need({at,st}<=d[mid],"Poni item does not have a physical approach")
        v=ev(i,"Alola V01: "+label,at,[command(355,f"{MOD}.take(:{key})".encode()),command(0)],sprite,repeats=False)
        add_new(maps[mid],{i:v})
    floors={i:d[i]-{(e.attrs["@x"],e.attrs["@y"]) for e in m.attrs["@events"].values()} for i,m in maps.items()}
    routes={}; p=(50,41)
    for tag in ("dusk","candy","potion","sticker"):
        st=PICKUPS[tag][3]
        routes[tag]=path(p,st,floors[6074]);p=st
    routes["beach"]=path(p,(3,25),floors[6074])
    routes["repel"]=path((49,35),(38,6),floors[6073])
    routes["from_repel"]=path((38,6),(49,35),floors[6073])
    routes["east"]=path((3,25),(50,41),floors[6074])
    out={i:serialize(m,extra_classes=CLASSES) for i,m in maps.items()}
    need(all(loads(out[i])==m and layout(m)==shapes[i] and all(m.attrs["@events"][k]==v for k,v in old[i].items())
             for i,m in maps.items()),"Poni items altered prior map pages or tiles")
    return out,routes
