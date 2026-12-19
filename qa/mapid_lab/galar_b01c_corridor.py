"""Verify the proposed Galar opening topology without mounting or enabling anything."""
from collections import deque
from hashlib import sha256
import json

import galar_postwick_pilot as p
import galar_route01 as r
import galar_wedgehurst as w
import galar_wedgehurst_station as s

HERE = p.HERE
IDS = (7000,7011,7001,7023)
NORTH_SOUTH = "north_south_seam"
STATION_DOOR = "station_door_pair"
EXPECTED = ((7000,7011,NORTH_SOUTH),(7011,7001,NORTH_SOUTH),(7001,7023,STATION_DOOR))
CLOSED_EXTRA = {"postwick_forest":[7000,0,18], "wedgehurst_route02":[7001,19,0],
                "station_boarding":[7023,14,3]}
VECTORS = {8:(0,-1),2:(0,1)}


def read_doc(name):
    return json.loads((HERE/name).read_bytes())


def layouts():
    return {mid:read_doc(file) for mid,file in (
        (7000,"galar_postwick_layout.json"),(7011,"galar_route01_layout.json"),
        (7001,"galar_wedgehurst_layout.json"),(7023,"galar_wedgehurst_station_layout.json"))}


def fixtures(layout):
    p.check(set(layout) == set(IDS),"a corridor layout is missing or extra")
    first,route,town,station = (layout[x] for x in IDS)
    fw,fh,fc,marks,caps = p.terrain(first)
    flags = [0]*4400
    for t in {*p.PERIMETER_TILES,*p.FACADE.values()}-{1954,1993}:
        flags[t] = 15
    for t in (1920,1960):
        flags[t:t+5] = [0]*5
    dry = p.dry_cells(fw,fh,fc,flags)
    first_block = {(x,y) for y in range(fh) for x in range(fw) if first["rows"][y][x] == "B"}
    rw,rh,rc,rdry,_,rblock = r.layout_cells(route)
    ww,wh,wc,wdry,_,_,wblock = w.geometry(town)
    sw,sh,sc,sdry,sblock = s.geometry(station)
    maps = {
        7000:(fw,fh,fc,dry,first_block,1), 7011:(rw,rh,rc,rdry,rblock,1),
        7001:(ww,wh,wc,wdry,wblock,1), 7023:(sw,sh,sc,sdry,sblock,2),
    }
    coordinates = {
        (7000,7011):(tuple(marks["route_1_approach"]),tuple(caps["route_1"]),8),
        (7011,7000):(tuple(route["approaches"]["south"]["cell"]),
                     tuple(route["approaches"]["south"]["cap"]),2),
        (7011,7001):(tuple(route["approaches"]["north"]["cell"]),
                     tuple(route["approaches"]["north"]["cap"]),8),
        (7001,7011):(tuple(town["marks"]["south_route01"]),tuple(town["caps"]["south_route01"]),2),
        (7001,7023):(tuple(town["marks"]["station"]),(11,11),8),
        (7023,7001):(tuple(station["marks"]["vestibule"]),tuple(station["caps"]["street_exit"]),2),
    }
    return maps,coordinates


def distance(a,b,passable):
    visited,queue = {a},deque([(a,0)])
    while queue:
        (x,y),steps = queue.popleft()
        if (x,y) == b:
            return steps
        for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
            key = x+dx,y+dy
            if key in passable and key not in visited:
                visited.add(key)
                queue.append((key,steps+1))
    raise ValueError("land-only approach is not reachable")


