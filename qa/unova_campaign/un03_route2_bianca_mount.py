"""Stage one Bianca action event on the already disposable Route 2 map."""
from build_johto_events import EVENT_CLASSES, event_page, ruby
from source_inventory import loads, require
from stage import serialize
from un02_bianca_mount import TILESETS
from un02_bianca_first_battle import SPRITE
from un02_route2_passability import ROUTE_FILE, coordinates, native_walkable

ACTOR=(13,1)
APPROACH=(13,2)

def stage_route2_bianca(files):
    route=loads(files[ROUTE_FILE])
    tiles=loads(files[TILESETS])
    events=route.attrs["@events"]
    before=events.copy()
    require(len(before)==2 and not ({ACTOR,APPROACH}&coordinates(route)) and
            all(native_walkable(route,tiles,p) for p in (ACTOR,APPROACH,(12,1))) and
            not native_walkable(route,tiles,(12,0)),
            "Bianca cannot replace the Route 2 return, shoes or north barrier")
    eid=max(before)+1
    page=event_page(script="BlueUnovaRoute2Bianca.play",sprite=SPRITE)
    page.attrs["@direction_fix"]=True
    events[eid]=ruby("RPG::Event",id=eid,x=ACTOR[0],y=ACTOR[1],name=b"Bianca Rota 2 BW1 QA",pages=[page])
    payload=serialize(route,EVENT_CLASSES)
    replay=loads(payload)
    actual=replay.attrs["@events"]
    require(len(actual)==3 and all(actual[k]==v for k,v in before.items()) and
            route.attrs["@data"]==replay.attrs["@data"] and
            actual[eid].attrs["@pages"][0].attrs["@trigger"]==0,
            "unexpected Route 2 terrain, event or access change")
    return {**files, ROUTE_FILE:payload}
