"""Stage the three trainers in the canyon's final valley."""
from alola_primary_v01_opening import add_new,command,dry,ev,layout,need
from alola_route01_primary_starter import path
from alola_route01_primary_home import CLASSES
from server.ruby_marshal import loads
from stage import serialize

MOD="BlueAlolaV01VastPoniFinalValley"
ACTORS={
    "hiroshi":(11,(40,14),(40,15),"Hiroshi no vale final do cânion","NPC_USUM_AceTrainer_Man","fight(:hiroshi)"),
    "heather":(12,(41,12),(41,13),"Heather no vale final do cânion","NPC_USUM_Veteran_Woman","fight(:heather)"),
    "eric":(13,(42,9),(42,10),"Eric no vale final do cânion","NPC_USUM_Veteran_Man","fight(:eric)"),
    "lillie":(14,(42,6),(42,7),"Lillie no portão da prova sem capitão","AlolaV01LillieKanto","lillie"),
}
def mount(blob,t):
    m=loads(blob);g=layout(m);old=dict(m.attrs["@events"])
    need(g[:2]==(52,43) and set(old)==set(range(1,11)),"final valley requires all three galleries to be properly mounted")
    d=dry(m,t)
    for key,(i,xy,st,label,art,call) in ACTORS.items():
        need({xy,st}<=d,"final valley actor clashes with the approved canyon terrain")
        add_new(m,{i:ev(i,"Alola V01: "+label,xy,[command(355,f"{MOD}.{call}".encode()),command(0)],art)})
    f=d-{(e.attrs["@x"],e.attrs["@y"]) for e in m.attrs["@events"].values()}
    start=(43,6); steps={}
    for k,(_,_,stand,_,_,_) in ACTORS.items():
        steps[k]=path(start,stand,f);start=stand
    steps["trial"]=path(start,(43,6),f)
    out=serialize(m,extra_classes=CLASSES)
    need(loads(out)==m and layout(m)==g and all(m.attrs["@events"][i]==e for i,e in old.items()),
         "valley trainers cannot change cave mouths or previously approved tiles")
    return out,steps
