"""Wire native transfers between the authored facade and the detached lab."""
from alola_route01_primary import WIDTH, HEIGHT, compose, require
from alola_route01_primary_hala import listener
from alola_route01_primary_home import CLASSES, ROUTE_DOOR, obj, transfer_event
from alola_route01_primary_iki import ROUTE_GATE, verify_ownership
from alola_route01_primary_hau import APPROACH as HAU_APPROACH, ACTOR_POS
from alola_route01_primary_starter import OFFER, path, route_floor
from server.ruby_marshal import loads
from stage import serialize

DOOR, APPROACH = (53, 54), (53, 55)
NAME = "Alola: porta do laboratório de Kukui".encode("utf8")
CALL = b"BlueAlolaPrimaryLabDoor.allowed?"
RETURN = b"Alola: saida do laboratorio"
KUKUI, KUKUI_NAME = (10,7), b"Alola: Kukui no laboratorio"
KUKUI_CALL = b"BlueAlolaPrimaryLabStory.interact"


def wire_lab_door(blob, sheet, registry):
    verify_ownership(registry)
    key = "alola:usum:professor_lab"
    roles = registry["maps"]
    require([k for k, value in roles.items() if value.get("id")==6031]==[key] and
            roles[key].get("owner")=="alola", "unowned lab candidate")
    route = loads(blob)
    meta = route.attrs
    require((meta["@width"], meta["@height"]) == (WIDTH, HEIGHT) and
            set(meta["@events"]) == {1,2,3,4}, "not the reviewed Route 1 map events")
    # The visible Kanto doorway is walkable; the owned event, not a repaint,
    # provides the seal. Exclude it when planning the actual walk.
    _, facade, _ = compose()
    floor = route_floor(sheet) - {DOOR, ROUTE_DOOR, ROUTE_GATE, ACTOR_POS, OFFER}
    require(facade[DOOR[0]+DOOR[1]*WIDTH] == 1993 and APPROACH in floor,
            "approved lab facade or dry approach moved")
    walk = path(HAU_APPROACH, APPROACH, floor)
    back = path(APPROACH, HAU_APPROACH, floor)
    require(walk and back and walk[-1][1:] == APPROACH and back[-1][1:] == HAU_APPROACH,
            "no safe lab round trip on the approved terrain")
    event = listener(5,DOOR,NAME,2,CALL)
    page = event.attrs["@pages"][0].attrs
    page["@graphic"].attrs["@opacity"] = 0
    page["@list"] = [obj("EventCommand",code=111,indent=0,parameters=[12,CALL]),
                     obj("EventCommand",code=201,indent=1,parameters=[0,6031,10,13,8,0]),
                     obj("EventCommand",code=412,indent=0,parameters=[]),
                     obj("EventCommand",code=0,indent=0,parameters=[])]
    meta["@events"][5] = event
    out = serialize(route, extra_classes=CLASSES)
    require(loads(out)==route, "sealed lab serialization changed")
    return out, walk, back


def wire_lab_exit(blob):
    lab=loads(blob)
    attrs=lab.attrs
    require((attrs["@width"],attrs["@height"])==(20,16) and attrs["@events"]=={},
            "wrong detached lab or duplicate door")
    event=transfer_event((10,14),(6010,*APPROACH),2)
    event.attrs["@name"]=RETURN
    event.attrs["@pages"][0].attrs["@trigger"]=0
    actor=listener(2,KUKUI,KUKUI_NAME,2,KUKUI_CALL)
    attrs["@events"]={1:event,2:actor}
    out=serialize(lab,extra_classes=CLASSES)
    require(loads(out)==lab,"return door serialization changed")
    return out
