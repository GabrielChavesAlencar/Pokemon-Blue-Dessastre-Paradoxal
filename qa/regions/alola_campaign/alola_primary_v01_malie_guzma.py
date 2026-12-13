"""Bind Guzma's return to authentic, pre-existing Malie and Hokulani maps."""
from copy import deepcopy
from alola_primary_v01_opening import add_new, command, dry, layout, ev, need
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

EVENTS={
  3:((52,27),"Guzma em Malie","NPC_USUM_Guzma","BlueAlolaV01MalieGuzma.guzma"),
  4:((49,26),"Recruta da Team Skull diante de Kukui","NPC_USUM_Skull_Grunt_Woman",""),
  5:((52,26),"Recruta da Team Skull com Guzma","NPC_USUM_Skull_Grunt_Man",""),
}

def floor(m,tiles):
    return dry(m,tiles)-{(e.attrs["@x"],e.attrs["@y"]) for e in m.attrs["@events"].values()}

def mount(garden,city,ten,summit,obs,outside,inside):
    g,c,t,m,o=map(loads,(garden,city,ten,summit,obs))
    old=dict(g.attrs["@events"])
    base=layout(g)
    n=[set(x.attrs["@events"]) for x in (g,c,t,m,o)]
    need(base[:2]==(75,64) and n==[set(range(1,m+1)) for m in (2,6,5,8,10)],
         "Guzma return requires Garden, city, and the real Hokulani gates")
    for i,(xy,label,sprite,script) in EVENTS.items():
        commands=([command(355,script.encode())] if script else [])+[command(0)]
        a=ev(i,"Alola V01: "+label,xy,commands,sprite,repeats=False)
        pages=a.attrs["@pages"]
        empty=deepcopy(pages.pop())
        empty.attrs["@condition"].attrs["@self_switch_valid"]=False
        pages[0].attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":b"B"})
        pages.insert(0,empty)
        add_new(g,{i:a})
    specs=[
        ("hall-exit",6060,o,inside,(23,23),(14,27)),
        ("summit-bus",6059,m,outside,(21,10),(14,15)),
        ("ten-to-malie",6019,t,outside,(5,5),(47,25)),
        ("city-to-garden",6006,c,outside,(1,49),(51,34)),
        ("garden-kukui",6057,g,outside,(37,61),(50,28)),
        ("garden-boss",6057,g,outside,(50,28),(52,28)),
        ("garden-back",6057,g,outside,(52,28),(50,28)),
    ]
    walks={label:(mid,path(a,b,floor(level,tiles))) for label,mid,level,tiles,a,b in specs}
    out=serialize(g,extra_classes=CLASSES)
    need(loads(out)==g and layout(g)==base and all(g.attrs["@events"][i]==e for i,e in old.items()),
         "Guzma cannot change the approved Garden or its old actors")
    return out,walks
