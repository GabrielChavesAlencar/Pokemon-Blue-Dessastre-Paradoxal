"""Five authored Kanto landings inside one Elite MapID (4022); no rooms mounted."""
import json
from pathlib import Path
import sys

from source_inventory import ROOT,loads,require
from author_sinnoh_playable_j10 import build_rxdata
from un02_route2_passability import native_walkable,tile_path
from un03_kanto_gym_source import GYM_SLOT,source_cases
from un03_striaton_dreamyard_passability import borders


W,H=68,58
LANDINGS={
    "hub":((22,35,39,54),(30,52),((24,39),(28,39),(32,39),(36,39))),
    "shauntal":((4,4,18,19),(7,17),((12,7),(6,18))),
    "grimsley":((23,4,40,20),(26,18),((34,7),(25,19))),
    "caitlin":((45,4,62,21),(48,19),((56,8),(47,20))),
    "marshal":((45,29,62,48),(48,46),((56,34),(47,47))),
}

def probe(archive,*,detached=None):
    maps=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    for key,mid in (("elite_four",4022),("pokemon_league",4045),("ns_castle",4040)):
        row=maps["unova:bw:"+key]
        require((row["owner"],row["id"],row["state"])==("unova",mid,"reserved"),"wrong Elite or Castle reference")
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
        detached["elite_hub_chambers"]=candidate
    return {"cells":W*H,"reference_id":4022,"local_walks":distances,"new_ids":0,
            "trainer_active":False,"doors_installed":0,"alder_active":False,"castle_active":False,
            "engine_tested":False,"campaign_active":False,"published":False}

if __name__=="__main__":
    print("UNOVA_UN08_ELITE_KANTO_FOUR_CHAMBERS_SOURCE_ONLY",
          json.dumps(probe(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True))
