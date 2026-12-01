"""QA-only native excavation, both remaining fights and the fossil choice."""
from collections import Counter
import importlib.util
import json
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location("entrance_native",ROOT/"qa/kalos_glittering_entrance_native/overlay.py")
entrance=importlib.util.module_from_spec(spec)
spec.loader.exec_module(entrance)
amb=entrance.amb
cave=entrance.cave
r04=entrance.r04
author=entrance.author
need=entrance.need
aliases=entrance.aliases
LABELS=entrance.LABELS
START=(25,1)
GALLERY="CINTILANTE_GALERIA"
LOWER="CINTILANTE_ESCAVACAO"
TRANSFERS=(LOWER,GALLERY,"R09","AMBRETTE")


def geometry(sheets,ids,marker,cave_layout):
    maps,_,_=entrance.geometry(sheets,ids,marker,cave_layout)
    # Read back the generated native bytes, proving our additional itinerary
    # uses exactly the already-authored maps/coordinates, not edited proxies.
    attrs={key:r04.loads(maps[f"Map{idx:03d}.rxdata"]).attrs for key,idx in ids.items()}
    layouts=r04.opening_layouts(route_seven=True,connecting=True,ambrette=True,glittering=True)
    choices=(GALLERY,LOWER,"R09")
    links,ground,actors={},{},{}
    from struct import unpack_from
    for key in choices:
        obj=attrs[key]
        width,height=obj["@width"],obj["@height"]
        data=obj["@data"].data
        passage=sheets[layouts[key]["kanto_map_role"]][1]
        dry={(x,y) for x in range(width) for y in range(height)
             if (unpack_from("<H",passage,20+2*unpack_from("<H",data,20+2*(y*width+x))[0])[0]&15)==0}
        ports=r04.ports_for(key,layouts,dry)
        for p in ports:
            event=obj["@events"][p["event"]].attrs
            need((event["@x"],event["@y"])==tuple(p["trigger"]),"Native portal coordinate drift")
            links[key,p["target"]]=p
        ground[key]=dry-{(e.attrs["@x"],e.attrs["@y"]) for e in obj["@events"].values()}
        actors[key]={num:(e.attrs["@x"],e.attrs["@y"]) for num,e in obj["@events"].items()}
    area,at=GALLERY,START
    route=[]
    def walk(target):
        nonlocal at
        for (x,y),d in r04.path(at,target,ground[area]):
            route.append(("W",ids[area],x,y,d))
        at=target
    def interact(event,label):
        x,y=actors[area][event]
        candidates=[]
        for dx,dy in ((0,1),(-1,0),(1,0),(0,-1)):
            key=(x+dx,y+dy)
            if key in ground[area]:
                try: steps=r04.path(at,key,ground[area])
                except ValueError: continue
                candidates.append((len(steps),key))
        need(candidates,"Authored excavation NPC unreachable")
        walk(min(candidates)[1])
        route.append((label,ids[area],*at,event,r04.direction(at,(x,y))))
    for i,dest in enumerate(TRANSFERS):
        if i==1:
            for event,op in ((802,"P"),(803,"G"),(801,"L"),(801,"Q"),(803,"H"),
                             (802,"C"),(802,"F"),(802,"S"),(803,"J"),(803,"N"),(803,"R"),(803,"X")):
                interact(event,op)
        p=links[area,dest]
        walk(tuple(p["standing"]))
        route.append(("T",ids[area],*at,p["event"],r04.direction(at,tuple(p["trigger"])),ids[dest],
                      *p["arrival"],p["arrival_direction"]))
        area,at=dest,tuple(p["arrival"])
    counts=dict(Counter(r[0] for r in route))
    need(counts["T"]==4 and all(counts[k]==1 for k in "PGLQHCFSJNRX") and
         (area,at)==("AMBRETTE",(33,14)),"Wrong fossil itinerary")
    return maps,route,{"ids":ids,"walk":counts,"transfers":TRANSFERS,"start":(ids[GALLERY],*START)}


def stage(base,out):
    need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("RUNNER_ENVIRONMENT")=="github-hosted",
         "Hosted disposable Windows only")
    work=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    base=base.resolve(strict=True)
    out=out.absolute()
    need(base==work/"BlueFontes" and out==work/"kalos-glittering-depth-native-overlay" and not out.exists() and not out.is_symlink(),
         "Unexpected scratch scope")
    raw=r04.read(base,"Data/MapInfos.rxdata")
    need(cave.sha(raw)==r04.BASE_INDEX,"Exact published index changed")
    old=r04.loads(raw)
    ids=aliases(old,[p.name for p in (base/"Data").iterdir()])
    roles=json.loads(r04.read(base,"Data/blue-kanto-install.json"))["maps"]
    tiles=r04.loads(r04.read(base,"Data/Tilesets.rxdata"))
    need(all(type(roles[k]) is int and roles[k] in old for k in cave.ROLES),"Missing installed native donor")
    cave_tile,layout=cave.cave_source(base,roles,tiles)
    sheets={k:r04.native_role(base,k,roles[k],tiles)[0] for k in ("5","7")}|{"36":cave_tile}
    pictures=[p for p in (*r04.MARKERS,"Object ball") if (base/f"Graphics/Characters/{p}.png").is_file() and
              r04.read(base,f"Graphics/Characters/{p}.png").startswith(bytes.fromhex("89504e470d0a1a0a"))]
    need(pictures,"No approved installed event marker")
    files,route,meta=geometry(sheets,ids,pictures[0],layout)
    new=old.copy()
    start_order=max(p.attrs["@order"] for p in old.values())
    for n,key in enumerate(sorted(ids),1):
        new[ids[key]]=r04.ruby("RPG::MapInfo",name=("QA Kalos - "+LABELS[key]).encode(),parent_id=0,
                   order=start_order+n,expanded=False,scroll_x=0,scroll_y=0)
    packed=r04.serialize(new)
    check=r04.loads(packed)
    need(set(check)-set(old)==set(ids.values()) and all(check[k]==v for k,v in old.items()),"Existing MapInfos altered")
    files["MapInfos.rxdata"]=packed
    files["manifest.qa.json"]=json.dumps(meta,sort_keys=True).encode("ascii")
    files["steps.txt"]="".join(",".join(map(str,x))+"\n" for x in route).encode("ascii")
    for name in ("KalosOpeningStory.rb","KalosPostViola.rb","KalosCamphrier.rb","KalosRouteSeven.rb",
                 cave.author.RUNTIME,amb.author.RUNTIME,author.RUNTIME):
        files[name]=(ROOT/"scripts/regions"/name).read_bytes()
    files["movement_qa.rb"]=(ROOT/"qa/kalos_connecting_native/check_cave.rb").read_bytes()
    fragments=author.source_fragments(base,ids)
    for key in author.PBS_NAMES[:2]:
        files[Path(key).name]=fragments[key]
    out.mkdir()
    for name,data in files.items():
        with (out/name).open("xb") as fh:
            fh.write(data)
    print("KALOS_GLITTERING_DEPTH_AUTHOR_REHEARSAL:"+str(meta["walk"]),flush=True)

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