def check_topology(intent,maps,coordinates):
    p.check(set(intent) == {"schema","state","ids","edges","stay_closed","rail_service"}
            and (intent["schema"],intent["state"],tuple(intent["ids"])) ==
            ("blue-mapid-galar-b01c-nonactivating-corridor-v1","plan_only",IDS)
            and intent["stay_closed"] == CLOSED_EXTRA and intent["rail_service"] is False,
            "fixture requests an active gate, a new map, or a train")
    edges = intent["edges"]
    p.check(len(edges) == len(EXPECTED), "missing or extra proposed edge")
    logical = {mid:set() for mid in IDS}
    used = set()
    for edge,(a,b,kind) in zip(edges,EXPECTED,strict=True):
        names = {"maps","kind","points","enabled"}|({"dx_if_mounted"} if kind == NORTH_SOUTH else set())
        p.check(set(edge) == names and edge["maps"] == [a,b] and edge["kind"] == kind
                and edge["enabled"] is False and len(edge["points"]) == 2,
                "unexpected edge or active transfer in corridor")
        for side,(mid,other) in enumerate(((a,b),(b,a))):
            point = edge["points"][side]
            p.check(set(point) == {"walk","cap","facing"}, "unexpected endpoint metadata")
            walk,cap,facing = tuple(point["walk"]),tuple(point["cap"]),point["facing"]
            p.check(coordinates[(mid,other)] == (walk,cap,facing), "endpoint disagrees with authored cap")
            width,height,_,path,blocked,_ = maps[mid]
            d = VECTORS[facing]
            p.check(walk in path and cap in blocked and cap not in path
                    and tuple(u+v for u,v in zip(walk,d)) == cap and (mid,cap) not in used,
                    "endpoint is inaccessible, not sealed, or overlaps another endpoint")
            used.add((mid,cap))
            if kind == NORTH_SOUTH:
                p.check(cap[1] == (0 if facing == 8 else height-1)
                        and 0 < cap[0] < width-1,
                        "proposal is not one tile inside the expected directional edge")
                p.check(type(edge["dx_if_mounted"]) is int and
                        edge["dx_if_mounted"] == edge["points"][1]["cap"][0]-edge["points"][0]["cap"][0],
                        "seam tile-alignment delta is wrong")
        logical[a].add(b)
        logical[b].add(a)
    for mid,x,y in CLOSED_EXTRA.values():
        p.check((x,y) in maps[mid][4] and (x,y) not in maps[mid][3]
                and (mid,(x,y)) not in used, "unrelated forest/Route 2/boarding cap is affected")
    p.check(logical == {7000:{7011},7011:{7000,7001},7001:{7011,7023},7023:{7001}},
            "proposed graph has a shortcut, one-way edge, or unmounted destination")


def verify(doc,layout=None,reg=None,catalog=None):
    layout = layouts() if layout is None else layout
    s.validate_ids(reg if reg is not None else read_doc("extended_registry.json"),
                   catalog if catalog is not None else read_doc("galar_lab_candidate.json"))
    maps,coord = fixtures(layout)
    check_topology(doc,maps,coord)
    # Fixtures exist in memory only. 1 and 2 are artificial palette slots,
    # no map index is augmented and no map/connection file is written.
    material = {}
    for mid,(width,height,cells,path,_,palette) in maps.items():
        raw = p.map_bytes(width,height,cells,palette)
        native = p.loads(raw)
        data = native.attrs
        p.check(native.name == "RPG::Map" and data["@tileset_id"] == palette
                and p.table_values(data["@data"]) == ((3,width,height,3),tuple(cells))
                and data["@events"] == {} and data["@encounter_list"] == []
                and not (data["@autoplay_bgm"] or data["@autoplay_bgs"]),
                f"fixture {mid} lost a layer or gained executable content")
        material[mid] = {"sha256_fixture":sha256(raw).hexdigest(),"dry_cells":len(path)}
    legs = (
        (7000,"postwick_to_road",tuple(layout[7000]["anchor_points"]["spawn"]),coord[(7000,7011)][0]),
        (7011,"route_1_without_grass",coord[(7011,7000)][0],coord[(7011,7001)][0]),
        (7001,"bridge_to_station_front",coord[(7001,7011)][0],coord[(7001,7023)][0]),
        (7023,"vestibule_to_ticket_desk",coord[(7023,7001)][0],tuple(layout[7023]["marks"]["ticket_desk"])),
    )
    steps = {}
    for mid,label,a,b in legs:
        path = maps[mid][3]
        outward,home = distance(a,b,path),distance(b,a,path)
        p.check(outward > 0 and outward == home and
                (mid != 7001 or b not in p.reachable(a,path-w.geometry(layout[7001])[4])),
                "land route is not reciprocal or Wedgehurst bypasses its bridge")
        steps[label] = [outward,home]
    return {"marker":"MAPID_GALAR_B01C_TOPOLOGY_INERT_MATERIALIZATION_OK",
            "synthetic_fixtures":material,"land_approach_steps_out_and_back":steps,
            "proposed_edge_pairs":len(EXPECTED),"active_edge_pairs":0,
            "separate_caps_unchanged":len(CLOSED_EXTRA),"windows_native":False,
            "game_files_written":False,"integration":False}


if __name__ == "__main__":
    print(json.dumps(verify(read_doc("galar_b01c_corridor_plan.json")),indent=2))
