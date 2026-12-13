"""Approved B2F hall and labs A/B, one existing MapID with separate sectors."""
import json
from copy import deepcopy
from hashlib import sha256
from alola_primary_v01_aether_visit import ART,ATLAS
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_opening import add_new,command,connected,dry,ev,layout,masks,need
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

MID,OWNER=6090,"alola:usum:aether_paradise_labs"
HALL,M=(6089,(38,54)),(48,41)
MOD="BlueAlolaV01AetherRescueLabs"
BASES=[(0,0),(0,24),(24,24)]
GATES={
    "to_hall":(1,(4,7),(4,8),6089,(19,6),2,"Subsolo para recepção Aether"),
    "to_a":(2,(15,7),(15,8),6090,(11,37),8,"Corredor para laboratório A"),
    "to_b":(3,(33,7),(33,8),6090,(36,38),8,"Corredor para laboratório B"),
    "from_a":(4,(11,38),(11,37),6090,(15,8),2,"Laboratório A para corredor"),
    "from_b":(5,(36,39),(36,38),6090,(33,8),2,"Laboratório B para corredor"),
}
HAU=(6,(6,7),(6,8),"Hau na chegada aos laboratórios","NPC_USUM_Hau")

def source(raw,reg):
    b=raw.replace(b"\r\n",b"\n")
    r=reg["maps"]; k=OWNER
    need([a for a,v in r.items() if v["id"]==MID]==[k] and r[k]["owner"]=="alola" and r[k]["state"]=="reserved",
         "B2F MapID must belong only to Aether")
    need(sha256(b).hexdigest()==ART,"approved B2F pixels changed")
    j=json.loads(b); parts=j["sectors"][3:6]
    need(j["number"]==24 and MID in j["map_id"] and not j["functional_transfers"] and
         [s["size"] for s in parts]==[[44,19],[22,16],[24,17]] and all(s["atlas_sha256"]==ATLAS for s in parts),
         "B2F hall and both lab sectors use an unexpected layout or atlas")
    return parts

def combine(parts,t):
    w,h=M
    need(masks(t,"@passages",425)&15==15,"lab sectors need solid separators")
    ls=[[425]*(w*h),[0]*(w*h),[0]*(w*h)]
    for (dx,dy),s in zip(BASES,parts):
        sw,sh=s["size"]
        for z in range(3):
            for y in range(sh):
                start=(dy+y)*w+dx
                ls[z][start:start+sw]=s["layers"][z][y*sw:(y+1)*sw]
    return compile_map({"size":[w,h],"layers":ls},t)

def mount(raw,reg,t,index,files,hall_blob):
    need(MID not in index and f"map{MID}.rxdata" not in {p.casefold() for p in files},
         "B2F cannot overwrite a live map")
    hall=loads(hall_blob);g=layout(hall);old=deepcopy(hall.attrs["@events"])
    need(g[:2]==HALL[1] and set(old)==set(range(1,7)) and
         (old[2].attrs["@x"],old[2].attrs["@y"])==(19,5),
         "Aether B2F needs the existing physical 1F elevator and Faba's stage")
    lift=portal(2,"Alola V01: Recepção Aether para conservação",(19,5),MID,(4,8),2,f"{MOD}.down?")
    rescue=lift.attrs["@pages"][0]
    rescue.attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":b"C"})
    hall.attrs["@events"][2].attrs["@pages"].append(rescue)
    m=combine(source(raw,reg),t)
    for key,(i,xy,_,mid,land,face,label) in GATES.items():
        add_new(m,{i:portal(i,"Alola V01: "+label,xy,mid,land,face,f"{MOD}.allowed?(:{key})")})
    i,xy,stand,label,sprite=HAU
    add_new(m,{i:ev(i,"Alola V01: "+label,xy,[command(355,f"{MOD}.hau".encode()),command(0)],sprite)})
    floor=dry(m,t)
    for _,xy,at,_,_,_,_ in GATES.values():
        need({xy,at}<=floor,"B2F exit is not a dry physical tile")
    halls=connected((4,8),floor-{xy})
    a=connected((11,37),floor); b=connected((36,38),floor)
    need({stand,(15,8),(33,8)}<=halls and not any(x&y for x,y in ((halls,a),(halls,b),(a,b))),
         "B2F sectors leak around their real doorways")
    steps={"hau":path((4,8),stand,floor-{xy,(4,7),(15,7),(33,7)}),
           "back":path(stand,(4,8),floor-{xy,(4,7),(15,7),(33,7)})}
    one,two=serialize(hall,extra_classes=CLASSES),serialize(m,extra_classes=CLASSES)
    need(loads(one)==hall and loads(two)==m and g==layout(hall) and
         hall.attrs["@events"][2].attrs["@pages"][:-1]==old[2].attrs["@pages"] and
         all(hall.attrs["@events"][i]==old[i] for i in old if i!=2),
         "Aether B2F changed the hall's first-visit art or events")
    return one,two,steps
