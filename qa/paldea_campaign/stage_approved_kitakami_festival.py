"""Stage an original-order 2D Mask Festival using approved Mossui and Hall sectors."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import shutil
import struct
import subprocess

from PIL import Image,ImageDraw
from compose_approved_opening_transfers import read_cells
from build_johto_events import EVENT_CLASSES,event_page
from mount_approved_cabo_poco_path import ROOT,RubyData
from mount_approved_gym_towns import crop
from mount_approved_player_home import connected
from paldea_cabo_poco import serialize
from stage_approved_blueberry_opening import draw
from stage_approved_cove_descent import actor,samples
from stage_approved_kitakami_signs import PATH,GRASS,route
from stage_approved_opening_art import child,require

TOWN,HALL=8063,8073
SITES={
 TOWN:("exteriores/43-mossui-town/mapa.png",(1,17,5,20),(15,18),PATH|GRASS|{(178,173,160),(211,208,189),(172,175,176)}),
 HALL:("exteriores/47-kitakami-hall/mapa.png",(6,16,8,24),(11,22),PATH|GRASS|
       {(177,163,148),(199,190,170),(223,211,185),(121,109,92),(179,164,138),(172,153,124)}),
}
ACTORS={
  "family":(TOWN,(5,8),(4,8),"Kitakami mask maker at the northwestern home","PaldeaQAMaskMaker"),
  "carmine":(TOWN,(4,10),(3,10),"Carmine outside her Mossui home","trainer_PALDEA_QA_CARMINE"),
  "booth":(HALL,(8,12),(9,12),"Ogre Oustin fruit basket","PaldeaQAKitakamiSign"),
  "red":(HALL,(10,10),(10,11),"Ogre Oustin red balloon","PaldeaQABalloonRed"),
  "green":(HALL,(13,10),(13,11),"Ogre Oustin green balloon","PaldeaQABalloonGreen"),
  "blue":(HALL,(10,15),(10,14),"Ogre Oustin blue balloon","PaldeaQABalloonBlue"),
  "orange":(HALL,(13,13),(13,12),"Ogre Oustin orange balloon","PaldeaQABalloonOrange"),
  "ogerpon":(HALL,(12,18),(12,19),"Masked figure by the festival stairs","PaldeaQAFestivalMask"),
}

def figures(out):
    draw(out,{"PaldeaQAMaskMaker":("#605e57","#b3b1ac","#d9a98e")})
    for suffix,color in {"Red":"#df5257","Green":"#63a04d","Blue":"#548dcd","Orange":"#e6a247"}.items():
        sheet=Image.new("RGBA",(128,128))
        d=ImageDraw.Draw(sheet)
        for y in range(0,128,32):
            for x in range(0,128,32):
                d.ellipse((x+7,y+4,x+24,y+20),fill=color,outline="#332d3f",width=2)
                d.line((x+16,y+21,x+16,y+30),fill="#f0e2d8",width=1)
                d.point((x+12,y+8), fill="#ffffff")
        p=out/"Graphics/Characters"/("PaldeaQABalloon"+suffix+".png")
        require(not p.exists(),"Existing festival balloon would change")
        sheet.save(p)
    sheet=Image.new("RGBA",(128,128))
    d=ImageDraw.Draw(sheet)
    for y in range(0,128,32):
        for x in range(0,128,32):
            d.polygon([(x+5,y+28),(x+9,y+11),(x+16,y+6),(x+23,y+11),(x+27,y+28)],
                      fill="#6c9f47",outline="#344c37")
            d.polygon([(x+8,y+16),(x+16,y+10),(x+24,y+16),(x+21,y+23),(x+11,y+23)],
                      fill="#6eb59f",outline="#346353")
            d.point((x+13,y+17),fill="#182e38")
            d.point((x+19,y+17),fill="#182e38")
    p=out/"Graphics/Characters"/"PaldeaQAFestivalMask.png"
    require(not p.exists(),"Existing mask sprite would change")
    sheet.save(p)

def stage(base,archive,out):
    base,archive=(n.resolve(strict=True) for n in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Fresh QA output required")
    lead=json.loads(child(base,"kitakami-first-den-source.json").read_bytes())
    require(len(lead["events"])==6 and "survey" in lead["events"] and not lead["campaign_installed"],"Den prerequisites absent")
    entries=json.loads(child(archive,"index.json").read_bytes())["maps"]
    solved={}
    maps={}
    for mid,(file,(l,r,t,b),start,palette) in SITES.items():
        m,(w,h),cells=read_cells(child(base,f"Data/Map{mid}.rxdata").read_bytes())
        past=deepcopy(m.attrs["@events"])
        occupied={(e.attrs["@x"],e.attrs["@y"]) for e in past.values()}
        new_actors={xy for mp,xy,*_ in ACTORS.values() if mp==mid}
        goals={stance for mp,_,stance,*_ in ACTORS.values() if mp==mid}
        require(not occupied&new_actors,"New festival actor overlaps an existing scene")
        img,meta=crop(archive,entries,file)
        require((w,h)==tuple(meta["tiles"]) or mid==TOWN and (w,h)==(60,32) and tuple(meta["tiles"])==(30,32),
                "Wrong approved layout")
        img=img.convert("RGB")
        old={(x,y) for y in range(h) for x in range(w) if cells[y*w+x]==385}
        dry={(x,y) for x in range(l,r+1) for y in range(t,b+1)
             if sum(c in palette for c in samples(img,(x,y)))>=26}
        allowed=(old|dry)-occupied-new_actors
        opened=set()
        for p in sorted(goals):
            opened|=route(allowed,start,p,old|opened)
        free=connected((old|opened)-occupied-new_actors,start)
        require(goals<=free and len(opened-old)<=110,"Festival paths not connected")
        require(({(15,16),(16,18),(2,12)} if mid==TOWN else {(13,23),(7,9),(1,3)})<=free,
                "A festival actor blocks a prior story approach")
        for x,y in opened-old:
            i=y*w+x
            require(cells[i]==384 and cells[i+w*h]==cells[i+2*w*h]==0,"Underlying graphics changed")
            cells[i]=385
        m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+struct.pack(f"<{len(cells)}H",*cells))
        maps[mid]=(m,(w,h),cells,past)
        solved[mid]=len(opened-old)
    rows={}
    for key,(mid,pos,stance,title,sprite) in ACTORS.items():
        name="Paldea: "+title+" [QA]"
        p=event_page(sprite=sprite,script=f"PaldeaKitakamiFestival.scene(@event_id,get_character(0),:{key})")
        require(p.attrs["@trigger"]==0 and not p.attrs["@through"],"Invalid street event")
        eid=actor(maps[mid][0].attrs["@events"],pos,name.encode("ascii"),[p])
        rows[key]={"id":eid,"mapid":mid,"stance":stance,"label":name,"coord":pos}
    shutil.copytree(base,out)
    for mid,(m,shape,cells,past) in maps.items():
        raw=serialize(m,EVENT_CLASSES)
        parsed,ds,data=read_cells(raw)
        require(parsed==m and shape==ds and data==cells and all(parsed.attrs["@events"][k]==v
                for k,v in past.items()),"Earlier Kitakami event changed")
        (out/f"Data/Map{mid}.rxdata").write_bytes(raw)
    figures(out)
    lua=child(base,"paldea-opening-starter.rb").read_text(encoding="utf-8")
    require("module PaldeaKitakamiDen\n" in lua and "module PaldeaKitakamiFestival\n" not in lua,"Wrong runtime")
    location="BLUE_PALDEA_KITAKAMI_FESTIVAL={\n"+",\n".join(f'  {k}:[{v["mapid"]},{json.dumps(v["stance"])}.freeze,'
             f'{json.dumps(v["label"])}.freeze].freeze' for k,v in rows.items())+"\n}.freeze\n"
    story=out/"paldea-opening-starter.rb"
    story.write_text(lua+"\n"+location+(ROOT/"qa/paldea_campaign/paldea_kitakami_festival.rb").read_text(encoding="utf-8"),
                     encoding="utf-8")
    subprocess.run(["ruby","-c",str(story)],check=True)
    require(all(p.read_bytes()==(out/"Data"/p.name).read_bytes() for p in (base/"Data").iterdir()
                if p.name not in {f"Map{mid}.rxdata" for mid in maps}),"Unrelated regional map changed")
    (out/"kitakami-festival-source.json").write_text(json.dumps({"events":rows,"signed_dry_opened":solved,
      "four_color_2d_challenge":True,"mask_maker_told_lore":True,"third_board_open":False,
      "campaign_installed":False,"engine_tested":False},indent=2)+"\n",encoding="utf-8")
    print("PALDEA_KITAKAMI_FESTIVAL_STATIC_OK",len(rows),solved)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("base","archive","out"): p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    stage(a.base,a.archive,a.out)
