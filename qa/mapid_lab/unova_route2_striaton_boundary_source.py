"""Read-only source comparison of a sealed Route 2 / Striaton boundary."""
from copy import deepcopy
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys

from unova_route2_bw1_source import (
    AUTHOR, EXPECTED_ROUTE, PROVEN, ROOT, ROUTE, TILESETS, baseline, checked_module,
    build_rxdata, digest, exact_route, loads, need, serialize, verify_overlay,
)
from build_johto_events import EVENT_CLASSES

BRANCH="refs/heads/qa/mapid-unova-route2-bw1-source"
SOURCE_COMMIT="3a329ad6ccf1cc39301c2d80204740b21caa097a"
ROUTE_WITH_LOCAL_EVENTS="ef2959107184bde2bc1d6257cbcf0e59885778294ea07af5d16d27d300cd634d"


def changed_cells(before,after):
    w,h=before.attrs["@width"],before.attrs["@height"]
    a,b=(m.attrs["@data"].data for m in (before,after))
    need(a[:20]==b[:20] and len(a)==len(b)==20+6*w*h,
         "north seam must not resize the sealed Route 2")
    rows=zip(struct.unpack_from(f"<{w*h*3}H",a,20),struct.unpack_from(f"<{w*h*3}H",b,20))
    return {(i%w,(i//w)%h,i//(w*h)) for i,(x,y) in enumerate(rows) if x!=y}


def verify_edge(walk,world,tiles,threshold,landing,direction):
    w,h=world.attrs["@width"],world.attrs["@height"]
    side={8:(0,1),2:(h-1,-1)}
    need(direction in side,"unknown authored facing")
    edge,offset=side[direction]
    x,y=threshold
    need(y==edge and 0<x<w-1 and landing==(x,y+offset) and 0<landing[1]<h-1,
         "threshold and return must be distinct adjacent interior/border cells")
    events={(e.attrs["@x"],e.attrs["@y"]) for e in world.attrs["@events"].values()}
    need(not ({threshold,landing}&events) and all(
         walk.tile_path(world,tiles,a,b)==1 for a,b in ((landing,threshold),(threshold,landing))),
         "authored threshold is blocked, occupied or not reciprocal")


def ruby_pair(author,road,preview):
    work=author/"qa/unova_campaign"
    gate=(work/"un03_striaton_access_gate.rb").read_bytes().decode("utf8")
    chain=(work/"un03_n_bianca_striaton_native.py").read_bytes().decode("utf8")
    def coord(name):
        found=re.findall(r"(?m)^  "+name+r"=\[([0-9]+),([0-9]+)\]\.freeze$",gate)
        need(len(found)==1,"authored story boundary moved")
        return tuple(map(int,found[0]))
    need(coord("NORTH")==road.NORTH_CLOSED_EDGE and coord("SOUTH")==preview.CITY_S and
         gate.count("progress[BlueUnovaFirstN::DONE]==true")==1 and
         gate.count("progress[BlueUnovaRoute2Bianca::DONE]==true")==1 and
         gate.count("!!current_tile?(CITY,SOUTH,2)")==1 and
         gate.count("current_tile?(ROUTE,NORTH,8)")==1,
         "position/facing, two victory prerequisites or unconditional escape differs")
    need(chain.count('("route",NORTH_CLOSED_EDGE,"city",CITY_S_IN,8,b"BlueUnovaStriatonAccess.can_enter?")')==1 and
         chain.count('("city",CITY_S,"route",NORTH_STOP,2,b"BlueUnovaStriatonAccess.can_return?")')==1,
         "author's isolated reciprocal arrival pair differs")


def inspect(author):
    sys.path.append(str(author/"qa/unova_campaign"))
    import un02_route2_draft as road
    import un02_route2_passability as walk
    import un02_route2_shoes_mount as shoes
    import un03_route2_bianca_mount as bianca
    import un03_striaton_dreamyard_preview as preview
    import un03_striaton_dreamyard_passability as rules
    for mod in (road,walk,shoes,bianca,preview,rules):
        checked_module(author,mod)
    ruby_pair(author,road,preview)
    ids=baseline(ROOT)|{4047,4078}
    need(len(ids)==993 and not {4018,4040,4066,4067}&ids,"live world or reference-only boundary drift")
    raw,tiles,palette_sha,slot=exact_route(author)
    _,_,tables=rules.palette()
    need(rules.validate_palette(tables)==digest(tiles[slot].attrs["@passages"].data),
         "candidate needs a different passage table")
    prev=bianca.stage_route2_bianca(shoes.stage_route2_shoes({ROUTE:raw,TILESETS:serialize(tiles)}))[ROUTE]
    need(digest(prev)==ROUTE_WITH_LOCAL_EVENTS,"expected prior-stage Route 2 event seal")
    verify_overlay(raw,prev,tiles,shoes,bianca,walk)
    closed=loads(prev)
    need(rules.borders(closed,tiles)=={road.SOUTH},"production-sized source's north must still be sealed")
    png,_,_=rules.palette()
    route_sketch=loads(build_rxdata({**preview.route2_seam(road.route_drawing()),"tileset_id":slot},png))
    city=loads(build_rxdata({**preview.striaton(),"tileset_id":slot},png))
    after=deepcopy(closed)
    after.attrs["@data"]=route_sketch.attrs["@data"]
    nx,ny=road.NORTH_CLOSED_EDGE
    diffs=changed_cells(closed,after)
    need(diffs=={(nx,ny,0),(nx,ny,1)} and
         rules.borders(after,tiles)=={road.SOUTH,road.NORTH_CLOSED_EDGE} and
         rules.borders(city,tiles)=={preview.CITY_S,preview.CITY_E} and
         not city.attrs["@events"] and not city.attrs["@encounter_list"] and
         after.attrs["@events"]==closed.attrs["@events"],"unexpected boundary, map event or seam delta")
    verify_edge(walk,after,tiles,road.NORTH_CLOSED_EDGE,road.NORTH_STOP,8)
    verify_edge(walk,city,tiles,preview.CITY_S,preview.CITY_S_IN,2)
    legs=((after,road.SOUTH_LANDING,road.NORTH_STOP),
          (city,preview.CITY_S_IN,(12,13)))
    lengths=[]
    for world,left,right in legs:
        steps=walk.tile_path(world,tiles,left,right)
        need(steps is not None and steps>0 and walk.tile_path(world,tiles,right,left)==steps,
             "unreachable authored approach or unsafe reverse path")
        lengths.append(steps)
    denied=0
    for world,threshold,landing,direction in ((closed,road.NORTH_CLOSED_EDGE,road.NORTH_STOP,8),
                                              (city,preview.CITY_S,preview.CITY_S,2),
                                              (after,road.NORTH_CLOSED_EDGE,road.NORTH_STOP,2)):
        try:
            verify_edge(walk,world,tiles,threshold,landing,direction)
        except ValueError:
            denied+=1
    need(denied==3 and digest(raw)==EXPECTED_ROUTE and digest(prev)==ROUTE_WITH_LOCAL_EVENTS and
         serialize(closed,EVENT_CLASSES)==prev and not walk.native_walkable(closed,tiles,road.NORTH_CLOSED_EDGE),
         "source proof accepted an unsafe arrival or mutated the sealed route")
    return {"map_count_unchanged":len(ids),"sealed_route":4047,"detached_city_reference":4066,
            "route_north_threshold":road.NORTH_CLOSED_EDGE,"route_return_landing":road.NORTH_STOP,
            "striaton_south_threshold":preview.CITY_S,"striaton_arrival":preview.CITY_S_IN,
            "geometric_delta_cells_layers":sorted(diffs),"reciprocal_approach_steps":lengths,
            "entry_requires":["N_WIN","BIANCA_ROUTE2_WIN"],"return_requires":[],"negative_controls":denied,
            "current_north_closed":True,"striaton_east_reference_only":True,"native_new_pair_tested":False,
            "transfers_emitted":0,"ids_reserved":0,"maps_mounted":0,"source_sha256":digest(prev),
            "detached_north_sha256":digest(serialize(after,EVENT_CLASSES)),
            "detached_striaton_sha256":digest(serialize(city,EVENT_CLASSES)),"palette_sha256":palette_sha}


if __name__=="__main__":
    need(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("GITHUB_REF")==BRANCH and
         os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and os.name=="posix","Linux trial only")
    author=(ROOT/"_unova-author").resolve(strict=True)
    def git(*args):
        return subprocess.run(["git","--no-replace-objects",*args],capture_output=True,text=True,check=True).stdout.strip()
    need(author.parent==ROOT and git("-C",str(author),"rev-parse","HEAD")==AUTHOR,
         "the original authored source changed")
    git("-C",str(ROOT),"merge-base","--is-ancestor",PROVEN,"HEAD")
    git("-C",str(ROOT),"merge-base","--is-ancestor",SOURCE_COMMIT,"HEAD")
    print("UNOVA_993_STRIATON_BOUNDARY_GEOMETRY_ONLY",json.dumps(inspect(author),sort_keys=True))
