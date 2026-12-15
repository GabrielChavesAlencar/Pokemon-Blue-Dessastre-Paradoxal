"""Bind the Teal Mask finale to Mossui, the Den trail and Loyalty Plaza."""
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
from stage_approved_kitakami_den import EARTH as CLAY
from stage_approved_kitakami_revival import PLAZA_COLORS
from stage_approved_opening_art import child,require

M,ONI,PLAZA=8063,8076,8075
MAPS={
 M:("exteriores/43-mossui-town/mapa.png",(9,25,12,23),(15,18),PATH|GRASS|{(178,173,160),(211,208,189),(172,175,176)}),
 ONI:("exteriores/55-oni-mountain/mapa.png",(91,104,47,55),(95,49),CLAY),
 PLAZA:("exteriores/45-loyalty-plaza/mapa.png",(4,17,6,14),(5,7),PATH|GRASS|PLAZA_COLORS),
}
# Fixed, locally inspected actor/interaction pairs next to the original scenes.
# Do not place an actor in the door, on an old stance, or on an articulation
# tile that disconnects already walkable ground. No transfers are added.
SCENES={
 "apology":(M,(((19,17),(18,17)),((19,16),(18,16)),((19,18),(18,18)),
              ((18,16),(18,17)),((18,18),(17,18))),"Mossui apologizes to Ogerpon","PaldeaQAMossuiCaretaker"),
 "kieran":(ONI,(((94,50),(95,50)),((94,51),(95,51)),((93,50),(94,50)),
               ((97,50),(96,50)),((98,50),(97,50)),((94,49),(94,50))),
              "Kieran's final trial at the Dreaded Den","PaldeaQAKieran"),
 "carmine":(PLAZA,(((12,11),(13,11)),((11,11),(12,11)),((12,10),(13,10)),
                   ((14,10),(14,11)),((13,11),(12,11))),"Carmine's farewell battle at Loyalty Plaza",
             "trainer_PALDEA_QA_CARMINE"),
}
PREVIOUS={
 M:{(15,16),(16,18),(10,16),(12,17),(20,18),(2,12),(25,16)},
 ONI:{(95,49),(97,49),(96,50),(105,73),(62,51),(107,66),(113,61)},
 PLAZA:{(14,11),(13,9),(10,9),(9,10)},
}


def place(old,dry,obs,start,pairs,before,limit):
    require(start in old-obs,"Missing signed finale root")
    walkable=old-obs
    require(before<=walkable,
            f"Earlier certified interaction is no longer floor: {sorted(before-walkable)}")
    formerly=connected(walkable,start)
    # Retain the input's graph, including components reached by a different map
    # entry. This stage is not authorized to lay a road between distinct entries.
    issues=[]
    for rank,(site,stance) in enumerate(pairs):
        if site in obs|before|{start} or stance in obs or not {site,stance}<=dry:
            issues.append((rank,site,"overlap or unsigned pair"))
            continue
        room=(old|dry)-obs-{site}
        paths=set()
        try:
            for pt in sorted((before&formerly)|{stance}):
                if pt not in connected((old|paths)-obs-{site},start):
                    paths|=route(room,start,pt,old|paths)
        except RuntimeError as exc:
            issues.append((rank,site,str(exc)))
            continue
        floor=paths-old
        reachable=connected((old|floor)-obs-{site},start)
        missing=({stance}|(formerly-{site}))-reachable
        x,y=site
        neighbors=walkable&{(x+1,y),(x-1,y),(x,y+1),(x,y-1)} if site in walkable else set()
        updated=walkable|floor
        # Removing one vertex cannot otherwise affect prior connections. Check
        # every edge endpoint of that vertex, even outside the starting component.
        if neighbors:
            missing|=neighbors-connected(updated-{site},min(neighbors))
        if not missing and len(floor)<=limit:
            yield (len(floor),site in old,rank,site,stance,floor)
        else:
            issues.append((rank,site,"prior access or bounds",sorted(missing)[:20],len(floor)))
    if issues:
        print("PALDEA_KITAKAMI_ENDING_GEOMETRY",start,issues,flush=True)


