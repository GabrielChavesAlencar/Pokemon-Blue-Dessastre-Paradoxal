"""Kanto-style Skyla landing geometry only; no cannon, trainer, exit or battle installed."""
from collections import deque
import json
from pathlib import Path
import sys

from source_inventory import ROOT,loads,require
from author_sinnoh_playable_j10 import build_rxdata
from un02_route2_passability import native_walkable,tile_path
from un03_kanto_gym_source import GYM_SLOT,source_cases
from un03_striaton_dreamyard_passability import borders

W,H=42,38
EXIT=(7,37)
PLATFORMS={
    "entrance":((3,29,11,36),(7,34),((7,36),(9,31))),
    "first_landing":((15,23,24,30),(17,28),((19,26),(22,24))),
    "second_landing":((28,18,38,24),(30,22),((33,21),(36,19))),
    "upper_landing":((21,10,29,15),(28,14),((23,12),(25,11))),
    "skyla":((7,3,15,9),(14,8),((10,5),(8,8))),
}
LAUNCHES={"entrance":(9,31),"first_landing":(22,24),"second_landing":(36,19),"upper_landing":(23,12)}
EDGES=(("entrance","first_landing"),("first_landing","second_landing"),("second_landing","upper_landing"),("upper_landing","skyla"))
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
    coords=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]["unova:bw:mistralton_gym"]
    require((coords["id"],coords["owner"],coords["state"])==(4033,"unova","reserved"),"Skyla gym reservation changed")
    report,palette=source_cases(archive)
    art={key:value["tile"] for key,value in report["tiles"].items()}
    tiles=[None]*GYM_SLOT+[palette]
    coords=[(x,y) for y in range(H) for x in range(W)]
    def floor(x,y):
        return (x,y)==EXIT or any(a<=x<=c and b<=y<=d for (a,b,c,d),_,_ in PLATFORMS.values())
    floor_ids=[art["water_plate"] if p in set(LAUNCHES.values()) else art["floor"] for p in coords]
    walls=[0 if floor(*p) else art["wall"] for p in coords]
    raw=build_rxdata({"width":W,"height":H,"tileset_id":GYM_SLOT,"layers":[floor_ids,walls,[0]*(W*H)]},b"")
    world=loads(raw)
    require(borders(world,tiles)=={EXIT} and not world.attrs["@events"] and not world.attrs["@encounter_list"],
            "cannon or trainer already active")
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
            "skyla" not in reachable("entrance",set(LAUNCHES)-{"upper_landing"}) and
            reachable("entrance",set(LAUNCHES))==set(PLATFORMS),"bad proposal topology")
    require(all("entrance" in reachable(name,set()) for name in PLATFORMS),"no safe reverse landing")
    return {"dimensions":[W,H],"cells_checked":W*H,"landings":list(PLATFORMS),"walking_paths":paths,
            "proposed_launch_controls":LAUNCHES,"authored_not_rom_coordinates":True,"native_cannons":False,
            "jet_awarded":False,"fly_awarded":False,"maps_mounted":0,"engine_tested":False,"published":False}


if __name__=="__main__":
    print("UNOVA_UN05_DRIFTVEIL_BW1_LAUNCHES_KANTO_LAYOUT_SOURCE_ONLY",
          json.dumps(probe(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True))
