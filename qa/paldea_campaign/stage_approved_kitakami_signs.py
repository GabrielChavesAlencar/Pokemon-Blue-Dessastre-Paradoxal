"""Bind Mossui's Kieran and both first signboards to approved, pixel-aligned trails."""
import argparse
from copy import deepcopy
import heapq
import json
from pathlib import Path
import shutil
import struct
import subprocess

from PIL import Image, ImageDraw
from compose_approved_opening_transfers import read_cells
from build_johto_events import EVENT_CLASSES, event_page
from mount_approved_cabo_poco_path import ROOT, RubyData
from mount_approved_gym_towns import crop
from mount_approved_player_home import connected
from paldea_cabo_poco import serialize
from stage_approved_cove_descent import actor, samples
from stage_approved_farewell_gate import command
from stage_approved_opening_art import child, require

TOWN, APPLE, PLAZA, ROAD, HALL=8063,8065,8075,8074,8073
DIRS=((1,0),(-1,0),(0,-1),(0,1))
PATH={(201,184,135),(194,176,122)}
GRASS={(152,180,105),(147,154,98),(152,172,100),(166,180,109),(151,175,114),(174,193,126),(151,173,96)}
TALL={(56,144,48),(160,224,192),(112,200,160),(56,88,16)}
SITES={
    TOWN:("mossui_town","43-mossui-town",(0,26,11,19),(15,18),PATH|GRASS|
          {(178,173,160),(211,208,189),(172,175,176)},20),
    APPLE:("apple_hills","44-apple-hills",(6,45,8,33),(16,22),PATH|GRASS|TALL|
           {(179,161,138),(163,167,160)},28),
    PLAZA:("loyalty_plaza","45-loyalty-plaza",(4,17,6,14),(5,7),PATH|
           {(163,167,160),(179,161,138),(199,190,170),(172,153,124),(179,164,138),(179,183,176),
            (223,211,185),(121,109,92),(96,110,112),(131,144,147),(153,166,169)},23),
    ROAD:("revelers_road","46-revelers-road",(9,37,15,45),(30,17),PATH|GRASS|
          {(172,175,176)},23),
    HALL:("kitakami_hall","47-kitakami-hall",(4,18,6,24),(11,22),PATH|GRASS|
          {(199,190,170),(177,163,148),(223,211,185),(121,109,92)},24),
}
# Offsets validated by matching interior pixel samples in the original art.
# The survey never opens a new unproven world edge.
ALIGNED=((APPLE,TOWN,42,2,.95),(APPLE,PLAZA,8,0,.97),(ROAD,TOWN,-15,28,.94),(ROAD,HALL,18,-5,.96))
EVENTS={
    "kieran":(TOWN,(16,17),(16,18),"Kieran at the Mossui Community Center",None),
    "mossui_apple":(TOWN,(1,12),(2,12),"Mossui path toward Apple Hills",(APPLE,44,14,4)),
    "apple_mossui":(APPLE,(45,14),(44,14),"Apple Hills path toward Mossui",(TOWN,2,12,6)),
    "apple_plaza":(APPLE,(22,10),(22,11),"Apple Hills path toward Loyalty Plaza",(PLAZA,14,11,8)),
    "plaza_apple":(PLAZA,(14,12),(14,11),"Loyalty Plaza path toward Apple Hills",(APPLE,22,11,2)),
    "loyalty_sign":(PLAZA,(12,9),(13,9),"First sign: Loyalty Plaza",None),
    "mossui_reveler":(TOWN,(26,16),(25,16),"Mossui bridge toward Reveler's Road",(ROAD,10,44,6)),
    "reveler_mossui":(ROAD,(9,44),(10,44),"Reveler's Road bridge toward Mossui",(TOWN,25,16,4)),
    "reveler_hall":(ROAD,(31,17),(31,18),"Reveler's Road path toward Kitakami Hall",(HALL,13,23,8)),
    "hall_reveler":(HALL,(13,24),(13,23),"Kitakami Hall path toward Reveler's Road",(ROAD,31,18,2)),
    "hall_sign":(HALL,(7,8),(7,9),"Second sign: Kitakami Hall",None),
}
KIERAN_RUNTIME=b"PaldeaMossuiRuntime.on_kieran(@event_id,get_character(0))"

def route(palette,start,finish,preferred):
    require(start in palette and finish in palette,"Unverified path anchor")
    best={start:0}
    trail={start:None}
    queue=[(0,start)]
    while queue:
        cost,here=heapq.heappop(queue)
        if cost!=best[here]:
            continue
        if here==finish:
            cells=[]
            while here is not None:
                cells.append(here)
                here=trail[here]
            return set(cells)
        for dx,dy in DIRS:
            new=(here[0]+dx,here[1]+dy)
            c=cost+(1 if new in preferred else 4)
            if new in palette and c<best.get(new,10**9):
                best[new]=c
                trail[new]=here
                heapq.heappush(queue,(c,new))
    raise RuntimeError(f"No contiguous signed fieldwork trail from {start} to {finish}")

