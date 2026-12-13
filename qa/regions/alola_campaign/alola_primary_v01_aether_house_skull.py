"""Place Lillie and the Skull recruit on the approved Aether House exterior."""
from copy import deepcopy
from alola_primary_v01_opening import add_new, command, dry, ev, layout, need
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

MOD="BlueAlolaV01AetherHouseSkull"
ACTORS={
    "skull":(3,(37,18),(37,19),8,"Recruta da Team Skull diante de Aether House","NPC_USUM_Skull_Grunt_Man"),
    "lillie":(4,(35,18),(35,19),8,"Lillie no pátio de Aether House","AlolaV01LillieKanto"),
}
def mount(raw,sheet):
    m=loads(raw);g=layout(m);old=dict(m.attrs["@events"])
    need(g[:2]==(50,42) and set(old)=={1,2} and old[2].attrs["@x"]==36 and old[2].attrs["@y"]==16,
         "Aether House battle must follow the true house door")
    for k,(i,xy,_,_,name,sprite) in ACTORS.items():
        a=ev(i,"Alola V01: "+name,xy,[command(355,f"{MOD}.{k}".encode()),command(0)],sprite,repeats=False)
        pages=a.attrs["@pages"]
        initial=deepcopy(pages[1])
        initial.attrs["@condition"].attrs["@self_switch_valid"]=False
        pages[0].attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":b"B"})
        pages.insert(0,initial)
        add_new(m,{i:a})
    floor=dry(m,sheet)-{(36,16)}-{z[1] for z in ACTORS.values()}
    legs={}
    for k,xy,q in [
      ("skull",(36,17),(37,19)),("lillie",(37,19),(35,19)),("door",(35,19),(36,17)),
      ("exit",(35,19),(25,40)),
    ]:
        legs[k]=path(xy,q,floor)
    out=serialize(m,extra_classes=CLASSES)
    need(loads(out)==m and layout(m)==g and all(m.attrs["@events"][i]==e for i,e in old.items()),
         "Aether House exterior changed approved tiles or portals")
    return out,legs
