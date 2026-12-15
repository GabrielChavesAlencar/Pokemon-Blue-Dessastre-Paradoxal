"""Add five approved Academy rooms to the existing Academy ID; leave them sealed."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import struct
import subprocess

from PIL import Image
from compose_approved_opening_transfers import read_cells
from mount_approved_cabo_poco_path import ROOT
from mount_approved_player_home import connected
from mount_approved_treasure_south import pages
from paldea_cabo_poco import RubyData,serialize
from build_johto_events import EVENT_CLASSES,event_page
from stage_approved_cove_descent import actor,samples
from stage_approved_farewell_gate import command
from stage_approved_opening_art import child,require

ACADEMY=8031
CITY=8002
GRID=(108,46)
LIGHT={(242,224,183),(234,216,171),(250,236,200),(232,209,163),(201,151,112),(195,170,118),(178,165,139)}
WARM={(203,192,169),(191,183,164),(229,217,188)}
COOL={(157,175,176),(186,201,198),(214,224,213)}
DORM=LIGHT|{(174,120,92),(196,139,107),(211,168,98)}
# Room rectangles use the Academy's ID; offsets do not change original art or imply a passage.
ROOMS=[
 ("lobby","03-academia-saguao-biblioteca",(40,22),(0,0),None,None),
 ("classroom_1a","04-academia-sala-1a",(28,18),(42,0),(20,25,12,15),LIGHT),
 ("cafeteria","05-academia-cantina",(34,19),(72,0),(10,29,14,16),LIGHT),
 ("staff_room","06-academia-sala-professores",(28,18),(62,24),(8,19,10,12),WARM),
 ("directors_office","07-academia-gabinete-clavell",(32,20),(1,24),(8,23,14,17),COOL),
 ("dorm","08-academia-dormitorio",(25,16),(35,24),(9,21,10,13),DORM),
]
CITY_CAP=(49,24)
CITY_FRONT=(49,25)
LOBBY_POS=(20,19)
LOBBY_CAP=(20,20)
NEMONA=(20,12)

def mask(im,palette,b):
    l,r,t,bottom=b
    c={(x,y) for x in range(l,r+1) for y in range(t,bottom+1)
       if sum(v in palette for v in samples(im,(x,y)))>=27}
    start=(l,bottom)
    require(start in c and connected(c,start)==c and len(c)>=8,"A room floor lacks a dry walk")
    return c,start

def prepare(base,archive,out):
    base,archive=(p.resolve(strict=True) for p in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Use a new QA stage directory")
    receipt=json.loads(child(base,"mesagoza-staircase-receipt.json").read_bytes())
    require(receipt["mapid"]==CITY and not receipt["academy_entry_open"] and not receipt["campaign_installed"],
            "Expected the approved but unlinked stairway")
    reg=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    require([x for x,y in reg.items() if y["id"]==ACADEMY]==["paldea:sv:academy"],"Reserved Academy ownership changed")
    index=json.loads(child(archive,"index.json").read_bytes())["maps"]
    w,h=GRID
    canvas=Image.new("RGBA",(w*32,h*32))
    shapes=[]
    rec={}
    floor=[]
    for role,folder,(sx,sy),(ox,oy),area,palette in ROOMS:
        rel=f"interiores/{folder}/mapa.png"
        m,=[x for x in index if any(f["file"]==rel for f in x["files"])]
        f,=[f for f in m["files"] if f["file"]==rel]
        path=child(archive,rel)
        data=path.read_bytes()
        require(m["status"]=="aprovado-visual" and not m["integrated"] and
                sha256(data).hexdigest()==f["sha256"] and f["tiles"]==[sx,sy],"Wrong approved room art")
        with Image.open(path) as src:
            im=src.convert("RGBA")
        require(im.size==(sx*32,sy*32) and ox+sx<=w and oy+sy<=h,"Out of bounds art")
        bounds=(ox*32,oy*32,(ox+sx)*32,(oy+sy)*32)
        require(all(bounds[2]<=x0 or x1<=bounds[0] or bounds[3]<=y0 or y1<=bounds[1]
                    for (x0,y0,x1,y1),_ in shapes),"New room overwrites an old sector")
        canvas.paste(im,(bounds[0],bounds[1]))
        shapes.append((bounds,im))
        rec[role]={"offset":[ox,oy],"shape":[sx,sy],"sha256":f["sha256"],"active":role=="lobby"}
        if area is not None:
            local,start=mask(im.convert("RGB"),palette,area)
            segment={(x+ox,y+oy) for x,y in local}
            floor.append((segment,(start[0]+ox,start[1]+oy)))
            rec[role]["standing_tiles"]=len(segment)
            rec[role]["private_front"]=[start[0]+ox,start[1]+oy]
    require(all(canvas.crop(box).tobytes()==im.tobytes() for box,im in shapes),"Composite modified approved pixels")
    ia=f"Data/Map{ACADEMY}.rxdata"
    ic=f"Data/Map{CITY}.rxdata"
    a,(aw,ah),a0=read_cells(child(base,ia).read_bytes())
    c,(cw,ch),c0=read_cells(child(base,ic).read_bytes())
    arows,crows=a.attrs["@events"],c.attrs["@events"]
    require((aw,ah)==(40,22) and not arows and not a.attrs["@encounter_list"]
            and (cw,ch)==(100,89) and len(crows)==7,"Unexpected Academy or city event")
    for land,closed,ts,sz,mid in [(CITY_FRONT,CITY_CAP,c0,cw,CITY),(LOBBY_POS,LOBBY_CAP,a0,aw,ACADEMY)]:
        x,y=land;u,v=closed
        require(ts[x+y*sz]==385 and ts[u+v*sz]==384,"Door threshold must stay blocked outside action")
    # Copy every old lobby layer verbatim at (0,0); paint only isolated new floors.
    table=[384]*(w*h)+[0]*(2*w*h)
    for z in range(3):
        for y in range(ah):
            table[(z*h+y)*w:(z*h+y)*w+aw]=a0[(z*ah+y)*aw:(z*ah+y)*aw+aw]
    for sector,start in floor:
        for x,y in sector:
            require(table[x+y*w]==384,"New floor would overwrite lobby")
            table[x+y*w]=385
    walk={(i%w,i//w) for i,v in enumerate(table[:w*h]) if v==385}
    lobby=connected(walk,LOBBY_POS)
    require(NEMONA in lobby and len(lobby)==sum(v==385 for v in a0[:aw*ah]) and
            all(connected(walk,start)==sector for sector,start in floor),
            "One room crosses or opens a different sector")
    a.attrs["@width"],a.attrs["@height"]=w,h
    a.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(table))+
                           struct.pack(f"<{len(table)}H",*table))
    ids=[]
    for rows,mid,cap,dest,arrival,face,label in [
        (crows,CITY,CITY_CAP,ACADEMY,LOBBY_POS,8,"Paldea: front door of the Academy [QA]"),
        (arows,ACADEMY,LOBBY_CAP,CITY,CITY_FRONT,2,"Paldea: return to the Academy stairway [QA]"),
    ]:
        p=event_page(warp=(dest,*arrival))
        seq=[(111,0,[12,b"PaldeaOpeningAcademy.on_door?(@event_id, get_character(0))"]),
             (201,1,[0,dest,*arrival,face,0]),(412,0,[]),(0,0,[])]
        p.attrs["@list"]=[command(*cmd) for cmd in seq]
        ids.append({"mapid":mid,"event":actor(rows,cap,label.encode(),[p]),"cap":cap,"arrival":arrival})
    p=event_page(script="PaldeaOpeningAcademy.on_nemona(@event_id, get_character(0))",sprite="NPC_SV_Nemona")
    nid=actor(arows,NEMONA,b"Paldea: Nemona welcomes you to the Academy [QA]",[p])
    abytes=serialize(a,EVENT_CLASSES);cbytes=serialize(c,EVENT_CLASSES)
    aa,_,actual=read_cells(abytes);cc,_,unchanged=read_cells(cbytes)
    require(aa==a and cc==c and actual==table and unchanged==c0,"Door stage changed city geometry")
    shutil.copytree(base,out)
    (out/ia).write_bytes(abytes)
    (out/ic).write_bytes(cbytes)
    target=out/"Graphics/Pictures"/f"PaldeaApproved{ACADEMY}"
    require(target.is_dir() and all(p.is_file() and re.fullmatch(r"\d{3}\.png",p.name) for p in target.iterdir()),
            "Existing Academy raster pages are not the expected QA bundle")
    shutil.rmtree(target)
    boxes=pages(canvas,target)
    code=out/"raster.rb"
    old=code.read_text(encoding="utf-8")
    header,sep,body=old.partition("}.freeze\n")
    require(bool(sep),"Renderer header missing")
    header,n=re.subn(r"(?m)^8031=>\[[^\n]*\](?=,?\n|$)",f"8031=>"+json.dumps([w,h,boxes]),header)
    require(n==1,"Exactly one Academy renderer entry required")
    code.write_text(header+sep+body,encoding="utf-8")
    require(all(f.read_bytes()==(out/"Data"/f.name).read_bytes() for f in (base/"Data").iterdir()
                if "Data/"+f.name not in [ia,ic]),"Unrelated map or shared data changed")
    bundle=child(out,"paldea-opening-starter.rb")
    bundle.write_text(bundle.read_text(encoding="utf-8")+"\n"+
        (ROOT/"qa/paldea_campaign/paldea_opening_academy.rb").read_text(encoding="utf-8"),encoding="utf-8")
    subprocess.run(["ruby","-c",str(code)],check=True)
    subprocess.run(["ruby","-c",str(bundle)],check=True)
    (out/"academy-entry-receipt.json").write_text(json.dumps({
        "mapid":ACADEMY,"grid":GRID,"rooms":rec,"entry_pair":ids,"nemona":nid,
        "new_art_mounted":5,"new_mapids":0,"treasure_hunt_activated":False,"campaign_installed":False,
        "engine_tested":False
    },indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_ACADEMY_ENTRY_STATIC_OK",ACADEMY,"five_sealed_rooms","lobby_door_gated")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("base","archive","out"):
        p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    prepare(a.base,a.archive,a.out)
