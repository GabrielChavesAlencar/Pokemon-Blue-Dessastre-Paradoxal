"""Connect two checked map edges in a disposable opening QA overlay only."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct

from PIL import Image
from mount_approved_cabo_poco_path import SPECS, CABO, POCO
from paldea_cabo_poco import RubyData, loads, serialize, table
from paldea_poco_seam import can_step
from build_johto_events import EVENT_CLASSES, event_page, ruby
from stage_approved_opening_art import child, require

# Directions are both the physical approach and arrival facing. Arrive one
# step inside, not on the other transfer; no return can fire automatically.
EDGES=(
    (8000, (32,1), (32,0), 8028, (23,65), 8, CABO, 19),
    (8028, (23,65), (23,66), 8000, (32,1), 2, POCO, 24),
)
ALL_IDS={8000,8001,8002,8012,8027,8028,8031}
MARKER="PALDEA_APPROVED_POCO_SEAM_STATIC_OK"

def read_cells(raw):
    m=loads(raw)
    w,h=m.attrs["@width"],m.attrs["@height"]
    return m,(w,h),list(table(m.attrs["@data"],3,w,h,3))

def open_edge(raw, passage, archive, edge):
    mid,approach,cap,other,arrival,facing,palette,minimum=edge
    _,_,_,rel,digest,grid,*_=next(s for s in SPECS if s[0]==mid)
    path=child(archive,rel)
    require(sha256(path.read_bytes()).hexdigest()==digest,"Approval hash changed")
    m,shape,cells=read_cells(raw)
    w,h=shape
    require(shape==grid and not m.attrs["@events"] and not m.attrs["@encounter_list"],
            "Unexpected input geometry, events or encounters")
    with Image.open(path) as src:
        im=src.convert("RGB")
        for x,y in (approach,cap):
            n=sum(im.getpixel((x*32+a,y*32+b)) in palette
                  for a in range(6,27,4) for b in range(6,27,4))
            require(n>=minimum, f"Unconfirmed dry road at {mid}/{x},{y}: {n} < {minimum}")
    x,y=cap
    at=x+y*w
    require(cells[at]==384 and cells[at+w*h]==cells[at+2*w*h]==0
            and not can_step(cells,shape,passage,approach,facing),"Expected sealed road edge")
    cells[at]=385
    require(can_step(cells,shape,passage,approach,facing)
            and can_step(cells,shape,passage,cap,10-facing),"Cap is not reciprocal on foot")
    m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+
         struct.pack(f"<{len(cells)}H",*cells))
    page=event_page(warp=(other,*arrival),touch=True)
    commands=page.attrs["@list"]
    commands[0].attrs["@parameters"]=[0,other,*arrival,facing,0]
    next_id=max(m.attrs["@events"],default=0)+1
    m.attrs["@events"][next_id]=ruby("RPG::Event",id=next_id,name=b"Paldea opening QA boundary",
                                     x=x,y=y,pages=[page])
    built=serialize(m,EVENT_CLASSES)
    checked,_,new_cells=read_cells(built)
    original,_,old_cells=read_cells(raw)
    require([i for i,(a,b) in enumerate(zip(old_cells,new_cells)) if a!=b]==[at],
            "Candidate changed more than one cell")
    require({k:v for k,v in checked.attrs.items() if k not in ("@data","@events")}==
            {k:v for k,v in original.attrs.items() if k not in ("@data","@events")},
            "Candidate changed protected map attributes")
    require(checked==m and page.attrs["@trigger"]==1 and page.attrs["@through"]
            and all(not page.attrs["@condition"].attrs[k] for k in (
                "@switch1_valid","@switch2_valid","@self_switch_valid","@variable_valid")),
            "Invalid serialized Player Touch")
    require([(c.attrs["@code"],c.attrs["@parameters"]) for c in commands]==
            [(201,[0,other,*arrival,facing,0]),(0,[])],"Only one physical transfer is allowed")
    perimeter={(i,0) for i in range(w)}|{(i,h-1) for i in range(w)}|{
               (0,j) for j in range(h)}|{(w-1,j) for j in range(h)}
    require({(i,j) for i,j in perimeter if new_cells[i+j*w]==385}=={cap},
            "Unrelated boundary became accessible")
    return built,{"from":mid,"to":other,"approach":approach,"threshold":cap,"arrival":arrival,
                  "facing":facing,"new_map_sha256":sha256(built).hexdigest()}

def prepare(geometry,archive,out,scope):
    require(scope=="isolated-fixture","Ungated transfers may never be installed in the campaign")
    geometry,archive=geometry.resolve(strict=True),archive.resolve(strict=True)
    require(not out.exists() and not out.resolve().is_relative_to(geometry),"Not a fresh QA output")
    report=json.loads(child(geometry,"receipt.json").read_bytes())
    require(set(report["changed_mapids"])==ALL_IDS-{8000,8027,8028} and report["portal_events"]==0,
            "Did not receive the sealed seven-map candidate")
    data=geometry/"Data"
    require({p.name for p in data.iterdir()}=={"MapInfos.rxdata","Tilesets.rxdata",
                 *(f"Map{i}.rxdata" for i in ALL_IDS)},"Unexpected map or shared table")
    tiles=loads(child(data,"Tilesets.rxdata").read_bytes())
    results={}
    for row,reverse in zip(EDGES,reversed(EDGES)):
        mid,approach,threshold,other,arrival,*_=row
        require((other,arrival)==reverse[:2] and arrival!=reverse[2] and reverse[3:5]==(mid,approach),
                "Missing return or recursive arrival")
        raw=child(data,f"Map{mid}.rxdata").read_bytes()
        slot=loads(raw).attrs["@tileset_id"]
        passage=table(tiles[slot].attrs["@passages"],1,386,1,1)
        results[mid]=open_edge(raw,passage,archive,row)
    shutil.copytree(data,out/"Data")
    shutil.copytree(geometry/"Graphics",out/"Graphics")
    for mid,(raw,_) in results.items():
        (out/f"Data/Map{mid}.rxdata").write_bytes(raw)
    for file in data.iterdir():
        if file.name not in {f"Map{i}.rxdata" for i in results}:
            require(file.read_bytes()==(out/"Data"/file.name).read_bytes(),"Unrelated file changed")
    (out/"seam-receipt.json").write_text(json.dumps({
        "marker":MARKER,"edges":[r for _,r in results.values()],"scope":scope,
        "game_engine_tested":False,"campaign_activation":False},indent=2)+"\n",encoding="utf-8")
    print(MARKER, "8000->8028", "8028->8000")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("geometry","archive","out"):
        p.add_argument("--"+key,type=Path,required=True)
    p.add_argument("--scope",required=True,choices=["isolated-fixture"])
    v=p.parse_args()
    prepare(v.geometry,v.archive,v.out,v.scope)
