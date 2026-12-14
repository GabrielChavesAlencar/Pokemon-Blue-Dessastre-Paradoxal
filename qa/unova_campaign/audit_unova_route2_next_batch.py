"""Audit the next Route 2 seam against the closed Accumula candidate; no engine."""
import argparse
from copy import deepcopy
import json
from pathlib import Path

from mount_unova_r01_v5 import need, transfers
from mount_unova_route2_approved_static import mount,CITY,R2,FLAG_TILE,BLOCK_TILE,NORTH_EDGE,NORTH_STOP,BIANCA
from prepare_unova_accumula_followup import audit as base_audit
from server.ruby_marshal import loads

def audit(stock,work,archive):
    work.mkdir()
    left=work/"opening"
    right=work/"road"
    base_audit(stock,left,archive)
    mount(stock,right,archive)
    old=left/"candidate/opening-overlay"
    new=right/"opening-overlay"
    db="Data"
    for mid in (4000,4001,4002,4003,4004,4006):
        file=f"{db}/Map{mid}.rxdata"
        need((old/file).read_bytes()==(new/file).read_bytes(),"An already verified pilot map changed")
    a=loads((old/f"{db}/Map{CITY}.rxdata").read_bytes())
    b=loads((new/f"{db}/Map{CITY}.rxdata").read_bytes())
    road=loads((new/f"{db}/Map{R2}.rxdata").read_bytes())
    oldevents=a.attrs["@events"]
    events=b.attrs["@events"]
    need(set(oldevents)=={1,2} and set(events)=={1,2,3,4,5,6} and
         {i:events[i] for i in oldevents}==oldevents,"Existing Accumula event changed")
    n=deepcopy(b)
    n.attrs["@events"]=deepcopy(oldevents)
    n.attrs["@data"]=deepcopy(a.attrs["@data"])
    need(n==a,"Changes outside the intended new collision apron and NPCs")
    a_data,b_data=(m.attrs["@data"].data for m in (a,b))
    need(len(a_data)==len(b_data),"Unexpected Accumula grid")
    width=b.attrs["@width"]
    altered=[]
    for i in range(20,len(a_data),2):
        prior,next_=a_data[i:i+2],b_data[i:i+2]
        if prior==next_: continue
        cell=(i-20)//2
        x,y=cell%width,cell//width
        need(0<=x<=10 and 11<=y<=12 and int.from_bytes(prior,"little")==BLOCK_TILE and
             int.from_bytes(next_,"little")==FLAG_TILE,"Changed collision outside the approved west apron")
        altered.append([x,y])
    need(altered,"No actual apron collision check")
    gate=events[3].attrs["@pages"][0]
    commands=[c.attrs for c in gate.attrs["@list"]]
    need([c["@code"] for c in commands]==[111,201,412,0] and
         commands[0]["@parameters"]==[12,b"BlueUnovaRoute2Passage.unlocked?"] and
         commands[1]["@indent"]==1 and commands[1]["@parameters"][1]==R2,
         "Route 2 movement became unguarded or changed destination")
    need(len(transfers(road))==1 and transfers(road)[0][1][1]==CITY and
         set(road.attrs["@events"])=={1,2,3},"Unexpected Route 2 exit or event")
    cells=road.attrs["@data"].data
    for p,expected in ((NORTH_EDGE,BLOCK_TILE),(NORTH_STOP,FLAG_TILE),(BIANCA,FLAG_TILE)):
        cell=p[1]*64+p[0];got=int.from_bytes(cells[20+2*cell:22+2*cell],"little")
        need(got==expected,"The northern boundary or challenge stance changed")
    base_index=loads((old.parent/"route-baseline/pilot/Data/MapInfos.rxdata").read_bytes())
    new_index=loads((new/"Data/MapInfos.rxdata").read_bytes())
    need(set(new_index)-set(base_index)=={R2} and all(base_index[i]==new_index[i] for i in base_index) and
         4040 not in new_index,"Unrelated index or Castle reservation changed")
    note={"guard":"BlueUnovaRoute2Passage.unlocked?","existing_pilot_maps_unchanged":[4000,4001,4002,4003,4004,4006],
        "accumula_west_collision_cells_changed":altered,"north_closed":True,"strength_closed":True,
        "requires_verified_accumula_native_before_next_native_batch":True,
        "tested_in_engine":False,"campaign_changed":False}
    (work/"route2-next-batch-receipt.json").write_text(json.dumps(note,indent=2)+"\n")
    print("UNOVA_ROUTE2_NEXT_BATCH_GUARDED_DELTA_STATIC_OK",len(altered))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("stock","work","archive"): p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    audit(a.stock,a.work,a.archive)
