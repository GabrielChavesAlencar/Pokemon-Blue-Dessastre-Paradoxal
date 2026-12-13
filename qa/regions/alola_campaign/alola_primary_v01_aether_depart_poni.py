"""Lillie's dawn, Gladion's Master Ball, and the real Poni dock destination."""
import json
from copy import deepcopy
from hashlib import sha256
from alola_primary_v01_aether_garden import ATLAS
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_opening import add_new,command,connected,dry,ev,layout,need
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

MID,OWNER=6009,"alola:usum:seafolk_village"
ART="98b13b8be280859ddfcdcee77487aa8b9ba5f76b23592a8f9af7c3eb3b25df0b"
MOD="BlueAlolaV01AetherDepartPoni"
ACTORS={
    "gladion":(6091,10,(26,15),(26,16),"Gladion após resgatar Nebby","AlolaV01SkullGrunt"),
    "ferry":(6088,13,(32,19),(31,19),"Barqueiro de Poni no cais","NPC_USUM_Aether_Foundation_Employee_Woman"),
    "return_ferry":(MID,1,(17,39),(16,39),"Barqueiro para voltar a Aether","NPC_USUM_Aether_Foundation_Employee_Woman"),
    "lillie":(MID,2,(26,26),(26,27),"Lillie em Seafolk Village","AlolaV01LillieKanto"),
    "mina":(MID,3,(22,25),(22,26),"Mina indica a casa de Hapu","AlolaV01MomKanto"),
}
def source(raw,reg):
    b=raw.replace(b"\r\n",b"\n"); m=reg["maps"]
    need([k for k,v in m.items() if v["id"]==MID]==[OWNER] and m[OWNER]["owner"]=="alola" and
         m[OWNER]["state"]=="reserved","Seafolk MapID in use by another owner")
    need(sha256(b).hexdigest()==ART,"approved Seafolk artwork changed")
    j=json.loads(b)
    need(j["map_id"]==MID and j["size"]==[52,43] and j["tileset_sha256"]==ATLAS and not j["functional_transfers"] and
         [a["tile"] for a in j["visual_anchors"]]==[[26,0],[26,27],[48,24],[16,39]],
         "Seafolk port or village layout does not match approved artwork")
    return j

def mount(raw,reg,outside,inside,index,files,blobs,hall_blob):
    need(MID not in index and f"map{MID}.rxdata" not in {x.casefold() for x in files},
         "Seafolk cannot overwrite an existing map")
    maps={i:loads(b) for i,b in blobs.items()}
    old={i:deepcopy(m.attrs["@events"]) for i,m in maps.items()}
    need(set(maps)=={6088,6091} and {i:layout(m)[:2] for i,m in maps.items()}=={6088:(37,23),6091:(52,43)} and
         set(old[6088])==set(range(1,13)) and set(old[6091])==set(range(1,10)),
         "Seafolk travel requires the second docks and exact mansion grounds")
    maps[MID]=compile_map(source(raw,reg),outside)
    for key,(mid,i,at,st,label,sprite) in ACTORS.items():
        m=maps[mid]; t=inside if mid==6088 else outside
        need({at,st}<=dry(m,t),"departure actor is not physically reachable")
        a=ev(i,"Alola V01: "+label,at,[command(355,f"{MOD}.{key}".encode()),command(0)],sprite,repeats=mid==MID)
        if mid!=MID:
            pages=a.attrs["@pages"]; blank=deepcopy(pages.pop())
            blank.attrs["@condition"].attrs["@self_switch_valid"]=False
            pages[0].attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":b"B"})
            pages.insert(0,blank)
        add_new(m,{i:a})
    levels={}
    for i,m in maps.items():
        f=dry(m, inside if i==6088 else outside)
        obstacles={(e.attrs["@x"],e.attrs["@y"]) for e in m.attrs["@events"].values()}
        levels[i]=f-obstacles
    # Cross the same real doors after the change of day, not a shortcut to the ferry.
    hall=loads(hall_blob)
    need(layout(hall)[:2]==(38,54) and set(hall.attrs["@events"])==set(range(1,14)),
         "Poni departure requires the authentic garden-to-docks path")
    hf=dry(hall,inside)-{(e.attrs["@x"],e.attrs["@y"]) for e in hall.attrs["@events"].values()}
    legs={"hall_to_dock":path((23,3),(19,21),hf),"garden_gladion":path((26,11),(26,16),levels[6091]),
          "garden_exit":path((26,16),(26,23),levels[6091]),
          "dock_ferry":path((16,7),(31,19),levels[6088]),
          "village_lillie":path((16,39),(26,27),levels[MID]),
          "village_mina":path((26,27),(22,26),levels[MID]),
          "village_north":path((22,26),(26,1),levels[MID]),
          "village_back":path((26,1),(16,39),levels[MID])}
    need((48,24) in connected((16,39),levels[MID]),"approved Seafolk wharf became inaccessible")
    out={i:serialize(m,extra_classes=CLASSES) for i,m in maps.items()}
    need(all(loads(b)==maps[i] and all(maps[i].attrs["@events"][k]==v for k,v in old.get(i,{}).items()) for i,b in out.items()),
         "Seafolk travel changed an earlier owned entry or tile layer")
    return out,legs
