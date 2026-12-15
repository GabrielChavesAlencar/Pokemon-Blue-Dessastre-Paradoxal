"""Wire Academy orientation to the visible desk, five approved rooms and their exits."""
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
from stage_approved_cove_descent import actor, samples
from stage_approved_farewell_gate import command
from stage_approved_opening_art import child, require
from stage_approved_academy_entry import ACADEMY, GRID, ROOMS
from draw_paldea_academy_qa import render

SOURCE = ROOT/"qa/paldea_campaign"
TERMINAL, TERMINAL_FRONT = (21,9), (21,10)
LOBBY_SPAWN = (20,19)
PHASES = {
    # role, local approach, local scene tile, sprite, exact event name
    "homeroom": ("classroom_1a",(14,16),(23,11),"PaldeaQAJacq","Jacq first homeroom"),
    "staff": ("staff_room",(15,16),(11,9),"NPC_SV_Nemona","Nemona and La Primera in the staff room"),
    "cafeteria": ("cafeteria",(16,17),(14,13),"trainer_PALDEA_QA_ARVEN","Arven and Cassiopeia in the cafeteria"),
    "director": ("directors_office",(15,18),(15,13),"PaldeaQAClavell","professor briefing in Clavell office"),
    "dorm": ("dorm",(12,14),(10,8),None,"first night in the Academy dorm"),
}
PATHS = {
    "homeroom": {(x,16) for x in range(14,21)},
    "staff": {(13,y) for y in range(13,16)} | {(14,15),(15,15),(15,16)},
    "cafeteria": {(16,17)},
    "director": {(15,18)},
    "dorm": {(12,14),(10,9)},
}
THRESHOLD_TONES={(189,158,118),(223,203,163),(142,111,85)}
LOBBY_TONES={(214,156,108),(210,174,125),(136,111,103),(110,121,136)}
DIRECTIONS=((0,-1),(-1,0),(1,0),(0,1))

def names(*parts):
    return "Paldea: "+" ".join(parts)+" [QA]"

def transfer_test(code,xy,face):
    return [(111,0,[12,code.encode("ascii")]),(201,1,[0,ACADEMY,*xy,face,0]),(412,0,[])]

def load_art(archive,row):
    filename=f"interiores/{row[1]}/mapa.png"
    p=child(archive,filename)
    with Image.open(p) as f:
        im=f.convert("RGB")
    return im,sha256(p.read_bytes()).hexdigest()

