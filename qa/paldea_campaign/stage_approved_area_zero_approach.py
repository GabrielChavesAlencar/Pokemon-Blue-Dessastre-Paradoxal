"""Stage the signed Medali → West Three → Zero Gate route.

Only three exact owned maps can be altered. Inputs may be taken from separate
QA branches because no complete Tilesets or MapInfos table is copied here.
"""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

from PIL import Image
from connect_approved_poco_seam import read_cells
from mount_approved_cabo_poco_path import ROOT, serialize
from mount_approved_player_home import connected
from build_johto_events import EVENT_CLASSES, event_page, ruby
from paldea_cabo_poco import RubyData
from stage_approved_area_zero_stations import command, step
from stage_approved_opening_art import child,require
from struct import pack

OWNERS={8009:"medali",8020:"province_09",8050:"zero_gate"}
ARTS={
    8009:("exteriores/09-medali/mapa.png","62225d355078291f65c1bdfa2fb2af516a7191d1a453406427692b80b3eaef76"),
    8020:("exteriores/24-paldea-west-area-3/mapa.png","5ea6d444d121c98de39c84bd3f592006dcf6d65297ed75fe505be4f874ee5929"),
}
MEDALI = {(26,55),(26,56),(25,56),(25,57)}
WEST_PALETTE = {(198,171,114),(145,125,88),(181,155,104)}
TOWN_PALETTE = {(201,173,129),(226,214,178),(236,222,161)}
WEST_AREA = (40,47,32,43)
TRANSITS = [
    (8009,(25,57),"Medali south road",8020,(42,33),6,False),
    (8020,(41,33),"West Three to Medali",8009,(25,56),8,False),
    (8020,(45,43),"West Three to Zero Gate",8050,(23,23),6,True),
    (8050,None,"Zero Gate to West Three",8020,(45,42),8,False)
]

def samples(im,point,palette):
    x,y=point
    return sum(im.getpixel((x*32+i,y*32+j)) in palette for i in range(6,27,4) for j in range(6,27,4))

