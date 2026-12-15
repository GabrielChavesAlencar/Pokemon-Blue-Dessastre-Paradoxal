"""Connect the two approved road approaches between Cortondo and South Province Area Two."""
import argparse
import json
from pathlib import Path
import shutil
import struct

from compose_approved_opening_transfers import read_cells
from build_johto_events import EVENT_CLASSES,event_page
from mount_approved_gym_towns import crop
from mount_approved_player_home import connected
from paldea_cabo_poco import RubyData,serialize
from stage_approved_cove_descent import actor,samples
from stage_approved_farewell_gate import command
from stage_approved_opening_art import child,require
from stage_approved_provincial_approaches import shortest

ROADS=[
 (8013,"exteriores/14-paldea-south-area-2/mapa.png",(4,47,12,37),(32,31),(5,13),(4,13),
  {(198,171,114),(145,125,88),(181,155,104),(197,166,119)},24,True,
  "cortondo",8003,(67,26),4,"road to Cortondo"),
 (8003,"exteriores/04-cortondo/mapa.png",(28,67,22,34),(31,34),(67,26),(68,26),
  {(196,175,135),(141,124,93),(226,214,178),(208,188,139),(218,204,180)},30,False,
  "cortondo_return",8013,(5,13),6,"road back from Cortondo"),
]

def stage(base,archive,out):
    base,archive=(p.resolve(strict=True) for p in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Use fresh QA output")
    court=json.loads(child(base,"cortondo-trial-receipt.json").read_bytes())
    province=json.loads(child(base,"provincial-travel-receipt.json").read_bytes())
    require(court["mapid"]==8003 and not court["badge_enabled"] and not court["campaign_installed"] and
            len(province["transfers"])==4 and not province["campaign_installed"],"Unexpected challenge or provincial stage")
    approved=json.loads(child(archive,"index.json").read_bytes())["maps"]
    shutil.copytree(base,out)
    records={}
    for (mid,path,bounds,start,approach,edge,palette,cut,earth,phase,dest,landing,direction,label) in ROADS:
        art,meta=crop(archive,approved,path)
        im=art.convert("RGB")
        file=f"Data/Map{mid}.rxdata"
        first=child(base,file).read_bytes()
        m,(w,h),cells=read_cells(first)
        prev,_,old=read_cells(first)
        rows=m.attrs["@events"]
        sw,sh=meta["tiles"]
        left,right,top,bottom=bounds
        require(0<left<=right<sw and 0<top<=bottom<sh and sw<=w and sh<=h and not m.attrs["@encounter_list"],
                "Approved road crop drifted")
        def dry(px):
            r,g,b=px
            return px in palette or (earth and 167<=r<=210 and 34<=r-g<=43 and 32<=g-b<=47)
        candidate={(x,y) for x in range(left,right+1) for y in range(top,bottom+1)
                   if sum(dry(c) for c in samples(im,(x,y)))>=cut}
        events={(e.attrs["@x"],e.attrs["@y"]) for e in rows.values()}
        floor={(i%w,i//w) for i,v in enumerate(cells[:w*h]) if v==385}
        witness=shortest((floor|candidate)-events-{edge},start,approach)
        add=set(witness)-floor
        require(32<=len(witness)<=58 and edge not in floor|events and
                sum(dry(c) for c in samples(im,edge))>=cut and
                all(x<sw and y<sh for x,y in witness),"An unreconciled road would leave its artwork")
        for x,y in add:
            i=x+y*w
            require(cells[i]==384 and cells[i+w*h]==cells[i+2*w*h]==0,"Approach overwrites map layer")
            cells[i]=385
        current=connected((floor|add)-events,start)
        if mid==8003:
            require({(40,25),(47,16),approach}<=current and not current&{(47,14),(90,19)},
                    "Cortondo entry bypasses the court or reception")
        else:
            require((64,30) in current and approach in current,"West province approach does not reach Mesagoza return")
        page=event_page(warp=(dest,*landing))
        guard=f"PaldeaProvincialTravel.on_gate?(@event_id,get_character(0),:{phase})".encode()
        page.attrs["@list"]=[command(*v) for v in [
              (111,0,[12,guard]),(201,1,[0,dest,*landing,direction,0]),(412,0,[]),(0,0,[])]]
        e=actor(rows,edge,("Paldea: "+label+" [QA]").encode(),[page])
        require(page.attrs["@trigger"]==0,"Portal must be an action")
        m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+struct.pack(f"<{len(cells)}H",*cells))
        raw=serialize(m,EVENT_CLASSES)
        check,_,after=read_cells(raw)
        require(check==m and all(rows[k]==v for k,v in prev.attrs["@events"].items()) and
                {i for i,(p,q) in enumerate(zip(old,after)) if p!=q}=={x+y*w for x,y in add},
                "Existing terrain or events changed unexpectedly")
        (out/file).write_bytes(raw)
        records[phase]={"mapid":mid,"event":e,"approach":approach,"arrival":landing,"steps":len(witness)-1,
                        "added":len(add),"scope":"Treasure Hunt briefing required"}
    require(all(f.read_bytes()==(out/"Data"/f.name).read_bytes() for f in (base/"Data").iterdir()
                if f.name not in {"Map8003.rxdata","Map8013.rxdata"}),"Unrelated state changed")
    (out/"cortondo-approach-receipt.json").write_text(json.dumps({"roads":records,"campaign_installed":False,
                        "art_count_changed":False,"engine_tested":False},indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_CORTONDO_APPROACH_STATIC_OK",len(records),sum(v["added"] for v in records.values()))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("base","archive","out"):
        p.add_argument("--"+key,type=Path,required=True)
    args=p.parse_args()
    stage(args.base,args.archive,args.out)
