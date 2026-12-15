"""Stage the fenced Cortondo Olive Roll court; do not open it or create rewards."""
import argparse
from collections import deque
import json
import shutil
import struct
from pathlib import Path

from compose_approved_opening_transfers import read_cells
from mount_approved_gym_towns import crop
from mount_approved_player_home import connected
from paldea_cabo_poco import RubyData, serialize
from stage_approved_cove_descent import samples
from stage_approved_opening_art import child, require

MID=8003
START=(41,13)
GOAL=(53,14)
STAND=(40,13)
FLOOR={(199,191,121),(225,210,144),(110,157,75),(82,123,57)}
D=((1,0),(0,1),(-1,0),(0,-1))
CITY_FLOOR={(208,188,139),(196,175,135),(147,148,81),(186,187,121),
            (141,124,93),(118,138,112),(226,214,178),(218,204,180),(170,161,106)}
RECEPTION_PATH=((31,34),(31,33),(31,32),(31,31),(31,30),(32,30),(33,30),
 (34,30),(34,29),(34,28),(34,27),(34,26),(35,26),(36,26),(36,25),(37,25),(38,25),(39,25),(40,25))
FIELD_PATH=((31,34),(31,33),(31,32),(31,31),(31,30),(32,30),(33,30),(34,30),(35,30),(36,30),(37,30),
 (38,30),(39,30),(40,30),(41,30),(41,29),(41,28),(41,27),(41,26),(42,26),(43,26),(44,26),(45,26),
 (46,26),(47,26),(48,26),(48,25),(49,25),(49,24),(49,23),(49,22),(49,21),(49,20),(49,19),
 (49,18),(49,17),(49,16),(48,16),(47,16))

def push_witness(area):
    """Prove reachability without letting the avatar walk through the olive."""
    work=deque([(STAND,START,[])])
    seen={(STAND,START)}
    while work:
        player,olive,steps=work.popleft()
        if olive==GOAL: return steps
        for dx,dy in D:
            next_p=(player[0]+dx,player[1]+dy)
            if next_p not in area: continue
            next_o=(olive[0]+dx,olive[1]+dy) if next_p==olive else olive
            if next_o not in area or (next_p,next_o) in seen: continue
            seen.add((next_p,next_o))
            work.append((next_p,next_o,steps+[(next_p,next_o)]))
    raise ValueError("A physical push sequence could not reach the candidate finish")

def stage(base,archive,out):
    base,archive=(x.resolve(strict=True) for x in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Use fresh QA output")
    prior=json.loads(child(base,"gym-terrain-receipt.json").read_bytes())
    require(prior["new_approved_arts_mounted"] in (1,5) and MID in {m["mapid"] for m in prior["maps"]} and not prior["campaign_installed"],"Missing sealed gym baseline")
    rows=json.loads(child(archive,"index.json").read_bytes())["maps"]
    im,meta=crop(archive,rows,"exteriores/04-cortondo/mapa.png")
    require(im.size==(2208,1600),"Cortondo approved grid changed")
    rgb=im.convert("RGB")
    area={(x,y) for x in range(39,54) for y in range(9,15)
          if sum(k in FLOOR for k in samples(rgb,(x,y)))>=26}
    require(len(area)==90 and START in area and GOAL in area and
            sum(v==(110,157,75) for v in samples(rgb,START))>=20,"Olive or fenced court shifted")
    witness=push_witness(area)
    require(13<=len(witness)<=20 and witness[-1][1]==GOAL,"Unexpected physical roll witness")

    name=f"Data/Map{MID}.rxdata"
    source=child(base,name).read_bytes()
    m,(w,h),cells=read_cells(source)
    shape=list(cells)
    pre={(i%w,i//w) for i,t in enumerate(cells[:w*h]) if t==385}
    approaches=set(RECEPTION_PATH+FIELD_PATH)
    for path in (RECEPTION_PATH,FIELD_PATH):
        require(path[0] in pre and all(abs(a-c)+abs(b-d)==1 for (a,b),(c,d) in zip(path,path[1:]))
                and all(sum(k in CITY_FLOOR for k in samples(rgb,v))>=28 for v in path),
                "A city approach no longer matches continuous painted ground")
    require((40,24) not in pre|approaches and (47,15) not in pre|approaches,
            "Would open the painted door or fence")
    require((w,h)==(110,50) and not m.attrs["@events"] and not m.attrs["@encounter_list"] and
            pre.isdisjoint(area) and connected(pre|area|approaches,START)==area,
            "Court not isolated from town or reception")
    city_added=approaches-pre
    changed=area|city_added
    for x,y in changed:
        loc=x+y*w
        require(cells[loc]==384 and not cells[loc+w*h] and not cells[loc+2*w*h],"Would overwrite an authored layer")
        cells[loc]=385
    m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+
                             struct.pack(f"<{len(cells)}H",*cells))
    raw=serialize(m)
    check,_,actual=read_cells(raw)
    require(check==m and {i for i,(a,b) in enumerate(zip(shape,actual)) if a!=b}==
            {x+y*w for x,y in changed},"Unrelated cells changed")
    shutil.copytree(base,out)
    (out/name).write_bytes(raw)
    for path in (base/"Data").iterdir():
        if path.name!=Path(name).name:
            require(path.read_bytes()==(out/"Data"/path.name).read_bytes(),"Other MapIDs or shared records changed")
    receipt={"mapid":MID,"art_sha256":meta["sha256"],"reviewed_floor":len(area),
             "city_walk_cells_added":len(city_added),"city_door_approach":RECEPTION_PATH[-1],
             "fence_approach":FIELD_PATH[-1],"painted_olive":START,"finish_candidate":GOAL,"push_witness":witness,"door_open":False,
             "trial_events_added":False,"engine_tested":False,"campaign_installed":False}
    (out/"cortondo-olive-court-receipt.json").write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_CORTONDO_OLIVE_COURT_STATIC_OK",MID,len(area),len(witness),len(city_added))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("base","archive","out"): p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    stage(a.base,a.archive,a.out)
