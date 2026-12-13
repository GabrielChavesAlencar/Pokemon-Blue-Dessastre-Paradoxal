"""Laboratory search: the approved 6090 sectors gain encounters and research."""
from copy import deepcopy
from alola_primary_v01_opening import add_new,command,dry,ev,layout,need
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

MOD="BlueAlolaV01AetherLabSearch"
MAN="NPC_USUM_Aether_Foundation_Employee_Man"
WOMAN="NPC_USUM_Aether_Foundation_Employee_Woman"
ACTORS={
    "muk":(7,(10,8),(10,9),"Aether B2F: guarda oeste",MAN,"fight(:muk)"),
    "magneton":(8,(20,8),(20,9),"Aether B2F: guarda central",MAN,"fight(:magneton)"),
    "porygon":(9,(27,8),(27,9),"Aether B2F: guarda leste",MAN,"fight(:porygon)"),
    "duo":(10,(36,34),(36,35),"Laboratório B: dupla Aether",MAN,"fight(:duo)"),
    "employee":(11,(37,34),(37,35),"Laboratório B: segunda funcionária",WOMAN,"hint"),
    "cosmog":(12,(43,28),(43,29),"Laboratório B: caderno de Cosmog","","read(:cosmog)"),
    "research":(13,(44,36),(44,37),"Laboratório B: computador de pesquisa","","read(:research)"),
    "restore":(14,(17,34),(17,35),"Laboratório A: Full Restore","Object ball","restore"),
}

def mount(blob,tileset):
    m=loads(blob);g=layout(m);events=m.attrs["@events"];old=deepcopy(events)
    need(g[:2]==(48,41) and set(old)==set(range(1,7)),"lab search needs owned hall and both approved rooms")
    for k,(i,at,_,label,sprite,action) in ACTORS.items():
        v=ev(i,"Alola V01: "+label,at,[command(355,f"{MOD}.{action}".encode()),command(0)],sprite,
             repeats=k in {"cosmog","research"})
        if k not in {"cosmog","research"}:
            pages=v.attrs["@pages"]
            # Page two turns on only when a particular battle/pickup has been cleared.
            blank=pages[1]
            blank.attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":b"A"})
        add_new(m,{i:v})
    d=dry(m,tileset)
    need(all({at,stand}<=d for _,at,stand,_,_,_ in ACTORS.values()),"B2F actor/stand intersects a wall")
    floor=d-{(e.attrs["@x"],e.attrs["@y"]) for e in events.values()}
    steps={}; start=(6,8)
    for k in ("muk","magneton","porygon"):
        at=ACTORS[k][2]; steps[k]=path(start,at,floor); start=at
    steps["door_b"]=path(start,(33,8),floor)
    start=(36,38)
    for k in ("duo","cosmog","research"):
        at=ACTORS[k][2];steps[k]=path(start,at,floor);start=at
    steps["leave_b"]=path(start,(36,38),floor)
    steps["door_a"]=path((33,8),(15,8),floor)
    steps["restore"]=path((11,37),ACTORS["restore"][2],floor)
    steps["leave_a"]=path(ACTORS["restore"][2],(11,37),floor)
    steps["lift"]=path((15,8),(4,8),floor)
    result=serialize(m,extra_classes=CLASSES)
    need(loads(result)==m and layout(m)==g and all(events[i]==v for i,v in old.items()),
         "lab search changed the corridor or an approved link")
    return result,steps