def aligned(images):
    result=[]
    for big,small,dx,dy,ratio in ALIGNED:
        major,minor=images[big],images[small]
        pts=[(x,y) for x in range(13,minor.width,32) for y in range(19,minor.height,32)
             if 0<=x+32*dx<major.width and 0<=y+32*dy<major.height]
        count=sum(major.getpixel((x+32*dx,y+32*dy))==minor.getpixel((x,y)) for x,y in pts)
        require(len(pts)>=300 and count/len(pts)>=ratio,"The approved regional inset no longer matches")
        result.append([big,small,[dx,dy],count,len(pts)])
    return result

def stage(base,archive,out):
    base,archive=(p.resolve(strict=True) for p in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Use fresh isolated QA output")
    market=json.loads(child(base,"mossui-study-source.json").read_bytes())
    require(market["rest_added"] and market["roto_stick_added"] and not market["campaign_installed"],
            "Mossui accommodation and equipment required")
    exteriors=json.loads(child(base,"kitakami-exteriors-terrain-receipt.json").read_bytes())
    require(exteriors["new_approved_arts_mounted"]==10 and exteriors["portals"]==0 and
            not exteriors["campaign_installed"],"All approved Kitakami landmarks must be sealed upstream")
    owners=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    entries=json.loads(child(archive,"index.json").read_bytes())["maps"]
    maps,art,controllers={},{},{}
    for mid,(owner,source,*_) in SITES.items():
        require([k for k,v in owners.items() if v["id"]==mid]==[f"paldea:sv:{owner}"],
                "Central owner mismatch for "+str(mid))
        native,shape,cells=read_cells(child(base,f"Data/Map{mid}.rxdata").read_bytes())
        img,index=crop(archive,entries,f"exteriores/{source}/mapa.png")
        approved_dimensions=tuple(index["tiles"])
        require(shape==approved_dimensions or mid==TOWN and shape==(60,32) and approved_dimensions==(30,32),
                "Approved map size or merged lobby changed")
        maps[mid]=(native,deepcopy(native),shape,cells)
        art[mid]=img.convert("RGB")
    survey=aligned(art)
    for mid,(m,_,(w,h),cells) in maps.items():
        *_, (l,r,t,b),start,palette,threshold=SITES[mid]
        old={(i%w,i//w) for i,v in enumerate(cells[:w*h]) if v==385}
        roots={stance for eid,(mp,_,stance,_,_) in EVENTS.items() if mp==mid}
        blocks={pos for mp,pos,*_ in EVENTS.values() if mp==mid}
        blocks|={(e.attrs["@x"],e.attrs["@y"]) for e in m.attrs["@events"].values()}
        allowed={(x,y) for x in range(l,r+1) for y in range(t,b+1)
                 if sum(v in palette for v in samples(art[mid],(x,y)))>=threshold}
        preferred={p for p in allowed if sum(v in PATH for v in samples(art[mid],p))>=20}
        available=(allowed|old)-blocks
        opened=set()
        for p in sorted(roots):
            opened|=route(available,start,p,preferred|old)
        for x,y in opened-old:
            i=y*w+x
            require(cells[i]==384 and cells[i+w*h]==cells[i+2*w*h]==0,"An existing plane would change")
            cells[i]=385
        floor=old|opened
        require(roots<=connected(floor-blocks,start) and len(opened-old)<=100,
                "A new event would block an existing physical corridor")
        m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+struct.pack(f"<{len(cells)}H",*cells))
        controllers[mid]={"free":floor-blocks,"added":len(opened-old)}
    names={}
    receipt={}
    for kind,(mid,at,stance,label,landing) in EVENTS.items():
        identity=f"Paldea: {label} [QA]"
        events=maps[mid][0].attrs["@events"]
        matches=[(i,e) for i,e in events.items() if (e.attrs["@x"],e.attrs["@y"])==at]
        require(abs(at[0]-stance[0])+abs(at[1]-stance[1])==1,"Changed event position")
        if kind=="kieran":
            require(len(matches)==1 and matches[0][1].attrs["@name"]==identity.encode("ascii"),"Wrong Kieran owner")
            eid,e=matches[0]
            p,=e.attrs["@pages"]
            ask,done=p.attrs["@list"]
            require(p.attrs["@trigger"]==0 and ask.attrs["@code"]==355 and
                    ask.attrs["@parameters"]==[KIERAN_RUNTIME] and done.attrs["@code"]==0,
                    "Kieran already redirects to a different scene")
            ask.attrs["@parameters"]=[b"PaldeaKitakamiSigns.on_kieran(@event_id,get_character(0))"]
        elif landing:
            require(not matches,"A new junction would overwrite an event")
            dest,x,y,face=landing
            require((x,y) in controllers[dest]["free"],"Transfer landing is obstructed")
            p=event_page(warp=(dest,x,y))
            guard=f"PaldeaKitakamiSigns.on_transfer?(@event_id,get_character(0),:{kind})"
            p.attrs["@list"]=[command(*row) for row in [
                (111,0,[12,guard.encode("ascii")]),(201,1,[0,dest,x,y,face,0]),(412,0,[]),(0,0,[])]]
            eid=actor(events,at,identity.encode("ascii"),[p])
        else:
            require(not matches,"A new sign would overwrite an event")
            p=event_page(sprite="PaldeaQAKitakamiSign" if kind=="hall_sign" else "",
                         script=f"PaldeaKitakamiSigns.on_sign(@event_id,get_character(0),:{kind})")
            eid=actor(events,at,identity.encode("ascii"),[p])
        names[kind]=(mid,stance,identity)
        receipt[kind]={"mapid":mid,"id":eid,"stance":stance,"at":at,"landing":landing}
    shutil.copytree(base,out)
    for mid,(m,prior,shape,cells) in maps.items():
        raw=serialize(m,EVENT_CLASSES)
        actual,actual_shape,compiled=read_cells(raw)
        ignore={receipt["kieran"]["id"]} if mid==TOWN else set()
        require(actual==m and shape==actual_shape and compiled==cells and all(actual.attrs["@events"][key]==event
                for key,event in prior.attrs["@events"].items() if key not in ignore),"Previously bound data changed")
        (out/f"Data/Map{mid}.rxdata").write_bytes(raw)
    chars=out/"Graphics/Characters"
    source=child(base,"Graphics/Characters/PaldeaQAKieran.png")
    dest=out/"Graphics/Trainers/PALDEA_QA_KIERAN.png"
    dest.parent.mkdir(parents=True,exist_ok=True)
    require(not dest.exists(),"Kieran trainer art already exists")
    with Image.open(source) as image:
        require(image.size==(112,144),"Kieran QA sprite dimensions changed")
        image.crop((0,0,28,36)).resize((112,144),Image.Resampling.NEAREST).save(dest)
    board=chars/"PaldeaQAKitakamiSign.png"
    require(not board.exists(),"A different sign sprite is already installed")
    panel=Image.new("RGBA",(128,128))
    for y in range(0,128,32):
        for x in range(0,128,32):
            d=ImageDraw.Draw(panel)
            d.rectangle((x+13,y+15,x+18,y+29),fill="#6f5d4f")
            d.rectangle((x+5,y+8,x+26,y+17),fill="#405760",outline="#aab8b8")
            d.line((x+9,y+12,x+22,y+12),fill="#b2c4c2",width=2)
    panel.save(board)
    runtime=child(out,"paldea-opening-starter.rb")
    before=runtime.read_text(encoding="utf-8")
    require("module PaldeaMossuiStudy\n" in before and "module PaldeaKitakamiSigns\n" not in before,
            "Unexpected fieldwork runtime input")
    table="BLUE_PALDEA_KITAKAMI_SIGNS={\n"+",\n".join(
        f"  {key}:[{mid},[{xy[0]},{xy[1]}].freeze,{json.dumps(label)}.freeze].freeze"
        for key,(mid,xy,label) in names.items())+"\n}.freeze\n"
    extra=(ROOT/"qa/paldea_campaign/paldea_kitakami_signs.rb").read_text(encoding="utf-8")
    runtime.write_text(before+"\n"+table+extra,encoding="utf-8")
    subprocess.run(["ruby","-c",str(runtime)],check=True)
    changed={f"Map{mid}.rxdata" for mid in maps}
    require(all(f.read_bytes()==(out/"Data"/f.name).read_bytes() for f in (base/"Data").iterdir()
                if f.name not in changed),"Unrelated campaign data changed")
    (out/"kitakami-signs-source.json").write_text(json.dumps({
        "signed_alignment_samples":survey,"events":receipt,"maps":sorted(maps),
        "marked_walk_tiles":{str(k):v["added"] for k,v in controllers.items()},
        "board_count":2,"third_board_unlocked":False,"engine_tested":False,"campaign_installed":False,
    },indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_KITAKAMI_FIRST_SIGNS_STATIC_OK",len(receipt),"no festival or ending")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("base","archive","out"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    stage(a.base,a.archive,a.out)
