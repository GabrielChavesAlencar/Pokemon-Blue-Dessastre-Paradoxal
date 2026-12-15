"""Certify local Savanna travel and its painted Plaza stairs; leave outside seams closed."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct

from compose_approved_opening_transfers import read_cells
from mount_approved_cabo_poco_path import ROOT,RubyData
from build_johto_events import EVENT_CLASSES
from mount_approved_gym_towns import crop
from mount_approved_player_home import connected
from paldea_cabo_poco import serialize
from stage_approved_cove_descent import samples
from stage_approved_opening_art import child,require

MID=8082
PIVOT=(17,30)
NORTH=((17,30),(16,30),(16,29),(16,28),(16,27),(16,26),(17,26),(18,26),(18,25),
       (18,24),(18,23),(18,22),(18,21),(18,20),(18,19),(17,19),(17,18),(16,18),
       (15,18),(14,18),(14,17),(14,16),(14,15),(14,14),(14,13),(13,13),(13,12),
       (12,12),(11,12),(10,12),(10,11),(9,11),(9,10),(8,10),(8,9),(8,8))
SOUTH=((17,30),(16,30),(15,30),(15,31),(15,32),(15,33),(15,34),(14,34),(14,35),
       (14,36),(14,37),(14,38),(14,39),(14,40),(14,41),(14,42),(14,43),(14,44),
       (14,45),(13,45),(12,45),(11,45),(10,45))
STAIRS=((10,44),(10,43),(10,42),(10,41))
ARENA={(9,41),(9,42),(9,43),(9,44)}|set(STAIRS)
PINK={(226,168,166),(211,153,151),(237,241,230)}
QUARTZ={(197,214,209),(234,242,224),(185,202,197),(187,204,199)}
COURT={(203,123,156),(234,242,224),(242,238,230)}
RIM={(121,192,205),(184,214,216),(212,233,228),(228,238,235)}
UNARMED_MOUTH={(3,3),(12,43)}  # Drawn cave mouths are not this path's entrance.


def land(c):
    r,g,b=c
    if 173<=r<=222 and 18<=r-g<=23 and 48<=g-b<=65:return "sand"
    if 151<=r<=198 and -3<=r-g<=9 and 56<=g-b<=65:return "grass"
    if 155<=r<=196 and r-g==36 and g-b==42:return "dry_plateau"
    return None


def inspect(img,index,raw,prior):
    m,(w,h),cells=read_cells(raw)
    require((w,h)==tuple(index["tiles"])==(63,63) and
            any(x["mapid"]==MID and x["sha256"]==index["sha256"] for x in prior["maps"]),
            "Wrong Savanna map or approved image")
    old={(x,y) for x in range(w) for y in range(h) if cells[y*w+x]==385}
    require(len(old)==18 and PIVOT in old and len(connected(old,PIVOT))==18 and not m.attrs["@events"],
            "Earlier Savanna country lane changed")
    paths=set(NORTH)|set(SOUTH)
    for seq in (NORTH,SOUTH+STAIRS):
        require(all(abs(x-u)+abs(y-v)==1 for (x,y),(u,v) in zip(seq,seq[1:])),
                "A supposed pathway skips native space")
    require(all(sum(land(p)!=None for p in samples(img,xy))>=27 for xy in paths),
            "A reviewed dry route became obstructed")
    for x,y in ARENA:
        allowed=PINK if y==44 else QUARTZ if y==43 else COURT
        require(sum(p in allowed for p in samples(img,(x,y)))==36,
                "Crispin Plaza stair or court geometry changed")
    require(not UNARMED_MOUTH&(old|paths|ARENA) and
            sum(land(p)!=None for p in samples(img,(6,7)))<27 and
            sum(land(p)!=None for p in samples(img,(5,5)))<27,
            "Unexpected change in the sealed northwestern frontage")
    # A broader topology survey may not silently invent the missing outdoor seam.
    # The narrow staged path above is independent of this diagnostic component.
    rim={(x,y) for x in range(10) for y in range(10)
         if sum(p in RIM for p in samples(img,(x,y)))>=27}
    options={(x,y) for x in range(32) for y in range(40)
             if sum(land(p)!=None for p in samples(img,(x,y)))>=27}
    require(PIVOT in options,"No exact Savanna pivot in boundary survey")
    reach=connected(options,PIVOT)
    touching=[(x,y) for x,y in sorted(rim)
              if {(x+1,y),(x-1,y),(x,y+1),(x,y-1)}&reach]
    require(len(rim)==15 and len(reach)==689 and not touching,
            "A changed Plaza rim needs a new physical ingress review")
    current=old|paths|ARENA
    require(len(current-old)<=65 and connected(current,PIVOT)==current,"Unbounded or detached Savanna tile")
    return m,(w,h),cells,current-old,{"plaza_rim_sample_cells":len(rim),"signed_land_component":len(reach),"adjacent_tiles":touching}


def stage(base,archive,out):
    base,archive=(p.resolve(strict=True) for p in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Use an isolated QA output")
    owners=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    require([k for k,v in owners.items() if v["id"]==MID]==["paldea:sv:savanna_biome"],
            "Changed Savanna registry owner")
    proof=json.loads(child(base,"blueberry-terrain-receipt.json").read_bytes())
    require(not proof["campaign_installed"],"This is a source-only path stage")
    raw=child(base,"Data/Map8082.rxdata").read_bytes()
    index=json.loads(child(archive,"index.json").read_bytes())["maps"]
    art,meta=crop(archive,index,"exteriores/59-terario-savana/mapa.png")
    art=art.convert("RGB")
    m,(w,h),cells,addon,rim_proof=inspect(art,meta,raw,proof)
    previous=list(cells)
    for x,y in addon:
        i=y*w+x
        require(cells[i]==384 and cells[i+w*h]==cells[i+2*w*h]==0,"A prior terrain plane would change")
        cells[i]=385
    m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+
                                    struct.pack(f"<{len(cells)}H",*cells))
    result=serialize(m,EVENT_CLASSES)
    observed,shape,after=read_cells(result)
    require(observed==m and shape==(w,h) and after==cells and
            {i for i,(a,b) in enumerate(zip(previous,after)) if a!=b}=={y*w+x for x,y in addon},
            "Unexpected Savanna data change")
    shutil.copytree(base,out)
    (out/"Data/Map8082.rxdata").write_bytes(result)
    require(all(p.read_bytes()==(out/"Data"/p.name).read_bytes() for p in (base/"Data").iterdir()
                if p.name!="Map8082.rxdata"),"An unrelated map changed")
    classes={"sand":[],"grass":[],"dry_plateau":[],"mixed":[]}
    exclude=ARENA|{SOUTH[-1],NORTH[-1]}
    for xy in sorted(addon-exclude):
        palette=[land(p) for p in samples(art,xy)]
        name=next((k for k in ("sand","grass","dry_plateau") if palette.count(k)>=27),"mixed")
        classes[name].append(xy)
    (out/"blueberry-savanna-walk-source.json").write_text(json.dumps({
        "mapid":MID,"art_sha256":meta["sha256"],"map_sha256":sha256(result).hexdigest(),
        "added_certified_cells":len(addon),"native_old_cells_preserved":18,
        "northwestern_frontage":NORTH[-1],"existing_junction":PIVOT,"savanna_plaza_stairs":STAIRS,
        "plaza_floor":sorted(ARENA),"exact_habitat_candidates":classes,"excluded":sorted(exclude),
        "outer_seam_survey":rim_proof,"external_travel":False,"caves_open":False,"crispin_trial_armed":False,
        "campaign_installed":False,"gameplay_tested":False},indent=2)+"\n",encoding="utf-8")
    print("PALDEA_BB_SAVANNA_LOCAL_WALK_STATIC_OK",MID,len(addon),len(ARENA),
          "northwest_and_plaza_connected","outer_seam_still_sealed")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("base","archive","out"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    stage(a.base,a.archive,a.out)
