"""Mount the Schoolyard speech and the three invitations without opening destinations."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess

from PIL import Image
from compose_approved_opening_transfers import read_cells
from mount_approved_cabo_poco_path import ROOT
from mount_approved_player_home import connected
from paldea_cabo_poco import RubyData, serialize
from build_johto_events import EVENT_CLASSES, event_page
from stage_approved_academy_entry import ACADEMY
from stage_approved_academy_travel import TERMINAL_FRONT, names, SOURCE
from stage_approved_cove_descent import actor, samples
from stage_approved_farewell_gate import command
from stage_approved_mesagoza_staircase import MAP,ART
from stage_approved_opening_art import child, require

LAND=(59,27)
YARD={(57,26),(58,26),(57,27),(58,27),LAND}
CLAVELL=(59,26)
RETURN=(60,27)
FRONT=(49,25)
CONTACTS=[
 ((49,30),"Nemona","NPC_SV_Nemona"),
 ((51,30),"Arven","trainer_PALDEA_QA_ARVEN"),
]

def stage(base,archive,out):
    base,archive=(p.resolve(strict=True) for p in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Expected isolated QA output")
    receipt=json.loads(child(base,"academy-travel-receipt.json").read_bytes())
    require(receipt["mapid"]==ACADEMY and len(receipt["rooms"])==5 and
            all(v["active"] for v in receipt["rooms"].values()) and not receipt["treasure_hunt_activated"]
            and not receipt["campaign_installed"],"Missing the approved Academy travel stage")
    p=child(archive,ART)
    idx=json.loads(child(archive,"index.json").read_bytes())["maps"]
    f,=[f for row in idx if row["status"]=="aprovado-visual" for f in row["files"] if f["file"]==ART]
    require(sha256(p.read_bytes()).hexdigest()==f["sha256"],"Schoolyard art changed")
    with Image.open(p) as data:
        art=data.convert("RGB")
    ia,im=[f"Data/Map{x}.rxdata" for x in (ACADEMY,MAP)]
    school,_,a0=read_cells(child(base,ia).read_bytes())
    city,(w,h),m0=read_cells(child(base,im).read_bytes())
    prior_school,_,_=read_cells(child(base,ia).read_bytes())
    prior_city,_,old_cells=read_cells(child(base,im).read_bytes())
    ar,events=school.attrs["@events"],city.attrs["@events"]
    require((w,h)==(100,89) and len(events)==8 and not city.attrs["@encounter_list"],"Misidentified city stage")
    desk=ar[receipt["desk"]]
    page,=desk.attrs["@pages"]
    seq=page.attrs["@list"]
    def code(c):
        return c.attrs["@code"]
    require(desk.attrs["@name"]==names("Academy travel terminal").encode() and
            len(seq)==18 and [code(v) for v in seq]==[355]+[111,201,412]*5+[355,0],
            "Travel desk already diverged")
    seq[0]=command(355,0,[b"@paldea_qa_room = PaldeaTreasureHunt.on_choose(@event_id, get_character(0))"])
    seq[-2:-2]=[command(111,0,[12,b"@paldea_qa_room == :schoolyard"]),
                command(201,1,[0,MAP,*LAND,8,0]),command(412,0,[])]
    # A separate sector prevents anyone bypassing the Academy or crossing the railing.
    for x,y in sorted(YARD):
        pos=y*w+x
        require(set(samples(art,(x,y)))=={(200,178,142)} and
                m0[pos]==384 and m0[pos+w*h]==m0[pos+2*w*h]==0,"Schoolyard changed or obstructed")
        m0[pos]=385
    walk={(i%w,i//w) for i,v in enumerate(m0[:w*h]) if v==385}
    require(connected(walk,LAND)==YARD and CLAVELL not in walk and RETURN not in walk and
            set([CLAVELL,RETURN])<={(LAND[0],LAND[1]-1),(LAND[0]+1,LAND[1])},
            "Schoolyard has an unintended exit or cannot access its actors")
    cb="PaldeaTreasureHunt.on_scene(@event_id, get_character(0), :"
    ids={"director":actor(events,CLAVELL,names("Clavell announces the Treasure Hunt").encode(),
                          [event_page(script=cb+"announcement)",sprite="PaldeaQAClavell")])}
    p=event_page(warp=(MAP,*FRONT))
    cmds=[
        (111,0,[12,b"PaldeaTreasureHunt.on_exit?(@event_id, get_character(0), true)"]),
        (201,1,[0,MAP,*FRONT,2,0]),
        (411,0,[]),
        (111,1,[12,b"PaldeaTreasureHunt.on_exit?(@event_id, get_character(0), false)"]),
        (201,2,[0,ACADEMY,*TERMINAL_FRONT,8,0]),(412,1,[]),
        (412,0,[]),(0,0,[]),
    ]
    p.attrs["@list"]=[command(*x) for x in cmds]
    ids["return"]=actor(events,RETURN,names("return from the Academy schoolyard").encode(),[p])
    upper=connected(walk-{p for p,_,_ in CONTACTS},FRONT)
    require((49,40) in upper and (50,30) in upper and (49,31) in upper,
            "Required stairway or contacts obstructed")
    for pos,n,s in CONTACTS:
        ids[n]=actor(events,pos,names(n,"at the start of the Treasure Hunt").encode(),
                   [event_page(script=cb+"invitations)",sprite=s)])
    city.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(m0))+
                            struct.pack(f"<{len(m0)}H",*m0))
    citybin,schoolbin=serialize(city,EVENT_CLASSES),serialize(school,EVENT_CLASSES)
    c2,_,cells=read_cells(citybin)
    s2,_,lobby=read_cells(schoolbin)
    require(c2==city and s2==school and lobby==a0 and
            {i for i,(a,b) in enumerate(zip(cells,old_cells)) if a!=b}=={x+y*w for x,y in YARD} and
            all(events[k]==v for k,v in prior_city.attrs["@events"].items()) and
            all(ar[k]==v for k,v in prior_school.attrs["@events"].items() if k!=receipt["desk"]),
            "Prior architecture or quest changed")
    shutil.copytree(base,out)
    (out/ia).write_bytes(schoolbin)
    (out/im).write_bytes(citybin)
    rb=child(out,"paldea-opening-starter.rb")
    rb.write_text(rb.read_text(encoding="utf-8")+"\n"+(SOURCE/"paldea_treasure_hunt.rb").read_text(
        encoding="utf-8"),encoding="utf-8")
    subprocess.run(["ruby","-c",str(rb)],check=True)
    require(all(f.read_bytes()==(out/"Data"/f.name).read_bytes() for f in (base/"Data").iterdir()
                if "Data/"+f.name not in [ia,im]),"An unrelated data record changed")
    (out/"treasure-hunt-receipt.json").write_text(json.dumps({
        "mapid":MAP,"schoolyard_cells":len(YARD),"actors":ids,"opening_invitations_mounted":True,
        "mount_mechanic_active":False,"provincial_gates_open":False,"campaign_installed":False,"engine_tested":False,
        "beginning_proof_scope":"announcement and briefing only"
    },indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_TREASURE_BRIEFING_STATIC_OK",MAP,len(YARD),"external_routes_still_sealed")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("base","archive","out"):
        p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args()
    stage(a.base,a.archive,a.out)
