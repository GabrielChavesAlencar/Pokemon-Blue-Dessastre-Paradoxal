"""QA-only high/low Route 8 and Ambrette using authored layout and commands."""
from collections import Counter
import importlib.util
import json
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location("cave_native",ROOT/"qa/kalos_connecting_native/overlay.py")
cave=importlib.util.module_from_spec(spec)
spec.loader.exec_module(cave)
r04=cave.r04
need=cave.need
import kalos_ambrette as author

LABELS=cave.LABELS|author.LABELS
START=(11,17)
TRANSFERS=("AMBRETTE","LAB_FOSSEIS","AMBRETTE","AQUARIO_AMBRETTE",
           "R08_BAIXA","AQUARIO_AMBRETTE","AMBRETTE","R08_ALTA")
# Corner with an authored no-connection boundary and the adjacent path.
WALLS={"AMBRETTE":((33,14),6,(34,14)),"R08_BAIXA":((10,3),8,(10,2))}
CHANGED=("R08_ALTA",*author.LABELS)


def aliases(index,files):
    old=set(index)
    on_disk={int(m[1]) for n in files if (m:=r04.SLOT.fullmatch(n))}
    need(old<=on_disk,"An existing map is missing")
    slots=sorted(set(range(1,442))-old-on_disk-r04.EXCLUDED)
    need(len(slots)>=len(LABELS),"No sufficient quarantined aliases")
    return dict(zip(sorted(LABELS),slots[:len(LABELS)],strict=True))


def geometry(sheets,ids,marker,cave_layout):
    prior,_,_=cave.geometry(sheets,{n:ids[n] for n in cave.LABELS},marker,cave_layout)
    layouts=r04.opening_layouts(route_seven=True,connecting=True,ambrette=True)
    need(set(layouts)==set(ids)==set(LABELS) and len(set(ids.values()))==28,"Wrong Ambrette shape")
    layouts["CAVERNA_CONEXAO"]=cave_layout
    links,actors,ground,wall_tiles={},{},{},{}
    for area in CHANGED:
        sheet=sheets[layouts[area]["kanto_map_role"]]
        obj,dry=r04.native_map(layouts[area],sheet)
        ports=r04.ports_for(area,layouts,dry)
        for p in ports:
            page=r04.event_page(warp=(ids[p["target"]],*p["arrival"]),touch=True)
            page.attrs["@list"][0].attrs["@parameters"][4]=p["arrival_direction"]
            x,y=p["trigger"]
            event=p["event"]
            obj.attrs["@events"][event]=r04.ruby("RPG::Event",id=event,x=x,y=y,name=b"QA Ambrette portal",pages=[page])
            links[area,p["target"]]=p
        npcs=cave.author.bind_events(obj,area,dry,ports,marker)
        npcs+=author.bind_events(obj,area,dry,ports,marker)
        actors[area]={item["event"]:tuple(item["tile"]) for item in npcs}
        ground[area]=dry-{tuple(p["trigger"]) for p in ports}-set(actors[area].values())
        if area in WALLS:
            standing,_,wall=WALLS[area]
            need(standing in ground[area] and wall not in dry and (standing if area=="AMBRETTE" else wall)==tuple(layouts[area]["landmarks"][
                {"AMBRETTE":"fronteira_r09","R08_BAIXA":"fronteira_cyllage"}[area]]),"Named authored frontier is open")
            node=layouts[area]["local_tile_slots"][wall[1]][wall[0]]
            wall_tiles[area]=node[0]
        prior[f"Map{ids[area]:03d}.rxdata"]=r04.serialize(obj,r04.EVENT_CLASSES)
    actual=set(links)
    expected={edge for a,b in author.EDGES for edge in ((a,b),(b,a))}|{("R08_ALTA","CAVERNA_CONEXAO")}
    need(actual==expected and len(prior)==28,"Future R09/Cyllage must not enter the fixture")
    area,at="R08_ALTA",START
    route=[]
    def walk(target):
        nonlocal at
        for (x,y),d in r04.path(at,target,ground[area]):
            route.append(("W",ids[area],x,y,d))
        at=target
    def interact(event,count=1):
        x,y=actors[area][event]
        candidates=[]
        for dx,dy in ((0,1),(-1,0),(1,0),(0,-1)):
            key=(x+dx,y+dy)
            if key in ground[area]:
                try: steps=r04.path(at,key,ground[area])
                except ValueError: continue
                candidates.append((len(steps),key))
        need(candidates,"Authored Ambrette NPC unreachable")
        walk(min(candidates)[1])
        for _ in range(count):
            route.append(("A",ids[area],*at,event,r04.direction(at,(x,y))))
    def wall():
        position,d,_=WALLS[area]
        walk(position)
        route.append(("B",ids[area],*at,d,wall_tiles[area]))
    for i,dest in enumerate(TRANSFERS):
        if i==1:
            interact(701)
            wall()
        elif i==2:
            interact(701,5) # no fossil, cancel, decline, restore, no duplicate
        elif i==4:
            interact(701) # pre-owned rod; no extra grant
        elif i==5:
            interact(701)
            wall()
        g=links[area,dest]
        walk(tuple(g["standing"]))
        route.append(("T",ids[area],*at,g["event"],r04.direction(at,tuple(g["trigger"])),ids[dest],
                      *g["arrival"],g["arrival_direction"]))
        area,at=dest,tuple(g["arrival"])
    counts=dict(Counter(r[0] for r in route))
    need({k:v for k,v in counts.items() if k!="W"}=={"A":8,"B":2,"T":8} and
         area=="R08_ALTA" and at==START,"Wrong Ambrette itinerary")
    return prior,route,{"ids":ids,"walk":counts,"transfers":TRANSFERS,"start":(ids[area],*START)}


def stage(base,out):
    need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("RUNNER_ENVIRONMENT")=="github-hosted",
         "Hosted disposable Windows only")
    work=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    base=base.resolve(strict=True)
    out=out.absolute()
    need(base==work/"BlueFontes" and out==work/"kalos-ambrette-native-overlay" and not out.exists() and not out.is_symlink(),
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
                 cave.author.RUNTIME,author.RUNTIME):
        files[name]=(ROOT/"scripts/regions"/name).read_bytes()
    files["movement_qa.rb"]=(ROOT/"qa/kalos_connecting_native/check_cave.rb").read_bytes()
    out.mkdir()
    for name,data in files.items():
        with (out/name).open("xb") as fh:
            fh.write(data)
    print("KALOS_AMBRETTE_AUTHOR_REHEARSAL:"+str(meta["walk"]),flush=True)

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
