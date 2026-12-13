"""Retain Poni's approved connectivity: Seafolk → Wilds → optional beach."""
import json
from hashlib import sha256
from alola_primary_v01_aether_garden import ATLAS
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_opening import add_new,dry,layout,need
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

A,B,C=6009,6074,6073
MOD="BlueAlolaV01PoniWilds"
MAPS={
    B:("alola:usum:poni_wilds","47eca6436084a776b7ebffaa80c6fca21158df6857fafb50eca68dd96cc77504",[(20,35),(2,25),(51,41),(16,5)]),
    C:("alola:usum:poni_beach","6ad4962e9ee7ee3f757da3d7f20d1970fda7103e95324c3e2850f408adb3f834",[(50,35),(33,20),(38,6)]),
}
PORTS={
    "to_wilds":(A,4,(26,1),(26,2),B,(20,34),8,"Seafolk para Poni Wilds"),
    "to_village":(B,1,(20,35),(20,34),A,(26,2),2,"Poni Wilds para Seafolk"),
    "to_beach":(B,2,(2,25),(3,25),C,(49,35),4,"Poni Wilds para Poni Beach"),
    "from_beach":(C,1,(50,35),(49,35),B,(3,25),6,"Poni Beach para Poni Wilds"),
}

def source(raw,reg,mid):
    key,h,anchors=MAPS[mid]
    r=reg["maps"]
    need([k for k,v in r.items() if v["id"]==mid]==[key] and r[key]["owner"]=="alola" and r[key]["state"]=="reserved",
         "Poni exterior MapID owner conflict")
    b=raw.replace(b"\r\n",b"\n")
    need(sha256(b).hexdigest()==h,"approved Poni matrix changed")
    j=json.loads(b)
    need(j["map_id"]==mid and j["size"]==[52,43] and j["tileset_sha256"]==ATLAS and not j["functional_transfers"] and
         [tuple(x["tile"]) for x in j["visual_anchors"]]==anchors,"Poni approved anchors or atlas changed")
    return j

def mount(wilds,beach,reg,t,index,files,village):
    need(all(mid not in index and f"map{mid}.rxdata" not in {s.casefold() for s in files} for mid in MAPS),
         "Poni gate cannot overwrite another compiled map")
    a=loads(village); g=layout(a); old=dict(a.attrs["@events"])
    need(g[:2]==(52,43) and set(old)=={1,2,3},"Poni Wilds needs authentic Seafolk plus Mina")
    bs={A:a,B:compile_map(source(wilds,reg,B),t),C:compile_map(source(beach,reg,C),t)}
    dry_tiles={i:dry(m,t) for i,m in bs.items()}
    for key,(mid,i,tile,stand,dest,land,face,label) in PORTS.items():
        need({tile,stand}<=dry_tiles[mid] and land in dry_tiles[dest],"Poni portal is not on physical ground")
        add_new(bs[mid],{i:portal(i,"Alola V01: "+label,tile,dest,land,face,f"{MOD}.allowed?(:{key})")})
    f=dry_tiles[B]-{(20,35),(2,25)}
    legs={"beach":path((20,34),(3,25),f),"village":path((3,25),(20,34),f),
          "east":path((20,34),(50,41),f)}
    out={i:serialize(m,extra_classes=CLASSES) for i,m in bs.items()}
    need(layout(a)==g and all(a.attrs["@events"][i]==v for i,v in old.items()) and all(loads(v)==bs[i] for i,v in out.items()),
         "Poni traversal changed old Seafolk events")
    return out,legs
