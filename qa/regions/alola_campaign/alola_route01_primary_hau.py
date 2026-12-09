"""Build the first Hau action event; never install or activate this candidate."""
from alola_route01_primary import WIDTH, HEIGHT, require
from alola_route01_primary_home import CLASSES, ROUTE_DOOR, transfer_event
from alola_route01_primary_starter import EVENT_ID as STARTER_ID, OFFER, SITE, path, route_floor, starter_event
from server.ruby_marshal import loads
from stage import serialize

APPROACH, ACTOR_POS, EVENT_ID = (9, 10), (10, 10), 2
ACTOR_NAME = b"Alola: primeiro Hau"
CHARACTER = b"NPC_USUM_Hau"
CALLBACK = b"BlueAlolaFirstHauPrimary.interact"


def hau_event():
    event = starter_event()
    event.attrs.update({"@id": EVENT_ID, "@name": ACTOR_NAME, "@x": ACTOR_POS[0], "@y": ACTOR_POS[1]})
    page = event.attrs["@pages"][0].attrs
    page["@graphic"].attrs.update({"@character_name": CHARACTER, "@direction": 4})
    page["@list"][0].attrs["@parameters"] = [CALLBACK]
    return event


def hau_walk(palette):
    floor = route_floor(palette)
    require(ACTOR_POS in floor, "Hau actor is off dry terrain")
    return path(SITE, APPROACH, floor - {ACTOR_POS, OFFER, ROUTE_DOOR})


def wire_hau(route_blob, palette):
    m = loads(route_blob)
    a = m.attrs
    events = a["@events"]
    require((a["@width"], a["@height"]) == (WIDTH, HEIGHT), "wrong route geometry")
    require(set(events) == {1, STARTER_ID} and
            events[1] == transfer_event(ROUTE_DOOR, (6027, 11, 13), 8) and
            events[STARTER_ID] == starter_event(), "home door or starter ownership mismatch")
    hau_walk(palette)
    events[EVENT_ID] = hau_event()
    result = serialize(m, extra_classes=CLASSES)
    require(loads(result) == m, "serialized Hau candidate changed")
    return result
