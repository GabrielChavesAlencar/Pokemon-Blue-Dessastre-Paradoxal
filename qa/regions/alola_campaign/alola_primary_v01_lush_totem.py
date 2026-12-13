"""Install Kukui at the clearing after the approved Mallow foraging layout."""
from alola_primary_v01_opening import add_new, command, dry, ev, layout, need
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

KUKUI=(18,49)
STAND=(17,49)

def mount(blob,sheet):
    m=loads(blob)
    old=dict(m.attrs["@events"])
    g=layout(m)
    land=dry(m,sheet)
    need(g[:2]==(72,52) and set(old)==set(range(1,16)) and {KUKUI,STAND}<=land,
         "Kukui requires the approved forest center")
    add_new(m,{16:ev(16,"Alola V01: Kukui após o Totem",[18,49],
                 [command(355,b"BlueAlolaV01LushTotem.kukui"),command(0)],"AlolaV01KukuiKanto")})
    b=serialize(m,extra_classes=CLASSES)
    need(loads(b)==m and layout(m)==g and all(m.attrs["@events"][i]==e for i,e in old.items()),"Totem altered other actors")
    floor=land-{KUKUI,(16,48)}
    return b,{"kukui":path((16,49),STAND,floor),"mallow":path(STAND,(16,49),floor)}
