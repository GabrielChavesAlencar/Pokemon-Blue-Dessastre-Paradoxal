"""Place Wicke's first-visit farewell on the established Aether dock."""
from alola_primary_v01_opening import add_new, command, dry, ev, layout, need
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

WICKE,STAND=(30,18),(31,18)

def mount(blob,conservation_blob,sheet):
    m=loads(blob)
    garden=loads(conservation_blob)
    need(layout(garden)[:2]==(38,54),"wrong Aether conservation floors")
    old=dict(m.attrs["@events"])
    shape=layout(m)
    f=dry(m,sheet)
    need(shape[:2]==(37,23) and set(old)=={1,2} and {WICKE,STAND}<=f,
         "farewell needs the authentic first Aether dock")
    add_new(m,{3:ev(3,"Alola V01: Wicke na despedida Aether",WICKE,
         [command(355,b"BlueAlolaV01FirstNihilego.wicke"),command(0)],
         "NPC_USUM_Aether_Foundation_Employee_Woman")})
    out=serialize(m,extra_classes=CLASSES)
    need(loads(out)==m and layout(m)==shape and all(m.attrs["@events"][i]==v for i,v in old.items()),
         "Wicke cannot replace other dock actors or tiles")
    return out,path((16,7),STAND,f-{WICKE,(16,6),(29,12)}),path((19,6),(19,21),dry(garden,sheet)-{(19,13),(19,5)})
