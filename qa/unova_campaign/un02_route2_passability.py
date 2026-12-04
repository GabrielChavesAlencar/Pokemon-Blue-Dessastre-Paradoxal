"""Compile and verify the Accumula/Route 2 QA corridor in memory; never mount a game."""
from collections import deque
from copy import deepcopy
from pathlib import Path
import json
import os
import struct
import sys
from tempfile import TemporaryDirectory

from source_inventory import loads, require
from un02_bianca_mount import (CONFIG, ENTRY, TILESETS, stage_bianca, unpack_source,
                               static_transfer_targets, touch)
from un02_bianca_first_battle import compile_through_starter, compile_bianca_first
from un02_cheren_first_battle import compile_cheren_first
from un02_mom_xtransceiver import compile_xtransceiver
from un02_route2_draft import (CITY_LANDING, CITY_THRESHOLD, SOUTH, SOUTH_LANDING,
                                NORTH_CLOSED_EDGE, NORTH_STOP, route_drawing, proposed_city_only)
from un02_route2_preflight import boundary
from unova_opening_stage import other_claims
from build_johto_events import EVENT_CLASSES, command, ruby
from compile_sinnoh_playable_j04 import passable_point
from stage import serialize
from author_sinnoh_playable_j10 import build_rxdata
from generate_sinnoh_original_j10a import png_bytes

ACCUMULA=4005
ROUTE=4047
CITY_FILE="Data/Map4005.rxdata"
ROUTE_FILE="Data/Map4047.rxdata"
PALETTE_NAME=b"BlueLab_UnovaOpening"
GUARD=b"BlueUnovaRoute2Passage.unlocked?"

def ensure_stock_target_unused(stock):
    require(ROUTE not in loads((stock/ENTRY).read_bytes()) and not (stock/ROUTE_FILE).exists()
            and ROUTE not in other_claims(stock),"Route 2 conflicts with the audited stock index or references")
    commons=loads((stock/"Data/CommonEvents.rxdata").read_bytes())
    pages=[e for e in commons if e is not None]
    for p in (stock/"Data").glob("Map[0-9]*.rxdata"):
        m=loads(p.read_bytes())
        pages.extend(page for e in m.attrs["@events"].values() for page in e.attrs["@pages"])
    explicit,variable=static_transfer_targets(pages)
    require(ROUTE not in explicit,"stock event already targets reserved Route 2")
    return variable

def coordinates(world):
    return {(e.attrs["@x"],e.attrs["@y"]) for e in world.attrs["@events"].values()}

def native_walkable(world,tiles,p):
    if not (0<=p[0]<world.attrs["@width"] and 0<=p[1]<world.attrs["@height"]):
        return False
    try:
        return passable_point(world,tiles,*p)
    except ValueError as error:
        if str(error) in ("SINNOH_J04_BLOCKED:EVENT_TILE_BLOCKED","SINNOH_J04_BLOCKED:EVENT_TILE_VOID"):
            return False
        raise

def tile_path(world,tiles,a,b):
    if not native_walkable(world,tiles,a) or not native_walkable(world,tiles,b):
        return None
    blocked=coordinates(world)-{a,b}
    pending=deque([(a,0)])
    seen={a}
    while pending:
        (x,y),n=pending.popleft()
        if (x,y)==b:
            return n
        for dx,dy in ((0,1),(1,0),(0,-1),(-1,0)):
            p=x+dx,y+dy
            if p not in seen and p not in blocked and native_walkable(world,tiles,p):
                seen.add(p)
                pending.append((p,n+1))
    return None

APRON={(x,y,0) for x in (14,15,16) for y in range(1,6)}|{(*CITY_THRESHOLD,0),(*CITY_THRESHOLD,1)}

def apply_north_apron(city,proposal):
    w,h=city.attrs["@width"],city.attrs["@height"]
    layout=city.attrs["@data"]
    cells=bytearray(layout.data)
    sketch=proposal.attrs["@data"].data
    require(cells[:20]==sketch[:20],"north proposal resized Accumula")
    for x,y,z in APRON:
        i=20+2*(z*w*h+y*w+x)
        cells[i:i+2]=sketch[i:i+2]
    layout.data=bytes(cells)

