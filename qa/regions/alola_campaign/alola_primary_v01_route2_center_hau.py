"""Place Hau outside the approved Route 2 facade, without adding any transfer."""
from alola_primary_v01_opening import add_new, command, dry, ev, layout, need
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

ID=26
FACE=(33,5)
STAND=(33,6)
GALLERY_RETURN=(37,8)
CALL=b"BlueAlolaV01Route2CenterHau.interact"
SPRITE="NPC_USUM_Hau"

def mount(blob,sheet):
    route=loads(blob)
    geometry=layout(route)
    before=dict(route.attrs["@events"])
    used={(e.attrs["@x"],e.attrs["@y"]) for e in before.values()}
    floor=dry(route,sheet)-used
    need(geometry[:2]==(40,36) and set(before)=={1,20,21,22,23,24,25} and
         {FACE,STAND,GALLERY_RETURN}<=floor and
         geometry[2][1][4*40+29:4*40+33]==(2192,2193,2194,2195),
         "Hau requires the original northern facade and approved gallery")
    route_leg=path(GALLERY_RETURN,STAND,floor-{FACE})
    need(0<len(route_leg)<=40,"unconnected physical approach to Hau")
    add_new(route,{ID:ev(ID,"Alola V01: Hau no Centro da Rota 2",FACE,
                         [command(355,CALL),command(0)],SPRITE)})
    output=serialize(route,extra_classes=CLASSES)
    readback=loads(output)
    need(readback==route and layout(readback)==geometry and all(readback.attrs["@events"][i]==e
        for i,e in before.items()),"Hau altered prior Route 2 geometry or events")
    return output,route_leg
