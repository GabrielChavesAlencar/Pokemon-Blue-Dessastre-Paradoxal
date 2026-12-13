"""Add Molayne's post-trial mask handoff without touching the approved Roller room."""
from copy import deepcopy
from alola_primary_v01_opening import add_new, command, dry, ev, layout, need
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

MOLAYNE,STAND=(17,65),(17,66)

def mount(blob,sheet):
    m=loads(blob);old=dict(m.attrs["@events"]);g=layout(m)
    d=dry(m,sheet)
    need(g[:2]==(30,72) and set(old)==set(range(1,10)) and {MOLAYNE,STAND}<=d,
         "Sophocles Roller must follow the approved room and search")
    a=ev(10,"Alola V01: Molayne com a máscara de Kukui",MOLAYNE,
          [command(355,b"BlueAlolaV01SophoclesTrial.molayne"),command(0)],"AlolaV01KukuiKanto",repeats=False)
    pages=a.attrs["@pages"]
    empty=deepcopy(pages.pop())
    empty.attrs["@condition"].attrs["@self_switch_valid"]=False
    active=pages[0].attrs["@condition"].attrs
    active["@self_switch_valid"]=True
    active["@self_switch_ch"]=b"B"
    pages.insert(0,empty)
    add_new(m,{10:a})
    out=serialize(m,extra_classes=CLASSES)
    need(loads(out)==m and layout(m)==g and all(m.attrs["@events"][i]==e for i,e in old.items()),
         "Roller quest cannot rewrite other Observatory actors")
    floor=d-{MOLAYNE,(15,65)}
    return out,{"mask":path((15,66),STAND,floor),"panel":path(STAND,(15,66),floor)}
