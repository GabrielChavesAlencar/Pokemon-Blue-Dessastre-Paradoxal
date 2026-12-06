"""An authored Route 6 approach for Clay's later BW1 contact; Chargestone remains sealed."""
import json
from pathlib import Path
import sys

from source_inventory import ROOT,loads,opening,require
from author_sinnoh_playable_j10 import build_rxdata
from generate_sinnoh_original_j10a import FENCE,FLOWERS,GRASS,LAMP,PATH,ROCK,TREE,WATER,at,fill,validate_scene,walkable
from un02_route2_passability import native_walkable,tile_path
from un03_kanto_corridor_draft import source_cases
from un03_striaton_dreamyard_passability import borders

W,H=34,30
EAST=(33,23)
ENTRY=(32,23)
CONTACT=(21,5)
CAVE_MOUTH=(21,0)
def drawing():
    world=opening.layout("Rota 6 | aproximação a Chargestone",W,H,GRASS,exterior=True)
    fill(world,0,11,22,33,24,PATH)
    fill(world,0,19,3,23,23,PATH)
    fill(world,0,2,7,16,11,WATER)
    fill(world,1,10,15,14,20,TREE)
    fill(world,1,26,7,29,12,ROCK)
    fill(world,1,18,2,24,2,ROCK)
    fill(world,1,25,17,30,19,FENCE)
    for x,y,kind in ((17,14,FLOWERS),(23,22,LAMP),(15,23,ROCK),(28,25,FLOWERS)):
        at(world,1,x,y,kind)
    at(world,1,*EAST,0)
    world["access"]=[EAST]
    world["landmarks"]=[ENTRY,(21,23),CONTACT]
    return validate_scene(world)

def probe(archive,*,detached=None):
    maps=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    for key,mid in (("route_06",4051),("chargestone_cave",4014)):
        row=maps["unova:bw:"+key]
        require(row["owner"]=="unova" and row["id"]==mid and row["state"]=="reserved","wrong reserved reference")
    evidence,palette=source_cases(archive)
    tiles=[None,palette]
    ids=evidence["tiles"]
    mapped={0:0,GRASS:ids["grass"]["tile"],PATH:ids["path"]["tile"],WATER:ids["water_barrier"]["tile"],
        TREE:ids["tree_barrier"]["tile"],FENCE:ids["fence_barrier"]["tile"],ROCK:ids["rock_barrier"]["tile"],
        LAMP:ids["trim_passable"]["tile"],FLOWERS:ids["flower_passable"]["tile"]}
    s=drawing()
    raw=build_rxdata({**s,"tileset_id":1,"layers":[*[[mapped[n] for n in line] for line in s["layers"][:2]],[0]*(W*H)]},b"")
    temp=loads(raw)
    require(borders(temp,tiles)=={EAST} and not temp.attrs["@events"] and not temp.attrs["@encounter_list"],
            "unexpected cave access or event")
    require(all(native_walkable(temp,tiles,(x,y))==walkable(s,x,y) for y in range(H) for x in range(W)),
            "native Kanto tile collision differs")
    steps=tile_path(temp,tiles,ENTRY,CONTACT)
    require(steps and steps==tile_path(temp,tiles,CONTACT,ENTRY) and not native_walkable(temp,tiles,CAVE_MOUTH),
            "contact unreachable or charged cave accidentally open")
    if detached is not None:
        detached["route6"]=raw
    return {"route6_reference":4051,"chargestone_reference_only":4014,"cells_checked":W*H,"steps":steps,
        "cave_open":False,"reward_given":False,"maps_mounted":0,"engine_tested":False,"published":False}

if __name__=="__main__":
    print("UNOVA_UN05_ROUTE6_CHARGESTONE_CONTACT_KANTO_LAYOUT_SOURCE_ONLY",
          json.dumps(probe(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True))
