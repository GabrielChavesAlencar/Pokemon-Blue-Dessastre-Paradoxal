"""Put Lana beside the existing Mallow without changing Lush Jungle's previous trial."""
from alola_primary_v01_altar_ceremony import page
from alola_primary_v01_opening import add_new,command,dry,ev,layout,need
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

def mount(blob,tiles):
    a=loads(blob); g=layout(a); old=dict(a.attrs["@events"])
    need(g[:2]==(72,52) and set(old)==set(range(1,17)),"Petal relay requires completed Lush Jungle geometry")
    xy,st=(15,49),(15,50)
    floor=dry(a,tiles)
    need({xy,st}<=floor,"Lana petal event must stand on a dry lane")
    e=ev(17,"Alola V01: Lana na trilha das pétalas",xy,
         [command(355,b"BlueAlolaV01LushPetals.lana"),command(0)],"AlolaV01MomKanto")
    blank=page(e,"","A")
    blank.attrs["@condition"].attrs["@self_switch_valid"]=False
    e.attrs["@pages"][0].attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":b"B"})
    e.attrs["@pages"].insert(0,blank)
    add_new(a,{17:e})
    floor-={(p.attrs["@x"],p.attrs["@y"]) for p in a.attrs["@events"].values()}
    legs={"lana":path((16,50),st,floor),"mallow":path(st,(16,49),floor),"back_to_lana":path((16,49),st,floor)}
    b=serialize(a,extra_classes=CLASSES)
    need(loads(b)==a and layout(a)==g and all(a.attrs["@events"][i]==v for i,v in old.items()),
         "Petal relay changed Lush Jungle's trial")
    return b,legs
