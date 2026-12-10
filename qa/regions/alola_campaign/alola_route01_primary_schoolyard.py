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
from alola_school_building_composition import OFFSETS
from alola_school_interior_plan import SHAPES, plan as interior_plan
from server.ruby_marshal import loads
from stage import serialize
import alola_trainers_school as school

ENTRY = b"Alola: entrada do patio da Escola"
EXIT = b"Alola: saida do patio da Escola"
CALL = b"BlueAlolaPrimarySchoolyard.allowed?"
SIDE_ENTRY, SIDE_RETURN = b"Alola: entrada lateral da Escola", b"Alola: retorno lateral da Escola"
SIDE_CALL = b"BlueAlolaPrimarySchoolyard.side_allowed?"
SIDE_PORT, SIDE_STAND = (12,10), (11,10)
YARD_FRONT_STAND = (17,11)


def csv_leg(data, label, rows):
    with (data/f"alola-primary-school-{label}.csv").open("x",encoding="ascii") as out:
        out.write("".join(f"{d},6030,{x},{y}\n" for d,x,y in rows))


def floor1_side():
    x0,y0=OFFSETS["1f"]
    shift=lambda v:(x0+v[0],y0+v[1])
    doc=SHAPES["1f"]
    grid,_,_=interior_plan("1f",doc)
    floor={shift((x,y)) for y,row in enumerate(grid) for x,cell in enumerate(row) if cell=="."}
    anchors={k:shift(v) for k,v in doc["anchors"].items()}
    port=shift(doc["doors"]["side"])
    require(port not in floor and port==(4,47) and anchors["side_inside"]==(5,47),
            "sealed side threshold or landing shifted")
    return port,anchors,floor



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
    inside,anchors,interior_floor=floor1_side()
    yard_floor=school.finish(doc,layers,blocked)
    require(SIDE_PORT in blocked and SIDE_STAND in yard_floor,"side threshold or approach changed")
    side=listener(2,SIDE_PORT,SIDE_ENTRY,4,SIDE_CALL)
    page=side.attrs["@pages"][0].attrs
    page["@graphic"].attrs["@opacity"]=0
    page["@list"]=[
        obj("EventCommand",code=111,indent=0,parameters=[12,SIDE_CALL]),
        obj("EventCommand",code=201,indent=1,parameters=[0,SCHOOL[1],*anchors["side_inside"],6,0]),
        obj("EventCommand",code=412,indent=0,parameters=[]),
        obj("EventCommand",code=0,indent=0,parameters=[])]
    side_exit=transfer_event(inside,(SCHOOL[1],*SIDE_STAND),4)
    side_exit.attrs.update({"@id":3,"@name":SIDE_RETURN})
    side_exit.attrs["@pages"][0].attrs["@trigger"]=0
    yard.attrs["@events"]={1:exit,2:side,3:side_exit}
    data=game/"Data"
    for label,start,end,floor in (
        ("side-to",YARD_FRONT_STAND,SIDE_STAND,yard_floor),
        ("side-back",SIDE_STAND,YARD_FRONT_STAND,yard_floor),
        ("mia-to",anchors["side_inside"],anchors["mia_approach"],interior_floor-{anchors["mia_position"]}),
        ("stair-to",anchors["mia_approach"],anchors["stair_approach"],interior_floor-{anchors["mia_position"]}),
        ("first-front-to",anchors["stair_approach"],anchors["front_inside"],interior_floor),
        ("first-back",anchors["front_inside"],anchors["side_inside"],interior_floor)):
        leg=path(start,end,floor)
        require(leg and leg[-1][1:]==end,f"unreachable authorized proof step: {label}")
        csv_leg(data,label,leg)
    route_blob,yard_blob=(serialize(m,extra_classes=CLASSES) for m in (route,yard))
    require(loads(route_blob)==route and loads(yard_blob)==yard,"school seam serialization drift")
    return route_blob,yard_blob,to,back
