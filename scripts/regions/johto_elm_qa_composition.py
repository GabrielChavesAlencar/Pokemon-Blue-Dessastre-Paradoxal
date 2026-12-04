"""Private scratch-only preparation of the existing authored Elm 20x16 room."""
from __future__ import annotations

from hashlib import sha256
import struct

from build_johto_events import EVENT_CLASSES, event_page, ruby
from build_johto_elm_lab_v1 import table_values
from johto_mapid_elm_activation import check_source
from server.ruby_marshal import loads, text
from stage import serialize

LAB_SHA = "9079a6e05409e160ec09a3f3fc444f145ae92e2fcfa9ec2ea9b12f74b05fecb6"
ART_SHA = "39fef3a3c34a7027fe2e46f9e0cf9282a8d48338cc3bb4491bbac37f888a24d4"


def warp_for(obj, expected_at, expected_target, landing):
    pairs = []
    for event in obj.attrs["@events"].values():
        if (event.attrs["@x"], event.attrs["@y"]) != expected_at:
            continue
        pages = event.attrs["@pages"]
        if len(pages) != 1:
            raise ValueError("Unexpected Elm threshold pages")
        page = pages[0].attrs
        ops = page["@list"]
        a = ops[0].attrs["@parameters"]
        if (page["@trigger"] != 1 or not page["@through"] or
                [o.attrs["@code"] for o in ops] != [201,0] or len(a) != 6 or
                (a[0], a[1], *a[2:4]) != (0, expected_target, *landing) or a[4] not in (2,4,6,8)):
            raise ValueError("Native Elm warp identity differs")
        pairs.append((event, a))
    if len(pairs) != 1:
        raise ValueError("Exactly one authored Elm warp required")
    return pairs[0]


def compose(*, lab, town, art, old_lab, old_town, warps, story, preserved_author_maps=74):
    if (type(lab) is not bytes or type(town) is not bytes or type(art) is not bytes or
            sha256(lab).hexdigest() != LAB_SHA or sha256(art).hexdigest() != ART_SHA or
            not all(type(n) is int and 600 <= n <= 999 for n in (old_lab, old_town)) or
            old_lab==old_town or preserved_author_maps!=74):
        raise ValueError("Only the exact independently regenerated room can be composed")
    doors, elm, balls = check_source(warps, story)
    room, exterior = loads(lab), loads(town)
    if room.name != "RPG::Map" or exterior.name != "RPG::Map":
        raise ValueError("Invalid authored map objects")
    if (room.attrs["@width"],room.attrs["@height"],len(room.attrs["@events"])) != (20,16,1):
        raise ValueError("Unexpected Elm geometry or events")
    src, src_args = warp_for(exterior,(5,21),old_lab,(10,11))
    prior, back = warp_for(room,(9,12),old_town,(5,22))
    eid = prior.attrs["@id"]
    back[1] = 1002
    # Keep the exact reverse warp here; never fabricate a new return or call
    # finish_prologue! before a native return changes the actual map/position.
    events = room.attrs["@events"]
    positions = {(prior.attrs["@x"],prior.attrs["@y"]), (10,11)}
    actors = {}
    for row in [elm,*balls]:
        i = max(events)+1
        pos = row["x"],row["y"]
        if pos in positions:
            raise ValueError("Actor overlaps a door/landing")
        positions.add(pos)
        code = (f"BlueJohtoElmMapIDPrologue.ball(:{row['species']},{i})" if "species" in row
                else f"BlueJohtoElmMapIDPrologue.elm({i})")
        name = row["key"]
        events[i] = ruby("RPG::Event",id=i,name=name.encode("ascii"),x=pos[0],y=pos[1],
                         pages=[event_page(script=code,sprite=row["sprite"])])
        actors[name] = i
    table = room.attrs["@data"]
    shape, grid = table_values(table.data,dimension=3)
    width,height,layers = shape
    cells = list(grid)
    for row in balls:
        idx = row["static_tile_x"]+width*(row["static_tile_y"]+height*2)
        if cells[idx] != row["static_tile_id"]:
            raise ValueError("Would erase a tile other than the authored static ball")
        cells[idx] = 0
    if any(v in (5328,5329,5330) for v in cells):
        raise ValueError("Duplicate static ball remains")
    table.data = struct.pack("<5I",3,*shape,len(cells))+struct.pack(f"<{len(cells)}H",*cells)
    raw = serialize(room,EVENT_CLASSES)
    verify = loads(raw).attrs["@events"]
    if len(verify) != 5 or verify[eid] != prior:
        raise ValueError("Marshal change corrupted the original return")
    for name,i in actors.items():
        obj=verify[i]
        page=obj.attrs["@pages"][0].attrs
        ops=page["@list"]
        if (text(obj.attrs["@name"])!=name or page["@trigger"]!=0 or
            [o.attrs["@code"] for o in ops] != [355,0] or
            not ops[0].attrs["@parameters"][0].startswith(b"BlueJohtoElmMapIDPrologue.")):
            raise ValueError("Starter projection does not encode the exact action callback")
    return {
        "qa_room_only_bytes":raw, "qa_candidate_mapid_not_reserved":1074,
        "preserved_author_maps":preserved_author_maps, "pending_actor_binding":actors,
        "pending_town_event":{"trusted_source_event":text(src.attrs["@name"]),
                              "source_mapid":1002,"xy":[5,21],"destination_qa_candidate":1074,
                              "arrival":[10,11,src_args[4]],"not_mounted":True},
        "room_return":{"mapid":1002,"arrival":[5,22,back[4]],"physical_verified":False},
        "campaign_or_prologue_finished":False, "runtime_installed":False,"expected_integrated_index":991,
    }
