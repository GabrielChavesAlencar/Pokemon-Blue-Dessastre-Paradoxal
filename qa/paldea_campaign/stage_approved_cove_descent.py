"""Stage the approved lower cove, version actor and only the lower cave seam."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess

from PIL import Image
from compose_approved_opening_transfers import read_cells
from mount_approved_cabo_poco_path import ROOT,SPECS
from mount_approved_inlet_grotto import DIGEST,MOUTH_CAP,SPAWN,DRY_WITNESS
from mount_approved_player_home import connected
from paldea_cabo_poco import RubyData,serialize
from build_johto_events import EVENT_CLASSES,event_page,ruby
from stage_approved_opening_art import child,require
from stage_approved_farewell_gate import command
from stage_approved_physical_starters import validate_source

POCO=8028
CAVE=8029
VERSION_PINS={
    "KORAIDON":("33ea01539f8c4baf22e643faa171db75d11daeeb",b"A"),
    "MIRAIDON":("b548de7b6f5c2594b5741a336de069eafe4329d8",b"B"),
}
CLIFF=(19,46)
UPPER=[(21,46),(20,46)]
LAND=(11,58)
ACTOR=(12,58)
RETREAT=(12,59)
SAND={(10,55),(10,56),(11,56),(11,57),(11,58),(11,59)}
MOUTH=(10,54)
COVE_LANDING=(10,55)
CALLS={
    "descend":("Paldea: cliff discovery [QA]","descend?",False),
    "retreat":("Paldea: temporary cove return [QA]","retreat?",False),
    "in":("Paldea: lower mouth to Inlet Grotto [QA]","mouth?",True),
    "out":("Paldea: lower mouth to Poco Path [QA]","mouth?",True),
}
DRAGON=b"Paldea: companion in the lower cove [QA]"
CAVE_DIGEST=DIGEST

def actor(events,xy,name,pages):
    x,y=xy
    require(all((v.attrs["@x"],v.attrs["@y"])!=xy for v in events.values()),"Event collision")
    i=max(events,default=0)+1
    events[i]=ruby("RPG::Event",id=i,name=name,x=x,y=y,pages=pages)
    return i

def transfer(events,xy,key,dest,land,facing):
    title,callback,touch=CALLS[key]
    page=event_page(warp=(dest,*land),touch=touch)
    code=f"PaldeaOpeningCovePath.{callback}(@event_id, get_character(0))".encode()
    sequence=[(111,0,[12,code]),(201,1,[0,dest,*land,facing,0]),(412,0,[]),(0,0,[])]
    page.attrs["@list"]=[command(*cmd) for cmd in sequence]
    require(page.attrs["@trigger"]==(1 if touch else 0) and page.attrs["@through"]==touch,
            "Wrong trigger for threshold")
    i=actor(events,xy,title.encode(),[page])
    return i,sequence

def char_pages():
    pages=[event_page(script="nil")]
    pages[0].attrs["@list"]=[command(0,0,[])]
    pages[0].attrs["@through"]=True
    for species,(_,switch) in VERSION_PINS.items():
        p=event_page(script="PaldeaOpeningCovePath.contact(@event_id, get_character(0))",
                     sprite=f"PaldeaQACove_{species}")
        p.attrs["@graphic"].attrs["@direction"]=4
        p.attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":switch})
        pages.append(p)
    return pages

def samples(im,xy):
    x,y=xy
    return [im.getpixel((32*x+a,32*y+b)) for a in range(6,27,4) for b in range(6,27,4)]

def artcheck(archive):
    spec,=[v for v in SPECS if v[0]==POCO]
    p=child(archive,spec[3])
    require(sha256(p.read_bytes()).hexdigest()==spec[4],"Approved Poco Path PNG changed")
    with Image.open(p) as src:
        im=src.convert("RGB")
    sand=(196,173,136)
    require(all(sum(p==sand for p in samples(im,xy))>=27 for xy in SAND|{ACTOR,RETREAT}),
            "Cove floor is not on approved dry sand")
    require(all(sum(g>r+24 and g>b+24 for r,g,b in samples(im,xy))>=31 for xy in [*UPPER,CLIFF]),
            "Cliff marker crossed a cliff face or sparse floor")
    require(sum(p==(51,57,68) for p in samples(im,MOUTH))>=8,"Wrong side of the Grotto mouth")
    p=child(archive,"cavernas/a01-inlet-grotto/mapa.png")
    require(sha256(p.read_bytes()).hexdigest()==CAVE_DIGEST,"Approved Inlet Grotto PNG changed")

def stage(base,archive,donor,out):
    base,archive,donor=(p.resolve(strict=True) for p in (base,archive,donor))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Expected a fresh QA staging area")
    cur=json.loads(child(base,"poco-capture-receipt.json").read_bytes())
    require(cur["mapid"]==POCO and not cur["engine_tested"] and not cur["campaign_installed"],
            "Expected unpublished physical capture tutorial")
    artcheck(archive)
    writes={}
    proof={}
    for mid,edit in [(POCO,SAND|set(UPPER)|{MOUTH}),(CAVE,{MOUTH_CAP})]:
        path=f"Data/Map{mid}.rxdata"
        raw=child(base,path).read_bytes()
        m,(w,h),cells=read_cells(raw)
        previous,_,vanilla=read_cells(raw)
        rows=m.attrs["@events"]
        require((w,h)==((52,67) if mid==POCO else (48,54)) and len(rows)==(2 if mid==POCO else 0),
                "Unexpected map version or unrelated events")
        for x,y in edit:
            i=x+y*w
            require(cells[i]==384 and cells[i+w*h]==cells[i+2*w*h]==0,"Refusing to replace an authored floor")
            cells[i]=385
        floor={(i%w,i//w) for i,v in enumerate(cells[:w*h]) if v==385}
        queues={}
        if mid==POCO:
            require(CLIFF not in floor and ACTOR not in floor and RETREAT not in floor and
                    set(UPPER)<=connected(floor,(23,65)) and
                    connected(floor,LAND)==SAND|{MOUTH},
                    "The cliff must not have an ordinary walk down or cut the main path")
            queues["descent"]=transfer(rows,CLIFF,"descend",POCO,LAND,8)
            queues["retreat_qa_only"]=transfer(rows,RETREAT,"retreat",POCO,UPPER[-1],6)
            queues["lower_mouth"]=transfer(rows,MOUTH,"in",CAVE,SPAWN,8)
            proof["actor"]=actor(rows,ACTOR,DRAGON,char_pages())
        else:
            require({MOUTH_CAP,SPAWN,DRY_WITNESS}<=connected(floor,SPAWN) and
                    {(x,y) for x,y in floor if x in (0,w-1) or y in (0,h-1)}=={MOUTH_CAP},
                    "The upper cave exit must remain shut")
            queues["lower_return"]=transfer(rows,MOUTH_CAP,"out",POCO,COVE_LANDING,2)
        m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+
                     struct.pack(f"<{len(cells)}H",*cells))
        raw=serialize(m,EVENT_CLASSES)
        rebuilt,_,current=read_cells(raw)
        require(rebuilt==m and all(rows[k]==v for k,v in previous.attrs["@events"].items())
                and {i for i,(old,new) in enumerate(zip(vanilla,current)) if old!=new}=={x+y*w for x,y in edit},
                "Unrelated bytes or event data changed")
        for label,(eid,sequence) in queues.items():
            p=rebuilt.attrs["@events"][eid].attrs["@pages"][0].attrs
            require([(v.attrs["@code"],v.attrs["@indent"],v.attrs["@parameters"]) for v in p["@list"]]==sequence,
                    "Transfer lost the guard")
            proof[label]={"mapid":mid,"event":eid,"transfer":sequence[1][2][1:5]}
        writes[path]=raw
    assets={}
    for species,(pin,_) in VERSION_PINS.items():
        raw,shape=validate_source(donor,species,pin)
        assets[f"Graphics/Characters/PaldeaQACove_{species}.png"]=raw
        proof[species]={"git_blob":pin,"sprite":shape}
    shutil.copytree(base,out)
    for path,raw in writes.items():
        (out/path).write_bytes(raw)
    for path,raw in assets.items():
        require(not (out/path).exists(),"Actor sprite already exists")
        (out/path).write_bytes(raw)
    require(all(f.read_bytes()==(out/"Data"/f.name).read_bytes() for f in (base/"Data").iterdir()
                if "Data/"+f.name not in writes),"Another map or shared data changed")
    script=child(out,"paldea-opening-starter.rb")
    src=ROOT/"qa/paldea_campaign"
    script.write_text(script.read_text(encoding="utf-8")+"\n" +
        "\n".join((src/f).read_text(encoding="utf-8") for f in
                 ["paldea_opening_cove.rb","paldea_opening_cove_path.rb"]),encoding="utf-8")
    subprocess.run(["ruby","-c",str(script)],check=True)
    proof.update({"transfer_requires_tutorial":True,"cave_mouth_requires_sandwich":True,
                  "upper_exit_open":False,"engine_tested":False,"campaign_installed":False})
    (out/"cove-descent-receipt.json").write_text(json.dumps(proof,indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_COVE_DESCENT_STATIC_OK","8028<->8029","upper_exit_sealed")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("base","archive","donor","out"):
        p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args()
    stage(a.base,a.archive,a.donor,a.out)
