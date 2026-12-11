"""Compile only the approved USUM Schoolyard and its reverse Route 1B door."""
from hashlib import sha256
import json
from struct import pack

from alola_primary_v01_opening import add_new, command, dry, ev, layout, need, obj
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import RubyData, loads
from stage import serialize

SCHOOL = 6030
ROUTE = 6010
KEY = "alola:usum:trainers_school"
ATLAS_SHA = "269d26248caa09c44596e0bfcdcd0034f9b39957288461a428875f8c1aca0650"
ART_SHA = "2dd28daeb5674ca524797a7cc0eef4900a0330366ba95dd7592c1845a99a8628"
ROUTE_PORT, OUT = (14, 44), (14, 45)
ENTRY, EXIT = (26, 27), (26, 28)
FRONT_STAND, SIDE_STAND = (26, 14), (8, 12)
LOOK = "AlolaV01LillieKanto"
VISIT = b"BlueAlolaV01OutskirtsCenter.visited?"


def port(eid, name, pos, destination, arrival, facing, requires_visit=False):
    commands = [command(201, 0, destination, *arrival, facing, 0, indent=int(requires_visit))]
    if requires_visit:
        commands = [command(111, 12, VISIT), *commands, command(412)]
    e = ev(eid, name, pos, [*commands, command(0)], LOOK)
    e.attrs["@pages"][0].attrs["@graphic"].attrs["@opacity"] = 0
    return e


def compile_yard(route_blob, approved, registry, outside, atlas):
    raw = approved.replace(b"\r\n", b"\n")
    need(sha256(raw).hexdigest() == ART_SHA and sha256(atlas).hexdigest() == ATLAS_SHA,
         "unverified Schoolyard matrix or Kanto palette")
    maps = registry["maps"]
    need([k for k, v in maps.items() if v["id"] == SCHOOL] == [KEY] and
         maps[KEY]["owner"] == "alola" and maps[KEY]["state"] == "reserved",
         "Map6030 has no exclusive Alola owner")
    d = json.loads(raw)
    need(d["map_id"] == SCHOOL and d["size"] == [36, 29] and d["tile_px"] == 32 and
         d["tileset_sha256"] == ATLAS_SHA and d["edition_base"] == "ULTRA_SUN / ULTRA_MOON" and
         not d["functional_transfers"] and not d["collisions_validated_in_engine"],
         "wrong visual-only Schoolyard revision")
    layers = d["layers"]
    max_index = (len(outside.attrs["@passages"].data)-20)//2
    need(len(layers) == 3 and all(len(l) == 36*29 and all(type(v) is int and
         (v == 0 or 384 <= v < max_index) for v in l) for l in layers), "wrong tile bounds")
    f = [v for l in layers for v in l]
    table = RubyData("Table", pack("<5I", 3, 36, 29, 3, len(f)) + pack(f"<{len(f)}H", *f))
    audio = obj("AudioFile", name=b"", volume=100, pitch=100)
    yard = obj("Map", width=36, height=29, tileset_id=outside.attrs["@id"], autoplay_bgm=False, bgm=audio,
               autoplay_bgs=False, bgs=audio, encounter_list=[], encounter_step=30, data=table, events={})
    route = loads(route_blob)
    prior = dict(route.attrs["@events"])
    w,h,before = layout(route)
    need((w,h) == (68,65) and before[1][ROUTE_PORT[0]+ROUTE_PORT[1]*w] == 1993 and
         before[1][2+54*w] == 859 and 12 not in prior and
         ROUTE_PORT not in {(e.attrs["@x"],e.attrs["@y"]) for e in prior.values()},
         "Route1B entry or closed city edge changed")
    route_floor = dry(route,outside)-{(e.attrs["@x"],e.attrs["@y"]) for e in prior.values()}-{ROUTE_PORT}
    yard_floor = dry(yard,outside)-{EXIT}
    need({OUT,(30,44)} <= route_floor and {ENTRY,FRONT_STAND,SIDE_STAND} <= yard_floor and
         not any((x,28) in yard_floor for x in range(36)), "door or exit does not match actual terrain")
    legs={"approach":path((30,44),OUT,route_floor), "front":path(ENTRY,FRONT_STAND,yard_floor),
          "side":path(FRONT_STAND,SIDE_STAND,yard_floor), "back":path(SIDE_STAND,ENTRY,yard_floor)}
    add_new(route,{12:port(12,"Alola V01: pátio da Escola",ROUTE_PORT,SCHOOL,ENTRY,8,True)})
    add_new(yard,{1:port(1,"Alola V01: saída do pátio",EXIT,ROUTE,OUT,2)})
    a,b=(serialize(m,extra_classes=CLASSES) for m in (route,yard))
    rr,yy=loads(a),loads(b)
    need(rr==route and yy==yard and layout(rr)==(w,h,before) and
         layout(yy)==(36,29,[tuple(l) for l in layers]) and
         all(rr.attrs["@events"][i]==e for i,e in prior.items()),
         "route or approved school layers were changed")
    return a,b,legs
