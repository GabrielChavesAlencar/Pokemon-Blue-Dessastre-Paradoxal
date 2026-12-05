"""Insert one new touch event only into the disposable Route 2 overlay."""
from build_johto_events import EVENT_CLASSES, event_page, ruby
from source_inventory import loads, require
from stage import serialize
from un02_bianca_mount import TILESETS
from un02_route2_passability import ROUTE_FILE, coordinates, native_walkable
from un02_route2_draft import SOUTH_LANDING

CUE = (18, 31)
NAME = b"Tenis de Corrida BW1 QA"


def stage_route2_shoes(files):
    route = loads(files[ROUTE_FILE])
    events = route.attrs["@events"]
    before = events.copy()
    tiles = loads(files[TILESETS])
    require(len(before) == 1 and abs(CUE[1] - SOUTH_LANDING[1]) == 1 and
            CUE[0] == SOUTH_LANDING[0] and CUE not in coordinates(route) and
            native_walkable(route, tiles, CUE), "Route 2 running shoes cue overlaps or is blocked")
    eid = max(before) + 1
    page = event_page(script="BlueUnovaRoute2Shoes.play", touch=True)
    events[eid] = ruby("RPG::Event", id=eid, x=CUE[0], y=CUE[1], name=NAME, pages=[page])
    raw = serialize(route, EVENT_CLASSES)
    replay = loads(raw)
    actual = replay.attrs["@events"]
    require(len(actual) == 2 and all(actual[k] == v for k, v in before.items()) and
            replay.attrs["@data"] == route.attrs["@data"], "Route 2 terrain or return event changed")
    baked = actual[eid].attrs["@pages"][0]
    cmds = baked.attrs["@list"]
    require(baked.attrs["@trigger"] == 1 and baked.attrs["@through"] is True and
            [c.attrs["@code"] for c in cmds] == [355, 0] and
            cmds[0].attrs["@parameters"] == [b"BlueUnovaRoute2Shoes.play"],
            "unexpected Route 2 running shoes event commands")
    return {**files, ROUTE_FILE: raw}