def cap_city_delta(before,after):
    w,h=before.attrs["@width"],before.attrs["@height"]
    a,b=(m.attrs["@data"].data for m in (before,after))
    require(a[:20]==b[:20],"north proposal resized Accumula")
    changed=[]
    for i,(x,y) in enumerate(zip(struct.unpack_from(f"<{w*h*3}H",a,20),struct.unpack_from(f"<{w*h*3}H",b,20))):
        if x!=y:
            changed.append((i%w,(i//w)%h,i//(w*h)))
    require((*CITY_THRESHOLD,1) in changed and set(changed)<=APRON,"north proposal touched terrain outside its apron")
    return len(changed)

def compile_route2_trial(files,stock):
    baseline=boundary()
    variable=ensure_stock_target_unused(stock)
    infos=loads(files[ENTRY])
    require(len(infos)==215 and ROUTE not in infos and ROUTE_FILE not in files,"wrong isolated pre-Route-2 map index")
    cfg=json.loads(files[CONFIG])
    require("route2_trial_doors" not in cfg and len(cfg["prior_doors"])==12 and len(cfg["doors"])==2,
            "preexisting door topology differs")
    tiles=loads(files[TILESETS])
    prior=loads(files[CITY_FILE])
    city=deepcopy(prior)
    tid=prior.attrs["@tileset_id"]
    require(tiles[tid].attrs["@tileset_name"]==PALETTE_NAME and
            files["Graphics/Tilesets/BlueLab_UnovaOpening.png"]==png_bytes(),
            "draft palette must be exactly the native pilot palette")
    draw=lambda scene: loads(build_rxdata({**scene,"tileset_id":tid},png_bytes()))
    apply_north_apron(city,draw(proposed_city_only()))
    route=draw(route_drawing())
    require(not route.attrs["@events"] and not route.attrs["@encounter_list"],"draft must not introduce extra events")
    delta=cap_city_delta(prior,city)
    require(not native_walkable(prior,tiles,CITY_THRESHOLD),"the real north edge was not closed")
    require(not ({CITY_THRESHOLD,CITY_LANDING}&coordinates(prior)) and
            all(CITY_LANDING!=tuple(d["arrival"]) for d in cfg["prior_doors"] if d["destination"]==ACCUMULA),
            "candidate overlaps existing arrival or event")
    city_steps=tile_path(city,tiles,(20,15),CITY_THRESHOLD)
    route_steps=tile_path(route,tiles,SOUTH_LANDING,NORTH_STOP)
    require(city_steps and route_steps and tile_path(route,tiles,NORTH_STOP,SOUTH_LANDING)==route_steps
            and tile_path(city,tiles,CITY_THRESHOLD,CITY_LANDING)==1
            and tile_path(route,tiles,SOUTH,SOUTH_LANDING)==1
            and not native_walkable(route,tiles,NORTH_CLOSED_EDGE),
            "native palette shows a blocked or unsafe candidate path")
    fwd=touch(city,CITY_THRESHOLD,ROUTE,SOUTH_LANDING,8)
    back=touch(route,SOUTH,ACCUMULA,CITY_LANDING,2)
    city.attrs["@events"][fwd].attrs["@name"]=b"Rota 2 entrada UN02 QA"
    route.attrs["@events"][back].attrs["@name"]=b"Rota 2 retorno UN02 QA"
    p=city.attrs["@events"][fwd].attrs["@pages"][0]
    transfer,terminator=p.attrs["@list"]
    transfer.attrs["@indent"]=1
    p.attrs["@list"]=[command(111,12,GUARD),transfer,command(412),terminator]
    old_index=deepcopy(infos)
    infos[ROUTE]=ruby("RPG::MapInfo",name=b"[Unova QA] Rota 2",parent_id=ACCUMULA,
                    order=max(e.attrs["@order"] for e in infos.values())+1,expanded=False,scroll_x=0,scroll_y=0)
    doors=[{"source":ACCUMULA,"event":fwd,"threshold":CITY_THRESHOLD,"destination":ROUTE,"arrival":SOUTH_LANDING},
           {"source":ROUTE,"event":back,"threshold":SOUTH,"destination":ACCUMULA,"arrival":CITY_LANDING}]
    cfg["route2_trial_doors"]=doors
    changed={**files,ENTRY:serialize(infos),CITY_FILE:serialize(city,EVENT_CLASSES),ROUTE_FILE:serialize(route,EVENT_CLASSES),
             CONFIG:json.dumps(cfg,sort_keys=True).encode("ascii")}
    require({k for k in files if changed[k]!=files[k]}=={ENTRY,CITY_FILE,CONFIG}
            and set(changed)-set(files)=={ROUTE_FILE},"fixture touched unrelated files")
    compiled_index=loads(changed[ENTRY])
    require(len(compiled_index)==216 and all(compiled_index[k]==v for k,v in old_index.items()),"prior map entries changed")
    snapshot=loads(changed[CITY_FILE])
    require(all(snapshot.attrs["@events"][k]==v for k,v in prior.attrs["@events"].items()),"prior Accumula events changed")
    for edge in doors:
        map_=loads(changed[f'Data/Map{edge["source"]}.rxdata'])
        page=map_.attrs["@events"][edge["event"]].attrs["@pages"][0]
        guarded=edge["source"]==ACCUMULA
        cmds=page.attrs["@list"]
        require(page.attrs["@trigger"]==1 and [c.attrs["@code"] for c in cmds]==([111,201,412,0] if guarded else [201,0]),
                "unexpected door command sequence")
        warping=cmds[1 if guarded else 0]
        require(warping.attrs["@parameters"]==[0,edge["destination"],*edge["arrival"],8 if guarded else 2,0]
                and (not guarded or (cmds[0].attrs["@parameters"]==[12,GUARD] and warping.attrs["@indent"]==1)),
                "native target, return or N condition changed")
    return changed,{**baseline,"mapfiles_in_memory":216,"runtime_mounted":False,"entry_guard_only":True,
                    "city_actual_palette_steps":city_steps,"route_actual_palette_steps":route_steps,
                    "proposal_changed_city_tiles":delta,"candidate_doors":doors,
                    "stock_variable_transfers_not_certified":variable,"native_tested":False,"can_install":False}

def compile_prologue(files,stock):
    return compile_xtransceiver(compile_cheren_first(
        compile_bianca_first(compile_through_starter(files,stock),stock),stock),stock)

if __name__=="__main__":
    require(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified"
            and os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal",
            "isolated Unova Actions only")
    root=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    stock,archive=(Path(x).resolve(strict=True) for x in sys.argv[1:])
    require(stock==root/"blue-un02-stock" and archive==root/"blue-un02-frlg.rar","expected runner-owned inputs")
    with TemporaryDirectory(dir=root,prefix="un02-bw1-route2-passability-") as folder:
        tmp=Path(folder)
        files,_=stage_bianca(stock,tmp,unpack_source(archive,tmp))
        _,report=compile_route2_trial(compile_prologue(files,stock),stock)
    print("UNOVA_UN02_ROUTE2_NATIVE_PALETTE_PREFLIGHT_ONLY",json.dumps(report,sort_keys=True))
