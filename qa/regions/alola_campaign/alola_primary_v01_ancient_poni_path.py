"""Ancient Poni Path: connect the reviewed western gate and introduce Hapu."""
import json
from hashlib import sha256
from alola_primary_v01_aether_garden import ATLAS
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_opening import add_new,command,dry,ev,layout,need
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

MID,OWNER=6075,"alola:usum:ancient_poni_path"
ART="c10e1e9294c71dff66657c8d3677fb39d3a147a66b6ceb20d439c4d81f54e1d1"
MOD="BlueAlolaV01AncientPoniPath"
ACTORS={
    "hapu":(2,(17,20),(17,21),"Hapu diante da sua casa","NPC_USUM_HAPU"),
    "mudsdale":(3,(14,20),(14,21),"Mudsdale de Hapu","Followers/MUDSDALE"),
    "grandma":(4,(15,21),(15,22),"Avó de Hapu em Ancient Poni Path","AlolaV01MomKanto"),
}
def source(raw,reg):
    b=raw.replace(b"\r\n",b"\n"); r=reg["maps"]
    need([k for k,v in r.items() if v["id"]==MID]==[OWNER] and r[OWNER]["owner"]=="alola" and
         r[OWNER]["state"]=="reserved","Ancient Poni Path ownership mismatch")
    need(sha256(b).hexdigest()==ART,"Ancient Poni Path approved art changed")
    j=json.loads(b)
    need(j["map_id"]==MID and j["size"]==[52,43] and j["tileset_sha256"]==ATLAS and not j["functional_transfers"] and
         [a["tile"] for a in j["visual_anchors"]]==[[0,31],[28,0],[51,28],[27,42],[16,20]],
         "Ancient Poni Path geometry differs from the approved route")
    return j

def mount(raw,reg,t,index,files,wilds):
    need(MID not in index and f"map{MID}.rxdata" not in {s.casefold() for s in files},
         "Ancient Poni Path cannot override another map")
    w=loads(wilds); shape=layout(w); old=dict(w.attrs["@events"])
    need(shape[:2]==(52,43) and set(old)==set(range(1,17)) and {(49,41),(50,41)}<=dry(w,t),
         "Ancient path requires the existing Poni Wilds eastern approach")
    m=compile_map(source(raw,reg),t)
    add_new(w,{17:portal(17,"Alola V01: Poni Wilds para Ancient Poni Path",(50,41),MID,(2,31),6,f"{MOD}.cross?(:into_path)")})
    add_new(m,{1:portal(1,"Alola V01: Ancient Poni Path para Poni Wilds",(1,31),6074,(49,41),4,f"{MOD}.cross?(:back_to_wilds)")})
    d=dry(m,t)
    for key,(i,at,st,label,art) in ACTORS.items():
        need({at,st}<=d,"Hapu family member intersects an obstacle")
        add_new(m,{i:ev(i,"Alola V01: "+label,at,[command(355,f"{MOD}.{key}".encode()),command(0)],art,
                        repeats=key=="grandma")})
    f=d-{(e.attrs["@x"],e.attrs["@y"]) for e in m.attrs["@events"].values()}
    legs={"hapu":path((2,31),(17,21),f),"grandma":path((17,21),(15,22),f),
          "south":path((15,22),(27,41),f),"return":path((27,41),(2,31),f),
          "from_south":path((27,41),(15,22),f)}
    out1,out2=serialize(w,extra_classes=CLASSES),serialize(m,extra_classes=CLASSES)
    need(loads(out1)==w and loads(out2)==m and layout(w)==shape and all(w.attrs["@events"][i]==v for i,v in old.items()),
         "Ancient Poni path cannot alter earlier Wilds events or art")
    return out1,out2,legs
