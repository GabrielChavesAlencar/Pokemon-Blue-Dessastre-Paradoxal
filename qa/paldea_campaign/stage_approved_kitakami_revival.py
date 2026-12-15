"""Bind Kieran's Loyalty Plaza battle, memorial awakening, and Hall caretaker."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import shutil
import struct
import subprocess

from compose_approved_opening_transfers import read_cells
from build_johto_events import EVENT_CLASSES,event_page
from mount_approved_cabo_poco_path import ROOT,RubyData
from mount_approved_gym_towns import crop
from mount_approved_player_home import connected
from paldea_cabo_poco import serialize
from stage_approved_cove_descent import actor,samples
from stage_approved_kitakami_signs import PATH,GRASS,route
from stage_approved_opening_art import child,require

P,H=8075,8073
PLAZA_COLORS={ (163,167,160),(179,161,138),(199,190,170),(172,153,124),(179,164,138),(179,183,176),
           (223,211,185),(121,109,92),(96,110,112),(131,144,147),(153,166,169) }
ACTORS={
 "kieran":(P,(9,9),(9,10),"Kieran returns the mask at Loyalty Plaza","PaldeaQAKieran"),
 "memorial":(P,(10,8),(10,9),"The Loyalty Plaza memorial awakens",""),
 "hall":(H,(14,11),(14,12),"Caretaker at Kitakami Hall reports where the masks went","PaldeaQAMossuiCaretaker"),
}
MAPS={
 P:("exteriores/45-loyalty-plaza/mapa.png",(4,17,6,14),(5,7),PATH|GRASS|PLAZA_COLORS,{(13,9),(14,11)}),
 H:("exteriores/47-kitakami-hall/mapa.png",(6,16,8,24),(11,22),PATH|GRASS|PLAZA_COLORS|{(177,163,148)},
    {(13,23),(7,9),(1,3),(9,12),(12,19)}),
}

def stage(base,archive,out):
    base,archive=(d.resolve(strict=True) for d in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Fresh QA storage required")
    lead=json.loads(child(base,"kitakami-crystal-source.json").read_bytes())
    require(lead["physical_cluster_turn_in"] and not lead["loyal_three_playable"] and not lead["campaign_installed"],
            "Crystal chapter prerequisite missing")
    idx=json.loads(child(archive,"index.json").read_bytes())["maps"]
    report,maps,bind={}, {}, {}
    for mid,(file,(l,r,t,b),start,palette,known) in MAPS.items():
        art,meta=crop(archive,idx,file)
        art=art.convert("RGB")
        m,(w,h),cells=read_cells(child(base,f"Data/Map{mid}.rxdata").read_bytes())
        require((w,h)==tuple(meta["tiles"]),"Approved plaza geometry changed")
        was=deepcopy(m.attrs["@events"])
        blocked={(v.attrs["@x"],v.attrs["@y"]) for v in was.values()}
        sites={xy for mp,xy,*_ in ACTORS.values() if mp==mid}
        stances={xy for mp,_,xy,*_ in ACTORS.values() if mp==mid}
        require(not sites&blocked,"A pre-existing town scene was overwritten")
        old={(x,y) for y in range(h) for x in range(w) if cells[y*w+x]==385}
        allowed={(x,y) for x in range(l,r+1) for y in range(t,b+1)
                 if sum(c in palette for c in samples(art,(x,y)))>=26}
        additions=set()
        for xy in sorted(stances):
            additions|=route((allowed|old)-blocked-sites,start,xy,old|additions)
        reach=connected((old|additions)-blocked-sites,start)
        require(stances|known<=reach and len(additions-old)<=30,"New event blocks existing physical scenes")
        for x,y in additions-old:
            i=y*w+x
            require(cells[i]==384 and cells[i+w*h]==cells[i+2*w*h]==0,"A prior graphical layer would change")
            cells[i]=385
        m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+struct.pack(f"<{len(cells)}H",*cells))
        maps[mid]=(m,(w,h),cells,was)
        report[mid]=len(additions-old)
    for kind,(mid,pos,stance,label,sprite) in ACTORS.items():
        title="Paldea: "+label+" [QA]"
        p=event_page(sprite=sprite,script=f"PaldeaKitakamiRevival.on_act(@event_id,get_character(0),:{kind})")
        require(p.attrs["@trigger"]==0 and not p.attrs["@through"] and abs(pos[0]-stance[0])+abs(pos[1]-stance[1])==1,
                "Scene placement cannot be automatically triggered")
        eid=actor(maps[mid][0].attrs["@events"],pos,title.encode("ascii"),[p])
        bind[kind]={"mapid":mid,"id":eid,"pos":pos,"stance":stance,"label":title}
    shutil.copytree(base,out)
    for mid,(m,shape,cells,was) in maps.items():
        raw=serialize(m,EVENT_CLASSES)
        observed,dims,grid=read_cells(raw)
        require(observed==m and dims==shape and cells==grid and all(observed.attrs["@events"][k]==e
                for k,e in was.items()),"Prior physical event changed")
        (out/f"Data/Map{mid}.rxdata").write_bytes(raw)
    before=child(base,"paldea-opening-starter.rb").read_text(encoding="utf-8")
    require("module PaldeaKitakamiCrystal\n" in before and "module PaldeaKitakamiRevival\n" not in before,
            "Unexpected runtime input")
    data="BLUE_PALDEA_KITAKAMI_REVIVAL={\n"+",\n".join(f'  {key}:[{r["mapid"]},{json.dumps(r["stance"])}.freeze,'
         f'{json.dumps(r["label"])}.freeze].freeze' for key,r in bind.items())+"\n}.freeze\n"
    script=out/"paldea-opening-starter.rb"
    script.write_text(before+"\n"+data+
                     (ROOT/"qa/paldea_campaign/paldea_kitakami_revival.rb").read_text(encoding="utf-8"),encoding="utf-8")
    subprocess.run(["ruby","-c",str(script)],check=True)
    require(all(p.read_bytes()==(out/"Data"/p.name).read_bytes() for p in (base/"Data").iterdir()
                if p.name not in {f"Map{mid}.rxdata" for mid in maps}),"Unrelated regional data changed")
    (out/"kitakami-revival-source.json").write_text(json.dumps({"bindings":bind,"added_signed_cells":report,
        "memorial_awakens":True,"masks_hunt_mounted":False,"campaign_installed":False,"engine_tested":False},
        indent=2)+"\n",encoding="utf-8")
    print("PALDEA_KITAKAMI_REVIVAL_STATIC_OK",len(bind),report)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("base","archive","out"): p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    stage(a.base,a.archive,a.out)
