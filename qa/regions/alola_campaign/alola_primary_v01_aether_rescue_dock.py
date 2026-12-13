"""Second Aether visit staged on the same approved B1F; no duplicate map."""
from copy import deepcopy
from alola_primary_v01_opening import add_new,command,dry,ev,layout,need
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

MOD="BlueAlolaV01AetherRescueDock"
LAND=(31,19)
LIFT=(16,6)
# The dock keeps open navigation; the elevator checks the six real wins.
ACTORS={
    "loading":(4,(30,16),(30,17),"Aether: corredor de desembarque","NPC_USUM_Aether_Foundation_Employee_Man"),
    "crates":(5,(21,12),(21,13),"Aether: pilhas de caixas","NPC_USUM_Aether_Foundation_Employee_Woman"),
    "west":(6,(7,13),(7,14),"Aether: área de carga","NPC_USUM_Aether_Foundation_Employee_Woman"),
    "south":(7,(17,17),(17,18),"Aether: corredor sul","NPC_USUM_Aether_Foundation_Employee_Man"),
    "central":(8,(13,8),(13,9),"Aether: corredor central","NPC_USUM_Aether_Foundation_Employee_Man"),
    "elevator":(9,(18,6),(18,7),"Aether: guarda do elevador","NPC_USUM_Aether_Foundation_Employee_Man"),
}

def mount(blob,tileset):
    m=loads(blob); g=layout(m); old=deepcopy(m.attrs["@events"])
    need(g[:2]==(37,23) and set(old)=={1,2,3},"rescue needs the authenticated first-visit dock and Wicke's return")
    need((old[1].attrs["@x"],old[1].attrs["@y"])==LIFT,"dock lift no longer aligned with the approved map")
    # Faba and first-visit Wicke keep their original pages; they are not by the boat on the second visit.
    for i in (2,3):
        f=m.attrs["@events"][i]; blank=deepcopy(f.attrs["@pages"][0])
        blank.attrs["@graphic"].attrs["@character_name"]=b""
        blank.attrs["@through"]=True
        blank.attrs["@list"]=[command(0)]
        blank.attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":b"C"})
        f.attrs["@pages"].append(blank)
    for key,(i,xy,_,label,sprite) in ACTORS.items():
        v=ev(i,"Alola V01: "+label,xy,[command(355,f"{MOD}.interact(:{key})".encode()),command(0)],sprite,repeats=False)
        pages=v.attrs["@pages"]; empty=deepcopy(pages.pop())
        empty.attrs["@condition"].attrs["@self_switch_valid"]=False
        pages[0].attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":b"B"})
        pages.insert(0,empty)
        add_new(m,{i:v})
    floor=dry(m,tileset)-{LIFT,*[a[1] for a in ACTORS.values()]}
    start=LAND; legs={}
    for key,a in ACTORS.items():
        legs[key]=path(start,a[2],floor)
        start=a[2]
    legs["lift"]=path(start,(16,7),floor)
    out=serialize(m,extra_classes=CLASSES)
    need(loads(out)==m and layout(m)==g and m.attrs["@events"][1]==old[1] and
         all(m.attrs["@events"][i].attrs["@pages"][:-1]==old[i].attrs["@pages"] for i in (2,3)),"second visit changed the first visit or dock geometry")
    return out,legs