def stage(base,archive,pins_file,out):
    base,archive=(p.resolve(strict=True) for p in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Expected a distinct QA output")
    pins=json.loads(pins_file.read_bytes())
    require(set(pins)=={f"Data/Map{mid}.rxdata" for mid in OWNERS},"Exact native input pins required")
    registry=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    owners={m:"paldea:sv:"+k for m,k in OWNERS.items()}
    require(all([k for k,v in registry.items() if v["id"]==mid]==[owner] and registry[owner]["owner"]=="paldea"
                for mid,owner in owners.items()),"Existing native route ownership changed")
    assets={}
    for mid,(rel,pin) in ARTS.items():
        art=child(archive,rel).read_bytes()
        require(sha256(art).hexdigest()==pin,"Approved overworld road art changed")
        with Image.open(BytesIO(art)) as im:
            assets[mid]=im.convert("RGB")
    require(all(samples(assets[8009],p,TOWN_PALETTE)>=34 for p in MEDALI|{(27,55)}),
            "Medali exit is not signed town road")
    minx,maxx,miny,maxy=WEST_AREA
    west={(x,y) for x in range(minx,maxx+1) for y in range(miny,maxy+1)
          if samples(assets[8020],(x,y),WEST_PALETTE)>=25}
    west=connected(west,(42,33))
    require(len(west)==16 and {(41,33),(45,42),(45,43)}<=west,
            "Zero Gate path is not on the approved dry road")
    plans={}
    for mid in OWNERS:
        rel=f"Data/Map{mid}.rxdata"
        raw=child(base,rel).read_bytes()
        require(sha256(raw).hexdigest()==pins[rel],"Native input changed: "+rel)
        obj,(w,h),cells=read_cells(raw)
        floor={(i%w,i//w) for i,item in enumerate(cells[:w*h]) if item==385}
        plans[mid]={"raw":raw,"obj":obj,"w":w,"h":h,"cells":cells,"floor":floor,"add":set(),"events":[]}
    require((27,55) in plans[8009]["floor"],"Medali southern entrance not physically reachable")
    require((54,30) in plans[8020]["floor"] and west.isdisjoint(plans[8020]["floor"]),
            "West Three has a conflicting prior gate corridor")
    require((23,23) in plans[8050]["floor"] and
            any(e.attrs["@name"]==b"Paldea: Area Zero entry [QA]" for e in plans[8050]["obj"].attrs["@events"].values()),
            "Zero Gate stations are not staged on the approved landing")
    outer_used={(e.attrs["@x"],e.attrs["@y"]) for e in plans[8050]["obj"].attrs["@events"].values()}
    exit_pos=next((p for p in ((24,23),(23,24),(22,23),(23,22))
                   if p in plans[8050]["floor"] and p not in outer_used),None)
    require(exit_pos is not None,"No dry physical return beside the Zero Gate exterior landing")
    transits=[(mid,where or exit_pos,name,to,land,face,guard) for mid,where,name,to,land,face,guard in TRANSITS]
    plans[8009]["add"]=MEDALI-plans[8009]["floor"]
    plans[8020]["add"]=west
    for mid,info in plans.items():
        w,h,cells=info["w"],info["h"],info["cells"]
        taken={(e.attrs["@x"],e.attrs["@y"]) for e in info["obj"].attrs["@events"].values()}
        for x,y in info["add"]:
            require(0<=x<w and 0<=y<h and (x,y) not in taken,"Road would overwrite an event")
            i=y*w+x
            require(cells[i]==384 and cells[i+w*h]==cells[i+2*w*h]==0,
                    "Approved road would change a non-ground layer")
            cells[i]=385
        info["floor"]|=info["add"]
        data=pack("<5I",3,w,h,3,len(cells))+pack(f"<{len(cells)}H",*cells)
        info["obj"].attrs["@data"]=RubyData("Table",data)
    for mid,where,name,to,land,face,guard in transits:
        src,dest=plans[mid],plans[to]
        require(where in src["floor"] and land in dest["floor"],"No signed floor for route endpoint")
        require(not any(other[0]==to and other[1]==land for other in transits),
                "Destination would instantly fire the reciprocal transfer")
        for info,xy in ((src,where),(dest,land)):
            require(all((e.attrs["@x"],e.attrs["@y"])!=xy for e in info["obj"].attrs["@events"].values()),
                    "Route would overwrite or land on an existing event")
        x,y=where
        events=src["obj"].attrs["@events"]
        eid=max(events,default=0)+1
        # The exterior landing has only one dry neighboring tile. Its
        # return must be explicit action, never a touch loop on this choke.
        touch=mid!=8050
        page=event_page(warp=(to,*land),touch=touch)
        page.attrs["@through"]=True
        actions=[command(201,0,[0,to,*land,face,0]),command(0,0,[])]
        if guard:
            condition=f"PaldeaAreaZeroApproach.threshold?(@event_id,get_character(0),{x},{y})"
            actions=[command(111,0,[12,condition.encode()]),command(201,1,[0,to,*land,face,0]),
                     command(412,0,[]),command(0,0,[])]
        page.attrs["@list"]=actions
        require(page.attrs["@trigger"]==(1 if touch else 0) and page.attrs["@through"],"Unexpected route page")
        events[eid]=ruby("RPG::Event",id=eid,name=f"Paldea: {name} [QA]".encode(),x=x,y=y,pages=[page])
        src["events"].append({"id":eid,"at":where,"dest":[to,*land],"gated":guard})
    runtime=Path(__file__).with_name("paldea_area_zero_approach.rb").read_bytes()
    outputs={"area-zero-approach-runtime.rb":runtime}
    for mid,info in plans.items():
        result=serialize(info["obj"],EVENT_CLASSES)
        check,_,cells=read_cells(result)
        old,_,old_cells=read_cells(info["raw"])
        observed={(i%info["w"],i//info["w"]) for i,(a,b) in enumerate(zip(cells,old_cells)) if a!=b}
        require(check==info["obj"] and observed==info["add"] and
                all(check.attrs["@events"][i]==e for i,e in old.attrs["@events"].items()),
                "An existing local encounter or event changed")
        outputs[f"Data/Map{mid}.rxdata"]=result
    for rel,body in outputs.items():
        target=out/rel
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(body)
    summary={"qa_only":True,"threshold_requires_three_story_endings":True,"new_floors":{m:len(r["add"]) for m,r in plans.items()},
              "events":{m:r["events"] for m,r in plans.items()},"files":{n:sha256(b).hexdigest() for n,b in outputs.items()}}
    (out/"area-zero-approach-receipt.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf8")
    print("PALDEA_ZERO_GATE_OVERWORLD_APPROACH_STATIC_OK",len(TRANSITS),len(west))

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    for k in ("base","archive","pins","out"):
        ap.add_argument(k,type=Path)
    a=ap.parse_args()
    stage(a.base,a.archive,a.pins,a.out)
