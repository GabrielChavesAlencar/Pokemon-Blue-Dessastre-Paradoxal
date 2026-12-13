"""Install Hapu's USUM ceremony in the already solved Hope altar."""
from alola_primary_v01_opening import add_new,command,dry,ev,layout,need
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

MOD="BlueAlolaV01HapuCeremony"
ACTORS={
    "hapu":(6,(29,7),(29,8),"Cerimônia de Hapu no altar","NPC_USUM_HAPU"),
    "lillie":(7,(27,9),(27,10),"Lillie na cerimônia de Hapu","AlolaV01LillieKanto"),
}
def mount(blob,t):
    m=loads(blob);g=layout(m);old=dict(m.attrs["@events"])
    need(g[:2]==(39,28) and set(old)==set(range(1,6)),"Hapu ceremony requires Machamp puzzle and its child map")
    d=dry(m,t)
    for k,(i,xy,st,label,sprite) in ACTORS.items():
        need({xy,st}<=d,"Hapu ceremony actor not on approved altar floor")
        add_new(m,{i:ev(i,"Alola V01: "+label,xy,[command(355,f"{MOD}.{k}".encode()),command(0)],sprite)})
    f=d-{(e.attrs["@x"],e.attrs["@y"]) for e in m.attrs["@events"].values()}
    legs={"hapu":path((29,13),(29,8),f),"exit":path((29,8),(29,13),f),
          "foyer":path((9,4),(9,25),f-{(9,11),(11,10)})}
    out=serialize(m,extra_classes=CLASSES)
    need(loads(out)==m and layout(m)==g and all(m.attrs["@events"][i]==v for i,v in old.items()),
         "Hapu ceremony cannot change puzzle segments or artwork")
    return out,legs
