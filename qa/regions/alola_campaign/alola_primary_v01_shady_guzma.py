"""Place the Shady House boss encounter and Nanu's exit scene."""
from copy import deepcopy
from alola_primary_v01_opening import add_new,command,dry,ev,layout,need
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

MOD="BlueAlolaV01ShadyGuzma"
C,I=6008,6070
ACTORS={
    "guzma":(I,12,(16,56),(16,57),8,"Guzma na Shady House","NPC_USUM_Guzma",False,True),
    "yungoos":(I,13,(20,55),(20,56),8,"Yungoos levado para Shady House","Followers/YUNGOOS",False,True),
    "chest":(I,14,(19,54),(19,55),8,"Baú de Buginium Z","object_PokeChest",False,False),
    "nanu":(C,3,(28,10),(28,11),8,"Nanu após o resgate de Yungoos","NPC_USUM_Nanu",True,False),
}
def mount(room,city,outside,inside):
    maps={I:loads(room),C:loads(city)}
    orig={mid:(layout(m),dict(m.attrs["@events"])) for mid,m in maps.items()}
    need(orig[I][0][:2]==(34,67) and set(orig[I][1])==set(range(1,12)) and
         orig[C][0][:2]==(52,43) and set(orig[C][1])=={1,2},"Guzma needs actual Shady roof and Po Town door")
    for k,(m,i,xy,_,_,name,sprite,hidden,erased) in ACTORS.items():
        v=ev(i,"Alola V01: "+name,xy,[command(355,f"{MOD}.{k}".encode()),command(0)],sprite,
             repeats=not (hidden or erased))
        if hidden:
            pages=v.attrs["@pages"]
            empty=deepcopy(pages.pop())
            empty.attrs["@condition"].attrs["@self_switch_valid"]=False
            pages[0].attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":b"B"})
            pages.insert(0,empty)
        add_new(maps[m],{i:v})
    f={i:dry(m,inside if i==I else outside)-{(e.attrs["@x"],e.attrs["@y"]) for e in m.attrs["@events"].values()}
       for i,m in maps.items()}
    paths={}
    for tag,m,a,b in [
       ("chest",I,(16,57),(19,55)),("lair-exit",I,(19,55),(16,65)),
       ("nanu",C,(26,10),(28,11)),("po-exit",C,(28,11),(26,41)),
    ]:
        paths[tag]=(m,path(a,b,f[m]))
    out={m:serialize(v,extra_classes=CLASSES) for m,v in maps.items()}
    need(all(loads(v)==maps[i] and layout(maps[i])==orig[i][0] and
             all(maps[i].attrs["@events"][k]==e for k,e in orig[i][1].items()) for i,v in out.items()),
         "Guzma changed the old roof or Po Town art")
    return out,paths
