"""Build exact R06/Parfum route and action itinerary against unchanged author sources."""
from collections import Counter
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location("r05",ROOT/"qa/kalos_r05_native/overlay.py")
r05=importlib.util.module_from_spec(spec)
spec.loader.exec_module(r05)
r04=r05.r04
need=r05.need
START=(19,9)
TRANSFERS=("R06","PARFUM_JARDIM","R06","R07_LESTE")
# real authored content index: butler, tracks, both Shauna posts.
ACTIONS=(401,404,402,404,405,403,405,404,401,401)

def parfum(sheets,ids,marker):
    files,_,_=r05.make(sheets,ids,marker)
    shapes=r04.opening_layouts(camphrier=True)
    areas=("R07_LESTE","R06","PARFUM_JARDIM")
    grounds,ports={},{}
    for area in areas:
        layout=shapes[area]
        _,walk=r04.native_map(layout,sheets[layout["kanto_map_role"]])
        original=r04.ports_for(area,shapes,walk)
        events=r04.loads(files[f"Map{ids[area]:03d}.rxdata"]).attrs["@events"]
        for g in original:
            page,=events[g["event"]].attrs["@pages"]
            need(page.attrs["@trigger"]==1,"Authored portal not native")
            ports[area,g["target"]]=g
        grounds[area]=walk-{tuple(g["trigger"]) for g in original}-{tuple(n[1]) for n in r05.west.NPCS.get(area,())}
    lab=r04.loads(files[f"Map{ids['PARFUM_JARDIM']:03d}.rxdata"]).attrs
    npcs={}
    for event_id,pos,name,callback in r05.west.NPCS["PARFUM_JARDIM"]:
        event=lab["@events"][event_id].attrs
        need((event["@x"],event["@y"])==tuple(pos) and event["@name"]==name.encode(),"Wrong garden author event")
        page,=event["@pages"]
        op=page.attrs["@list"][0].attrs
        need(page.attrs["@trigger"]==0 and op["@code"]==355 and
             op["@parameters"]==[f"BlueKalosCamphrier.{callback}".encode()],"Garden callback differs")
        npcs[event_id]=pos
    area="R07_LESTE"
    at=START
    trail=[]
    def walk(point):
        nonlocal at
        for (x,y),d in r04.path(at,point,grounds[area]):
            trail.append(("W",ids[area],x,y,d))
        at=point
    def transfer(dest, denied=False):
        nonlocal area,at
        g=ports[area,dest]
        walk(tuple(g["standing"]))
        d=r04.direction(at,tuple(g["trigger"]))
        if denied:
            trail.append(("D",ids[area],*at,g["event"],d))
        else:
            trail.append(("T",ids[area],*at,g["event"],d,ids[dest],*g["arrival"],g["arrival_direction"]))
            area,at=dest,tuple(g["arrival"])
    transfer("R06",True)
    transfer("R06")
    transfer("PARFUM_JARDIM")
    for eid in ACTIONS:
        x,y=npcs[eid]
        options=[]
        for dx,dy in ((0,1),(-1,0),(1,0),(0,-1)):
            p=x+dx,y+dy
            if p in grounds[area]:
                try: steps=r04.path(at,p,grounds[area])
                except ValueError: continue
                options.append((len(steps),p))
        need(options,"Unreachable maze action")
        walk(min(options)[1])
        trail.append(("A",ids[area],*at,eid,r04.direction(at,(x,y))))
    transfer("R06")
    transfer("R07_LESTE")
    walk((5,9))
    trail.append(("B",ids[area],*at,4))
    need(area=="R07_LESTE" and at==(5,9),"Wrong terminal bridge")
    counts=dict(Counter(row[0] for row in trail))
    need(counts["W"]>125 and {k:v for k,v in counts.items() if k!="W"}=={"A":10,"B":1,"T":4,"D":1},
         "Unexpected authored route scale")
    return files,trail,{"ids":ids,"start":(ids["R07_LESTE"],*START),"steps":counts,"transfers":TRANSFERS}


def stage(base,out):
    need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("RUNNER_ENVIRONMENT")=="github-hosted",
         "GitHub hosted Windows only")
    work=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    base=base.resolve(strict=True)
    out=out.absolute()
    need(base==work/"BlueFontes" and out==work/"kalos-r06-parfum-overlay" and not out.exists() and not out.is_symlink(),
         "Detached fixture boundary")
    raw=r04.read(base,"Data/MapInfos.rxdata")
    need(sha256(raw).hexdigest()==r04.BASE_INDEX,"Exact pinned product changed")
    old=r04.loads(raw)
    ids=r05.aliases(old,[p.name for p in (base/"Data").iterdir()])
    roster=json.loads(r04.read(base,"Data/blue-kanto-install.json"))["maps"]
    stock=r04.loads(r04.read(base,"Data/Tilesets.rxdata"))
    need(all(type(roster[k]) is int and roster[k] in old for k in ("5","7")),"Installed donors unconfirmed")
    sheets={k:r04.native_role(base,k,roster[k],stock)[0] for k in ("5","7")}
    sprites=[n for n in (*r04.MARKERS,"Object ball") if (base/f"Graphics/Characters/{n}.png").is_file() and
             r04.read(base,f"Graphics/Characters/{n}.png").startswith(bytes.fromhex("89504e470d0a1a0a"))]
    need(sprites,"No approved portrait marker")
    files,trail,meta=parfum(sheets,ids,sprites[0])
    replacement=old.copy()
    order=max(row.attrs["@order"] for row in old.values())
    for n,key in enumerate(sorted(ids),1):
        replacement[ids[key]]=r04.ruby("RPG::MapInfo",name=("QA Kalos - "+r05.LABELS[key]).encode(),
            parent_id=0,order=order+n,expanded=False,scroll_x=0,scroll_y=0)
    index=r04.serialize(replacement)
    parsed=r04.loads(index)
    need(set(parsed)-set(old)==set(ids.values()) and all(parsed[k]==v for k,v in old.items()),
         "Existing MapInfos rows changed")
    files["MapInfos.rxdata"]=index
    files["manifest.qa.json"]=json.dumps(meta,sort_keys=True).encode("ascii")
    files["steps.txt"]="".join(",".join(map(str,x))+"\n" for x in trail).encode("ascii")
    for name in ("KalosOpeningStory.rb","KalosPostViola.rb",r05.west.RUNTIME):
        files[name]=(ROOT/"scripts/regions"/name).read_bytes()
    out.mkdir()
    for name,raw in files.items():
        with (out/name).open("xb") as file:
            file.write(raw)
    print("KALOS_R06_PARFUM_STAGED:"+str(meta["steps"]),flush=True)


if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
