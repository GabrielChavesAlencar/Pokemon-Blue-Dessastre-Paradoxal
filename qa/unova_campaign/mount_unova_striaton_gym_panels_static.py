"""Private, approved-art three-panel Striaton puzzle collision proof."""
import argparse
import json
from pathlib import Path

from mount_unova_independent_geometry import build, ROOT, need, loads, serialize, transfers, route
from mount_unova_r01_v5 import GAME_CLASSES
from build_johto_events import event_page
from mount_unova_route2_approved_static import apply_event
from mount_unova_accumula_raster_static import stage_script

ID=4067
COLUMNS=(6,9,11)
PASS_COLUMNS=(8,9,10)
START=(8,30)
LEADER=(9,6)

def authored_geometry():
    g=json.loads((ROOT/"qa/mapid_lab/unova-striaton-gym-v1-geometry.json").read_bytes())
    p=g["geometry_px_top_left"]
    rows=tuple(int(y//32) for y in p["panel_row_centers_south_to_north"])
    cols=tuple(int(x//32) for x in p["panel_centers_each_x"])
    bands=tuple(tuple(y for y in range(32) if top<=(y+.5)*32<=bottom)
                for _,top,_,bottom,_ in p["curtains_south_to_north"])
    answers=tuple(p["panels_west_to_east"].index(x)
                  for x in p["answers_south_to_north"])
    need(cols==COLUMNS and rows==(26,18,11) and answers==(2,0,1)
         and bands==((22,23,24),(15,16,17),(7,8,9)),
         "Curtains or plates shifted outside the approved plan")
    return cols,rows,bands,answers

def proof(cols,rows,bands):
    baseline={(x,y) for y in range(4,31) for x in range(5,13)
              if all(y not in band for band in bands)}
    for stage in range(4):
        opening={(x,y) for band in bands[:stage] for y in band for x in PASS_COLUMNS}
        reachable=route(baseline|opening,START)
        for idx,y in enumerate(rows):
            need(all(((x,y) in reachable)==(idx<=stage) for x in cols),
                 f"Wrong plate access at stage {stage}, row {idx}")
        need((LEADER in reachable)==(stage==3),"Leader bypass or unreachable hall")
        need(not any(y in (0,31) for _,y in reachable),"Opened a world exit")
    return baseline

def attach(stock,work,archive):
    build("striaton-gym",stock,work,archive)
    cols,rows,bands,answers=authored_geometry()
    proof(cols,rows,bands)
    out=work/"overlay/Data"
    dest=out/"Map4067.rxdata"
    world=loads(dest.read_bytes())
    for room,y in enumerate(rows):
        for element,x in enumerate(cols):
            e=room*3+element+1
            # Stock player-touch page with no blocking graphic. No warp.
            page=event_page(script=f"UnovaApprovedStriatonPanelsQA.touch({room},{element})")
            page.attrs["@trigger"]=1
            page.attrs["@through"]=True
            apply_event(world,e,(x,y),page,f"Striaton QA plate {e}")
    data=serialize(world,GAME_CLASSES)
    need(loads(data)==world and len(world.attrs["@events"])==9 and not transfers(world),
         "Approved Striaton events failed native data round trip")
    dest.write_bytes(data)
    source=Path(__file__).with_suffix(".rb").read_text()
    (work/"panels.rb").write_text(source)
    stage_script(stock/"Data/Scripts.rxdata",out/"Scripts.rxdata",
                 ((work/"raster.rb").read_text()+"\n"+source).encode())
    report={"map":ID,"panels":9,"collision_states":4,"leaders_or_badges_mounted":False,
            "open_curtain_art_mounted":False,"external_transfers":0,"engine_test":False}
    (work/"panels-receipt.json").write_text(json.dumps(report,indent=2)+"\n")
    print("UNOVA_STRIATON_APPROVED_PANELS_STATIC_OK",json.dumps(report))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for a in ("stock","work","archive"):
        p.add_argument("--"+a,type=Path,required=True)
    a=p.parse_args()
    attach(a.stock,a.work,a.archive)
