"""Stage the owned Hala conversation beside, not on, Iki's return tile."""
from alola_route01_primary import require
from alola_route01_primary_home import CLASSES, obj
from alola_route01_primary_iki import IKI_GATE, ROUTE_PAD, gated_event
from alola_route01_primary_mahalo import IKI_PORT, MAHALO, TRAIL_PAD, trail_event
from alola_route01_primary_nebby import lillie_event
from server.ruby_marshal import loads
from stage import serialize

HALA, LILLIE = (15,2), (13,2)
HALA_ID, LILLIE_ID = 3, 4
HALA_NAME, LILLIE_NAME = b"Alola: Hala em Iki", b"Alola: Lillie em Iki"
CALL = b"BlueAlolaPrimaryHalaHandoff.interact"


def listener(event_id, pos, name, facing, callback):
    event=lillie_event()
    event.attrs.update({"@id":event_id, "@name":name, "@x":pos[0], "@y":pos[1]})
    page=event.attrs["@pages"][0].attrs
    page["@graphic"].attrs["@direction"]=facing
    page["@list"]=[obj("EventCommand",code=0,indent=0,parameters=[])]
    if callback:
        page["@list"].insert(0,obj("EventCommand",code=355,indent=0,parameters=[callback]))
    return event


def wire_hala(blob, floor):
    m=loads(blob)
    a=m.attrs
    require((a["@width"],a["@height"])==(29,27) and a["@events"]=={
        1:gated_event(1,IKI_GATE,(6010,*ROUTE_PAD),2),
        2:trail_event(2,IKI_PORT,(MAHALO,*TRAIL_PAD),8)}, "Iki ports or actor ownership differs")
    require({HALA,LILLIE,(14,2),(14,1),(14,3)}<=floor,"listeners are off the authorial stage")
    a["@events"][HALA_ID]=listener(HALA_ID,HALA,HALA_NAME,4,CALL)
    a["@events"][LILLIE_ID]=listener(LILLIE_ID,LILLIE,LILLIE_NAME,6,None)
    result=serialize(m,extra_classes=CLASSES)
    require(loads(result)==m,"Iki handoff serialization changed")
    return result


def wire_festival_hau(blob, floor):
    """Mount Hau and a QA-only Kukui actor on distinct Iki tiles."""
    m=loads(blob)
    events=m.attrs["@events"]
    require(set(events)=={1,2,3,4} and { (14,9), (15,9) } <= floor,
            "ceremonial platform or Iki ownership changed")
    actor=listener(5,(15,9),b"Alola: Hau no festival",4,
                   b"BlueAlolaPrimaryFestivalBattle.interact")
    actor.attrs["@pages"][0].attrs["@graphic"].attrs["@character_name"]=b"NPC_USUM_Hau"
    events[5]=actor
    require({(14,2),(14,3),(15,3),(16,3)} <= floor, "Iki Kukui approach is not walkable")
    events[6]=listener(6,(16,3),b"Alola: Kukui em Iki",4,
                       b"BlueAlolaPrimaryIkiPokedex.interact")
    out=serialize(m,extra_classes=CLASSES)
    require(loads(out)==m,"festival actor serialization changed")
    return out