def stage(base,archive,out):
    base,archive=(d.resolve(strict=True) for d in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Use a fresh QA destination")
    require(json.loads(child(base,"kitakami-mask-hunt-source.json").read_bytes())["native_boss_wins"],
            "The mask hunts must already be mounted")
    index=json.loads(child(archive,"index.json").read_bytes())["maps"]
    maps,bindings,delta,choices={}, {}, {}, {}
    for mid,(file,(l,r,t,b),start,palette) in MAPS.items():
        m,(w,h),cells=read_cells(child(base,f"Data/Map{mid}.rxdata").read_bytes())
        previous=deepcopy(m.attrs["@events"])
        obs={(e.attrs["@x"],e.attrs["@y"]) for e in previous.values()}
        img,meta=crop(archive,index,file)
        art=img.convert("RGB")
        require((w,h)==tuple(meta["tiles"]) or mid==M and (w,h)==(60,32) and tuple(meta["tiles"])==(30,32),
                "Wrong signed final map")
        old={(x,y) for y in range(h) for x in range(w) if cells[y*w+x]==385}
        dry={(x,y) for x in range(l,r+1) for y in range(t,b+1)
             if sum(c in palette for c in samples(art,(x,y)))>=27}
        key,pairs,title,sprite=next((key,pairs,title,sprite) for key,(owner,pairs,title,sprite)
                                    in SCENES.items() if owner==mid)
        pristine={(x,y) for x,y in dry if (x,y) in old or
                  cells[y*w+x]==384 and cells[y*w+x+w*h]==cells[y*w+x+2*w*h]==0}
        options=list(place(old,pristine,obs,start,pairs,PREVIOUS[mid],25))
        require(bool(options),f"Final story prevents a previous approach on Map{mid}")
        count,_,__,at,stance,addition=min(options)
        choices[key]=(mid,at,stance,title,sprite)
        for x,y in addition:
            i=y*w+x
            require(cells[i]==384 and cells[i+w*h]==cells[i+2*w*h]==0,"Previous terrain plane would change")
            cells[i]=385
        m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+struct.pack(f"<{len(cells)}H",*cells))
        maps[mid]=(m,(w,h),cells,previous)
        delta[mid]=count
    for key,(mid,at,stance,title,sprite) in choices.items():
        label="Paldea: "+title+" [QA]"
        p=event_page(sprite=sprite,script=f"PaldeaKitakamiEnding.on_actor(@event_id,get_character(0),:{key})")
        require(p.attrs["@trigger"]==0 and not p.attrs["@through"] and
                abs(at[0]-stance[0])+abs(at[1]-stance[1])==1,"Bad final scene configuration")
        eid=actor(maps[mid][0].attrs["@events"],at,label.encode("ascii"),[p])
        bindings[key]={"mapid":mid,"id":eid,"position":at,"stance":stance,"label":label}
    shutil.copytree(base,out)
    for mid,(m,shape,cells,was) in maps.items():
        raw=serialize(m,EVENT_CLASSES)
        n,ds,grid=read_cells(raw)
        require(m==n and shape==ds and cells==grid and all(n.attrs["@events"][k]==ev for k,ev in was.items()),
                "An earlier quest actor was overwritten")
        (out/f"Data/Map{mid}.rxdata").write_bytes(raw)
    source=child(base,"paldea-opening-starter.rb").read_text(encoding="utf-8")
    require("module PaldeaKitakamiMasks\n" in source and "module PaldeaKitakamiEnding\n" not in source,
            "Missing Mask Squad runtime")
    table="BLUE_PALDEA_KITAKAMI_ENDING={\n"+",\n".join(f'  {kind}:[{r["mapid"]},{json.dumps(r["stance"])}.freeze,'
          f'{json.dumps(r["label"])}.freeze].freeze' for kind,r in bindings.items())+"\n}.freeze\n"
    path=out/"paldea-opening-starter.rb"
    path.write_text(source+"\n"+table+
                    (ROOT/"qa/paldea_campaign/paldea_kitakami_ending.rb").read_text(encoding="utf-8"),encoding="utf-8")
    subprocess.run(["ruby","-c",str(path)],check=True)
    require(all(p.read_bytes()==(out/"Data"/p.name).read_bytes() for p in (base/"Data").iterdir()
                if p.name not in {f"Map{mid}.rxdata" for mid in maps}),"Unrelated data changed")
    (out/"kitakami-main-ending-source.json").write_text(json.dumps({"new_bindings":bindings,"added_dry":delta,
        "native_ogerpon_battles":4,"true_capture_then_farewell_required":True,
        "awards_teal_mask_ending":True,"mochi_mayhem":False,"campaign_installed":False,"engine_tested":False},
        indent=2)+"\n",encoding="utf-8")
    print("PALDEA_KITAKAMI_ENDING_STATIC_OK",len(bindings),delta)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("base","archive","out"):p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    stage(a.base,a.archive,a.out)
