"""Compile the first Dreaded Den visit on signed Hall, mountain and cave drawings."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess

from compose_approved_opening_transfers import read_cells
from build_johto_events import EVENT_CLASSES, event_page
from mount_approved_cabo_poco_path import ROOT, RubyData
from mount_approved_gym_towns import crop
from mount_approved_league_caves import SITES as CAVES
from mount_approved_player_home import connected
from mount_approved_sector_group import shade, stage_group
from paldea_cabo_poco import serialize
from stage_approved_cove_descent import actor, samples
from stage_approved_farewell_gate import command
from stage_approved_kitakami_signs import route
from stage_approved_opening_art import child, require

HALL,MOUNTAIN,DEN=8073,8076,8078
KEYS={HALL:"kitakami_hall",MOUNTAIN:"oni_mountain",DEN:"dreaded_den"}
FILES={HALL:"exteriores/47-kitakami-hall/mapa.png",MOUNTAIN:"exteriores/55-oni-mountain/mapa.png",
       DEN:"cavernas/c002-dreaded-den/mapa.png"}
EARTH={(191,169,136),(170,150,116),(203,183,153),(181,167,141),(234,224,199),(200,184,155),(220,206,177),
       (219,205,179),(151,173,96),(201,184,135),(152,180,105),(147,154,98),(194,176,122),(177,163,148),
       (225,215,188),(184,169,145),(205,190,166),(194,183,159),(241,231,204),(210,193,161),(241,234,213),
       (151,140,116),(139,175,102),(115,157,101),(166,165,117),(152,172,100),(154,138,113)}
COURT={(199,190,170),(223,211,185),(121,109,92),(179,161,138)}
TRAIL={(201,184,135),(194,176,122),(234,224,199),(220,206,177),(225,215,188),(241,231,204)}
CAVERN=shade(65,129,(10,18),(17,33))
SITES={
    HALL:((0,16,2,24),(11,22),EARTH|COURT,60),
    MOUNTAIN:((58,116,23,83),(105,73),EARTH,190),
    DEN:((8,12,7,14),(10,13),CAVERN,25),
}
ACTORS={
    "to_mountain":(HALL,(1,2),(1,3),"Hall trail to Oni Mountain",(MOUNTAIN,105,73,4)),
    "to_hall":(MOUNTAIN,(105,74),(105,73),"Oni Mountain return to Kitakami Hall",(HALL,1,3,2)),
    "kieran":(MOUNTAIN,(96,49),(97,49),"Kieran at the Dreaded Den approach",None),
    "to_den":(MOUNTAIN,(95,48),(95,49),"Dreaded Den cave mouth",(DEN,10,13,8)),
    "from_den":(DEN,(10,14),(10,13),"Dreaded Den exit",(MOUNTAIN,95,49,2)),
    "survey":(DEN,(10,8),(10,9),"Search the Dreaded Den",None),
}

def patch(base,archive,out):
    base,archive=(d.resolve(strict=True) for d in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Fresh QA output required")
    receipts=json.loads(child(base,"kitakami-signs-source.json").read_bytes())
    require(receipts["board_count"]==2 and not receipts["campaign_installed"],"Kitakami fieldwork input required")
    idx=json.loads(child(archive,"index.json").read_bytes())["maps"]
    owner=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    art,maps,report={}, {}, {}
    for mid,site in KEYS.items():
        require([k for k,row in owner.items() if row["id"]==mid]==["paldea:sv:"+site],"MapID owner conflict")
        im,meta=crop(archive,idx,FILES[mid])
        native,shape,cells=read_cells(child(base,f"Data/Map{mid}.rxdata").read_bytes())
        require(shape==tuple(meta["tiles"]),"Map geometry differs from signed art")
        art[mid]=im.convert("RGB")
        maps[mid]=(native,deepcopy(native.attrs["@events"]),shape,cells)
    hall,mountain=art[HALL],art[MOUNTAIN]
    pts=[(x,y) for x in range(13,hall.width,32) for y in range(19,hall.height,32)
         if x+104*32<mountain.width and y+71*32<mountain.height]
    matches=sum(hall.getpixel((x,y))==mountain.getpixel((x+104*32,y+71*32)) for x,y in pts)
    require(len(pts)>=400 and matches/len(pts)>.98,"Hall and Mountain overlap changed")
    mouth=samples(mountain,(95,48))
    require(mouth.count((44,42,49))>=16 and
            sum(c in TRAIL for c in samples(mountain,(95,49)))>=26,"No authenticated cave frontage")
    for mid,(m,past,(w,h),cells) in maps.items():
        (l,r,t,b),start,colors,max_open=SITES[mid]
        occupied={(e.attrs["@x"],e.attrs["@y"]) for e in past.values()}
        future={xy for mp,xy,*_ in ACTORS.values() if mp==mid}
        require(not future&occupied,"Covered existing event")
        stances={xy for mp,_,xy,*_ in ACTORS.values() if mp==mid}
        if mid==MOUNTAIN:
            stances.add((63,48))  # earlier signed terrace walk, not a generic climb
        dry={(x,y) for x in range(l,r+1) for y in range(t,b+1)
             if sum(k in colors for k in samples(art[mid],(x,y)))>=28}
        old={(x,y) for y in range(h) for x in range(w) if cells[y*w+x]==385}
        preferred={loc for loc in dry if sum(c in TRAIL for c in samples(art[mid],loc))>=28}
        available=(dry|old)-occupied-future
        selected=set()
        for xy in sorted(stances):
            selected|=route(available,start,xy,old|preferred|selected)
        actual=connected((old|selected)-occupied-future,start)
        require(stances<=actual and 0<len(selected-old)<=max_open,"Unreachable foothill or unbounded spill")
        if mid==HALL:
            require({(13,23),(7,9)}<=actual,"Mossui return or second sign blocked")
        for x,y in selected-old:
            i=y*w+x
            require(cells[i]==384 and cells[i+w*h]==cells[i+2*w*h]==0,"Terrain or metadata overlap")
            cells[i]=385
        m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+struct.pack(f"<{len(cells)}H",*cells))
        report[mid]={"added_dry":len(selected-old),"free":actual}
    rows={}
    for key,(mid,xy,stance,label,go) in ACTORS.items():
        m=maps[mid][0]
        name="Paldea: "+label+" [QA]"
        require(abs(xy[0]-stance[0])+abs(xy[1]-stance[1])==1,"Scene approach changed")
        if go:
            dest,x,y,face=go
            require((x,y) in report[dest]["free"],"Obstructed reciprocal landing")
            page=event_page(warp=(dest,x,y))
            guard=f"PaldeaKitakamiDen.on_pass?(@event_id,get_character(0),:{key})"
            page.attrs["@list"]=[command(*row) for row in [
                (111,0,[12,guard.encode("ascii")]),(201,1,[0,dest,x,y,face,0]),(412,0,[]),(0,0,[])]]
        else:
            page=event_page(sprite="PaldeaQAKieran" if key=="kieran" else "",
                            script=f"PaldeaKitakamiDen.on_{key}(@event_id,get_character(0))")
        require(page.attrs["@trigger"]==0 and not page.attrs["@through"],"Scene action must not auto-run")
        eid=actor(m.attrs["@events"],xy,name.encode("ascii"),[page])
        rows[key]={"mapid":mid,"at":xy,"stance":stance,"label":name,"id":eid,"landing":go}
    shutil.copytree(base,out)
    hashes={}
    for mid,(m,past,shape,cells) in maps.items():
        raw=serialize(m,EVENT_CLASSES)
        parsed,dims,plane=read_cells(raw)
        require(parsed==m and dims==shape and plane==cells and all(parsed.attrs["@events"][k]==v
                for k,v in past.items()),"Native binary changed a prior story actor")
        (out/f"Data/Map{mid}.rxdata").write_bytes(raw)
        hashes[mid]=sha256(raw).hexdigest()
    runtime=child(base,"paldea-opening-starter.rb").read_text(encoding="utf-8")
    require("module PaldeaKitakamiSigns\n" in runtime and "module PaldeaKitakamiDen\n" not in runtime,
            "Wrong prerequisite runtime")
    table="BLUE_PALDEA_KITAKAMI_DEN={\n"+",\n".join(f'  {k}:[{v["mapid"]},{json.dumps(v["stance"])}.freeze,'
            f'{json.dumps(v["label"])}.freeze].freeze' for k,v in rows.items())+"\n}.freeze\n"
    body=(ROOT/"qa/paldea_campaign/paldea_kitakami_den.rb").read_text(encoding="utf-8")
    path=out/"paldea-opening-starter.rb"
    path.write_text(runtime+"\n"+table+body,encoding="utf-8")
    subprocess.run(["ruby","-c",str(path)],check=True)
    require(all(p.read_bytes()==(out/"Data"/p.name).read_bytes()
            for p in (base/"Data").iterdir() if p.name not in {f"Map{mid}.rxdata" for mid in maps}),
            "Unrelated data touched")
    (out/"kitakami-first-den-source.json").write_text(json.dumps({"events":rows,"binary_sha256":hashes,
        "added_dry":{mid:spec["added_dry"] for mid,spec in report.items()},"alignment":[matches,len(pts)],
        "cave_grid_is_approved_2d_adaptation":True,"festival_unlocked_by_cave_visit":False,
        "campaign_installed":False,"engine_tested":False},indent=2)+"\n",encoding="utf-8")
    print("PALDEA_KITAKAMI_FIRST_DEN_STATIC_OK",len(rows),[(k,v["added_dry"]) for k,v in report.items()])

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ("base","archive","terrain","out"):
        p.add_argument("--"+arg,type=Path,required=True)
    a=p.parse_args()
    stage_group(a.base,a.archive,a.terrain,[spec for spec in CAVES if spec[0]==DEN],
                "kitakami-exteriors-terrain-receipt.json",10,"kitakami-den-shape-receipt.json",
                "PALDEA_APPROVED_FIRST_DEN_ART_STATIC_OK")
    patch(a.terrain,a.archive,a.out)
