"""Mount a guarded schoolyard seam only inside the fenced Route 1 harness."""
import json

from alola_route01_primary_schoolyard_plan import (
    audit, ROUTE, SCHOOL, ROUTE_PORT, ROUTE_LANDING, YARD_PORT, YARD_LANDING)
from alola_route01_primary import WIDTH, HEIGHT, require
from alola_route01_primary_hala import listener
from alola_route01_primary_home import CLASSES, ROUTE_DOOR, obj, transfer_event
from alola_route01_primary_iki import ROUTE_GATE
from alola_route01_primary_hau import APPROACH as HAU_APPROACH, ACTOR_POS
from alola_route01_primary_starter import OFFER, path, route_floor
from alola_route01_primary_lab_door import DOOR as LAB_DOOR
from server.ruby_marshal import loads
from stage import serialize
import alola_trainers_school as school

ENTRY = b"Alola: entrada do patio da Escola"
EXIT = b"Alola: saida do patio da Escola"
CALL = b"BlueAlolaPrimarySchoolyard.allowed?"


def wire_yard(game, route_data, palette, registry, reference, campus):
    report=audit(registry,reference)
    require(report["yard_walk_steps"]==16 and report["native_transfers"]==0,
            "school source seam not sealed or corridor changed")
    route=loads(route_data)
    attrs=route.attrs
    require((attrs["@width"],attrs["@height"])==(WIDTH,HEIGHT) and
            set(attrs["@events"])=={1,2,3,4,5},"not the reviewed Route 1 opening")
    floor=route_floor(palette)-{ROUTE_DOOR,ROUTE_GATE,ACTOR_POS,OFFER,LAB_DOOR,ROUTE_PORT}
    to=path(HAU_APPROACH,ROUTE_LANDING,floor)
    back=path(ROUTE_LANDING,HAU_APPROACH,floor)
    require(to and back and to[-1][1:]==ROUTE_LANDING and back[-1][1:]==HAU_APPROACH,
            "school approach is not safely reachable across approved tiles")
    actor=listener(6,ROUTE_PORT,ENTRY,2,CALL)
    page=actor.attrs["@pages"][0].attrs
    page["@graphic"].attrs["@opacity"]=0
    page["@list"]=[
        obj("EventCommand",code=111,indent=0,parameters=[12,CALL]),
        obj("EventCommand",code=201,indent=1,parameters=[0,SCHOOL[1],*YARD_LANDING,8,0]),
        obj("EventCommand",code=412,indent=0,parameters=[]),
        obj("EventCommand",code=0,indent=0,parameters=[])]
    attrs["@events"][6]=actor
    require(attrs["@data"].data==loads(route_data).attrs["@data"].data,"road terrain changed")
    doc=json.loads((reference/"alola_trainers_school_layout.json").read_text(encoding="utf8"))
    layers,blocked=school.geometry(doc)
    slot=attrs["@tileset_id"]
    school.audit_palette(game,loads((game/"Data/Tilesets.rxdata").read_bytes()),slot,doc,layers,blocked)
    yard=loads(campus)
    require((yard.attrs["@width"],yard.attrs["@height"])==(36,77) and not yard.attrs["@events"],
            "only the sealed campus candidate may receive the established yard return")
    exit=transfer_event(YARD_PORT,(ROUTE[1],*ROUTE_LANDING),2)
    exit.attrs["@name"]=EXIT
    exit.attrs["@pages"][0].attrs["@trigger"]=0
    yard.attrs["@events"]={1:exit}
    route_blob,yard_blob=(serialize(m,extra_classes=CLASSES) for m in (route,yard))
    require(loads(route_blob)==route and loads(yard_blob)==yard,"school seam serialization drift")
    return route_blob,yard_blob,to,back
