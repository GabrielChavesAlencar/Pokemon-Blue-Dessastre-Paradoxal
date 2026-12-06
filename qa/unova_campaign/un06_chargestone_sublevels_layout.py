"""Authored B1F/B2F landings appended to the same reserved Chargestone ID; no stairs/events."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
import sys

from source_inventory import loads,require
from author_sinnoh_playable_j10 import build_rxdata
from un02_route2_passability import native_walkable,tile_path
from un03_kanto_palette_inventory import PREFIX,TILESET_TABLE_SHA
from un03_striaton_dreamyard_passability import borders
from un06_chargestone_gallery_layout import probe as surface

W,H=66,57
B1=((43,7,62,29),(47,25),[(49,23),(54,23),(58,18),(48,16),(56,15),(50,12),(57,10),(51,8),(61,10)])
B2=((8,34,37,54),(13,50),[(22,45),(31,39)])

def probe(archive,*,detached=None):
    sample={}
    src=surface(archive,detached=sample)
    require(src["map_reference"]==4014 and src["ice_tags"]==0,"surface draft altered")
    ground=loads(sample["after"])
    t=ground.attrs["@data"].data
    _,w,h,depth,count=struct.unpack_from("<5I",t)
    require((w,h,depth,count)==(40,30,3,3600),"surface dimensions changed")
    old=struct.unpack_from(f"<{count}H",t,20)
    ground_floor=old[28*w+19]
    ground_wall=old[w*h]
    planes=[[ground_floor]*(W*H),[ground_wall]*(W*H),[0]*(W*H)]
    for layer in range(3):
        for y in range(h):
            start=layer*w*h+y*w
            planes[layer][y*W:y*W+w]=old[start:start+w]
    for rect,_,_ in (B1,B2):
        x0,y0,x1,y1=rect
        for y in range(y0,y1+1):
            for x in range(x0,x1+1):
                planes[1][y*W+x]=0
    raw=build_rxdata({"width":W,"height":H,"tileset_id":6,"layers":planes},b"")
    world=loads(raw)
    table=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Data/Tilesets.rxdata"],
                                     stderr=subprocess.PIPE,timeout=30)
    require(sha256(table).hexdigest()==TILESET_TABLE_SHA,"wrong Kanto collision table")
    tiles=loads(table)
    require(not borders(world,tiles) and not world.attrs["@events"] and not world.attrs["@encounter_list"],
            "an unverified floor, boundary or encounter is active")
    require(all(native_walkable(ground,tiles,(x,y))==native_walkable(world,tiles,(x,y))
        for x in range(w) for y in range(h)),"surface collision changed")
    points=[(19,7),B1[1],B2[1]]
    require(all(tile_path(world,tiles,a,b) is None for a in points for b in points if a!=b),
            "a sublevel can be bypassed on foot")
    distances={}
    for label,(_,entry,targets) in (("b1f",B1),("b2f",B2)):
        d=[tile_path(world,tiles,entry,p) for p in targets]
        require(all(n and n==tile_path(world,tiles,p,entry) for n,p in zip(d,targets)),"unsafe landing path")
        distances[label]=d
    if detached is not None:
        detached["chargestone_sublevels"]=raw
    return {"map_reference":4014,"surface_unchanged_cells":w*h,"overall_cells":W*H,
        "authored_landing_distances":distances,"authored_available_b1f_points":7,"stairs_installed":False,
        "plasma_installed":False,"n_installed":False,"mistralton_open":False,"engine_tested":False,
        "campaign_active":False,"published":False}
if __name__=="__main__":
    print("UNOVA_UN06_CHARGESTONE_B1F_B2F_KANTO_LAYOUT_SOURCE_ONLY",
          json.dumps(probe(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True))
