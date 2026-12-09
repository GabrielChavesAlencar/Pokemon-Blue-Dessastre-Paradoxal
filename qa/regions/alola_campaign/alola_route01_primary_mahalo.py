"""Compose the existing north Iki ↔ south Mahalo seam in a detached map pair."""
from alola_route01_primary import require
from alola_route01_primary_home import CLASSES
from alola_route01_primary_iki import IKI_GATE, ROUTE_PAD, gated_event, verify_ownership
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

IKI, MAHALO = 6000, 6028
IKI_PORT, IKI_PAD = (14,1), (14,2)
TRAIL_PORT, TRAIL_PAD = (18,29), (18,28)
TRAIL_NAME = b"Alola: passagem entre Iki e Mahalo"


def trail_event(event_id, pos, dest, facing):
    event=gated_event(event_id,pos,dest,facing)
    event.attrs["@name"]=TRAIL_NAME
    return event


def wire_mahalo(iki_blob, trail_blob, iki_floor, trail_floor, registry):
    verify_ownership(registry)
    roles=registry["maps"]
    key="alola:usum:mahalo_trail"
    require([k for k,r in roles.items() if r.get("id")==MAHALO]==[key] and
            roles[key].get("owner")=="alola","Mahalo MapID registration mismatch")
    iki,trail=loads(iki_blob),loads(trail_blob)
    a,b=iki.attrs,trail.attrs
    require((a["@width"],a["@height"])==(29,27) and (b["@width"],b["@height"])==(26,31),
            "unexpected Iki or Mahalo geometry")
    require(a["@events"]=={1:gated_event(1,IKI_GATE,(6010,*ROUTE_PAD),2)} and b["@events"]=={},
            "unexpected existing exit or event; never overwrite")
    require({IKI_PORT,IKI_PAD,(14,24)}<=iki_floor and (14,0) not in iki_floor and
            {TRAIL_PORT,TRAIL_PAD,(18,27)}<=trail_floor and (18,30) not in trail_floor,
            "seam touches an obstacle or an unsealed edge")
    path((14,24),IKI_PAD,iki_floor-{IKI_GATE,IKI_PORT})
    a["@events"][2]=trail_event(2,IKI_PORT,(MAHALO,*TRAIL_PAD),8)
    b["@events"][1]=trail_event(1,TRAIL_PORT,(IKI,*IKI_PAD),2)
    result={IKI:serialize(iki,extra_classes=CLASSES), MAHALO:serialize(trail,extra_classes=CLASSES)}
    require(loads(result[IKI])==iki and loads(result[MAHALO])==trail,"Mahalo event serialization changed")
    return result
