"""Author a private Route 2 drawing and source-only reciprocal access sketch."""
from collections import deque
import json
import os
from pathlib import Path
import sys

from source_inventory import git_blob, loads, opening, require
from un02_route2_preflight import boundary
from generate_sinnoh_original_j10a import (BRIDGE,FENCE,FLOWERS,GRASS,LAMP,PATH,ROCK,TREE,WATER,
                                          at,fill,png_bytes,svg_preview,validate_scene,walkable)
from author_sinnoh_playable_j10 import build_rxdata

SOUTH=(18,33)
SOUTH_LANDING=(18,32)
NORTH_CLOSED_EDGE=(12,0)
NORTH_STOP=(12,1)
CITY_THRESHOLD=(15,0)
CITY_LANDING=(15,1)

def distance(scene,start,target):
    if not walkable(scene,*start) or not walkable(scene,*target):
        return None
    queue=deque([(start,0)])
    seen={start}
    while queue:
        (x,y),n=queue.popleft()
        if (x,y)==target:
            return n
        for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
            p=x+dx,y+dy
            if p not in seen and walkable(scene,*p):
                seen.add(p)
                queue.append((p,n+1))
    return None

def route_drawing():
    scene=opening.layout("Rota 2 de Unova | rascunho autoral",32,34,GRASS,exterior=True)
    fill(scene,0,16,20,20,33,PATH)
    fill(scene,0,10,18,20,22,PATH)
    fill(scene,0,10,1,14,20,PATH)
    fill(scene,0,5,25,16,26,PATH)
    fill(scene,0,14,10,23,11,PATH)
    fill(scene,0,22,10,25,17,PATH)
    fill(scene,0,2,5,6,12,WATER)
    at(scene,0,6,9,BRIDGE)
    fill(scene,1,1,13,7,14,TREE)
    fill(scene,1,26,7,28,14,TREE)
    fill(scene,1,3,18,7,20,TREE)
    fill(scene,1,24,22,28,25,TREE)
    fill(scene,1,20,4,26,5,TREE)
    fill(scene,1,2,28,11,28,FENCE)
    fill(scene,1,21,28,26,28,FENCE)
    for x,y in ((28,29),(8,8),(24,19),(5,22)):
        at(scene,1,x,y,ROCK)
    for x,y in ((15,5),(7,23),(22,27),(25,15)):
        at(scene,1,x,y,FLOWERS)
    for x,y in ((15,30),(15,20),(9,2)):
        at(scene,1,x,y,LAMP)
    at(scene,1,*SOUTH,0)
    scene["access"]=[SOUTH]
    scene["landmarks"]=[SOUTH_LANDING,NORTH_STOP,(8,25),(24,13),(12,10)]
    return validate_scene(scene)

def proposed_city_only():
    city=opening.accumula()
    city["symbol"]="Accumula | esboço da saída norte (não aplicado)"
    fill(city,0,14,1,16,5,PATH)
    at(city,0,*CITY_THRESHOLD,PATH)
    at(city,1,*CITY_THRESHOLD,0)
    city["access"]=[CITY_THRESHOLD]
    city["landmarks"]=[CITY_LANDING,(15,6),(18,15)]
    return validate_scene(city)

def verify_drawing(route,city,baseline):
    require(route["access"]==[SOUTH] and city["access"]==[CITY_THRESHOLD],"an unreviewed portal was introduced")
    require(SOUTH[1]==route["height"]-1 and NORTH_CLOSED_EDGE[1]==CITY_THRESHOLD[1]==0,
            "wrong gateway orientation")
    require(all(0<x<route["width"]-1 for x in (SOUTH[0],NORTH_CLOSED_EDGE[0]))
            and 0<CITY_THRESHOLD[0]<city["width"]-1,"corners cannot be gateways")
    require(distance(route,SOUTH,SOUTH_LANDING)==1 and distance(city,CITY_THRESHOLD,CITY_LANDING)==1,
            "softlock risk: threshold and landing must be distinct neighboring cells")
    corridor=distance(route,SOUTH_LANDING,NORTH_STOP)
    require(corridor is not None and corridor>=20 and distance(route,NORTH_STOP,SOUTH_LANDING)==corridor,
            "draft corridor is disconnected or trivial")
    require(not walkable(route,*NORTH_CLOSED_EDGE) and not walkable(baseline,*CITY_THRESHOLD)
            and distance(city,(15,6),CITY_LANDING) is not None,"closed edge or staged access lost")
    route_boundary={(x,y) for x in range(route["width"]) for y in range(route["height"])
                    if x in (0,route["width"]-1) or y in (0,route["height"]-1)}
    require({p for p in route_boundary if walkable(route,*p)}=={SOUTH},"unexpected walkable opening")
    return corridor

def inspect_draft():
    gate=boundary()
    baseline=opening.accumula()
    before=json.dumps(baseline,sort_keys=True)
    route,city=route_drawing(),proposed_city_only()
    corridor=verify_drawing(route,city,baseline)
    require(before==json.dumps(opening.accumula(),sort_keys=True),"the actual opening was modified")
    art=png_bytes()
    raw=build_rxdata({**route,"tileset_id":1},art)
    result=loads(raw)
    require(result.name=="RPG::Map" and result.attrs["@width"]==32 and result.attrs["@height"]==34
            and result.attrs["@events"]=={},"draft emitted transfer/event data")
    report={**gate,"draft_authored":True,"draft_dimensions":[32,34],"draft_events":0,
            "draft_binary_blob_in_memory":git_blob(raw),"palette":"BlueOriginalOpening",
            "source_walkability_only":True,"draft_walkable_cells":route["walkable_reachable"],
            "draft_corridor_steps":corridor,
            "proposed_accumula_threshold_and_landing":[CITY_THRESHOLD,CITY_LANDING],
            "proposed_route_threshold_and_landing":[SOUTH,SOUTH_LANDING],
            "striaton_north_edge_closed":True,"map_id_bound":False,"remap_or_registry_write":False}
    return report,route,city

def export_preview(folder,report,route,city):
    require(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified"
            and os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal",
            "preview export is only for the isolated GitHub Actions runner")
    root=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    require(folder.resolve()==root/"blue-unova-route2-preview" and not folder.exists(),
            "unexpected preview output")
    folder.mkdir()
    for filename,contents in (("rota-2.svg",svg_preview(route)),("accumula-norte.svg",svg_preview(city)),
                              ("preflight.json",json.dumps(report,ensure_ascii=False,indent=2)+"\n")):
        (folder/filename).write_text(contents,encoding="utf-8")

if __name__=="__main__":
    require(len(sys.argv)<=2,"supply at most one preview directory")
    report,route,city=inspect_draft()
    if len(sys.argv)==2:
        export_preview(Path(sys.argv[1]),report,route,city)
    print("UNOVA_UN02_ROUTE2_AUTHOR_DRAFT_SOURCE_ONLY",json.dumps(report,sort_keys=True))
