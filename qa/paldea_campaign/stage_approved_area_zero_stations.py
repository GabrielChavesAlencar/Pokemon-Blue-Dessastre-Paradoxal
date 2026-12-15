"""Attach Area Zero doors and four station panels to the approved dry staging layout."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import argparse

from connect_approved_poco_seam import read_cells
from mount_approved_cabo_poco_path import ROOT, loads, serialize
from mount_approved_player_home import connected
from build_johto_events import EVENT_CLASSES, event_page, ruby
from stage_approved_opening_art import child, require

# sector ordinals come from the pinned stage_group SITES receipt, not a newly
# estimated world-map seam. All user-facing transfers are in the same region.
GROUPS={(8050,0),(8050,1),(8051,0),(8052,0),(8053,0),
        (8054,0),(8055,0),(8056,0)}
KINDS=[
    ("entry", (8050,0), (8050,1), "portal", None),
    ("gate_exit", (8050,1), (8050,0), "portal", None),
    ("descent", (8050,1), (8051,0), "portal", None),
    ("gate_out", (8051,0), (8050,1), "portal", None),
    ("lab_in", (8051,0), (8056,0), "portal", None),
    ("lab_out", (8056,0), (8051,0), "portal", None),
]
for n in range(1,5):
    KINDS += [(f"station_{n}_in", (8051,0), (8051+n,0), "station_in",n),
              (f"station_{n}_out", (8051+n,0), (8051,0), "station_out",n),
              (f"station_{n}_terminal", (8051+n,0), None, "station_terminal",n)]

def command(code, indent, params):
    return ruby("RPG::EventCommand",code=code,indent=indent,parameters=params)

def step(a,b):
    return abs(a[0]-b[0])+abs(a[1]-b[1])

def stage(base, pins_file, out):
    base=base.resolve(strict=True)
    require(not out.exists() and not out.resolve().is_relative_to(base),"Use a fresh QA output")
    pins=json.loads(pins_file.read_bytes())
    expected={f"Data/Map{i}.rxdata" for i in range(8050,8057)}|{"area-zero-terrain-receipt.json"}
    require(set(pins)==expected,"Expected exact native Area Zero input pins")
    data={}
    for name,digest in pins.items():
        data[name]=child(base,name).read_bytes()
        require(sha256(data[name]).hexdigest()==digest,"Area Zero staging input changed: "+name)
    receipt=json.loads(data["area-zero-terrain-receipt.json"])
    require(not receipt["campaign_installed"] and receipt["portals"]==0,"Unexpected existing Area Zero campaign")
    owners=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    names={8050:"zero_gate",8051:"area_zero_descent",8052:"research_station_1",8053:"research_station_2",
           8054:"research_station_3",8055:"research_station_4",8056:"zero_lab"}
    require(all([n for n,o in owners.items() if o["id"]==mid]==["paldea:sv:"+name] and
                owners["paldea:sv:"+name]["owner"]=="paldea" for mid,name in names.items()),"MapID owner changed")
    by_id={r["mapid"]:r for r in receipt["maps"]}
    maps={}
    parts={}
    landings={}
    used={}
    for mid in names:
        origin=data[f"Data/Map{mid}.rxdata"]
        obj,shape,layers=read_cells(origin)
        w,h=shape
        require(tuple(by_id[mid]["grid"])==shape and not obj.attrs["@events"],"Unreviewed map dimensions or events")
        floor={(i%w,i//w) for i,c in enumerate(layers[:w*h]) if c==385}
        maps[mid]=obj
        used[mid]=set()
        for ordinal,sector in enumerate(by_id[mid]["sectors"]):
            part_key=(mid,ordinal)
            if part_key not in GROUPS:
                continue
            a=tuple(sector["anchor"])
            require(not sector["portal_open"] and a in floor,"Invalid approved entry anchor")
            area=connected(floor,a)
            require(len(area)==sector["dry_cells"],"A staged Area Zero sector is not physically isolated")
            require(a not in used[mid],"Duplicate landing")
            parts[part_key]=(a,area)
            landings[part_key]=a
            used[mid].add(a)
    require(parts.keys()==GROUPS,"Area Zero sector set changed")
    bound=[]
    summary=[]
    for name,(mid,ord_),target,kind,n in KINDS:
        anchor,floor=parts[(mid,ord_)]
        # Touch events use distinct verified floor cells away from arrival
        # points. Keep an unoccupied physical neighbor as a player approach.
        candidates=sorted(floor-used[mid],key=lambda p:(-step(p,anchor),p[1],p[0]))
        chosen=None
        for at in candidates:
            if step(at,anchor)<2:
                continue
            approach=next((p for p in sorted(floor-used[mid]) if step(at,p)==1),None)
            if approach is not None:
                chosen=(at,approach)
                break
        require(chosen is not None,"No independent dry cell for "+name)
        (x,y),approach=chosen
        used[mid].update({(x,y),approach})
        actor_name="Paldea: Area Zero "+name+" [QA]"
        fn=f"PaldeaAreaZeroPhysical.{'portal?' if target else 'panel'}(:{name}, @event_id, get_character(0))"
        if target:
            dest=target[0]
            dx,dy=landings[target]
            page=event_page(warp=(dest,dx,dy),touch=True)
            page.attrs["@list"]=[command(111,0,[12,fn.encode()]),command(201,1,[0,dest,dx,dy,2,0]),
                                  command(412,0,[]),command(0,0,[])]
        else:
            page=event_page(script=fn)
            # Walk onto the reviewed panel approach; no inferred sprite.
            page.attrs["@trigger"]=1
            page.attrs["@through"]=True
        require(page.attrs["@trigger"]==1 and page.attrs["@through"],"Unexpected Area Zero trigger")
        events=maps[mid].attrs["@events"]
        eid=max(events,default=0)+1
        events[eid]=ruby("RPG::Event",id=eid,name=actor_name.encode(),x=x,y=y,pages=[page])
        bound.append(f'[:{name},{mid},{eid},{json.dumps(actor_name)},{x},{y},:{kind},{n if n else "nil"}]')
        summary.append({"map_id":mid,"event_id":eid,"coordinate":[x,y],"role":name,
                        "approach":approach,"target":[target[0],*landings[target]] if target else None})
    src=Path(__file__).parent
    runtime="\n".join((src/name).read_text(encoding="utf8") for name in (
        "paldea_area_zero_story_gate.rb","paldea_area_zero_physical.rb"))
    runtime+="\nPaldeaAreaZeroPhysical.bind!([\n"+",\n".join(bound)+"\n])\n"
    files={"area-zero-station-runtime.rb":runtime.encode()}
    for mid,m in maps.items():
        rel=f"Data/Map{mid}.rxdata"
        packed=serialize(m,EVENT_CLASSES)
        final,_,layers=read_cells(packed)
        origin,_,old_layers=read_cells(data[rel])
        require(final==m and layers==old_layers and
                {k:v for k,v in final.attrs.items() if k!="@events"}==
                {k:v for k,v in origin.attrs.items() if k!="@events"},"Unrelated Area Zero map data changed")
        files[rel]=packed
    for rel,body in files.items():
        p=out/rel
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(body)
    (out/"area-zero-station-stage.json").write_text(json.dumps({"qa_only":True,
        "overworld_ingress":False,"professor_battle_installed":False,"credits_enabled":False,
        "events":summary,"files":{rel:sha256(body).hexdigest() for rel,body in files.items()}},indent=2)+"\n",encoding="utf8")
    print("PALDEA_AREA_ZERO_PHYSICAL_STATIONS_STATIC_OK",len(summary),len(maps))

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    for key in ("base","pins","out"):
        ap.add_argument(key,type=Path)
    p=ap.parse_args()
    stage(p.base,p.pins,p.out)
