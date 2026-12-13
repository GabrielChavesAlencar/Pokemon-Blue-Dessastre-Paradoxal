"""Exeggutor assistance is a real map interaction; the edition flute is on the pedestal."""
from alola_primary_v01_opening import add_new,command,dry,ev,layout,need
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

MOD="BlueAlolaV01ExeggutorFlute"
ACTORS={
    "up":(6,(24,23),(24,24),"Exeggutor ao pé do patamar","Followers/EXEGGUTOR_1"),
    "down":(7,(21,8),(21,9),"Exeggutor no patamar superior","Followers/EXEGGUTOR_1"),
    "take":(8,(19,5),(19,6),"Pedestal da flauta da versão",""),
}
def mount(blob,t):
    m=loads(blob);g=layout(m);old=dict(m.attrs["@events"])
    need(g[:2]==(52,43) and set(old)==set(range(1,6)),"Flute needs the authentic three rescue actors")
    d=dry(m,t)
    for key,(i,xy,st,label,art) in ACTORS.items():
        need({xy,st}<=d,"Exeggutor ledge placement must use approved dry tiles")
        add_new(m,{i:ev(i,"Alola V01: "+label,xy,[command(355,f"{MOD}.{key}".encode()),command(0)],art)})
    f=d-{(e.attrs["@x"],e.attrs["@y"]) for e in m.attrs["@events"].values()}
    legs={"approach":path((23,25),(24,24),f),"pedestal":path((20,8),(19,6),f),
          "down":path((19,6),(21,9),f),"boat":path((24,24),(50,36),f)}
    out=serialize(m,extra_classes=CLASSES)
    need(loads(out)==m and g==layout(m) and all(m.attrs["@events"][i]==v for i,v in old.items()),
         "Flute placement changed original island or rescue positions")
    return out,legs
