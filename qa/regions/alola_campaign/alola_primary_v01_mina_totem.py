"""Mount the Totem at the approved central mat without moving Mina's furniture."""
from alola_primary_v01_altar_ceremony import page
from alola_primary_v01_opening import add_new,command,dry,ev,layout,need
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

def mount(raw,tiles):
    m=loads(raw); g=layout(m); old=dict(m.attrs["@events"])
    need(g[:2]==(23,18) and set(old)=={1,2},"The Totem needs the original Whiscash studio and Mina")
    xy,st=(11,11),(11,12); land=dry(m,tiles)
    need({xy,st}<=land,"The Ribombee area is not walkable")
    e=ev(3,"Alola V01: Totem Ribombee na casa-barco",xy,
        [command(355,b"BlueAlolaV01MinaTotem.totem"),command(0)],"Followers/RIBOMBEE")
    blank=page(e,"","A"); blank.attrs["@condition"].attrs["@self_switch_valid"]=False
    e.attrs["@pages"][0].attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":b"B"})
    e.attrs["@pages"].append(page(e,"","D"))
    e.attrs["@pages"].insert(0,blank)
    add_new(m,{3:e})
    path((12,8),st,land-{xy,(11,16),(12,7)})
    blob=serialize(m,extra_classes=CLASSES)
    need(loads(blob)==m and layout(m)==g and all(m.attrs["@events"][i]==v for i,v in old.items()),
         "Mina Totem changed studio or failed to preserve Mina")
    return blob
