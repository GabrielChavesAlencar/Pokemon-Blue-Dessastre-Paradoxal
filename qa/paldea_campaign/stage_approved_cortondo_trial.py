"""Bind a guarded Cortondo reception and physical olive trial on approved QA terrain."""
import argparse
import json
from pathlib import Path
import shutil
import struct
import subprocess

from PIL import Image,ImageDraw
from build_johto_events import EVENT_CLASSES,event_page
from compose_approved_opening_transfers import read_cells
from mount_approved_cabo_poco_path import ROOT
from mount_approved_cortondo_court import MID,START,GOAL,push_witness
from mount_approved_gym_towns import crop,RECEPTION
from mount_approved_player_home import connected
from paldea_cabo_poco import RubyData,serialize
from stage_approved_cove_descent import actor,samples
from stage_approved_farewell_gate import command
from stage_approved_opening_art import child,require

RECEPTION_PATH={(17,y) for y in range(8,18)}|{(15,17),(16,17)}
RECEPTION_PALETTE=RECEPTION[1]|{(124,138,130),(200,210,197),(201,207,189),(133,145,140)}
RECEPTION_FRONT=(90,19)
CITY_FRONT=(40,25)
COURT_FRONT=(47,14)
FIELD_FRONT=(47,16)
OLIVE_COLORS={(110,157,75),(85,120,64)}

def render(out,exterior):
    chars=out/"Graphics"/"Characters"
    room=out/"Graphics"/"Pictures"
    frame=Image.new("RGBA",(48,48))
    patch=Image.new("RGBA",(64,64))
    origin=(40*32,13*32)
    olive_pixels=[]
    for y in range(64):
        for x in range(64):
            rgba=exterior.getpixel((origin[0]+x,origin[1]+y))
            if rgba[:3] in OLIVE_COLORS:
                patch.putpixel((x,y),(199,191,121,255))
                olive_pixels.append((x,y,rgba))
    require(len(olive_pixels)==1228,"Approved olive silhouette changed")
    a=min(x for x,y,c in olive_pixels)
    b=min(y for x,y,c in olive_pixels)
    for x,y,c in olive_pixels:
        frame.putpixel((x-a+1,y-b+12),c)
    patch.save(room/"PaldeaQACortondoOliveMask.png")
    def sheet(image,filename):
        w,h=image.size
        sheet=Image.new("RGBA",(w*4,h*4))
        for row in range(4):
            for col in range(4): sheet.paste(image,(col*w,row*h))
        sheet.save(chars/(filename+".png"))
    sheet(frame,"PaldeaQACortondoOlive")
    basket=Image.new("RGBA",(32,32))
    d=ImageDraw.Draw(basket)
    d.rounded_rectangle((4,12,27,29),3,fill="#946345",outline="#563c37",width=2)
    d.ellipse((4,10,27,20),fill="#68483d",outline="#d9a474",width=2)
    d.line((7,22,24,22),fill="#d39a65",width=2)
    d.line((8,26,23,26),fill="#d39a65",width=2)
    sheet(basket,"PaldeaQACortondoBasket")
    staff=Image.new("RGBA",(24,32))
    d=ImageDraw.Draw(staff)
    d.rounded_rectangle((5,13,18,26),3,fill="#445a73",outline="#303441",width=2)
    d.ellipse((6,2,17,15),fill="#d0976c",outline="#54423b")
    d.rectangle((7,3,16,6),fill="#573e3e")
    d.point((10,9),fill="#332e36")
    d.point((14,9),fill="#332e36")
    d.rectangle((8,26,10,30),fill="#343542")
    d.rectangle((13,26,15,30),fill="#343542")
    d.rectangle((10,17,15,19),fill="#d9ba70")
    sheet(staff,"PaldeaQACortondoStaff")

def warp(*args):
    # Each branch binds a single owner/coordinate guard to an engine transfer.
    p=event_page(warp=(MID,*args[0][1]))
    guard,to,direction=args[0]
    seq=[(111,0,[12,guard.encode()]),(201,1,[0,MID,*to,direction,0])]
    if len(args)==2:
        guard,to,direction=args[1]
        seq.extend([(411,0,[]),(111,1,[12,guard.encode()]),(201,2,[0,MID,*to,direction,0]),(412,1,[])])
    seq.extend([(412,0,[]),(0,0,[])])
    p.attrs["@list"]=[command(*q) for q in seq]
    return p

