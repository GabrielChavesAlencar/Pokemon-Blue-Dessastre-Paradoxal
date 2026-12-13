"""Wire the visually sourced third gallery without replacing approved galleries."""
import json
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_opening import add_new,command,connected,dry,ev,layout,need
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_starter import path
from alola_route01_primary_home import CLASSES
from server.ruby_marshal import loads
from stage import serialize

MID,OWNER=6110,"alola:usum:vast_poni_canyon_third_cave"
EVIDENCE="alola:canyon:qa-child-of-6079:usum-third-sectional-geometry"
MOD="BlueAlolaV01VastPoniThird"
ROCK=[(23,19),(23,18),(23,17)]
PORTS={
    "enter":(6079,9,(36,28),(36,29),6110,(9,30),8,"Patamar para terceira galeria"),
    "back":(6110,1,(9,31),(9,30),6079,(36,29),2,"Terceira galeria para patamar"),
    "ladder_up":(6110,2,(25,17),(25,18),6110,(23,11),8,"Escada inferior da terceira galeria"),
    "ladder_down":(6110,3,(23,12),(23,11),6110,(25,18),2,"Escada superior da terceira galeria"),
    "exit":(6110,4,(29,8),(29,9),6079,(39,16),2,"Terceira galeria para vale final"),
    "reenter":(6079,10,(39,15),(39,16),6110,(29,9),2,"Vale final para terceira galeria"),
}
def asset(raw,reg):
    a=json.loads(raw)
    r=reg["maps"]
    need([k for k,v in r.items() if v["id"]==6109]==["alola:usum:vast_poni_canyon_caves"] and
         [k for k,v in r.items() if v["id"]==MID]==[OWNER] and r[OWNER]["owner"]=="alola" and
         r[OWNER]["state"]=="reserved" and EVIDENCE in r[OWNER]["history"][-1],"third canyon gallery owner mismatch")
    need(a["map_id"]==MID and a["parent_id"]==6079 and a["size"]==[44,34] and
         a["anchors"]==[[9,31],[23,19],[25,17],[23,11],[29,8]] and
         a["source"]=="https://pente.koro-pokemon.com/usum/map-poni-no-daikyoukoku.shtml",
         "canyon third gallery notes or anchors changed")
    return a
def mount(raw,reg,inside,outside,index,files,ext_blob):
    need(MID not in index and f"map{MID}.rxdata" not in {x.casefold() for x in files},
         "Vast Poni third gallery must not replace another map")
    ext=loads(ext_blob);g=layout(ext);old=dict(ext.attrs["@events"])
    need(g[:2]==(52,43) and set(old)==set(range(1,9)),"third gallery requires the two live galleries and high ledge")
    m=compile_map(asset(raw,reg),inside); maps={6079:ext,MID:m}
    d={6079:dry(ext,outside),MID:dry(m,inside)}
    for key,(mid,i,tile,at,target,land,face,label) in PORTS.items():
        need({tile,at}<=d[mid] and land in d[target],"third gallery portal is not aligned with its tilemap")
        add_new(maps[mid],{i:portal(i,"Alola V01: "+label,tile,target,land,face,f"{MOD}.cross?(:{key})")})
    add_new(m,{5:ev(5,"Alola V01: Bloco de Machamp da terceira galeria",ROCK[0],
                  [command(355,f"{MOD}.hint".encode()),command(0)],"Object boulder")})
    f=d[MID]-{(9,31),(25,17),(23,12),(29,8)}
    need(set(ROCK)<=f and not connected((9,30),f)&connected((23,11),f),"third gallery ladder is not a separated height")
    ef=d[6079]-{(e.attrs["@x"],e.attrs["@y"]) for e in ext.attrs["@events"].values()}
    legs={"outside":path((43,6),(36,29),ef),"rock":path((9,30),(23,20),f-{ROCK[0]}),
          "after":path((23,18),(25,18),f-{ROCK[-1]}),"ledge":path((23,11),(29,9),f),
          "end":path((39,16),(43,6),ef)}
    a,b=serialize(ext,extra_classes=CLASSES),serialize(m,extra_classes=CLASSES)
    need(loads(a)==ext and loads(b)==m and g==layout(ext) and all(ext.attrs["@events"][i]==e for i,e in old.items()),
         "new third cave changed the approved exterior or its gates")
    return a,b,legs
