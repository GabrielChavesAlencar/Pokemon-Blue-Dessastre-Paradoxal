"""Private scratch-only preparation of the existing authored Elm 20x16 room."""
from __future__ import annotations

import copy
from hashlib import sha256
import struct

from build_johto_events import EVENT_CLASSES, event_page, ruby
from build_johto_elm_lab_v1 import decode_png, table_values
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


def exact_lab_art(art, atlas_sources):
    if type(art) is not bytes:
        return False
    if sha256(art).hexdigest() == ART_SHA:
        return True
    if (type(atlas_sources) is not tuple or len(atlas_sources)!=2 or
            any(type(data) is not bytes for data in atlas_sources)):
        return False
    interior, ball = atlas_sources
    if (sha256(interior).hexdigest()!="cee6ae0ac8a852a0092a6f4107c92e406ff9a2001679739c7fe2210d1906c333" or
            sha256(ball).hexdigest()!="f2e1f57cb9422d37d777d2924e0d54f1cbb95247378036f7416e87b189252220"):
        return False
    # The Python runtime bundled by the installer may compress PNG bytes
    # differently. Authenticate the original assets, exact dimensions and
    # every pixel, rather than approving an arbitrary alternate file digest.
    iw,ih,irows = decode_png(interior, expected_width=256)
    bw,bh,brows = decode_png(ball, expected_width=128, max_height=128)
    w,h,rows = decode_png(art, expected_width=256)
    if (iw,ih,bw,bh,w,h)!=(256,618*32,128,128,256,619*32) or rows[:ih]!=irows:
        return False
    appended = [r[:128]*3+bytes(1024-3*128) for r in brows[:32]]
    if rows[ih:]!=appended:
        return False
    print("MAPID_ELM_AUTHORIZED_ATLAS_PIXEL_EQUIVALENT rows=19808",flush=True)
    return True


def compose(*, lab, town, art, old_lab, old_town, warps, story, preserved_author_maps=74, atlas_sources=None):
    if (type(lab) is not bytes or type(town) is not bytes or type(art) is not bytes or
            sha256(lab).hexdigest() != LAB_SHA or
            not all(type(n) is int and 600 <= n <= 999 for n in (old_lab, old_town)) or
            old_lab==old_town or preserved_author_maps!=74):
        raise ValueError("Only the exact independently regenerated room can be composed")
    if not exact_lab_art(art,atlas_sources):
        raise ValueError("Elm atlas is neither the reviewed encoding nor identical authorized pixels")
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


def compose_town_candidate(*, projected_1002, original_79, original_palette, projected_palette,
                           town_low, old_lab, lab_qa, authored_sha256):
    """One private binary delta: copy the real authored entrance and rekey only Elm."""
    if (authored_sha256 != "e5ffa3a8831101eca319b2567ebc3f6cff22ac673072776a31bf69fceaefc9c9"
            or sha256(original_79).hexdigest() != authored_sha256):
        raise ValueError("Map 1002 must come from exact source 79")
    city, orig, low, lab = (loads(x) for x in (projected_1002,original_79,town_low,lab_qa))
    if any(x.name != "RPG::Map" for x in (city, orig, low, lab)):
        raise ValueError("Invalid map object in Elm patch")
    if (city.attrs["@width"],city.attrs["@height"]) != (22,48) or any(
        city.attrs[key] != orig.attrs[key] for key in ("@data","@width","@height")):
        raise ValueError("Town projected geometry on different source")
    p=original_palette[orig.attrs["@tileset_id"]].attrs
    q=projected_palette[city.attrs["@tileset_id"]].attrs
    if any(p[field]!=q[field] for field in ("@passages","@priorities","@terrain_tags")):
        raise ValueError("Projected New Bark palette does not preserve collisions")
    # Both exact exterior squares require real passable map cells; no weak
    # string-only proof. The compiler can later verify native collision.
    (width,height,_), tiles=table_values(city.attrs["@data"].data,dimension=3)
    _, flags=table_values(q["@passages"].data,dimension=1)
    _, tags=table_values(q["@terrain_tags"].data,dimension=1)
    _, prio=table_values(q["@priorities"].data,dimension=1)
    for x,y in ((5,21),(5,22)):
        ids=[tiles[x+width*(y+height*z)] for z in range(3)]
        if not ids[0] or any((flags[t]&15) or tags[t]!=0 or prio[t]!=0 for t in ids if t):
            raise ValueError("Elm door or return floor is not a plain dry native equivalent")
    old = copy.deepcopy(city.attrs["@events"])
    if not isinstance(old,dict) or any((e.attrs["@x"],e.attrs["@y"]) in {(5,21),(5,22)} for e in old.values()):
        raise ValueError("Would overlap canonical town event or return landing")
    found, _=warp_for(low,(5,21),old_lab,(10,11))
    door=copy.deepcopy(found)
    eid=max(old,default=0)+1
    door.attrs["@id"]=eid
    door.attrs["@pages"][0].attrs["@list"][0].attrs["@parameters"][1]=1074
    city.attrs["@events"][eid]=door
    blob=serialize(city,EVENT_CLASSES)
    verified=loads(blob)
    for k,v in loads(projected_1002).attrs.items():
        if k!="@events" and verified.attrs[k]!=v:
            raise ValueError("Elm altered existing town geometry or metadata")
    if {k:v for k,v in verified.attrs["@events"].items() if k!=eid}!=old:
        raise ValueError("Existing native town events changed")
    arrived, to=warp_for(verified,(5,21),1074,(10,11))
    _, back=warp_for(lab,(9,12),1002,(5,22))
    if (to[4]!=2 or back[4]!=2 or arrived.attrs["@id"]!=eid or
        any((e.attrs["@x"],e.attrs["@y"])==(10,11) for e in lab.attrs["@events"].values())):
        raise ValueError("Native arrival or return can touch unintended event")
    return {"town_qa_bytes":blob,"town_existing_events_preserved":len(old),"new_town_event":eid,
            "opening_interiors_required":1,"return_has_no_finish_callback":True,
            "reciprocal_typed_transfers":[[1002,5,21,1074,10,11,2],[1074,9,12,1002,5,22,2]],
            "native_walk_or_campaign_enabled":False}
