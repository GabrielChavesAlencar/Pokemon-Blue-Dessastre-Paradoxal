"""Three independent capturable Pinsir encounters on the local Exeggutor anchors."""
from alola_primary_v01_opening import add_new,command,dry,ev,layout,need
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

MOD="BlueAlolaV01ExeggutorRescue"
ACTORS={
    "shore":(3,(41,34),(41,35),"Exeggutor ameaçado na orla"),
    "trail":(4,(32,31),(32,32),"Exeggutor ameaçado na trilha"),
    "ridge":(5,(23,24),(23,25),"Exeggutor ameaçado no rochedo"),
}
def mount(blob,t):
    m=loads(blob);g=layout(m);old=dict(m.attrs["@events"])
    need(g[:2]==(52,43) and set(old)=={1,2},"Pinsir encounters need the approved ferry and Lillie")
    d=dry(m,t)
    for k,(i,xy,st,label) in ACTORS.items():
        need({xy,st}<=d,"Exeggutor rescue actor cannot be reached")
        add_new(m,{i:ev(i,"Alola V01: "+label,xy,[command(355,f"{MOD}.interact(:{k})".encode()),command(0)],
             "Followers/EXEGGUTOR_1")})
    f=d-{(v.attrs["@x"],v.attrs["@y"]) for v in m.attrs["@events"].values()}
    p=(48,35); routes={}
    for k,(_,_,st,_) in ACTORS.items():
        routes[k]=path(p,st,f);p=st
    out=serialize(m,extra_classes=CLASSES)
    need(loads(out)==m and g==layout(m) and all(m.attrs["@events"][i]==v for i,v in old.items()),
         "Pinsir stage changed the approved island or ferry")
    return out,routes
