"""Install David beside Kiawe without replacing the original Wela trial."""
from alola_primary_v01_altar_ceremony import page
from alola_primary_v01_opening import add_new,command,dry,ev,layout,need
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

def mount(data,tiles):
    a=loads(data); g=layout(a); old=dict(a.attrs["@events"])
    need(g[:2]==(62,62) and set(range(1,17))<=set(old) and
         (old[9].attrs["@x"],old[9].attrs["@y"])==(51,9),"Kiawe's previous arena is missing")
    d=dry(a,tiles);xy,st=(52,10),(52,11)
    need({xy,st}<=d,"David's chosen perch is not dry")
    eid=27
    actor=ev(eid,"Alola V01: David no desafio da Pétala Vermelha",xy,
        [command(355,b"BlueAlolaV01WelaPetals.david"),command(0)],"NPC_USUM_Hiker")
    blank=page(actor,"","A")
    blank.attrs["@condition"].attrs["@self_switch_valid"]=False
    actor.attrs["@pages"][0].attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":b"B"})
    actor.attrs["@pages"].insert(0,blank)
    add_new(a,{eid:actor})
    floor=d-{(e.attrs["@x"],e.attrs["@y"]) for e in a.attrs["@events"].values()}
    path((51,12),st,floor);path(st,(51,10),floor)
    blob=serialize(a,extra_classes=CLASSES)
    need(loads(blob)==a and layout(a)==g and all(a.attrs["@events"][i]==e for i,e in old.items()),
         "Red petal changed Wela's earlier arena or ladder")
    return blob
