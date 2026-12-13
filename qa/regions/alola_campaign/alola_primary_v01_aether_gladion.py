"""Revisit the real Aether House and introduce Gladion and Kahuna Nanu."""
from copy import deepcopy
from alola_primary_v01_opening import add_new,command,dry,ev,layout,need
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

I,Y,R=6103,6067,6024
MOD="BlueAlolaV01AetherHouseGladion"
ACTORS={
    "gladion":(I,9,(17,9),(17,10),8,"Gladion na volta a Aether House","AlolaV01SkullGrunt"),
    "yungoos":(I,10,(10,10),(10,11),8,"Yungoos de volta à Aether House","Followers/YUNGOOS"),
    "nanu":(Y,8,(36,18),(36,19),8,"Nanu convida para a grande prova","NPC_USUM_Nanu"),
}
def mount(raw12,rawyard,rawroute,outside,inside):
    maps={I:loads(raw12),Y:loads(rawyard),R:loads(rawroute)}
    sizes=[(I,(26,35),8),(Y,(50,42),7),(R,(48,48),5)]
    old={m:(layout(v),dict(v.attrs["@events"])) for m,v in maps.items()}
    need(all(old[m][0][:2]==sh and set(old[m][1])==set(range(1,n+1)) for m,sh,n in sizes),
         "reunion must follow real return from Po Town via Sharpedo and Aether House")
    for key,(m,i,p,_,_,label,sprite) in ACTORS.items():
        v=ev(i,"Alola V01: "+label,p,[command(355,f"{MOD}.{key}".encode()),command(0)],sprite,repeats=False)
        pages=v.attrs["@pages"]
        blank=deepcopy(pages.pop())
        blank.attrs["@condition"].attrs["@self_switch_valid"]=False
        pages[0].attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":b"B"})
        pages.insert(0,blank)
        add_new(maps[m],{i:v})
    floors={i:dry(m,inside if i==I else outside)-{(e.attrs["@x"],e.attrs["@y"]) for e in m.attrs["@events"].values()}
            for i,m in maps.items()}
    paths={}
    for tag,m,a,b in [
       ("shore-to-house",R,(34,27),(43,30)),("reunion",I,(13,14),(17,10)),
       ("interior-exit",I,(17,10),(13,14)),("nanu",Y,(36,17),(36,19)),("yard-exit",Y,(36,19),(25,40)),
    ]:
        paths[tag]=(m,path(a,b,floors[m]))
    out={m:serialize(maps[m],extra_classes=CLASSES) for m in (I,Y)}
    need(all(loads(v)==maps[i] and layout(maps[i])==old[i][0] and
        all(maps[i].attrs["@events"][n]==e for n,e in old[i][1].items()) for i,v in out.items()),
        "Aether reunion changed approved arts or original plot actors")
    return out,paths
