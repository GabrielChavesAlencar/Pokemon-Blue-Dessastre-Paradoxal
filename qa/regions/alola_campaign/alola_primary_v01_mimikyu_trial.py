"""Install Acerola outside for the real Ghostium Z reward and keep authored tiles intact."""
from copy import deepcopy
from alola_primary_v01_opening import add_new,command,dry,ev,layout,need
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

ACEROLA,STAND=(30,17),(30,18)
def mount(blob,sheet):
    m=loads(blob)
    geo=layout(m)
    existing=dict(m.attrs["@events"])
    need(geo[:2]==(58,45) and set(existing)=={1,2} and {ACEROLA,STAND,(28,18)}<=dry(m,sheet),
         "Acerola reward must follow the approved Megamart door")
    actor=ev(3,"Alola V01: Acerola entrega Ghostium Z",ACEROLA,
        [command(355,b"BlueAlolaV01MimikyuTrial.acerola"),command(0)],"NPC 28",repeats=False)
    pages=actor.attrs["@pages"]
    empty=deepcopy(pages.pop())
    empty.attrs["@condition"].attrs["@self_switch_valid"]=False
    pages[0].attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":b"B"})
    pages.insert(0,empty)
    add_new(m,{3:actor})
    out=serialize(m,extra_classes=CLASSES)
    need(loads(out)==m and layout(m)==geo and all(m.attrs["@events"][i]==v for i,v in existing.items()),
         "Mimikyu reward altered the Megamart exterior art or doors")
    floor=dry(m,sheet)-{ACEROLA,(28,17)}
    return out,{"acerola":path((28,18),STAND,floor),"door":path(STAND,(28,18),floor)}
