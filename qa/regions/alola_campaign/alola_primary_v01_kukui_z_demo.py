"""Attach Kukui's Z-Move demo to the approved Route 2 surface without editing art."""
from copy import deepcopy
from alola_primary_v01_opening import add_new, command, dry, ev, layout, need
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

ILIMA=(37,8)
STAND=(38,8)
KUKUI=(38,7)
ID=28
SPRITE="AlolaV01KukuiKanto"
NAME="Alola V01: Kukui demonstra Golpe Z"

def mount(blob,sheet):
    route=loads(blob)
    geo=layout(route)
    events=route.attrs["@events"]
    previous=deepcopy(events)
    used={(e.attrs["@x"],e.attrs["@y"]) for e in events.values()}
    dry_tiles=dry(route,sheet)
    need(geo[:2]==(40,36) and set(events)=={1,*range(20,28)} and
         not ({STAND,KUKUI}&used) and {ILIMA,STAND,KUKUI}<=dry_tiles,
         "Kukui needs the existing approved Route 2 and an unoccupied tile")
    walk=path(ILIMA,STAND,dry_tiles-used-{KUKUI})
    need(walk==[(6,*STAND)],"Kukui should be reached directly outside Verdant")
    add_new(route,{ID:ev(ID,NAME,KUKUI,[command(355,b"BlueAlolaV01KukuiZDemo.interact"),command(0)],SPRITE)})
    payload=serialize(route,extra_classes=CLASSES)
    result=loads(payload)
    need(result==route and layout(result)==geo and
         {k:v for k,v in events.items() if k!=ID}==previous,
         "Kukui changed the approved geometry or another event")
    return payload
