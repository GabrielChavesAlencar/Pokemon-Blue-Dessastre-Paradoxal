"""Three daily USUM berry piles, separate from Grass encounters."""
from alola_primary_v01_opening import add_new,command,dry,ev,layout,need
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

MOD="BlueAlolaV01PoniBerryPiles"
PILES={
    "nw":(14,(9,7),(9,8),"Frutífera noroeste de Poni"),
    "north":(15,(25,16),(25,17),"Frutífera central de Poni"),
    "ne":(16,(44,11),(44,12),"Frutífera nordeste de Poni"),
}
def mount(blob,t):
    m=loads(blob);g=layout(m);old=dict(m.attrs["@events"]);d=dry(m,t)
    need(g[:2]==(52,43) and set(old)==set(range(1,14)),"Poni fruit needs trainer and item witnesses first")
    for k,(i,at,st,label) in PILES.items():
        need({at,st}<=d,"Poni berry pile "+k+" is not walkable")
        add_new(m,{i:ev(i,"Alola V01: "+label,at,[command(355,f"{MOD}.pick(:{k})".encode()),command(0)],"")})
    f=d-{(e.attrs["@x"],e.attrs["@y"]) for e in m.attrs["@events"].values()}
    legs={};p=(50,41)
    for k,(_,_,st,_) in PILES.items():
        legs[k]=path(p,st,f);p=st
    legs["east"]=path(p,(50,41),f)
    out=serialize(m,extra_classes=CLASSES)
    need(loads(out)==m and layout(m)==g and all(m.attrs["@events"][i]==v for i,v in old.items()),
         "Poni fruit changed protected tiles or original actors")
    return out,legs
