"""Add the approved Poco Path tutorial without altering its floor or return gate."""
import argparse
import json
from hashlib import sha1
from pathlib import Path
import shutil
import subprocess

from compose_approved_opening_transfers import read_cells
from mount_approved_cabo_poco_path import ROOT
from mount_approved_player_home import connected
from paldea_cabo_poco import serialize
from build_johto_events import EVENT_CLASSES,event_page,ruby
from stage_approved_opening_art import child,require

NAME=b"Paldea: Nemona catching tutorial [QA]"
MAP=8028
ACTOR=(25,62)
APPROACH=(24,62)
ARRIVAL=(23,65)

def stage(base,out):
    base=base.resolve(strict=True)
    require(not out.exists() and not out.resolve().is_relative_to(base),"Expected a fresh staging area")
    receipt=json.loads(child(base,"farewell-gate-receipt.json").read_bytes())
    require(not receipt["campaign_installed"] and not receipt["engine_tested"] and
            any(g["mapid"]==MAP and g["destination"]==8000 for g in receipt["gates"]),
            "Expected the guarded round trip with no save seeded")
    path=f"Data/Map{MAP}.rxdata"
    raw=child(base,path).read_bytes()
    m,(w,h),cells=read_cells(raw)
    ev=m.attrs["@events"]
    require((w,h)==(52,67) and len(ev)==1,"Unreviewed Poco Path fixture")
    x,y=ACTOR
    require(cells[x+y*w]==384 and all((e.attrs['@x'],e.attrs['@y'])!=ACTOR for e in ev.values()),
            "Nemona must stand beside the trail, not on the walkable road")
    floor={(i%w,i//w) for i,v in enumerate(cells[:w*h]) if v==385}
    require(APPROACH in connected(floor,ARRIVAL) and ACTOR[0]-APPROACH[0]==1 and ACTOR[1]==APPROACH[1],
            "No physical approach for the catch tutorial")
    pg=event_page(script="PaldeaOpeningCapture.on_interact(@event_id, get_character(0))",sprite="NPC_SV_Nemona")
    pg.attrs["@graphic"].attrs["@direction"]=4
    id=max(ev)+1
    ev[id]=ruby("RPG::Event",id=id,name=NAME,x=x,y=y,pages=[pg])
    blob=serialize(m,EVENT_CLASSES)
    after,_,outcells=read_cells(blob)
    prior,_,_=read_cells(raw)
    require(after==m and outcells==cells and all(ev[i]==v for i,v in prior.attrs["@events"].items())
            and pg.attrs["@trigger"]==0,"Existing warp or collision data changed")
    sprite=child(base,"Graphics/Characters/NPC_SV_Nemona.png").read_bytes()
    require(sha1(f"blob {len(sprite)}\0".encode()+sprite).hexdigest()=="32ec094f4e4e537c5b30d338d6a68fd6da6f95e7",
            "Expected the same pinned Nemona sprite")
    shutil.copytree(base,out)
    (out/path).write_bytes(blob)
    target=child(out,"paldea-opening-starter.rb")
    extra=(ROOT/"qa/paldea_campaign/paldea_opening_capture.rb").read_text(encoding="utf-8")
    target.write_text(target.read_text(encoding="utf-8")+"\n"+extra,encoding="utf-8")
    subprocess.run(["ruby","-c",str(target)],check=True)
    require(all(f.read_bytes()==(out/"Data"/f.name).read_bytes() for f in (base/"Data").iterdir()
                if "Data/"+f.name!=path),"Another map or shared data changed")
    (out/"poco-capture-receipt.json").write_text(json.dumps({
       "mapid":MAP,"event":id,"actor":ACTOR,"approach":APPROACH,"species":"LECHONK","level":3,
       "pokeball_gifts":[5,10],"new_game_seeded":False,"engine_tested":False,"campaign_installed":False
    },indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_POCO_CAPTURE_STATIC_OK",MAP,id)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("base","out"):
        p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args()
    stage(a.base,a.out)
