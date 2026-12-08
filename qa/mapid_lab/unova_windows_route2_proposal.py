"""Audit an in-memory Route 2 transplant against the authenticated MapID build."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

from server.ruby_marshal import loads
from scripts.regions.stage import serialize
from scripts.mapid_windows.deployment import need,plain
from build_johto_events import EVENT_CLASSES,command,ruby
from author_sinnoh_playable_j10 import build_rxdata
from generate_sinnoh_original_j10a import png_bytes

CITY,ROUTE=4005,4047
GATE=b"BlueUnovaRoute2Passage.unlocked?"


def checked_module(author,module):
    need(Path(module.__file__).resolve().parent==author/"qa/unova_campaign",
         "unexpected authored source module")


def audit(game,author,index_bytes,tile_bytes,real_claims,*,with_bytes=False):
    import un02_route2_draft as design
    import un02_route2_passability as walk
    import un02_bianca_mount as doors
    for module in (design,walk,doors):
        checked_module(author,module)
    idx=loads(index_bytes)
    need(type(idx) is dict and len(idx)==992 and {4000,CITY,4078,1074,9032}<=idx.keys() and
         ROUTE not in idx and ROUTE not in real_claims and
         not (game/"Data/Map4047.rxdata").exists(),"Route 2 identity is not free in the exact 992-map candidate")
    prior=loads(plain(game/"Data/Map4005.rxdata").read_bytes())
    city=deepcopy(prior)
    tiles=loads(tile_bytes)
    tid=city.attrs["@tileset_id"]
    png=png_bytes()
    art=plain(game/"Graphics/Tilesets/BlueLab_UnovaOpening.png").read_bytes()
    need(art==png and tiles[tid].attrs["@tileset_name"]==b"BlueLab_UnovaOpening",
         "Route 2 terrain does not match the verified opening palette")
    def draw(scene):
        return loads(build_rxdata({**scene,"tileset_id":tid},png))
    walk.apply_north_apron(city,draw(design.proposed_city_only()))
    route=draw(design.route_drawing())
    delta=walk.cap_city_delta(prior,city)
    north,landing=design.CITY_THRESHOLD,design.CITY_LANDING
    south,return_tile=design.SOUTH,design.SOUTH_LANDING
    need(not ({north,landing}&walk.coordinates(prior)) and not walk.native_walkable(prior,tiles,north) and
         not route.attrs["@events"] and not route.attrs["@encounter_list"],
         "source terrain, existing event or Route 2 event inventory differs")
    need(walk.tile_path(city,tiles,(20,15),north) and walk.tile_path(city,tiles,north,landing)==1 and
         walk.tile_path(route,tiles,south,return_tile)==1 and not walk.native_walkable(route,tiles,design.NORTH_CLOSED_EDGE),
         "route failed its authored entry, landing or sealed northern edge")
    steps=walk.tile_path(route,tiles,return_tile,design.NORTH_STOP)
    need(steps and walk.tile_path(route,tiles,design.NORTH_STOP,return_tile)==steps,
         "the verified route corridor isn't reciprocal")
    first=doors.touch(city,north,ROUTE,return_tile,8)
    second=doors.touch(route,south,CITY,landing,2)
    page=city.attrs["@events"][first].attrs["@pages"][0]
    transfer,terminator=page.attrs["@list"]
    transfer.attrs["@indent"]=1
    page.attrs["@list"]=[command(111,12,GATE),transfer,command(412),terminator]
    expected=dict(idx)
    idx[ROUTE]=ruby("RPG::MapInfo",name=b"[Unova QA] Rota 2",parent_id=CITY,
                   order=max(row.attrs["@order"] for row in idx.values())+1,
                   expanded=False,scroll_x=0,scroll_y=0)
    index=serialize(idx)
    p_index=loads(index)
    need(len(p_index)==993 and {k:v for k,v in p_index.items() if k!=ROUTE}==expected,
         "route proposal changed a previously verified map identity")
    c=serialize(city,EVENT_CLASSES)
    r=serialize(route,EVENT_CLASSES)
    live_city=loads(c)
    live_route=loads(r)
    need(all(live_city.attrs["@events"][k]==v for k,v in prior.attrs["@events"].items()) and
         len(live_city.attrs["@events"])==len(prior.attrs["@events"])+1 and
         set(live_route.attrs["@events"])=={second},"proposal touched an existing event")
    a=live_city.attrs["@events"][first].attrs["@pages"][0].attrs["@list"]
    b=live_route.attrs["@events"][second].attrs["@pages"][0].attrs["@list"]
    need([k.attrs["@code"] for k in a]==[111,201,412,0] and
         a[0].attrs["@parameters"]==[12,GATE] and a[1].attrs["@parameters"]==[0,ROUTE,*return_tile,8,0] and
         [k.attrs["@code"] for k in b]==[201,0] and b[0].attrs["@parameters"]==[0,CITY,*landing,2,0],
         "proposed arms do not preserve the authored event gate")
    report={"ids_in_memory":993,"new_id":ROUTE,"old_ids_untouched":len(expected),
            "corridor_steps_each_way":steps,"city_cells_changed":delta,
            "city_event":first,"route_event":second,
            "city_sha256":sha256(c).hexdigest(),"route_sha256":sha256(r).hexdigest(),
            "native_route_mounted":False,"title_or_install_changed":False}
    return (report,index,c,r) if with_bytes else report
