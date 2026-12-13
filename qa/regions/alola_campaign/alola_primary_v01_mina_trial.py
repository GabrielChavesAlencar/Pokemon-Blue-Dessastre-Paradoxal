"""Place Mina in the already approved houseboat, independently of later petal stops."""
from alola_primary_v01_opening import add_new,command,dry,ev,layout,need
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

def mount(data,tiles):
    a=loads(data); g=layout(a); old=dict(a.attrs["@events"])
    need(g[:2]==(23,18) and set(old)=={1},"Mina cannot overwrite the studio doorway")
    spot=(12,7)
    add_new(a,{2:ev(2,"Alola V01: Mina no ateliê do barco Whiscash",spot,
         [command(355,b"BlueAlolaV01MinaTrial.mina"),command(0)],"AlolaV01MomKanto")})
    walk=path((11,15),(12,8),dry(a,tiles)-{spot,(11,16)})
    blob=serialize(a,extra_classes=CLASSES)
    need(loads(blob)==a and layout(a)==g and a.attrs["@events"][1]==old[1],"Mina changed the room or its exit")
    return blob,walk
