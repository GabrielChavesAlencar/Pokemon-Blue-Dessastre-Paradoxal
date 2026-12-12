"""Candidate: mount Big Wave Skull story onto the proven beach geometry only."""
from copy import deepcopy

from alola_primary_v01_opening import add_new, command, dry, ev, layout, need
from alola_primary_v01_route2_beach import BEACH, BEACH_EDGE, BEACH_PORT, BEACH_STAND, CRAB, CRAB_EVENT, CRAB_STAND, ROUTE, ROUTE_STAND
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

GIFT_ID=4
GIFT=(25,17)
STAND=(25,18)
EXIT_NAME="Alola V01: Praia Big Wave para Rota 2"
GIFT_NAME="Alola V01: Atendente da Praia Big Wave"
MOD="BlueAlolaV01BigWaveSkull"

def mount(route_blob,beach_blob,sheet,attendant_sprite,grunt_sprite):
    route,beach=loads(route_blob),loads(beach_blob)
    route_before,beach_before=layout(route),layout(beach)
    rv,bv=route.attrs["@events"],beach.attrs["@events"]
    need(route_before[:2]==(40,36) and beach_before[:2]==(46,43) and
         set(rv)=={1,20,21} and set(bv)=={BEACH_PORT} and
         len(rv[CRAB_EVENT].attrs["@pages"])==2 and attendant_sprite and grunt_sprite,
         "expected proven Big Wave map and Route 2 choke")
    original=bv[BEACH_PORT]
    need((original.attrs["@x"],original.attrs["@y"])==BEACH_EDGE and
         original.attrs["@name"]==EXIT_NAME.encode("utf8"),
         "Big Wave event identity changed")
    initial=ev(BEACH_PORT,EXIT_NAME,BEACH_EDGE,
               [command(355,(MOD+".challenge").encode("ascii")),command(0)],grunt_sprite)
    opened=portal(BEACH_PORT,EXIT_NAME,BEACH_EDGE,ROUTE,ROUTE_STAND,6,MOD+".can_leave?")
    page=deepcopy(opened.attrs["@pages"][0])
    page.attrs["@condition"].attrs["@self_switch_valid"]=True
    initial.attrs["@pages"].append(page)
    bv[BEACH_PORT]=initial
    add_new(beach,{5:ev(5,"Alola V01: Segundo recruta da Team Skull",(43,40),
        [command(0)],grunt_sprite,through=True,repeats=False),GIFT_ID:ev(GIFT_ID,GIFT_NAME,GIFT,
        [command(355,(MOD+".reward").encode("ascii")),command(0)],attendant_sprite)})
    floor=dry(beach,sheet)
    need(STAND in floor and BEACH_STAND in floor and GIFT not in {STAND,BEACH_STAND,BEACH_EDGE},
         "attendant approach not on the approved map")
    out=serialize(beach,extra_classes=CLASSES)
    b2=loads(out)
    need(b2==beach and layout(b2)==beach_before and layout(route)==route_before and
         set(b2.attrs["@events"])=={BEACH_PORT,GIFT_ID,5},"Big Wave Skull altered map geometry")
    rfloor=dry(route,sheet)
    return out,{"gift-out":path(BEACH_STAND,STAND,floor-{GIFT}),
        "gift-back":path(STAND,BEACH_STAND,floor-{GIFT}),
        "route-north":path(ROUTE_STAND,(34,3),rfloor),
        "route-north-back":path((34,3),ROUTE_STAND,rfloor)}
