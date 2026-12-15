"""Bind only the four approved Porto/Asado/Cascarrafa road edges after the local preflight."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess

from compose_approved_opening_transfers import read_cells
from build_johto_events import EVENT_CLASSES,event_page
from mount_approved_cabo_poco_path import ROOT
from paldea_cabo_poco import serialize
from stage_approved_cove_descent import actor
from stage_approved_farewell_gate import command
from stage_approved_kofu_transit import CITY,PORT,ASADO
from stage_approved_opening_art import child,require

EDGES=[
 ("city_to_asado",CITY,(1,39),(0,39),ASADO,(80,31),4,"Cascarrafa road to Asado"),
 ("asado_to_city",ASADO,(80,31),(81,31),CITY,(1,39),6,"Asado road to Cascarrafa"),
 ("asado_to_port",ASADO,(1,22),(0,22),PORT,(52,16),4,"Asado road to Porto Marinada"),
 ("port_to_asado",PORT,(52,16),(53,16),ASADO,(1,22),6,"Porto Marinada road to Asado"),
]

def stage(base,out):
    base=base.resolve(strict=True)
    require(not out.exists() and not out.resolve().is_relative_to(base),"Use fresh QA output")
    q=json.loads(child(base,"kofu-transit-receipt.json").read_bytes())
    require(set(q["routes"])=={str(CITY),str(PORT),str(ASADO)} and q["portals"]==0 and not q["campaign_installed"],
            "Four road portals need the sealed three-owner geometry")
    data={}
    for mid in (CITY,PORT,ASADO):
        rel=f"Data/Map{mid}.rxdata"
        src=child(base,rel).read_bytes()
        m,(w,h),cells=read_cells(src)
        old,_,_=read_cells(src)
        floor={(i%w,i//w) for i,v in enumerate(cells[:w*h]) if v==385}
        data[mid]=(rel,m,old,cells,floor)
    info={}
    for name,mid,at,tile,dest,landing,face,label in EDGES:
        m=data[mid][1]
        require(tile in [tuple(v) for v in q["routes"][str(mid)]["edges"]] and at in data[mid][4] and
                landing in data[dest][4] and tile not in data[mid][4] and
                abs(tile[0]-at[0])+abs(tile[1]-at[1])==1,
                "Missing a proven road edge or landing")
        p=event_page(warp=(dest,*landing))
        guard=f"PaldeaKofuTransit.guard?(@event_id,get_character(0),:{name})".encode()
        p.attrs["@list"]=[command(*v) for v in [
            (111,0,[12,guard]),(201,1,[0,dest,*landing,face,0]),(412,0,[]),(0,0,[])]]
        eid=actor(m.attrs["@events"],tile,("Paldea: "+label+" [QA]").encode(),[p])
        require(p.attrs["@trigger"]==0,"Kofu transfer cannot be implicit on touch")
        info[name]={"from_map":mid,"stance":at,"event":eid,"to_map":dest,"landing":landing}
    shutil.copytree(base,out)
    for mid,(rel,m,old,cells,_) in data.items():
        raw=serialize(m,EVENT_CLASSES)
        after,_,read=read_cells(raw)
        require(after==m and read==cells and all(m.attrs["@events"][k]==v for k,v in old.attrs["@events"].items()),
                "Earlier Kofu actors or geometry were disturbed")
        (out/rel).write_bytes(raw)
    rb=child(out,"paldea-opening-starter.rb")
    appended=ROOT/"qa/paldea_campaign/paldea_kofu_transit.rb"
    rb.write_text(rb.read_text(encoding="utf-8")+"\n"+appended.read_text(encoding="utf-8"),encoding="utf-8")
    subprocess.run(["ruby","-c",str(rb)],check=True)
    guarded=set(n[0] for n in data.values())
    require(all(f.read_bytes()==(out/"Data"/f.name).read_bytes() for f in (base/"Data").iterdir()
                if "Data/"+f.name not in guarded),"An unrelated table or map changed")
    (out/"kofu-road-links-receipt.json").write_text(json.dumps({"transfers":info,
       "story_guard":"Treasure Hunt briefing","gym_entrance_open":False,
       "new_arts":0,"engine_tested":False,"campaign_installed":False},indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_KOFU_LINKS_STATIC_OK",len(info),"gym_entrance_sealed")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("base","out"): p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    stage(a.base,a.out)
