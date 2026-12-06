"""Topology of an authored BW1-style roller coaster, with Kanto art and no mounted rides."""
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

W,H=44,38
EXIT=(7,37)
PLATFORMS={
    "entrance":((3,29,11,36),(7,34),((7,36),(10,30))),
    "a":((15,24,23,30),(16,29),((19,27),(22,25))),
    "b":((29,19,37,25),(30,24),((33,22),(36,20))),
    "loop":((21,10,29,15),(28,14),((22,11),)),
    "elesa":((7,3,15,9),(14,8),((10,5),(8,8))),
}
SWITCHES={"a":(19,27),"b":(33,22)}
# Reverse boarding is always usable; the shortcut is a separate post-badge proposal.
EDGES=(("entrance","a"),("a","b"),("b","loop"),("loop","elesa"))
REQUIRED={("a","b"):"a",("b","loop"):"b"}

def virtual(start,flags,won=False):
    seen={start}
    queue=deque([start])
    while queue:
        node=queue.popleft()
        edges=[]
        for a,b in EDGES:
            if a==node and ((a,b) not in REQUIRED or REQUIRED[(a,b)] in flags):
                edges.append(b)
            if b==node:
                edges.append(a)
        if node=="elesa" and won:
            edges.append("entrance")
        for n in edges:
            if n not in seen:
                seen.add(n)
                queue.append(n)
    return seen

def probe(archive):
    require(refs()["references"]["nimbasa_gym"]==4039,"Nimbasa gym reservation changed")
    report,palette=source_cases(archive)
    art={key:value["tile"] for key,value in report["tiles"].items()}
    tiles=[None]*GYM_SLOT+[palette]
    coords=[(x,y) for y in range(H) for x in range(W)]
    def floor(x,y):
        return (x,y)==EXIT or any(a<=x<=c and b<=y<=d for (a,b,c,d),_,_ in PLATFORMS.values())
    floor_ids=[art["water_plate"] if p in set(SWITCHES.values()) else art["floor"] for p in coords]
    walls=[0 if floor(*p) else art["wall"] for p in coords]
    raw=build_rxdata({"width":W,"height":H,"tileset_id":GYM_SLOT,"layers":[floor_ids,walls,[0]*(W*H)]},b"")
    world=loads(raw)
    require(borders(world,tiles)=={EXIT} and not world.attrs["@events"] and not world.attrs["@encounter_list"],
            "track or trainer already active")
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
    require(virtual("entrance",set())=={"entrance","a"} and
            virtual("entrance",{"a"})=={"entrance","a","b"} and
            "elesa" not in virtual("entrance",{"b"}) and
            virtual("entrance",{"a","b"})==set(PLATFORMS),"bad switch topology")
    require(all("entrance" in virtual(name,set()) for name in PLATFORMS),"loss of progress traps the player")
    return {"dimensions":[W,H],"cells_checked":W*H,"platforms":list(PLATFORMS),"boarding_walks":paths,
            "switches":SWITCHES,"shortcut_requires_elesa":True,"authored_track_not_rom_coordinates":True,
            "ride_events":0,"trainers":0,"new_map_ids":0,"maps_mounted":0,"engine_tested":False,"published":False}

if __name__=="__main__":
    print("UNOVA_UN05_NIMBASA_BW1_COASTER_KANTO_LAYOUT_SOURCE_ONLY",
          json.dumps(probe(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True))
