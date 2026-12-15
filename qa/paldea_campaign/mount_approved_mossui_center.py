"""Mount the approved Mossui Community Center lobby as a sealed sector of Map8063."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import re
import shutil
import struct
import subprocess

from PIL import Image
from compose_approved_opening_transfers import read_cells
from build_johto_events import EVENT_CLASSES
from mount_approved_cabo_poco_path import ROOT, RubyData
from mount_approved_gym_towns import crop
from mount_approved_player_home import connected
from mount_approved_treasure_south import pages
from paldea_cabo_poco import serialize
from stage_approved_cove_descent import samples
from stage_approved_opening_art import child, require

MOSSUI=8063
TOWN="exteriores/43-mossui-town/mapa.png"
CENTER="interiores/28-centro-comunitario-mossui/mapa.png"
OFFSET=(32,0)
FRONT=(15,16)
OUTSIDE_CAP=(15,15)
ARRIVAL=(46,17)
INSIDE_CAP=(46,18)
COUNTER=(44,10)
UPSTAIRS_CLOSED=((35,4),(53,4))
PALETTE={(166,171,134),(173,178,141),(159,164,127),(171,176,139),(162,167,130),
         (201,191,142),(143,146,112),(157,162,125),(156,161,124)}


def stage(base,archive,out):
    base,archive=(p.resolve(strict=True) for p in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Use fresh QA output")
    survey=json.loads(child(base,"kitakami-road-survey.json").read_bytes())
    require(survey["transfers"]==0 and not survey["campaign_installed"],"Expected shared approved road survey")
    registry=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    require([k for k,v in registry.items() if v["id"]==MOSSUI]==["paldea:sv:mossui_town"],
            "Mossui's central map owner changed")
    index=json.loads(child(archive,"index.json").read_bytes())["maps"]
    exterior,tm=crop(archive,index,TOWN)
    interior,cm=crop(archive,index,CENTER)
    rel=f"Data/Map{MOSSUI}.rxdata"
    m,(ow,oh),old=read_cells(child(base,rel).read_bytes())
    events=deepcopy(m.attrs["@events"])
    require((ow,oh)==tuple(tm["tiles"])==(30,32) and tuple(cm["tiles"])==(28,21)
            and not m.attrs["@encounter_list"],"Unexpected Mossui shape or encounter data")
    require(old[FRONT[0]+FRONT[1]*ow]==385 and old[OUTSIDE_CAP[0]+OUTSIDE_CAP[1]*ow]==384,
            "Outdoor approach not proven or already open")
    rgb=interior.convert("RGB")
    ox,oy=OFFSET
    floor={(x+ox,y+oy) for x in range(9,20) for y in range(10,18)
           if sum(c in PALETTE for c in samples(rgb,(x,y)))>=27}
    require(ARRIVAL in floor and COUNTER in floor and connected(floor,ARRIVAL)==floor and len(floor)>=85
            and not ({INSIDE_CAP,*UPSTAIRS_CLOSED}&floor),"Lobby apron contains an unsupported door or obstructed mat")
    w,h=60,32
    canvas=Image.new("RGBA",(w*32,h*32))
    canvas.paste(exterior,(0,0))
    canvas.paste(interior,(ox*32,oy*32))
    require(canvas.crop((0,0,exterior.width,exterior.height)).tobytes()==exterior.tobytes() and
            canvas.crop((ox*32,oy*32,ox*32+interior.width,oy*32+interior.height)).tobytes()==interior.tobytes(),
            "Approved pixels changed")
    cells=[384]*(w*h)+[0]*(2*w*h)
    for z in range(3):
        for y in range(oh):
            start=(z*h+y)*w
            before=(z*oh+y)*ow
            cells[start:start+ow]=old[before:before+ow]
    for x,y in floor:
        i=x+y*w
        require(cells[i]==384 and cells[i+w*h]==cells[i+2*w*h]==0,"New sector overwrites an outside tile")
        cells[i]=385
    all_walk={(i%w,i//w) for i,v in enumerate(cells[:w*h]) if v==385}
    require(connected(all_walk,ARRIVAL)==floor and FRONT not in floor and all(x>=ox for x,y in floor),
            "An unintended link opens the community center")
    m.attrs["@width"],m.attrs["@height"]=w,h
    m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+
                             struct.pack(f"<{len(cells)}H",*cells))
    bs=serialize(m,EVENT_CLASSES)
    reread,shape,compiled=read_cells(bs)
    require(reread==m and shape==(w,h) and compiled==cells and reread.attrs["@events"]==events,
            "Compilation changed old events or geometry")
    shutil.copytree(base,out)
    (out/rel).write_bytes(bs)
    target=out/"Graphics/Pictures"/f"PaldeaApproved{MOSSUI}"
    require(target.is_dir(),"Approved exterior raster binding is missing")
    shutil.rmtree(target)
    boxes=pages(canvas,target)
    code=out/"raster.rb"
    new,n=re.subn(rf"(?m)^{MOSSUI}=>\[[^\n]*\](?=,?\n|$)",
                  f"{MOSSUI}=>"+json.dumps([w,h,boxes]),code.read_text(encoding="utf-8"))
    require(n==1,"Need exactly one earlier exterior raster binding")
    code.write_text(new,encoding="utf-8")
    subprocess.run(["ruby","-c",str(code)],check=True)
    require(all(p.read_bytes()==(out/"Data"/p.name).read_bytes()
                for p in (base/"Data").iterdir() if p.name!=Path(rel).name),"Unrelated map or table changed")
    (out/"mossui-center-survey.json").write_text(json.dumps({
       "mapid":MOSSUI,"new_mapids":0,"art_sha256":cm["sha256"],"grid":[w,h],"arrival":ARRIVAL,
       "outside_front":FRONT,"inside_counter":COUNTER,"lobby_cells":len(floor),"new_portals":0,
       "sleep_rooms_added":0,"engine_tested":False,"campaign_installed":False,
    },indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_MOSSUI_CENTER_STATIC_OK",MOSSUI,len(floor),"lobby_only_no_portal")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("base","archive","out"): p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    stage(a.base,a.archive,a.out)
