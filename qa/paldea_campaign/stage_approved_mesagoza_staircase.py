"""Mount Mesagoza's plaza, Star scene and guarded Academy staircase."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess

from PIL import Image
from compose_approved_opening_transfers import read_cells
from draw_paldea_star_qa import render
from mount_approved_cabo_poco_path import ROOT
from mount_approved_player_home import connected
from paldea_cabo_poco import RubyData,serialize
from build_johto_events import EVENT_CLASSES,event_page
from stage_approved_cove_descent import actor,samples
from stage_approved_farewell_gate import command
from stage_approved_opening_art import child,require

MAP=8002
ART="exteriores/03-mesagoza/mapa.png"
PAVING={(216,211,197),(182,195,193),(144,138,182),(155,171,118),(204,183,126),(189,143,158),
        (182,156,133),(117,171,158),(199,154,116),(121,167,189),(132,154,158),(237,228,206),
        (124,154,152),(184,176,163),(238,224,200)}
LOW={(x,y) for x in range(46,54) for y in range(43,59)}|{(x,59) for x in range(48,52)}
HIGH={(x,y) for x in range(48,52) for y in range(25,41)}
ROLES=(
    ((47,46),(47,47),"Paldea: Team Star Shroodle [QA]","trainer_PALDEA_QA_STAR_F",0),
    ((49,46),(49,47),"Paldea: Nemona offers the Tera Orb [QA]","NPC_SV_Nemona",1),
    ((51,46),(51,47),"Paldea: Team Star Yungoos [QA]","trainer_PALDEA_QA_STAR_M",2),
    ((50,47),(50,48),"Paldea: Penny before the Academy [QA]","PaldeaQAPenny",None),
)
STAIRS=(("up",(49,42),(49,43),(49,40),8,"Paldea: stairs toward the Academy [QA]"),
        ("down",(49,41),(49,40),(49,43),2,"Paldea: stairs back to Mesagoza plaza [QA]"))

def leave_page():
    p=event_page(script="nil")
    p.attrs["@list"]=[command(0,0,[])]
    p.attrs["@through"]=True
    p.attrs["@condition"].attrs["@self_switch_valid"]=True
    return p

def stage(base,archive,out):
    base,archive=(v.resolve(strict=True) for v in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Expected isolated stage")
    gate=json.loads(child(base,"mesagoza-south-gate-receipt.json").read_bytes())
    require(gate["gate_requires_battle_result"] and not gate["academy_open"] and not gate["campaign_installed"],
            "Wrong scoped southern gate build")
    path=f"Data/Map{MAP}.rxdata"
    old=child(base,path).read_bytes()
    m,(w,h),tiles=read_cells(old)
    prior,_,cells=read_cells(old)
    rows=m.attrs["@events"]
    require((w,h)==(100,89) and len(rows)==1 and not m.attrs["@encounter_list"],
            "Existing Mesagoza scene conflict")
    art=child(archive,ART)
    idx=json.loads(child(archive,"index.json").read_bytes())["maps"]
    row,=[v for v in idx if any(f["file"]==ART for f in v["files"])]
    f,=[f for f in row["files"] if f["file"]==ART]
    require(row["status"]=="aprovado-visual" and f["tiles"]==[w,h] and sha256(art.read_bytes()).hexdigest()==f["sha256"],
            "Approved Mesagoza art changed")
    with Image.open(art) as src:
        img=src.convert("RGB")
    add=LOW|HIGH
    for x,y in add:
        require(all(c in PAVING for c in samples(img,(x,y))),"A plaza or stair tile reaches a building or water")
        i=x+y*w
        require(tiles[i]==384 and tiles[i+w*h]==tiles[i+2*w*h]==0,"Refusing to overwrite painted terrain")
        tiles[i]=385
    pathable={(i%w,i//w) for i,v in enumerate(tiles[:w*h]) if v==385}
    front=connected(pathable-{v[0] for v in ROLES},(49,87))
    require({r[1] for r in ROLES}<front and (49,43) in front and not front&HIGH and
            connected(pathable,(49,40))==HIGH and (49,24) not in pathable,
            "Unreachable actors, open school door or bypassed staircase")
    log=[]
    for pos,approach,name,sprite,phase in ROLES:
        fn=("on_penny(@event_id, get_character(0))" if phase is None else
                f"on_actor({phase}, @event_id, get_character(0))")
        p=event_page(script="PaldeaOpeningStarField."+fn,sprite=sprite)
        eid=actor(rows,pos,name.encode(),[p,leave_page()])
        require(p.attrs["@trigger"]==0 and not p.attrs["@through"],"Actor is not a real button event")
        log.append({"event":eid,"position":pos,"stance":approach,"actor":sprite,"phase":phase})
    steps=[]
    for key,at,front,arrival,dir_,name in STAIRS:
        require(at not in pathable and front in pathable and arrival in pathable,"Stair bypass")
        condition=f"PaldeaOpeningStarField.stair?(@event_id, get_character(0), :{key})".encode()
        p=event_page(warp=(MAP,*arrival))
        seq=[(111,0,[12,condition]),(201,1,[0,MAP,*arrival,dir_,0]),(412,0,[]),(0,0,[])]
        p.attrs["@list"]=[command(*cmd) for cmd in seq]
        eid=actor(rows,at,name.encode(),[p])
        steps.append({"event":eid,"stance":front,"arrive":arrival,"guard":"Team Star complete"})
    m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(tiles))+
                                 struct.pack(f"<{len(tiles)}H",*tiles))
    built=serialize(m,EVENT_CLASSES)
    after,_,b_tiles=read_cells(built)
    require(after==m and all(rows[j]==v for j,v in prior.attrs["@events"].items()) and
             {i for i,(a,b) in enumerate(zip(cells,b_tiles)) if a!=b}=={x+y*w for x,y in add},
            "Existing return, route or story state was changed")
    shutil.copytree(base,out)
    (out/path).write_bytes(built)
    pics=render(out/"Graphics/Characters",out/"Graphics/Trainers")
    for pic in pics:
        with Image.open(pic) as p:
            require(p.mode=="RGBA" and p.getpixel((0,0))[3]==0 and p.getbbox() and
                    p.size==((96,128) if pic.parent.name=="Characters" else (112,144)),
                    "Invalid original QA sprite extent or alpha")
    require(all(f.read_bytes()==(out/"Data"/f.name).read_bytes() for f in (base/"Data").iterdir()
             if "Data/"+f.name!=path),"Unrelated map or shared file changed")
    script=child(out,"paldea-opening-starter.rb")
    src=ROOT/"qa/paldea_campaign"
    extra="\n".join((src/f).read_text(encoding="utf-8") for f in
                   ("paldea_opening_team_star.rb","paldea_opening_star_field.rb"))
    script.write_text(script.read_text(encoding="utf-8")+"\n"+extra,encoding="utf-8")
    subprocess.run(["ruby","-c",str(script)],check=True)
    (out/"mesagoza-staircase-receipt.json").write_text(json.dumps({
        "mapid":MAP,"actor_events":log,"stairs":steps,"walkable_cells_added":len(add),
        "qa_art":[{"file":str(p.relative_to(out)),"sha256":sha256(p.read_bytes()).hexdigest()} for p in pics],
        "academy_entry_open":False,"engine_tested":False,"campaign_installed":False
    },indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_MESAGOZA_TEAM_STAR_STATIC_OK",MAP,len(add),"academy_door_sealed")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("base","archive","out"):
        p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args()
    stage(a.base,a.archive,a.out)
