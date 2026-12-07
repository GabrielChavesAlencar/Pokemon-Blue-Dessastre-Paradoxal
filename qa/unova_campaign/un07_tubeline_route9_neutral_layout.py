"""Neutral authored Tubeline and Route 9 terrain; no passage installed."""
import json
from pathlib import Path
import sys

from source_inventory import ROOT,loads,opening,require
from author_sinnoh_playable_j10 import build_rxdata
from generate_sinnoh_original_j10a import FENCE,FLOWERS,GRASS,LAMP,PATH,ROCK,TREE,WATER,at,fill,validate_scene,walkable
from un02_route2_passability import native_walkable,tile_path
from un03_kanto_corridor_draft import source_cases
from un03_striaton_dreamyard_passability import borders


def decorate(s,x,y):
    fill(s,0,3,y-9,x-3,y-6,WATER)
    fill(s,0,3,y+6,x-3,y+9,WATER)
    fill(s,1,5,2,7,4,TREE)
    fill(s,1,x-8,2,x-5,4,ROCK)
    at(s,1,10,y,FLOWERS)
    at(s,1,x-10,y+1,LAMP)
    return s

def bridge():
    w,h=50,27
    s=opening.layout("Tubeline | ponte autoral Kanto",w,h,GRASS,exterior=True)
    decorate(s,w-1,13)
    fill(s,0,1,12,48,14,PATH)
    for y in (11,15):
        fill(s,1,3,y,46,y,FENCE)
    s["access"]=[(1,13)]
    s["landmarks"]=[(25,13),(48,13)]
    return validate_scene(s)

def route():
    w,h=40,27
    s=opening.layout("Rota 9 | corredor autoral Kanto",w,h,GRASS,exterior=True)
    decorate(s,w-1,13)
    fill(s,0,1,12,38,14,PATH)
    fill(s,0,21,8,23,13,PATH)
    fill(s,1,19,5,25,7,FENCE)
    s["access"]=[(1,13)]
    s["landmarks"]=[(22,8),(38,13)]
    return validate_scene(s)

def probe(archive,*,detached=None):
    reg=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    for key,mid in (("route_08",4053),("tubeline_bridge",4068),("route_09",4054),("opelucid_city",4041),("ns_castle",4040)):
        row=reg["unova:bw:"+key]
        require((row["id"],row["owner"],row["state"])==(mid,"unova","reserved"),"UN07 reference changed: "+key)
    src,palette=source_cases(archive)
    c=src["tiles"]
    types={0:0,GRASS:c["grass"]["tile"],PATH:c["path"]["tile"],WATER:c["water_barrier"]["tile"],
           TREE:c["tree_barrier"]["tile"],FENCE:c["fence_barrier"]["tile"],ROCK:c["rock_barrier"]["tile"],
           LAMP:c["trim_passable"]["tile"],FLOWERS:c["flower_passable"]["tile"]}
    results={}
    for label,s in (("tubeline",bridge()),("route9",route())):
        w,h=s["width"],s["height"]
        raw=build_rxdata({**s,"tileset_id":1,"layers":[
            *[[types[t] for t in plane] for plane in s["layers"][:2]],[0]*(w*h)]},b"")
        native=loads(raw)
        tiles=[None,palette]
        require(not borders(native,tiles) and not native.attrs["@events"] and not native.attrs["@encounter_list"],
                "unverified connection or scene is active")
        require(all(native_walkable(native,tiles,(x,y))==walkable(s,x,y) for y in range(h) for x in range(w)),
                "neutral Kanto collision disagrees")
        start=s["access"][0]
        goals=s["landmarks"]
        paths=[tile_path(native,tiles,start,point) for point in goals]
        require(all(n and n==tile_path(native,tiles,point,start) for point,n in zip(goals,paths)),"unsafe return path")
        if detached is not None:
            detached[label]=raw
        results[label]={"cells":w*h,"dry_roundtrip_distances":paths}
    return {"drafts":results,"neutral_source":True,"ghetsis_installed":False,"opelucid_open":False,
            "castle_active":False,"world_bytes_emitted":0,"campaign_active":False,"engine_tested":False,"published":False}

if __name__=="__main__":
    print("UNOVA_UN07_TUBELINE_ROUTE9_KANTO_NEUTRAL_LAYOUT_SOURCE_ONLY",
        json.dumps(probe(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True))
