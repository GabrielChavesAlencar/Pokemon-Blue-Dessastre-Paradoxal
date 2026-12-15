"""Bind Nemona's real first-battle handler to the approved court in QA."""
import argparse
from hashlib import sha1,sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess

from PIL import Image
from connect_approved_poco_seam import read_cells
from mount_approved_cabo_poco_path import ROOT
from mount_approved_cabo_road import DIGEST
from mount_approved_player_home import connected
from paldea_cabo_poco import RubyData,serialize
from build_johto_events import EVENT_CLASSES,event_page,ruby
from stage_approved_opening_art import child,require

NAME=b"Paldea: Nemona first beach battle [QA]"
POSITIONS=((58,16),(59,16),(60,16))
ACTOR=(61,16)
ASSETS={
 "NPC_SV_Nemona.png":("32ec094f4e4e537c5b30d338d6a68fd6da6f95e7","Graphics/Characters"),
 "PALDEAN_SV_NEMONA.png":("40b3b1401b756c80486992016ddeae3d3b30d6d5","Graphics/Trainers")
}

def stage(base,archive,sprites,out):
    base,archive,sprites=(v.resolve(strict=True) for v in (base,archive,sprites))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Expected isolated staging")
    receipt=json.loads(child(base,"intro-events-receipt.json").read_bytes())
    require(receipt["intro_event_mounted"] and not receipt["poco_path_open"] and
            not receipt["campaign_installed"],"Expected the sealed intro fixture")
    a=child(archive,"exteriores/01-cabo-poco/mapa.png")
    require(sha256(a.read_bytes()).hexdigest()==DIGEST,"Wrong approved court asset")
    with Image.open(a) as src:
        art=src.convert("RGBA")
    require(art.size==(72*32,36*32),"Court raster dimensions changed")
    for x,y in (*POSITIONS,ACTOR):
        pixels=[art.getpixel((x*32+i,y*32+j)) for i in range(6,27,4) for j in range(6,27,4)]
        require(all(alpha==255 for r,g,b,alpha in pixels) and
              any((b>=188 and g>=136) or (r>=210 and g>=170) for r,g,b,a in pixels),
              "Court position does not match its painted surface")
    path="Data/Map8000.rxdata"
    raw=child(base,path).read_bytes()
    m,(w,h),cells=read_cells(raw)
    before=list(cells)
    ev=m.attrs["@events"]
    require((w,h)==(72,36) and len(ev)==5 and all(v.attrs["@name"]!=NAME for v in ev.values()),
             "Unexpected battle or unrelated Cabo Poco events")
    for x,y in POSITIONS:
        i=x+y*w
        require(cells[i]==384 and not cells[i+w*h] and not cells[i+2*w*h],"Court approach already occupied")
        cells[i]=385
    x,y=ACTOR
    require(cells[x+y*w]==384 and all((v.attrs["@x"],v.attrs["@y"])!=(x,y) for v in ev.values()),
            "Nemona would block another event")
    walk={(i%w,i//w) for i,v in enumerate(cells[:w*h]) if v==385}
    require(set(POSITIONS)<=connected(walk,(57,16)) and (32,0) not in walk,"Wanted a closed story exit")
    id=max(ev)+1
    pg=event_page(script="PaldeaOpeningBeachBattle.on_interact(@event_id, get_character(0))",sprite="NPC_SV_Nemona")
    pg.attrs["@graphic"].attrs["@direction"]=4
    ev[id]=ruby("RPG::Event",id=id,name=NAME,x=x,y=y,pages=[pg])
    m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+
             struct.pack(f"<{len(cells)}H",*cells))
    b=serialize(m,EVENT_CLASSES)
    z,_,after=read_cells(b)
    same,_,_=read_cells(raw)
    require(z==m and {i for i,(a,c) in enumerate(zip(before,after)) if a!=c}==
            {x+y*w for x,y in POSITIONS} and all(ev[k]==v for k,v in same.attrs["@events"].items()),
            "Court edits changed old geometry or actors")
    shutil.copytree(base,out)
    (out/path).write_bytes(b)
    for name,(pin,sub) in ASSETS.items():
        f=child(sprites,name)
        payload=f.read_bytes()
        require(sha1(f"blob {len(payload)}\0".encode()+payload).hexdigest()==pin,"Wrong Nemona sprite")
        with Image.open(f) as img:
            if sub.endswith("Characters"):
                require(img.width%4==img.height%4==0,"Invalid Nemona character sheet")
            img.verify()
        target=out/sub/name
        target.parent.mkdir(parents=True,exist_ok=True)
        require(not target.exists(),"Nemona sprite collides with earlier QA")
        target.write_bytes(payload)
    target=out/"paldea-opening-starter.rb"
    extra=(ROOT/"qa/paldea_campaign/paldea_opening_beach_battle.rb").read_text(encoding="utf-8")
    target.write_text(target.read_text(encoding="utf-8")+"\n"+extra,encoding="utf-8")
    subprocess.run(["ruby","-c",str(target)],check=True)
    (out/"nemona-beach-receipt.json").write_text(json.dumps({
        "mapid":8000,"event":id,"beach_actor":ACTOR,"actor_approach":POSITIONS[-1],
        "poco_path_open":False,"battle_count":1,"engine_tested":False,"campaign_activated":False},
        indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_NEMONA_BEACH_STATIC_OK",8000,id)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("base","archive","sprites","out"):
        p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args()
    stage(a.base,a.archive,a.sprites,a.out)
