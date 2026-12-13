"""Stage the six USUM Poni Wilds fights without changing wild terrain or links."""
from alola_primary_v01_opening import add_new,command,dry,ev,layout,need
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

MOD="BlueAlolaV01PoniWildsTrainers"
ACTORS={
    "elwood":(3,(21,30),(21,31),"Elwood de Poni Wilds","NPC_USUM_AceTrainer_Man","fight(:elwood)"),
    "couple":(4,(34,25),(34,26),"Cara e Douglas em Poni Wilds","AlolaV01MomKanto","fight(:couple)"),
    "douglas":(5,(35,25),(35,26),"Douglas em Poni Wilds","NPC_USUM_Black_Belt","couple_hint"),
    "lindsey":(6,(13,15),(13,16),"Lindsey de Poni Wilds","NPC_USUM_AceTrainer_Woman","fight(:lindsey)"),
    "kekoa":(7,(30,8),(30,9),"Kekoa de Poni Wilds","NPC_USUM_AceTrainer_Man","fight(:kekoa)"),
    "fil":(8,(43,28),(43,29),"Cozinheiro Fil em Poni Wilds","NPC_USUM_Cook","fight(:fil)"),
    "julia":(9,(46,19),(46,20),"Julia no desafio de Poni Wilds","AlolaV01LillieKanto","fight(:julia)"),
}
def mount(blob,t):
    m=loads(blob);g=layout(m);old=dict(m.attrs["@events"])
    need(g[:2]==(52,43) and set(old)=={1,2},"Poni trainers need the physical village and beach exits")
    d=dry(m,t)
    for key,(i,at,stand,label,sprite,cmd) in ACTORS.items():
        need({at,stand}<=d,"Poni trainer "+key+" is not on an accessible tile")
        add_new(m,{i:ev(i,"Alola V01: "+label,at,[command(355,f"{MOD}.{cmd}".encode()),command(0)],sprite)})
    f=d-{(e.attrs["@x"],e.attrs["@y"]) for e in m.attrs["@events"].values()}
    start=(50,41); j=ACTORS["julia"][2]
    legs={"pre_julia":path(start,j,f),"pre_back":path(j,start,f)}
    for k in ["elwood","couple","lindsey","kekoa","fil","julia"]:
        to=ACTORS[k][2];legs[k]=path(start,to,f);start=to
    legs["east"]=path(start,(50,41),f)
    out=serialize(m,extra_classes=CLASSES)
    need(loads(out)==m and g==layout(m) and all(m.attrs["@events"][i]==v for i,v in old.items()),
         "Poni trainers changed protected wild terrain or active exits")
    return out,legs
