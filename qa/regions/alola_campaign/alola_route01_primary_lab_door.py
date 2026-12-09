"""Wire only the sealed authored Lab facade; do not add Map6031 or warp."""
from alola_route01_primary import WIDTH, HEIGHT, compose, require
from alola_route01_primary_hala import listener
from alola_route01_primary_home import CLASSES, ROUTE_DOOR
from alola_route01_primary_iki import ROUTE_GATE, verify_ownership
from alola_route01_primary_hau import APPROACH as HAU_APPROACH, ACTOR_POS
from alola_route01_primary_starter import OFFER, path, route_floor
from server.ruby_marshal import loads
from stage import serialize

DOOR, APPROACH = (53, 54), (53, 55)
NAME = "Alola: porta do laboratório de Kukui".encode("utf8")
CALL = b"BlueAlolaPrimaryLabDoor.interact"


def wire_lab_door(blob, sheet, registry):
    verify_ownership(registry)
    key = "alola:usum:professor_lab"
    roles = registry["maps"]
    require([k for k, value in roles.items() if value.get("id")==6031]==[key] and
            roles[key].get("owner")=="alola", "unowned lab candidate")
    route = loads(blob)
    meta = route.attrs
    require((meta["@width"], meta["@height"]) == (WIDTH, HEIGHT) and
            set(meta["@events"]) == {1,2,3,4}, "not the reviewed Route 1 map events")
    # The visible Kanto doorway is walkable; the owned event, not a repaint,
    # provides the seal. Exclude it when planning the actual walk.
    _, facade, _ = compose()
    floor = route_floor(sheet) - {DOOR, ROUTE_DOOR, ROUTE_GATE, ACTOR_POS, OFFER}
    require(facade[DOOR[0]+DOOR[1]*WIDTH] == 1993 and APPROACH in floor,
            "approved lab facade or dry approach moved")
    walk = path(HAU_APPROACH, APPROACH, floor)
    back = path(APPROACH, HAU_APPROACH, floor)
    require(walk and back and walk[-1][1:] == APPROACH and back[-1][1:] == HAU_APPROACH,
            "no safe lab round trip on the approved terrain")
    event = listener(5,DOOR,NAME,2,CALL)
    event.attrs["@pages"][0].attrs["@graphic"].attrs["@opacity"] = 0
    meta["@events"][5] = event
    out = serialize(route, extra_classes=CLASSES)
    require(loads(out)==route, "sealed lab serialization changed")
    return out, walk, back
