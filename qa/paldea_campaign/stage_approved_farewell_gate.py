"""Stage the Paldea farewell and native conditional bidirectional transfers."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess

from compose_approved_opening_transfers import read_cells
from mount_approved_cabo_poco_path import ROOT
from mount_approved_player_home import connected
from paldea_cabo_poco import RubyData,serialize
from build_johto_events import EVENT_CLASSES,event_page,ruby
from stage_approved_opening_art import child,require

K={
 8000:("Paldea: gate to Poco Path [QA]",(32,1),(32,0),8028,(23,65),8),
 8028:("Paldea: return to Cabo Poco [QA]",(23,65),(23,66),8000,(32,1),2),
}
MOM=(54,16)
COND=b"PaldeaOpeningFarewell.gate_ready?(@event_id, get_character(0))"
BLOCKED=b'pbMessage("Ainda falta falar com a sua mae depois da praia.")'

def command(code,indent,params):
    return ruby("RPG::EventCommand",code=code,indent=indent,parameters=params)

def move(mid,m,shape,cells):
    label,start,cap,dest,arrival,facing=K[mid]
    w,h=shape
    rows=m.attrs["@events"]
    require(mid in (8000,8028) and dest!=mid and start==K[dest][4]
            and arrival==K[dest][1] and arrival!=K[dest][2],"Invalid reciprocal thresholds")
    x,y=cap
    i=x+y*w
    sx,sy=start
    require(cells[i]==384 and not cells[i+w*h] and not cells[i+w*h*2] and cells[sx+sy*w]==385
            and abs(x-sx)+abs(y-sy)==1,"Gate must originate on its sealed corridor")
    require(all((x,y)!=(ev.attrs["@x"],ev.attrs["@y"]) for ev in rows.values()),"Occupied gate")
    cells[i]=385
    p=event_page(warp=(dest,*arrival),touch=True)
    wanted=[(111,0,[12,COND]),(201,1,[0,dest,*arrival,facing,0]),(411,0,[]),(355,1,[BLOCKED]),
            (412,0,[]),(0,0,[])]
    p.attrs["@list"]=[command(*r) for r in wanted]
    id=max(rows,default=0)+1
    rows[id]=ruby("RPG::Event",id=id,name=label.encode(),x=x,y=y,pages=[p])
    return id,wanted

def prepare(base,out):
    base=base.resolve(strict=True)
    require(not out.exists() and not out.resolve().is_relative_to(base),"Need a fresh QA fixture")
    proof=json.loads(child(base,"nemona-beach-receipt.json").read_bytes())
    require(proof["battle_count"]==1 and not proof["poco_path_open"] and not proof["campaign_activated"],
            "Expected the isolated beach battle with open-state unseeded")
    writes={}
    log=[]
    for mid in K:
        n=f"Data/Map{mid}.rxdata"
        orig=child(base,n).read_bytes()
        m,(w,h),cells=read_cells(orig)
        prior,_,baseline=read_cells(orig)
        rows=m.attrs["@events"]
        require(len(rows)==(6 if mid==8000 else 0),"Unreviewed events on the story seam")
        if mid==8000:
            x,y=MOM
            require(cells[x+y*w]==385 and all((x,y)!=(ev.attrs["@x"],ev.attrs["@y"]) for ev in rows.values()),
                    "Farewell marker must lie on the approved staircase approach")
            id=max(rows)+1
            p=event_page(script="PaldeaOpeningFarewell.on_farewell(@event_id, get_character(0))",touch=True)
            rows[id]=ruby("RPG::Event",id=id,name=b"Paldea: Mom's farewell [QA]",x=x,y=y,pages=[p])
        id,wanted=move(mid,m,(w,h),cells)
        m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+
                 struct.pack(f"<{len(cells)}H",*cells))
        payload=serialize(m,EVENT_CLASSES)
        parsed,_,outcells=read_cells(payload)
        pg=parsed.attrs["@events"][id].attrs["@pages"][0].attrs
        cap=K[mid][2]
        require(parsed==m and [i for i,(a,b) in enumerate(zip(baseline,outcells)) if a!=b]==[cap[0]+cap[1]*w]
                and all(rows[k]==ev for k,ev in prior.attrs["@events"].items()),"Overwrote prior state")
        require(pg["@trigger"]==1 and pg["@through"] and
              [(v.attrs["@code"],v.attrs["@indent"],v.attrs["@parameters"]) for v in pg["@list"]]==wanted,
              "Gate contains an unconditional transfer")
        floor={(i%w,i//w) for i,v in enumerate(outcells[:w*h]) if v==385}
        require({(x,y) for x,y in floor if x in (0,w-1) or y in (0,h-1)}=={cap},
                "Boundary gained a bypass or wrong cap")
        if mid==8000:
            area=connected(floor,(14,16))
            require({MOM,(60,16),K[mid][1],cap}<=area,"Cabo road does not lead physically to its closed gate")
        writes[n]=payload
        log.append({"mapid":mid,"event":id,"source":cap,"destination":K[mid][3],"condition":"farewell_complete"})
    shutil.copytree(base,out)
    for name,payload in writes.items():
        (out/name).write_bytes(payload)
    for f in (base/"Data").iterdir():
        if "Data/"+f.name not in writes:
            require(f.read_bytes()==(out/"Data"/f.name).read_bytes(),"Another map or shared data changed")
    target=out/"paldea-opening-starter.rb"
    extra=(ROOT/"qa/paldea_campaign/paldea_opening_farewell.rb").read_text(encoding="utf-8")
    target.write_text(target.read_text(encoding="utf-8")+"\n"+extra,encoding="utf-8")
    subprocess.run(["ruby","-c",str(target)],check=True)
    (out/"farewell-gate-receipt.json").write_text(json.dumps({
         "gates":log,"farewell":MOM,"starter_and_dex_required":True,"gift_quantity":{"POTION":5,"PALDEA_MOM_SANDWICH":1,"cash":10000},
         "new_games_seeded":False,"engine_tested":False,"campaign_installed":False,
         "script_sha256":sha256(target.read_bytes()).hexdigest()},indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_FAREWELL_GATES_STATIC_OK","8000<->8028","closed_until_farewell")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("base","out"):
        p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args()
    prepare(a.base,a.out)
