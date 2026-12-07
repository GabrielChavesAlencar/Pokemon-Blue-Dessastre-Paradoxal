"""Castle 4040 reservation study, Kanto-authored unmounted floor plan only."""
import json
from pathlib import Path
import sys

from source_inventory import ROOT,loads,require
from author_sinnoh_playable_j10 import build_rxdata
from un02_route2_passability import native_walkable,tile_path
from un03_kanto_gym_source import GYM_SLOT,source_cases
from un03_striaton_dreamyard_passability import borders


W,H=66,56
LANDINGS={
    "vestibule":((4,39,24,54),(8,53),((8,54),(22,42))),
    "passage":((28,25,42,41),(31,39),((40,27),(30,40))),
    "audience_room":((45,5,61,22),(47,20),((54,10),(46,21))),
}
SOUTH_BOUNDARY=(8,55)
CHOSEN_ANCHOR=(54,10)

def probe(archive,*,detached=None):
    maps=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    for key,mid in (("elite_four",4022),("pokemon_league",4045),("ns_castle",4040)):
        row=maps["unova:bw:"+key]
        require((row["owner"],row["id"],row["state"])==("unova",mid,"reserved"),"wrong Palace/Castle 4040 reference")
    evidence,palette=source_cases(archive)
    art={key:value["tile"] for key,value in evidence["tiles"].items()}
    tiles=[None]*GYM_SLOT+[palette]
    points=[(x,y) for y in range(H) for x in range(W)]
    portal_drafts={pos for (_,_,goals) in LANDINGS.values() for pos in goals}
    def passable(x,y):
        return any(a<=x<=c and b<=y<=d for (a,b,c,d),_,_ in LANDINGS.values())
    candidate=build_rxdata({"width":W,"height":H,"tileset_id":GYM_SLOT,"layers":[
         [art["water_plate"] if p in portal_drafts else art["floor"] for p in points],
         [0 if passable(*p) else art["wall"] for p in points],[0]*(W*H)]},b"")
    map=loads(candidate)
    require(not borders(map,tiles) and not map.attrs["@events"] and not map.attrs["@encounter_list"],
            "a placeholder copied an active connection")
    require(all(native_walkable(map,tiles,p)==passable(*p) for p in points),"Kanto atlas collision mismatch")
    distances={}
    for name,(_,start,goals) in LANDINGS.items():
        paths=[tile_path(map,tiles,start,p) for p in goals]
        require(all(n and n==tile_path(map,tiles,p,start) for p,n in zip(goals,paths)),"missing safe return")
        require(all(k==name or tile_path(map,tiles,start,next_start) is None for k,(_,next_start,_) in LANDINGS.items()),
                "unchecked chamber can be bypassed on foot")
        distances[name]=paths
    if detached is not None:
        detached["castle_neutral_4040"]=candidate
    return {"cells":W*H,"reference_id":4040,"castle_reserved_only":True,"door_proof":False,
            "encounter_proof":False,"anchor_candidate":CHOSEN_ANCHOR,"return_active":False,"local_walks":distances,"new_ids":0,
            "trainer_active":False,"doors_installed":0,"alder_active":False,"castle_active":False,
            "engine_tested":False,"campaign_active":False,"published":False}

if __name__=="__main__":
    print("UNOVA_UN09_CASTLE_4040_KANTO_NEUTRAL_LAYOUT_SOURCE_ONLY",
          json.dumps(probe(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True))
