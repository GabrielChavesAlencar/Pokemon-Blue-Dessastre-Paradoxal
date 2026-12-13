"""Third Guzma battle: Aether's approved north garden remains the same map."""
from copy import deepcopy
from alola_primary_v01_opening import add_new,command,dry,ev,layout,need
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

MOD="BlueAlolaV01AetherGuzma"
ACTORS={
    "golbat":(5,(26,20),(26,21),"Recruta Skull da via sul","NPC_USUM_Skull_Grunt_Man","fight(:golbat)"),
    "raticate":(6,(26,17),(26,18),"Recruta Skull da via norte","NPC_USUM_Skull_Grunt_Woman","fight(:raticate)"),
    "watch":(7,(27,14),(27,15),"Vigia Skull da mansão","NPC_USUM_Skull_Grunt_Man","warning"),
    "guzma":(8,(26,12),(26,13),"Guzma em Aether Paradise","AlolaV01SkullGrunt","fight(:guzma)"),
}
def mount(blob,t):
    m=loads(blob);g=layout(m);old=dict(m.attrs["@events"])
    need(g[:2]==(52,43) and set(old)==set(range(1,5)),"Skull garden stage requires the owned bridge, Hau, and both pickups")
    for k,(i,at,_,label,sprite,action) in ACTORS.items():
        v=ev(i,"Alola V01: "+label,at,[command(355,f"{MOD}.{action}".encode()),command(0)],sprite,
             repeats=k=="watch")
        if k!="watch":
            pg=v.attrs["@pages"]
            pg[1].attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":b"A"})
        add_new(m,{i:v})
    d=dry(m,t)
    need(all({at,stand}<=d for _,at,stand,_,_,_ in ACTORS.values()),"a Skull position was drawn over an obstacle")
    f=d-{(e.attrs["@x"],e.attrs["@y"]) for e in m.attrs["@events"].values()}
    steps={};start=(26,11)
    for k in ACTORS:
        at=ACTORS[k][2]; steps[k]=path(start,at,f);start=at
    steps["mansion"]=path(start,(26,11),f)
    out=serialize(m,extra_classes=CLASSES)
    need(loads(out)==m and layout(m)==g and all(m.attrs["@events"][i]==v for i,v in old.items()),
         "garden battles cannot redraw the approved exterior or remove earlier events")
    return out,steps