def stage(base,archive,out):
    base,archive=(p.resolve(strict=True) for p in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Use fresh QA output")
    prior=json.loads(child(base,"cortondo-olive-court-receipt.json").read_bytes())
    require(prior["mapid"]==MID and prior["reviewed_floor"]==90 and not prior["door_open"] and
            not prior["campaign_installed"],"Cortondo geometry receipt changed")
    index=json.loads(child(archive,"index.json").read_bytes())["maps"]
    exterior,meta=crop(archive,index,"exteriores/04-cortondo/mapa.png")
    reception,_=crop(archive,index,"interiores/09-paldea-09-recepcao-cortondo/mapa.png")
    require(meta["sha256"]==prior["art_sha256"],"Approved Cortondo exterior changed")
    picture=reception.convert("RGB")
    file=f"Data/Map{MID}.rxdata"
    original=child(base,file).read_bytes()
    m,(w,h),cells=read_cells(original)
    require((w,h)==(110,50) and not m.attrs["@events"] and not m.attrs["@encounter_list"],
            "Expected the single-owner isolated trial map")
    old=list(cells)
    rows=m.attrs["@events"]
    floor={(i%w,i//w) for i,v in enumerate(cells[:w*h]) if v==385}
    changes=set()
    for x,y in sorted(RECEPTION_PATH):
        require(sum(c in RECEPTION_PALETTE for c in samples(picture,(x,y)))>=34,
                "Reception route would enter an obstacle")
        uid=(x+75,y+2)
        if uid in floor: continue
        i=uid[0]+uid[1]*w
        require(cells[i]==384 and cells[i+w*h]==cells[i+2*w*h]==0,"Would overwrite authored reception")
        changes.add(i)
        cells[i]=385
        floor.add(uid)
    desk=(92,9)
    front=(92,10)
    court=connected(floor,COURT_FRONT)
    hall=connected(floor,RECEPTION_FRONT)
    city=connected(floor,CITY_FRONT)
    require(len(court)==90 and CITY_FRONT not in court and RECEPTION_FRONT not in city and
            len(push_witness(court))==len(prior["push_witness"]) and front in hall and FIELD_FRONT in city and desk not in floor,
            "Native trial would bypass doors or the proven route")
    E="PaldeaCortondoTrial"
    add=lambda pos,name,page: actor(rows,pos,("Paldea: Cortondo "+name+" [QA]").encode(),[page])
    ids={}
    ids["entrance"]=add((40,24),"reception entrance",warp(
       (f"{E}.door?(@event_id,get_character(0),:inside)",RECEPTION_FRONT,8)))
    ids["exit"]=add((90,20),"reception exit",warp(
       (f"{E}.door?(@event_id,get_character(0),:outside)",CITY_FRONT,2)))
    ids["desk"]=add(desk,"registration",event_page(script=E+".desk(@event_id,get_character(0))",sprite="PaldeaQACortondoStaff"))
    ids["attendant"]=add((47,15),"course attendant",warp(
       (f"{E}.field(@event_id,get_character(0),:inside)",COURT_FRONT,8),
       (f"{E}.field(@event_id,get_character(0),:outside)",FIELD_FRONT,2)))
    ids["olive"]=add(START,"movable olive",event_page(script=E+".push(@event_id,get_character(0))",sprite="PaldeaQACortondoOlive"))
    marker=event_page(script="nil",sprite="PaldeaQACortondoBasket")
    marker.attrs["@list"]=[command(0,0,[])]
    marker.attrs["@through"]=True
    marker.attrs["@trigger"]=1 # inert touch page; no action event competes with the olive
    ids["goal"]=add(GOAL,"goal basket",marker)
    m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+struct.pack(f"<{len(cells)}H",*cells))
    raw=serialize(m,EVENT_CLASSES)
    after,_,result=read_cells(raw)
    require(after==m and set(rows)==set(ids.values()) and
            {i for i,(x,y) in enumerate(zip(old,result)) if x!=y}==changes and
            all(not rows[i].attrs["@pages"][0].attrs["@through"] for k,i in ids.items() if k!="goal"),
            "Cortondo event or terrain serialization changed")
    shutil.copytree(base,out)
    (out/file).write_bytes(raw)
    render(out,exterior)
    rb=child(out,"paldea-opening-starter.rb")
    src=ROOT/"qa/paldea_campaign"
    rb.write_text(rb.read_text(encoding="utf-8")+"\n"+"\n".join(
        (src/n).read_text(encoding="utf-8") for n in ("paldea_cortondo_olive.rb","paldea_cortondo_trial.rb")),encoding="utf-8")
    subprocess.run(["ruby","-c",str(rb)],check=True)
    require(all(f.read_bytes()==(out/"Data"/f.name).read_bytes() for f in (base/"Data").iterdir()
                if "Data/"+f.name!=file),"Unrelated game data changed")
    (out/"cortondo-trial-receipt.json").write_text(json.dumps({"mapid":MID,"events":ids,"start":START,"goal":GOAL,
        "reception":RECEPTION_FRONT,"programmed":"reception and olive trial","badge_enabled":False,
        "engine_tested":False,"campaign_installed":False},indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_CORTONDO_TRIAL_STATIC_OK",MID,len(ids),"no_badge")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("base","archive","out"):
        p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args()
    stage(a.base,a.archive,a.out)
