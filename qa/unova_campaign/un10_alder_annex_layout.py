"""Authored postgame arena annex without changing the checked League plaza."""
from pathlib import Path
import json
import struct
import sys

from source_inventory import ROOT,loads,require
from author_sinnoh_playable_j10 import build_rxdata
from un02_route2_passability import native_walkable,tile_path
from un03_striaton_dreamyard_passability import borders
from un03_kanto_corridor_draft import source_cases
from un07_league_plaza_layout import probe as plaza

W,H=65,49
ENTRY=(53,43)
CHAMPION=(53,32)
RETURN=(53,44)

def probe(archive,*,detached=None):
    reg=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    for key,mid in (("pokemon_league",4045),("elite_four",4022),("ns_castle",4040)):
        row=reg["unova:bw:"+key]
        require((row["id"],row["owner"],row["state"])==(mid,"unova","reserved"),"UN10 reference changed")
    src={}
    result=plaza(archive,detached=src)
    require(not result["alder_active"] and not result["elite_active"],"baseline plaza already installed")
    evidence,palette=source_cases(archive)
    atlas=evidence["tiles"]
    old=loads(src["league_plaza"])
    array=old.attrs["@data"].data
    _,w,h,depth,count=struct.unpack_from("<5I",array)
    require((w,h,depth,count)==(38,30,3,3420),"unexpected plaza extent")
    preserved=struct.unpack_from(f"<{count}H",array,20)
    frames=[[atlas["grass"]["tile"]]*(W*H),[atlas["fence_barrier"]["tile"]]*(W*H),[0]*(W*H)]
    for z in range(3):
        for y in range(h):
            i=z*w*h+y*w
            frames[z][y*W:y*W+w]=preserved[i:i+w]
    for y in range(28,45):
        for x in range(43,62):
            n=y*W+x
            frames[0][n]=atlas["path"]["tile"]
            frames[1][n]=0
    for point in ((45,30),(60,30),(45,42),(60,42)):
        frames[1][point[1]*W+point[0]]=atlas["trim_passable"]["tile"]
    raw=build_rxdata({"width":W,"height":H,"tileset_id":1,"layers":frames},b"")
    map=loads(raw)
    tiles=[None,palette]
    require(all(native_walkable(old,tiles,(x,y))==native_walkable(map,tiles,(x,y))
        for y in range(h) for x in range(w)),"postgame annex changed the first Liga plaza")
    require(not borders(map,tiles) and not map.attrs["@events"] and not map.attrs["@encounter_list"],
            "annex created an unapproved exit or trainer")
    require(tile_path(map,tiles,(19,28),ENTRY) is None,"Alder annex bypassed the trial by walking")
    walk=tile_path(map,tiles,ENTRY,CHAMPION)
    require(walk and walk==tile_path(map,tiles,CHAMPION,ENTRY) and tile_path(map,tiles,ENTRY,RETURN)==1,
            "Alder annex cannot be traversed both ways")
    if detached is not None:
        detached["postgame_alder_annex"]=raw
    return {"preserved_plaza_cells":w*h,"cells":W*H,"annex_walk_steps":walk,
            "alder_installed":False,"native_tested":False,"castle_active":False,"published":False}

if __name__=="__main__":
    print("UNOVA_UN10_ALDER_POSTGAME_ANNEX_KANTO_SOURCE_ONLY",
          json.dumps(probe(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True))
