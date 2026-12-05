"""Editable Dreamyard Cut seam. Only author terrain and simulate the return contract."""
from copy import deepcopy
from dataclasses import dataclass, replace
import json

from generate_sinnoh_original_j10a import FENCE, PATH, TREE, at
from source_inventory import require
from un02_route2_passability import native_walkable, tile_path
from un03_striaton_dreamyard_passability import borders, map_objects, palette
from un03_striaton_dreamyard_preview import (
    CITY_E, CITY_E_IN, CITY_FACADE_VIEW, CITY_S, CITY_S_IN,
    D, S, YARD_STOP, YARD_W, YARD_W_IN, preview
)

TREE_TILE=(18,12)
WEST=(17,12)
EAST=(19,12)
MUNNA_APPROACH=YARD_STOP
FENNEL_APPROACH=CITY_FACADE_VIEW # outside reference only, no lab or NPC placed

def drafts(scenes):
    closed=deepcopy(scenes[D])
    w,h=closed["width"],closed["height"]
    require((w,h)==(34,24),"changed ruin draft dimensions")
    for y in range(1,h-1):
        at(closed,1,TREE_TILE[0],y,FENCE)
        at(closed,2,TREE_TILE[0],y,0)
    at(closed,1,*TREE_TILE,TREE)
    opened=deepcopy(closed)
    at(opened,0,*TREE_TILE,PATH)
    at(opened,1,*TREE_TILE,0)
    return {"closed":closed,"open":opened,"city":deepcopy(scenes[S])}

def geometry(worlds,tiles):
    closed,opened,city=(worlds[k] for k in ("closed","open","city"))
    require(all(not w.attrs["@events"] and not w.attrs["@encounter_list"] for w in worlds.values()),
            "unexpected event or encounters in terrain")
    require(borders(closed,tiles)==borders(opened,tiles)=={YARD_W} and
            borders(city,tiles)=={CITY_S,CITY_E},"unexpected opening around Cut")
    require(not native_walkable(closed,tiles,TREE_TILE) and native_walkable(opened,tiles,TREE_TILE) and
            [native_walkable(closed,tiles,p) for p in (WEST,EAST)]==[True,True],"invalid Cut tile or approach")
    require(tile_path(closed,tiles,YARD_W_IN,WEST) and
            tile_path(closed,tiles,YARD_W_IN,MUNNA_APPROACH) is None and
            tile_path(closed,tiles,MUNNA_APPROACH,YARD_W_IN) is None,"closed Cut route can be bypassed")
    a=tile_path(opened,tiles,YARD_W_IN,MUNNA_APPROACH)
    b=tile_path(opened,tiles,MUNNA_APPROACH,YARD_W_IN)
    c=tile_path(city,tiles,CITY_E_IN,FENNEL_APPROACH)
    require(a and a==b and c and c==tile_path(city,tiles,FENNEL_APPROACH,CITY_E_IN) and
            tile_path(city,tiles,CITY_S_IN,FENNEL_APPROACH) and
            tile_path(city,tiles,CITY_E,CITY_E_IN)==1 and tile_path(closed,tiles,YARD_W,YARD_W_IN)==1,
            "native palette does not preserve a return via the exterior")
    return [int(a),int(b),int(c)]

@dataclass(frozen=True)
class StoryTrial:
    tree_cut: bool=False
    dream_mist: int=0
    c_gear: int=0

def do(state,action,*,scene,pos,local_trio=False,local_cut_event=False,hm=False,compatible=False,outcome=None):
    if (action=="cut" and scene=="yard" and pos==WEST and not state.tree_cut and
            all((local_trio,local_cut_event,hm,compatible))):
        return replace(state,tree_cut=True)
    if (action=="rescue" and scene=="yard" and pos==MUNNA_APPROACH and
            state.tree_cut and not state.dream_mist and outcome=="win"):
        return replace(state,dream_mist=1)
    if (action=="fennel_return" and scene=="city" and pos==FENNEL_APPROACH and
            state.dream_mist==1 and not state.c_gear):
        return replace(state,c_gear=1)
    return state

def prove():
    _,scenes=preview()
    png,_digest,tiles=palette()
    worlds=map_objects(drafts(scenes),png)
    sizes=geometry(worlds,tiles)
    initial=StoryTrial()
    key={"local_trio":True,"local_cut_event":True,"hm":True,"compatible":True}
    require(do(initial,"cut",scene="yard",pos=WEST,**{**key,"local_cut_event":False})==initial and
            do(initial,"cut",scene="city",pos=WEST,**key)==initial and
            do(initial,"cut",scene="yard",pos=YARD_W_IN,**key)==initial,"foreign or remote Cut allowed")
    require(do(initial,"rescue",scene="yard",pos=MUNNA_APPROACH,outcome="win")==initial,"rescue bypassed Cut")
    opened=do(initial,"cut",scene="yard",pos=WEST,**key)
    require(opened.tree_cut and do(opened,"rescue",scene="yard",pos=MUNNA_APPROACH,outcome="loss")==opened and
            do(opened,"fennel_return",scene="city",pos=FENNEL_APPROACH)==opened,
            "loss or early return advanced Dreamyard")
    saved=do(opened,"rescue",scene="yard",pos=MUNNA_APPROACH,outcome="win")
    require(saved.dream_mist==1 and do(saved,"rescue",scene="yard",pos=MUNNA_APPROACH,outcome="win")==saved and
            do(saved,"fennel_return",scene="yard",pos=FENNEL_APPROACH)==saved,"duplicated reward or wrong village")
    done=do(saved,"fennel_return",scene="city",pos=FENNEL_APPROACH)
    require(done.c_gear==1 and do(done,"fennel_return",scene="city",pos=FENNEL_APPROACH)==done,
            "C-Gear return is not once-only")
    return {"coordinates_authorial":True,"tree_tile":TREE_TILE,
            "paths_after_cut_and_to_fennel_exterior":sizes,"closed_bypass":False,
            "rewards_only_in_symbolic_trial":True,"native_events":0,"native_tested":False,
            "maps_mounted":0,"map_ids_allocated":0,"can_install":False,"published":False}

if __name__=="__main__":
    print("UNOVA_UN03_DREAMYARD_TREE_RETURN_SOURCE_ONLY",json.dumps(prove(),sort_keys=True))
