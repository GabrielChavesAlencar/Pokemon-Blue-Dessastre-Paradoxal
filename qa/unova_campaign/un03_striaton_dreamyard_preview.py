"""Original Blue tiles, reference drawings only: do not stage maps or portals."""
from copy import deepcopy
import json
import os
from pathlib import Path
import sys

from source_inventory import git_blob, loads, opening, require
from un01_rollout_readiness import snapshot
from un02_route2_draft import NORTH_CLOSED_EDGE, NORTH_STOP, SOUTH, distance, route_drawing
from generate_sinnoh_original_j10a import (FENCE,FLOWERS,GRASS,LAMP,PATH,PLANT,ROCK,TREE,WALL,
                                          WATER,WINDOW,at,fill,png_bytes,svg_preview,validate_scene,walkable)
from author_sinnoh_playable_j10 import build_rxdata

R="UNOVA_ROUTE_02"
S="UNOVA_STRIATON_CITY"
D="UNOVA_DREAMYARD"
CITY_S=(12,27)
CITY_S_IN=(12,26)
CITY_E=(35,10)
CITY_E_IN=(34,10)
YARD_W=(0,12)
YARD_W_IN=(1,12)
YARD_STOP=(26,12)
GYM_VIEW=(22,8)
CITY_FACADE_VIEW=(8,15)

# Both sides of the seam have their own threshold and non-triggering arrival cell.
LINKS=(
    ((R,NORTH_CLOSED_EDGE,NORTH_STOP),(S,CITY_S,CITY_S_IN)),
    ((S,CITY_E,CITY_E_IN),(D,YARD_W,YARD_W_IN)),
)

def striaton():
    s=opening.layout("Striaton | prévia autoral de circulação",36,28,GRASS,exterior=True)
    fill(s,0,10,10,14,27,PATH)
    fill(s,0,10,8,35,12,PATH)
    fill(s,0,7,13,16,16,PATH)
    fill(s,0,16,13,22,16,PATH)
    fill(s,0,24,15,31,22,WATER)
    fill(s,1,4,8,8,12,WALL)    # Frente de serviço, sem porta/interior.
    fill(s,2,5,9,7,9,WINDOW)
    fill(s,1,18,3,26,6,WALL)  # Volume indicativo do ginásio, sem entrada.
    fill(s,2,19,4,25,4,WINDOW)
    fill(s,1,1,19,7,23,TREE)
    fill(s,1,28,3,32,6,TREE)
    fill(s,1,17,21,21,22,FENCE)
    fill(s,1,5,4,8,5,FLOWERS)
    for x,y,tile in ((9,17,LAMP),(16,11,LAMP),(17,8,LAMP),(26,13,FLOWERS),(6,16,PLANT),(30,24,ROCK)):
        at(s,1,x,y,tile)
    at(s,1,*CITY_S,0)
    at(s,1,*CITY_E,0)
    s["access"]=[CITY_S,CITY_E]
    s["landmarks"]=[CITY_S_IN,CITY_E_IN,(12,13),GYM_VIEW,CITY_FACADE_VIEW]
    return validate_scene(s)

def dreamyard():
    s=opening.layout("Dreamyard | prévia autoral de ruínas",34,24,GRASS,exterior=True)
    fill(s,0,0,10,26,13,PATH)
    fill(s,0,14,5,17,18,PATH)
    fill(s,0,17,16,23,18,PATH)
    fill(s,0,24,8,27,15,PATH)
    fill(s,1,13,5,20,5,WALL)
    fill(s,1,20,6,20,9,WALL)
    fill(s,1,24,6,29,7,WALL)
    fill(s,1,12,16,12,19,WALL)
    fill(s,1,16,20,21,20,WALL)
    fill(s,1,23,14,23,18,FENCE)
    fill(s,1,28,14,31,15,FENCE)
    fill(s,1,2,2,7,6,TREE)
    fill(s,1,25,18,31,21,TREE)
    fill(s,0,3,16,8,20,WATER)
    for x,y,tile in ((11,8,ROCK),(21,10,ROCK),(12,14,ROCK),(14,14,FLOWERS),
                      (22,17,FLOWERS),(28,12,ROCK),(7,10,PLANT),(26,10,LAMP)):
        at(s,1,x,y,tile)
    at(s,1,*YARD_W,0)
    s["access"]=[YARD_W]
    s["landmarks"]=[YARD_W_IN,YARD_STOP,(16,8),(18,17)]
    return validate_scene(s)

