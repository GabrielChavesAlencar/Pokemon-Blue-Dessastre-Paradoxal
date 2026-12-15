"""Bind the ordered prologue to three QA map events, not live progression."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess

from connect_approved_poco_seam import read_cells
from mount_approved_cabo_poco_path import ROOT
from paldea_cabo_poco import serialize
from build_johto_events import EVENT_CLASSES, event_page, ruby
from stage_approved_opening_art import child, require

SCENES={
    8000:(("clavell","Paldea: Clavell presents partners [QA]",(19,14),(18,14),True),),
    8027:(
        ("mom","Paldea: Mom at home [QA]",(51,15),(51,16),True),
        ("gear","Paldea: bag and hat by the bed [QA]",(19,12),(18,12),False),
    )
}

def stage(base,out):
    base=base.resolve(strict=True)
    require(not out.exists() and not out.resolve().is_relative_to(base),"Expected detached opening QA output")
    proof=json.loads(child(base,"physical-starters-receipt.json").read_bytes())
    require(len(proof["actors"])==3 and proof["party_award_wired"] and not proof["intro_event_mounted"]
            and not proof["poco_path_open"] and not proof["campaign_installed"],"Wrong starter fixture")
    shutil.copytree(base,out)
    rows=[]
    for mid,scenes in SCENES.items():
        name=f"Data/Map{mid}.rxdata"
        m,(w,h),cells=read_cells(child(base,name).read_bytes())
        prior=set(m.attrs["@events"])
        for role,label,(x,y),(ax,ay),touch in scenes:
            require(0<x<w-1 and 0<y<h-1 and abs(x-ax)+abs(y-ay)==1 and cells[ax+ay*w]==385
                    and cells[x+y*w]==(385 if touch else 384),"Intro scene is off its approved approach")
            require(not any((x,y)==(v.attrs["@x"],v.attrs["@y"]) for v in m.attrs["@events"].values()),
                    "Intro scene would overlap another event")
            script=f"PaldeaOpeningIntroCue.run(@event_id, get_character(0), :{role})"
            page=event_page(script=script,touch=touch)
            i=max(m.attrs["@events"],default=0)+1
            m.attrs["@events"][i]=ruby("RPG::Event",id=i,name=label.encode(),x=x,y=y,pages=[page])
            rows.append({"role":role,"mapid":mid,"event":i,"tile":[x,y],"approach":[ax,ay],
                         "trigger":"touch" if touch else "action","final_actor_sprite":False})
        b=serialize(m,EVENT_CLASSES)
        checked,_,values=read_cells(b)
        require(checked==m and values==cells and prior<=set(checked.attrs["@events"]),
                "Scene changed collision or prior actors")
        (out/name).write_bytes(b)
    engine=child(base,"paldea-opening-starter.rb").read_text(encoding="utf-8")
    engine+="\n"+(ROOT/"qa/paldea_campaign/paldea_opening_intro.rb").read_text(encoding="utf-8")
    engine+="\n"+(ROOT/"qa/paldea_campaign/paldea_opening_intro_cue.rb").read_text(encoding="utf-8")
    target=out/"paldea-opening-starter.rb"
    target.write_text(engine,encoding="utf-8")
    subprocess.run(["ruby","-c",str(target)],check=True)
    for f in (base/"Data").iterdir():
        if f.name not in {f"Map{i}.rxdata" for i in SCENES}:
            require(f.read_bytes()==(out/"Data"/f.name).read_bytes(),"Unrelated map or table changed")
    (out/"intro-events-receipt.json").write_text(json.dumps({
        "scenes":rows,"intro_event_mounted":True,"poco_path_open":False,"engine_tested":False,
        "new_game_integration":False,"campaign_installed":False,"script_sha256":sha256(target.read_bytes()).hexdigest()},
        indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_INTRO_EVENTS_STATIC_OK",*(r["role"] for r in rows))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("base","out"):
        p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args()
    stage(a.base,a.out)
