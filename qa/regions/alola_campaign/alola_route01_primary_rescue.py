"""Persist only the rescue cast on authored Mahalo; no bridge transfer or reward."""
from alola_route01_primary import require
from alola_route01_primary_home import CLASSES, obj
from alola_route01_primary_mahalo import IKI, IKI_PAD, TRAIL_PORT, trail_event
from alola_route01_primary_nebby import ID as LILLIE_ID, lillie_event
from server.ruby_marshal import loads
from stage import serialize

# Authored coordinates from the already-tested temporary cutscene.
CAST = {
    3: (b"ponte", (9,14)),
    4: (b"protecao", (9,15)),
    5: (b"Nebby", (13,14)),
    6: (b"Tapu Koko", (15,14)),
}
NAME = b"Alola QA: resgate - "
CUES = ((11,14), (12,14), (13,14), (13,15), (15,14), (14,14))


def rescue_actor(event_id):
    role, (x,y) = CAST[event_id]
    actor=lillie_event()
    actor.attrs.update({"@id":event_id, "@name":NAME+role, "@x":x, "@y":y})
    page=actor.attrs["@pages"][0].attrs
    page["@through"]=True
    page["@list"]=[obj("EventCommand",code=0,indent=0,parameters=[])]
    return actor


def wire_rescue(blob, floor):
    raw=loads(blob)
    a=raw.attrs
    previous={1:trail_event(1,TRAIL_PORT,(IKI,*IKI_PAD),2), LILLIE_ID:lillie_event()}
    require((a["@width"],a["@height"])==(26,31) and a["@events"]==previous,
            "Mahalo already has another actor or access")
    require((set(CUES) | {pos for _,pos in CAST.values()}) <= floor,
            "cutscene poses differ from the authored walking surface")
    for event_id in CAST:
        a["@events"][event_id]=rescue_actor(event_id)
    out=serialize(raw,extra_classes=CLASSES)
    require(loads(out)==raw,"rescue cast serialization changed")
    return out
