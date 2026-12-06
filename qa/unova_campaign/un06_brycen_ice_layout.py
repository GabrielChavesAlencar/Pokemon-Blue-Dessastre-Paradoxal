"""Authored BW1-inspired Brycen ice lanes and safe banks; no native puzzle or leader yet."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image
from source_inventory import ROOT,loads,require
from author_sinnoh_playable_j10 import build_rxdata
from compile_sinnoh_playable_j04 import passability_table
from generate_sinnoh_original_j10a import FLOOR,FLOOR_ALT,WALL
from un02_route2_passability import native_walkable,tile_path
from un03_kanto_corridor_draft import choose_id
from un03_kanto_palette_inventory import PREFIX,TILESET_TABLE_SHA,main as validate_archive
from un03_striaton_dreamyard_passability import borders
from un06_chargestone_gallery_layout import CAVES

W,H=42,36
EXIT=(8,35)
ENTRY=(8,34)
SWITCH=(24,20)
BARRIER=(25,13)
ARENA=(25,6)
BANKS=((5,30,11,34),(7,18,9,19),(24,18,27,20),(23,14,26,14),(21,4,30,8))
ICE={(8,y) for y in range(20,30)}|{(x,19) for x in range(9,25)}|{(25,y) for y in [9,10,11,12,13,15,16,17,18]}

def probe(archive,*,detached=None):
    reg=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    row=reg["unova:bw:icirrus_gym"]
    require((row["owner"],row["id"],row["state"])==("unova",4025,"reserved"),"Icirrus Gym reservation changed")
    validate_archive(archive)
    def member(n,limit):
        b=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+n],stderr=subprocess.PIPE,timeout=30)
        require(0<len(b)<=limit,"invalid archive member size")
        return b
    table,png=member("Data/Tilesets.rxdata",150_000),member("Graphics/Tilesets/Caves.png",4_000_000)
    require(sha256(table).hexdigest()==TILESET_TABLE_SHA and sha256(png).hexdigest()==CAVES,"wrong pinned sheet")
    tiles=loads(table)
    palette=tiles[6]
    a,p,t=(passability_table(palette.attrs[k]) for k in ("@passages","@priorities","@terrain_tags"))
    art=Image.open(BytesIO(png)).convert("RGBA")
    def select(tag):
        return {n:0 for n in range(384,min(len(a),len(p),len(t))) if p[n]==0 and t[n]==tag}
    floor,_=choose_id(art,a,p,select(0),FLOOR,("bank",(132,128,142),False,.95),set())
    ice,_=choose_id(art,a,p,select(12),FLOOR_ALT,("tagged ice",(169,204,212),False,.85),{floor})
    wall,_=choose_id(art,a,p,select(0),WALL,("barrier",(80,86,102),True,.48),{floor,ice})
    require(t[ice]==12 and t[floor]==0,"ice must be stock automatic terrain")
    coords=[(x,y) for y in range(H) for x in range(W)]
    states={}
    for raised in (True,False):
        def allowed(q):
            x,y=q
            return not (raised and q==BARRIER) and (q==EXIT or q in ICE or
                any(aa<=x<=c and b<=y<=d for aa,b,c,d in BANKS))
        raw=build_rxdata({"width":W,"height":H,"tileset_id":6,"layers":[
            [ice if q in ICE else floor for q in coords],[0 if allowed(q) else wall for q in coords],[0]*(W*H)]},b"")
        m=loads(raw)
        require(borders(m,tiles)=={EXIT} and not m.attrs["@events"] and not m.attrs["@encounter_list"],
            "elevator, switch, or encounter accidentally activated")
        require(all(native_walkable(m,tiles,q)==allowed(q) for q in coords),"stock collision mismatch")
        states[raised]=m
        if detached is not None:
            detached["ice_closed" if raised else "ice_open"]=raw
    require(tile_path(states[True],tiles,ENTRY,SWITCH) and tile_path(states[True],tiles,ENTRY,ARENA) is None,
        "closed ice gate should allow reaching the switch, not the leader")
    changed=[q for q in coords if native_walkable(states[True],tiles,q)!=native_walkable(states[False],tiles,q)]
    require(changed==[BARRIER],"hypothetical switch altered extra cells")
    trips=(((8,30),(0,-1),(8,19)),((8,19),(1,0),(25,19)),((25,19),(0,-1),(25,14)),
        ((25,14),(0,-1),(25,8)),((25,8),(0,1),(25,14)),((25,14),(0,1),(25,19)),
        ((25,19),(-1,0),(8,19)),((8,19),(0,1),(8,30)))
    dist=[]
    for start,d,target in trips:
        x,y=start
        n=0
        while True:
            to=x+d[0],y+d[1]
            require(native_walkable(states[False],tiles,to),"ice lane would stop on a hazard")
            x,y=to
            n+=1
            if to not in ICE:
                break
        require((x,y)==target,"wrong ice bank")
        dist.append(n)
    return {"map_reference":4025,"terrain_tag":12,"cells_per_state":W*H,"proposed_lanes":dist,
        "switch_installed":False,"curves_or_ramps_installed":False,"gym_open":False,"engine_tested":False,"published":False}

if __name__=="__main__":
    print("UNOVA_UN06_ICIRRUS_BRYCEN_KANTO_ICE_LAYOUT_SOURCE_ONLY",
        json.dumps(probe(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True))
