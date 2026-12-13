"""Malie's approved dock, Charizard landing, and Nanu's real Grand Trial actors."""
from copy import deepcopy
from alola_primary_v01_opening import add_new,command,dry,ev,layout,need
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

MOD="BlueAlolaV01NanuGrandTrial"
LAND=(82,47)
ACTORS={
    "nanu":(8,(81,46),(81,47),8,"Nanu grande prova em Malie","NPC_USUM_Nanu"),
    "gladion":(9,(85,47),(85,48),8,"Gladion prepara retorno a Aether Paradise","AlolaV01SkullGrunt"),
}
def mount(blob,s):
    m=loads(blob);g=layout(m);old=dict(m.attrs["@events"])
    need(g[:2]==(94,52) and set(old)==set(range(1,8)),
         "Nanu's Grand Trial needs the authenticated Malie dock and all earlier exits")
    for key,(i,xy,_,_,label,sprite) in ACTORS.items():
        v=ev(i,"Alola V01: "+label,xy,[command(355,f"{MOD}.{key}".encode()),command(0)],sprite,repeats=False)
        pages=v.attrs["@pages"]
        empty=deepcopy(pages.pop())
        empty.attrs["@condition"].attrs["@self_switch_valid"]=False
        pages[0].attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":b"B"})
        pages.insert(0,empty)
        add_new(m,{i:v})
    floor=dry(m,s)-{(e.attrs["@x"],e.attrs["@y"]) for e in m.attrs["@events"].values()}
    legs={
        "nanu":path(LAND,(81,47),floor),
        "gladion":path((81,47),(85,48),floor),
    }
    out=serialize(m,extra_classes=CLASSES)
    need(loads(out)==m and layout(m)==g and all(m.attrs["@events"][i]==e for i,e in old.items()),
         "Nanu cannot change Malie's art or prior exits")
    return out,legs
