"""USUM-specific pre-canyon Skull checkpoint after the island flute."""
from copy import deepcopy
from alola_primary_v01_opening import add_new,command,dry,ev,layout,need
from alola_route01_primary_starter import path
from alola_route01_primary_home import CLASSES
from server.ruby_marshal import loads
from stage import serialize

MOD="BlueAlolaV01PoniSkullGate"
ACTORS={
    "first":(6,(28,10),(28,11),"Primeira recruta no caminho do cânion","NPC_USUM_Skull_Grunt_Woman","fight(:first)"),
    "last":(7,(28,6),(28,7),"Segundo recruta no caminho do cânion","NPC_USUM_Skull_Grunt_Man","fight(:last)"),
    "plumeria":(8,(29,5),(29,6),"Plumeria pede para resgatar Guzma","AlolaV01SkullGrunt","plumeria"),
    "lillie":(9,(27,5),(27,6),"Lillie no portão de Vast Poni Canyon","AlolaV01LillieKanto","lillie"),
}
def mount(blob,wilds,village,t):
    m=loads(blob); w=loads(wilds); v=loads(village)
    g=layout(m); old=dict(m.attrs["@events"])
    need(g[:2]==(52,43) and set(old)==set(range(1,6)) and set(w.attrs["@events"])==set(range(1,18)) and
         set(v.attrs["@events"])==set(range(1,6)),"Skull gate requires the authentic Poni corridor")
    d=dry(m,t)
    for key,(i,xy,st,label,art,call) in ACTORS.items():
        need({xy,st}<=d,"Poni Skull confrontations are not physically accessible")
        e=ev(i,"Alola V01: "+label,xy,[command(355,f"{MOD}.{call}".encode()),command(0)],art,repeats=False)
        pg=e.attrs["@pages"]; blank=deepcopy(pg.pop())
        blank.attrs["@condition"].attrs["@self_switch_valid"]=False
        pg[0].attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":b"B"})
        pg.insert(0,blank)
        add_new(m,{i:e})
    def floor(x):
        return dry(x,t)-{(e.attrs["@x"],e.attrs["@y"]) for e in x.attrs["@events"].values()}
    f=floor(m)
    legs={"village":path((48,24),(26,2),floor(v)),"wilds":path((20,34),(49,41),floor(w))}
    start=(2,31)
    for tag,(_,_,at,_,_,_) in ACTORS.items():
        route=path(start,at,f)
        legs[tag]=route; start=at
    legs["north"]=path(start,(28,1),f)
    out=serialize(m,extra_classes=CLASSES)
    need(loads(out)==m and layout(m)==g and all(m.attrs["@events"][i]==x for i,x in old.items()),
         "Skull gate changed approved passage or artwork")
    return out,legs
