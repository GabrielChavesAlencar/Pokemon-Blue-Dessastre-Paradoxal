"""Authored BW1 mine-gym lift landings with pinned Kanto art; no installed lift or battle."""
from collections import deque
import json
from pathlib import Path
import sys

from source_inventory import loads,require
from author_sinnoh_playable_j10 import build_rxdata
from un02_route2_passability import native_walkable,tile_path
from un03_kanto_gym_source import GYM_SLOT,source_cases
from un03_striaton_dreamyard_passability import borders
from un05_nimbasa_driftveil_preflight import probe as refs

W,H=42,38
EXIT=(7,37)
PLATFORMS={
    "entrance":((3,29,11,36),(7,34),((7,36),(9,31))),
    "mine_entry":((15,23,24,30),(17,28),((19,26),(22,24))),
    "beam_walk":((28,18,38,24),(30,22),((33,21),(36,19))),
    "lower_lift":((21,10,29,15),(28,14),((23,12),(25,11))),
    "clay":((7,3,15,9),(14,8),((10,5),(8,8))),
}
LIFTS={"entrance":(9,31),"mine_entry":(22,24),"beam_walk":(36,19),"lower_lift":(23,12)}
EDGES=(("entrance","mine_entry"),("mine_entry","beam_walk"),("beam_walk","lower_lift"),("lower_lift","clay"))
# Geometry only. Both ends of a lift are safe; gates and actual movement have a separate proof.
def reachable(start,opened):
    seen={start}
    queue=deque([start])
    while queue:
        node=queue.popleft()
        for a,b in EDGES:
            target=b if a==node and a in opened else a if b==node else None
            if target and target not in seen:
                seen.add(target)
                queue.append(target)
    return seen

def probe(archive):
    require(refs()["references"]["driftveil_gym"]==4021,"Driftveil gym reservation changed")
    report,palette=source_cases(archive)
    art={key:value["tile"] for key,value in report["tiles"].items()}
    tiles=[None]*GYM_SLOT+[palette]
    coords=[(x,y) for y in range(H) for x in range(W)]
    def floor(x,y):
        return (x,y)==EXIT or any(a<=x<=c and b<=y<=d for (a,b,c,d),_,_ in PLATFORMS.values())
    floor_ids=[art["water_plate"] if p in set(LIFTS.values()) else art["floor"] for p in coords]
    walls=[0 if floor(*p) else art["wall"] for p in coords]
    raw=build_rxdata({"width":W,"height":H,"tileset_id":GYM_SLOT,"layers":[floor_ids,walls,[0]*(W*H)]},b"")
    world=loads(raw)
    require(borders(world,tiles)=={EXIT} and not world.attrs["@events"] and not world.attrs["@encounter_list"],
            "lift or trainer already active")
    require(all(native_walkable(world,tiles,p)==floor(*p) for p in coords),"Kanto gym palette changes platform collision")
    paths={}
    for name,(_,a,points) in PLATFORMS.items():
        distances=[tile_path(world,tiles,a,p) for p in points]
        require(all(n and n==tile_path(world,tiles,p,a) for p,n in zip(points,distances)),
                "unreachable boarding point at "+name)
        paths[name]=distances
        for other,(_,b,_) in PLATFORMS.items():
            if name!=other:
                require(tile_path(world,tiles,a,b)is None,"on foot bypass between "+name+" and "+other)
    require(reachable("entrance",set())=={"entrance"} and
            "clay" not in reachable("entrance",set(LIFTS)-{"lower_lift"}) and
            reachable("entrance",set(LIFTS))==set(PLATFORMS),"bad lift topology")
    require(all("entrance" in reachable(name,set()) for name in PLATFORMS),"no safe reverse lift")
    return {"dimensions":[W,H],"cells_checked":W*H,"landings":list(PLATFORMS),"walking_paths":paths,
            "proposed_lift_controls":LIFTS,"authored_not_rom_coordinates":True,"native_lifts":False,
            "quake_awarded":False,"bulldoze_awarded":False,"maps_mounted":0,"engine_tested":False,"published":False}


if __name__=="__main__":
    print("UNOVA_UN05_DRIFTVEIL_BW1_LIFTS_KANTO_LAYOUT_SOURCE_ONLY",
          json.dumps(probe(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True))
