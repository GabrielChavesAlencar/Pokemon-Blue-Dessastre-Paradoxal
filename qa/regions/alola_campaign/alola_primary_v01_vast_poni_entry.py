"""First Vast Poni Canyon sector and real USUM Recon rematch, no cave shortcut."""
import json
from hashlib import sha256
from alola_primary_v01_aether_garden import ATLAS
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_opening import add_new,command,dry,ev,layout,need
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_starter import path
from alola_route01_primary_home import CLASSES
from server.ruby_marshal import loads
from stage import serialize

MID,OWNER=6079,"alola:usum:vast_poni_canyon"
ART="58087fd912019e6a46ab9bd2a0ae6cd39c5a1b70841b1df8bf94dc39ba8a2ba5"
MOD="BlueAlolaV01VastPoniEntry"
ACTORS={
    "hapu":(2,(12,38),(12,39),"Hapu na entrada de Vast Poni Canyon","NPC_USUM_HAPU"),
    "recon":(3,(12,34),(12,35),"Ultra Recon no início do cânion","AlolaV01KukuiKanto"),
    "lillie":(4,(15,28),(15,29),"Lillie antes da primeira caverna","AlolaV01LillieKanto"),
}
def source(raw,reg):
    b=raw.replace(b"\r\n",b"\n"); r=reg["maps"]
    need([k for k,v in r.items() if v["id"]==MID]==[OWNER] and r[OWNER]["owner"]=="alola" and r[OWNER]["state"]=="reserved",
         "Vast Poni Canyon owner conflict")
    need(sha256(b).hexdigest()==ART,"approved canyon art changed")
    j=json.loads(b)
    need(j["map_id"]==MID and j["size"]==[52,43] and j["tileset_sha256"]==ATLAS and not j["functional_transfers"] and
         [a["tile"] for a in j["visual_anchors"]]==[[11,42],[15,28],[13,17],[37,32],[43,5]],"canyon approved anchors differ")
    return j

def mount(raw,reg,t,index,files,path_blob):
    need(MID not in index and f"map{MID}.rxdata" not in {x.casefold() for x in files},"Vast Poni cannot replace live map")
    before=loads(path_blob);g=layout(before);old=dict(before.attrs["@events"])
    need(g[:2]==(52,43) and set(old)==set(range(1,10)) and {(28,1),(28,2)}<=dry(before,t),
         "canyon gate requires the genuine Ancient Poni approach")
    m=compile_map(source(raw,reg),t)
    add_new(before,{10:portal(10,"Alola V01: Ancient Poni para Vast Poni Canyon",(28,1),MID,(11,40),8,f"{MOD}.cross?(:in_canyon)")})
    add_new(m,{1:portal(1,"Alola V01: Vast Poni Canyon para Ancient Poni",(11,41),6075,(28,2),2,f"{MOD}.cross?(:out_canyon)")})
    d=dry(m,t)
    need({(11,41),(11,40)}<=d,"canyon entry and landing must stay physically valid")
    for k,(i,xy,st,label,art) in ACTORS.items():
        need({xy,st}<=d,"canyon first actors touch a wall")
        add_new(m,{i:ev(i,"Alola V01: "+label,xy,[command(355,f"{MOD}.{k}".encode()),command(0)],art)})
    f=d-{(e.attrs["@x"],e.attrs["@y"]) for e in m.attrs["@events"].values()}
    steps={}; at=(11,40)
    for k,(_,_,stand,_,_) in ACTORS.items():
        steps[k]=path(at,stand,f);at=stand
    steps["exit"]=path(at,(11,40),f)
    a,b=serialize(before,extra_classes=CLASSES),serialize(m,extra_classes=CLASSES)
    need(loads(a)==before and loads(b)==m and layout(before)==g and all(before.attrs["@events"][i]==v for i,v in old.items()),
         "canyon entry changed Ancient Poni Path callbacks")
    return a,b,steps