def stage(base,archive,out):
    base,archive=(p.resolve(strict=True) for p in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Use a fresh QA directory")
    receipt=json.loads(child(base,"academy-entry-receipt.json").read_bytes())
    require(receipt["mapid"]==ACADEMY and not receipt["campaign_installed"] and
            not receipt["treasure_hunt_activated"],"Expected the approved isolated rooms")
    data=f"Data/Map{ACADEMY}.rxdata"
    initial=child(base,data).read_bytes()
    m,(w,h),cells=read_cells(initial)
    old,_,original=read_cells(initial)
    rows=m.attrs["@events"]
    require((w,h)==GRID and len(rows)==2 and not m.attrs["@encounter_list"],"Unexpected Academy data")
    slots={r[0]:r for r in ROOMS}
    effects=set()
    def add(pos):
        x,y=pos
        idx=x+y*w
        require(0<=x<w and 0<=y<h and cells[idx]==384 and cells[idx+w*h]==cells[idx+2*w*h]==0,
                f"Unsafe change at {pos}")
        cells[idx]=385
        effects.add(idx)
    lobby,dig=load_art(archive,slots["lobby"])
    require(dig==receipt["rooms"]["lobby"]["sha256"] and
            all(v in LOBBY_TONES for v in samples(lobby,TERMINAL_FRONT)),"Not the painted terminal approach")
    add(TERMINAL_FRONT)
    common=[(355,0,[b"@paldea_qa_room = PaldeaAcademyTravel.on_choose(@event_id, get_character(0))"])]
    mounted={}
    for ph,(role,arrival,scene,sprite,dialogue) in PHASES.items():
        spec=slots[role]
        art,dig=load_art(archive,spec)
        sec=receipt["rooms"][role]
        require(not sec["active"] and dig==sec["sha256"],"Archive mismatch in "+role)
        ox,oy=spec[3]
        def at(p):
            return (p[0]+ox,p[1]+oy)
        for p in sorted(PATHS[ph]):
            palette=spec[5] | (THRESHOLD_TONES if p==arrival or ph=="homeroom" else set())
            sampled=samples(art,p)
            require(sum(v in palette for v in sampled)>=27 and sum(v in spec[5] for v in sampled)>=24,
                    f"{role} floor obstructed at {p}")
            add(at(p))
        dest=at(arrival)
        exit_=at((arrival[0],arrival[1]+1))
        npc=at(scene)
        sx,sy=spec[2]
        require(arrival[1]+1<sy and cells[exit_[0]+exit_[1]*w]==384,"Room exit is not a sealed approach")
        # Scene targets are blocked interaction tiles rather than extra routes through furniture.
        require(cells[npc[0]+npc[1]*w]==384,"Actor overlaps traversable terrain")
        walk={(i%w,i//w) for i,v in enumerate(cells[:w*h]) if v==385}
        branch=connected(walk,dest)
        require(tuple(sec["private_front"]) in branch and
                all(ox<=x<ox+sx and oy<=y<oy+sy for x,y in branch) and
                any((npc[0]+x,npc[1]+y) in branch for x,y in DIRECTIONS),
                "Cannot reach actor or return without crossing a different room: "+role)
        p=event_page(warp=(ACADEMY,*TERMINAL_FRONT))
        seq=transfer_test(f"PaldeaAcademyTravel.on_return?(@event_id, get_character(0), :{ph})",TERMINAL_FRONT,8)+[(0,0,[])]
        p.attrs["@list"]=[command(*v) for v in seq]
        exit_id=actor(rows,exit_,names("Academy return from",ph).encode(),[p])
        kw={"sprite":sprite} if sprite else {}
        p=event_page(script=f"PaldeaAcademyOrientation.on_room(:{ph}, @event_id, get_character(0))",**kw)
        npc_id=actor(rows,npc,names(dialogue).encode(),[p])
        common+=transfer_test(f"@paldea_qa_room == :{ph}",dest,8)
        mounted[role]={"landing":dest,"return":exit_,"return_event":exit_id,"scene":npc_id,
                       "target":npc,"walkable":len(branch),"sprite":sprite,"active":True}
    walk={(i%w,i//w) for i,v in enumerate(cells[:w*h]) if v==385}
    require(TERMINAL_FRONT in connected(walk,LOBBY_SPAWN) and TERMINAL not in walk,
            "Travel desk cannot be reached from original entrance")
    page=event_page(script="nil")
    page.attrs["@list"]=[command(*v) for v in common+[(355,0,[b"@paldea_qa_room = nil"]),(0,0,[])]]
    terminal_id=actor(rows,TERMINAL,names("Academy travel terminal").encode(),[page])
    m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+
                              struct.pack(f"<{len(cells)}H",*cells))
    b=serialize(m,EVENT_CLASSES)
    reopened,_,result=read_cells(b)
    require(reopened==m and len(rows)==13 and
            all(rows[k]==v for k,v in old.attrs["@events"].items()) and
            {i for i,(a,z) in enumerate(zip(original,result)) if a!=z}==effects,
            "Previously mounted Academy content changed")
    shutil.copytree(base,out)
    (out/data).write_bytes(b)
    charts=out/"Graphics/Characters"
    for p in render(charts):
        with Image.open(p) as im:
            require(im.mode=="RGBA" and im.size==(96,128) and im.getbbox(),"Invalid QA sprite")
    for role in mounted.values():
        if role["sprite"]:
            child(out,"Graphics/Characters/"+role["sprite"]+".png")
    rb=child(out,"paldea-opening-starter.rb")
    code=rb.read_text(encoding="utf-8")
    rb.write_text(code+"\n"+"\n".join((SOURCE/p).read_text(encoding="utf-8") for p in
        ["paldea_academy_orientation.rb","paldea_academy_travel.rb"]),encoding="utf-8")
    subprocess.run(["ruby","-c",str(rb)],check=True)
    require(all(f.read_bytes()==(out/"Data"/f.name).read_bytes()
                for f in (base/"Data").iterdir() if "Data/"+f.name!=data),"Unrelated game data changed")
    (out/"academy-travel-receipt.json").write_text(json.dumps({
        "mapid":ACADEMY,"rooms":mounted,"desk":terminal_id,"added_tiles":len(effects),
        "new_mapids":0,"engine_tested":False,"treasure_hunt_activated":False,"campaign_installed":False
    },indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_ACADEMY_TRAVEL_STATIC_OK",ACADEMY,len(effects),"five_reciprocal_rooms")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("base","archive","out"):
        p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args()
    stage(a.base,a.archive,a.out)