def route2_seam(source):
    s=deepcopy(source)
    s["symbol"]="Rota 2 | encaixe norte proposto, não aplicado"
    require(not walkable(source,*NORTH_CLOSED_EDGE),"real Route 2 north must remain closed")
    at(s,1,*NORTH_CLOSED_EDGE,0)
    at(s,0,*NORTH_CLOSED_EDGE,PATH)
    s["access"]=[SOUTH,NORTH_CLOSED_EDGE]
    return validate_scene(s)

def open_border(s):
    w,h=s["width"],s["height"]
    edge={(x,y) for x in range(w) for y in (0,h-1)}|{(x,y) for y in range(h) for x in (0,w-1)}
    return {xy for xy in edge if walkable(s,*xy)}

def require_port(scene,port,arrival):
    require(port in open_border(scene),"threshold must be on open border")
    w,h=scene["width"],scene["height"]
    require(0<arrival[0]<w-1 and 0<arrival[1]<h-1 and arrival not in scene["access"],
            "return landing must be inside and outside all markers")
    require(distance(scene,arrival,port)==1,"threshold and landing must be adjacent")

def prove_links(scenes,links=LINKS):
    allowed={R:{SOUTH,NORTH_CLOSED_EDGE},S:{CITY_S,CITY_E},D:{YARD_W}}
    require(set(scenes)==set(allowed),"preview may only cover the three exterior sheets")
    require(all(open_border(scenes[k])==v and set(scenes[k]["access"])==v for k,v in allowed.items()),
            "preview has an unexpected open boundary")
    require(tuple(links)==LINKS,"unexpected adjacency/direction sketch")
    for left,right in links:
        for name,port,arrival in (left,right):
            require_port(scenes[name],port,arrival)
    lengths={}
    for name,a,b in ((R,SOUTH,NORTH_STOP),(S,CITY_S_IN,CITY_E_IN),(D,YARD_W_IN,YARD_STOP)):
        n=distance(scenes[name],a,b)
        require(n is not None and n>=15 and distance(scenes[name],b,a)==n,"draft corridor or return disconnected")
        lengths[name]=n
    return lengths

def preview():
    _,readiness=snapshot()
    base=route_drawing()
    untouched=json.dumps(base,sort_keys=True)
    scenes={R:route2_seam(base),S:striaton(),D:dreamyard()}
    steps=prove_links(scenes)
    require(untouched==json.dumps(base,sort_keys=True) and not walkable(base,*NORTH_CLOSED_EDGE),
            "real Route 2 was edited")
    fingerprints={}
    for name,scene in scenes.items():
        raw=build_rxdata({**scene,"tileset_id":1},png_bytes())
        m=loads(raw)
        require(m.name=="RPG::Map" and not m.attrs["@events"] and not m.attrs["@encounter_list"],
                "reference drawing leaked warp, NPC or encounters")
        fingerprints[name]={"dimensions":[m.attrs["@width"],m.attrs["@height"]],"map_blob_in_memory":git_blob(raw),
                            "steps_in_source":steps[name]}
    report={"drafts":fingerprints,"reference_only_registry":readiness["un03_reserved_only"],"candidate_seams":LINKS,
            "render_only":True,"route2_existing_north_closed":True,"production_registry_written":False,
            "gym_interior_drawn":False,"events_mounted":0,"native_tested":False,"can_open_UN03":False,"can_install":False}
    return report,scenes

def export(folder,report,scenes):
    require(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified"
            and os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal",
            "export is only for isolated GitHub Actions")
    runner=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    require(folder.resolve()==runner/"blue-unova-striaton-preview" and not folder.exists(),"unexpected output path")
    folder.mkdir()
    for key,name in ((R,"rota2-norte-encaixe.svg"),(S,"striaton.svg"),(D,"dreamyard.svg")):
        (folder/name).write_text(svg_preview(scenes[key]),encoding="utf-8")
    (folder/"encaixes.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    require(len(sys.argv)<=2,"only a preview directory may be supplied")
    report,scenes=preview()
    if len(sys.argv)==2:
        export(Path(sys.argv[1]),report,scenes)
    print("UNOVA_UN03_STRIATON_DREAMYARD_PREVIEW_SOURCE_ONLY",json.dumps(report,sort_keys=True))
