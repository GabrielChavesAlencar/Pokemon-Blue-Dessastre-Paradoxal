"""Persist only the existing starter-home seam on the new Map6010 terrain."""
from alola_route01_primary import WIDTH, HEIGHT, compose, require
from server.ruby_marshal import RubyObject, loads
from stage import serialize

HOME, ROUTE, EVENT_ID = 6027, 6010, 1
HOME_WALK, HOME_DOOR = (11, 13), (11, 14)
ROUTE_WALK, ROUTE_DOOR = (42, 37), (42, 36)
CLASSES = {
    "RPG::Event", "RPG::Event::Page", "RPG::Event::Page::Condition",
    "RPG::Event::Page::Graphic", "RPG::EventCommand", "RPG::MoveRoute",
    "RPG::MoveCommand",
}


def obj(class_name, **fields):
    return RubyObject("RPG::"+class_name, {"@"+k: v for k,v in fields.items()})


def transfer_event(pos, destination, facing):
    condition = obj("Event::Page::Condition", switch1_valid=False, switch2_valid=False,
                    variable_valid=False, self_switch_valid=False, switch1_id=1,
                    switch2_id=1, variable_id=1, variable_value=0, self_switch_ch=b"A")
    graphic = obj("Event::Page::Graphic", tile_id=0, character_name=b"", character_hue=0,
                  direction=2, pattern=0, opacity=255, blend_type=0)
    move = obj("MoveRoute", repeat=True, skippable=False,
               list=[obj("MoveCommand", code=0, parameters=[])])
    commands = [obj("EventCommand", code=201, indent=0, parameters=[0,*destination,facing,0]),
                obj("EventCommand", code=0, indent=0, parameters=[])]
    page = obj("Event::Page", condition=condition, graphic=graphic, move_type=0,
               move_speed=3, move_frequency=3, move_route=move, walk_anime=True,
               step_anime=False, direction_fix=False, through=True, always_on_top=False,
               trigger=1, list=commands)
    return obj("Event", id=EVENT_ID, name=b"Alola: porta da casa inicial",
               x=pos[0], y=pos[1], pages=[page])


def wire_home(home_blob, route_blob):
    maps = {HOME: loads(home_blob), ROUTE: loads(route_blob)}
    for mid, size in ((HOME,(22,16)), (ROUTE,(WIDTH,HEIGHT))):
        attrs = maps[mid].attrs
        require((attrs["@width"], attrs["@height"]) == size and attrs["@events"] == {},
                "unexpected map dimensions or existing events; never overwrite")
    terrain = compose()
    at = lambda p: p[0] + p[1]*WIDTH
    require(terrain[1][at(ROUTE_DOOR)] == 1993 and
            terrain[1][at(ROUTE_WALK)] == 0, "approved house threshold changed")
    bindings = {
        HOME: (HOME_DOOR, (ROUTE,*ROUTE_WALK), 2),
        ROUTE: (ROUTE_DOOR, (HOME,*HOME_WALK), 8),
    }
    blobs = {}
    for mid, (pos, destination, facing) in bindings.items():
        m = maps[mid]
        m.attrs["@events"] = {EVENT_ID:transfer_event(pos,destination,facing)}
        blobs[mid] = serialize(m,extra_classes=CLASSES)
        require(loads(blobs[mid]) == m, "serialized home event changed")
    return blobs
