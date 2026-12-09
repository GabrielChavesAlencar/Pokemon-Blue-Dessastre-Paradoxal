"""Compose the gated primary Route 1A / Iki pair without allocating new IDs."""
from alola_route01_primary import WIDTH, HEIGHT, require
from alola_route01_primary_home import CLASSES, ROUTE_DOOR, obj, transfer_event
from alola_route01_primary_hau import APPROACH, ACTOR_POS, hau_event
from alola_route01_primary_starter import OFFER, path, route_floor, starter_event
from server.ruby_marshal import loads
from stage import serialize

ROUTE, IKI = 6010, 6000
ROUTE_GATE, ROUTE_PAD, ROUTE_EVENT = (8, 3), (8, 4), 4
IKI_GATE, IKI_PAD, IKI_EVENT = (14, 25), (14, 24), 1
GUARD = b"BlueAlolaPrimaryIkiTransit.allowed?"
NAME = b"Alola: passagem entre Rota 1 e Iki"


def verify_ownership(registry):
    roles = {"iki_town": IKI, "route_01": ROUTE, "player_home": 6027}
    records = registry.get("maps", {})
    for role, mid in roles.items():
        key = "alola:usum:" + role
        owned = records.get(key, {})
        require(owned.get("owner") == "alola" and owned.get("id") == mid and
                [k for k, r in records.items() if r.get("id") == mid] == [key],
                "Alola registered owner mismatch: " + role)


def gated_event(event_id, pos, dest, facing):
    event = transfer_event(pos, dest, facing)
    event.attrs.update({"@id": event_id, "@name": NAME})
    page = event.attrs["@pages"][0].attrs
    start = obj("EventCommand", code=111, indent=0, parameters=[12, GUARD])
    close = obj("EventCommand", code=412, indent=0, parameters=[])
    transfer, end = page["@list"]
    transfer.attrs["@indent"] = 1
    page["@list"] = [start, transfer, close, end]
    return event


def route_to_iki(sheet):
    floor = route_floor(sheet)
    require(ROUTE_GATE in floor, "Iki threshold is not dry on Route 1A")
    return path(APPROACH, ROUTE_PAD, floor - {ROUTE_GATE, ACTOR_POS, ROUTE_DOOR, OFFER})


def wire_iki(route_blob, iki_blob, sheet, iki_floor, registry):
    verify_ownership(registry)
    route, iki = loads(route_blob), loads(iki_blob)
    a, b = route.attrs, iki.attrs
    require((a["@width"], a["@height"]) == (WIDTH, HEIGHT) and
            (b["@width"], b["@height"]) == (29, 27), "wrong Route 1A or Iki geometry")
    expected = {1: transfer_event(ROUTE_DOOR,(6027,11,13),8), 2: hau_event(), 3: starter_event()}
    require(a["@events"] == expected and b["@events"] == {},
            "unexpected event owner; never replace an existing access")
    require({IKI_PAD, IKI_GATE, (14,23)} <= iki_floor and (14,26) not in iki_floor,
            "Iki southern approach differs from its authored terrain")
    route_to_iki(sheet)
    a["@events"][ROUTE_EVENT] = gated_event(ROUTE_EVENT, ROUTE_GATE, (IKI,*IKI_PAD), 8)
    b["@events"][IKI_EVENT] = gated_event(IKI_EVENT, IKI_GATE, (ROUTE,*ROUTE_PAD), 2)
    result = {ROUTE: serialize(route,extra_classes=CLASSES), IKI: serialize(iki,extra_classes=CLASSES)}
    require(loads(result[ROUTE]) == route and loads(result[IKI]) == iki, "transit serialization changed")
    return result
